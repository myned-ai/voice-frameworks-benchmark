"""LiveKit AgentSession pipeline with benchmark PCM input and output."""

import asyncio
import dataclasses
import os
import time

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from livekit import rtc
from livekit.agents import (
    DEFAULT_API_CONNECT_OPTIONS,
    NOT_GIVEN,
    Agent,
    AgentSession,
    stt,
)
from livekit.agents.voice import io
from livekit.plugins import openai, silero

RATE = 16000
# Aligned endpointing (docs/methodology.md "Endpoint alignment"): Silero 0.5 on / 0.35 off (on LiveKit's smoothed
# probability), 64 ms onset, 600 ms of silence (19 x 32 ms frames) to stop.
SILENCE_S = int(os.environ.get("ENDPOINT_SILENCE_MS", "600")) / 1000
# LIVEKIT_TURN=timer only: LiveKit commits min_delay after the last speech with whatever transcript it has, so with
# a batch recogniser the delay had to cover the slowest recognition too (the first run's setting).
MIN_DELAY_S = int(os.environ.get("LIVEKIT_MIN_DELAY_MS", "1100")) / 1000
# 1: LiveKit's own VAD, turn detector, endpointing, interruption and early-start settings.
DEFAULTS = os.environ.get("FRAMEWORK_DEFAULTS", "0") == "1"
# LIVEKIT_TURN="transcript" (the default) uses the matched rule: commit at max(speech end + SILENCE_S,
# last final transcript). "timer" keeps the first run's fixed delay, LIVEKIT_MIN_DELAY_MS.
TRANSCRIPT_RULE = os.environ.get("LIVEKIT_TURN", "transcript") == "transcript"
# Speech needed to interrupt a reply: 60 ms like the other three (Voice Pipes: three 20 ms chunks). LiveKit's default
# is 500 ms; with it, an answer started in a pause was heard before the caller could stop it.
MIN_INTERRUPTION_S = int(os.environ.get("LIVEKIT_MIN_INTERRUPTION_MS", "60")) / 1000
# LiveKit's max_speech_duration: seconds from the start of the latest speech segment to its final transcript, beyond
# which LiveKit skips the early start. Unset: LiveKit's own value (10 s).
MAX_SPEECH_S = os.environ.get("LIVEKIT_MAX_SPEECH_S")
# 1: one Silero model per process and one VAD object per session on it, as LiveKit's prewarm gives.
# 0: one model per session, as in the published tests of simultaneous conversations. The published tests with real
# models, one conversation at a time, loaded one model per process and shared one VAD object.
SHARED_VAD = os.environ.get("LIVEKIT_SHARED_VAD", "0") == "1"
# 1: tell the client, for every turn, whether an early reply was waiting when the turn was committed and
# whether LiveKit used it.
REPORT_EARLY_START = os.environ.get("LIVEKIT_REPORT_EARLY_START", "0") == "1"
# 1: the handshake carries the server process id, so the concurrency report can count sessions per process.
REPORT_PID = os.environ.get("LIVEKIT_REPORT_PID", "0") == "1"
AUDIO_API = "http://speech-api:8080/v1"
PROMPT = "Answer the question in one short, complete sentence."


loaded_vad = None  # LIVEKIT_SHARED_VAD=1: the VAD whose model the sessions of this process share
options_logged = False  # LIVEKIT_REPORT_EARLY_START=1: the early-start options LiveKit resolved, logged once
report_tasks = set()  # early-start reports in flight


def load_vad():
    # One VAD object per session, as LiveKit's one-process-per-job workers have. A VAD object shared by the sessions
    # of one process sends each session the metrics of all the others, and AgentSession keeps every one until it
    # closes. With LIVEKIT_SHARED_VAD=1 the objects share one loaded model, the part that LiveKit's prewarm shares;
    # each still has its own options, streams and metrics.
    global loaded_vad
    if SHARED_VAD and loaded_vad is not None:
        return silero.VAD(session=loaded_vad._onnx_session, opts=dataclasses.replace(loaded_vad._opts))
    vad = silero.VAD.load(
        min_speech_duration=0.064, min_silence_duration=SILENCE_S,
        activation_threshold=0.5, deactivation_threshold=0.35, onnx_file_path="/models/silero_vad.onnx",
    )
    if SHARED_VAD:
        loaded_vad = vad
        return silero.VAD(session=vad._onnx_session, opts=dataclasses.replace(vad._opts))
    return vad


if SHARED_VAD and not DEFAULTS:
    # Loaded when the server process starts, before it reports ready, as LiveKit's prewarm does and as the published
    # tests with real models did. Time to ready and memory at rest then include the model.
    load_vad()


app = FastAPI()


def send_later(coroutine):
    """Send in the background. A send racing the client's close is dropped instead of logging an error."""
    async def guarded():
        try:
            await coroutine
        except (RuntimeError, OSError, WebSocketDisconnect):
            pass
    asyncio.get_running_loop().create_task(guarded())


class SegmentTracker:
    """Per-session count of VAD segments that are closed but not yet recognised."""

    def __init__(self):
        self.pending = 0
        self.idle = asyncio.Event()
        self.idle.set()

    def closed(self):
        self.pending += 1
        self.idle.clear()

    def done(self):
        self.pending = max(0, self.pending - 1)
        if not self.pending:
            self.idle.set()


class TranscriptTurnDetector:
    """Turn detector for the matched rule: speech end + endpointing delay only ends the turn once every closed
    segment of the turn has its final text. Everything else stays LiveKit's own: a resumed caller cancels the
    wait, and a new final restarts the check with the complete transcript."""

    model = "wait-for-transcripts"
    provider = "benchmark"

    def __init__(self, tracker):
        self._tracker = tracker

    async def supports_language(self, language):
        return True

    async def unlikely_threshold(self, language):
        return 0.5

    async def predict_end_of_turn(self, ctx, *, timeout=None):
        if self._tracker.pending:
            await self._tracker.idle.wait()
            # Ordering heuristic: let the final that ended the wait reach the turn transcript before commit.
            await asyncio.sleep(0.02)
        return 1.0


class TrackedSTT(stt.STT):
    """The batch recogniser plus the segment count. AgentSession wraps it in LiveKit's own StreamAdapter, which
    runs one recognize call per closed VAD segment, so the tracker sees exactly the recognitions in flight."""

    def __init__(self, wrapped_stt, tracker):
        super().__init__(capabilities=stt.STTCapabilities(
            streaming=False, interim_results=False,
            keyterms=wrapped_stt.capabilities.keyterms, chat_context=wrapped_stt.capabilities.chat_context,
        ))
        self._wrapped_stt = wrapped_stt
        self._tracker = tracker

    @property
    def model(self):
        return self._wrapped_stt.model

    @property
    def provider(self):
        return self._wrapped_stt.provider

    def prewarm(self):
        self._wrapped_stt.prewarm()

    async def _recognize_impl(self, buffer, *, language=NOT_GIVEN, conn_options=DEFAULT_API_CONNECT_OPTIONS):
        return await self._wrapped_stt.recognize(buffer=buffer, language=language, conn_options=conn_options)

    async def recognize(self, *args, **kwargs):
        try:
            return await super().recognize(*args, **kwargs)
        finally:
            # Closed on a result, empty or not, and on an error, so a failed recognition cannot stall the turn:
            # LiveKit then commits what it has, and the benchmark records that turn.
            self._tracker.done()

    async def aclose(self):
        await self._wrapped_stt.aclose()
        await super().aclose()


class PCMInput(io.AudioInput):
    def __init__(self, ws, disconnected):
        super().__init__(label="benchmark WebSocket")
        self.ws = ws
        self.disconnected = disconnected

    async def __aiter__(self):
        try:
            async for pcm in self.ws.iter_bytes():
                if len(pcm) == 640:
                    yield rtc.AudioFrame(data=pcm, sample_rate=RATE, num_channels=1, samples_per_channel=320)
        finally:
            self.disconnected.set()


class PCMOutput(io.AudioOutput):
    """Send PCM as soon as it is produced, but report playout at real-time speed like a playing client.

    Reporting the segment finished as soon as the last frame is sent would end the agent's speech before a
    listener could hear it, leaving nothing to interrupt. clear_buffer is LiveKit's interruption hook; it is
    forwarded to the client as {"type": "interrupted"}.

    Pause is supported like LiveKit's room output, so its default false-interruption handling stays on: a
    caller who starts talking pauses the reply instead of cancelling it, and LiveKit resumes it if no words
    follow. A pause stops playback at the client ({"type": "interrupted"}), holds new frames, and on resume
    sends the audio not yet played.
    """

    def __init__(self, ws):
        super().__init__(label="benchmark WebSocket", capabilities=io.AudioOutputCapabilities(pause=True), sample_rate=RATE)
        self.ws = ws
        self.duration = 0.0
        self.started_at = None
        self.finishing = None
        self.segment = 0.0
        self.audio = bytearray()  # the current segment, to resend what was not played after a pause
        self.paused_at = None  # playback position of the current segment when paused
        self.flushed = False
        self.started = False  # on_playback_started sent for the current segment

    def position(self):
        if self.paused_at is not None:
            return self.paused_at
        if self.started_at is None:
            return 0.0
        return max(0.0, min(self.duration or self.segment, time.monotonic() - self.started_at))

    async def capture_frame(self, frame):
        await super().capture_frame(frame)
        if not self.duration:
            previous_end = 0.0
            if self.finishing:
                # A new segment before the last one finished playing: close the last one and queue behind it.
                previous_end = self.started_at + self.segment
                self.cancel_finish()
                self.finish(self.segment)
            self.audio = bytearray()
            self.flushed = False
            self.started = False
            if self.paused_at is not None:
                self.paused_at = 0.0
            else:
                self.started_at = max(time.monotonic(), previous_end)
                self.started = True
                self.on_playback_started(created_at=time.time())
        self.audio += frame.data.tobytes()
        self.duration += frame.duration
        if self.paused_at is None:
            await self.ws.send_bytes(frame.data.tobytes())

    def cancel_finish(self):
        if self.finishing:
            self.finishing.cancel()
            self.finishing = None

    def finish(self, duration):
        self.finishing = None
        self.on_playback_finished(playback_position=duration, interrupted=False)

    def schedule_finish(self):
        remaining = self.started_at + self.segment - time.monotonic()
        self.finishing = asyncio.get_running_loop().call_later(max(0.0, remaining), self.finish, self.segment)

    def flush(self):
        super().flush()
        if self.duration:
            self.segment = self.duration
            self.duration = 0.0
            self.flushed = True
            if self.paused_at is None:
                self.schedule_finish()

    def pause(self):
        super().pause()
        if self.paused_at is not None:
            return
        playing = self.started and (self.duration or self.finishing)
        self.paused_at = self.position() if playing else 0.0
        self.cancel_finish()
        if playing:
            send_later(self.ws.send_json({"type": "interrupted"}))

    def resume(self):
        super().resume()
        if self.paused_at is None:
            return
        position, self.paused_at = self.paused_at, None
        rest = bytes(self.audio[int(position * RATE) * 2:])
        if not (self.duration or self.flushed) or not rest:
            return
        self.started_at = time.monotonic() - position
        if not self.started:
            self.started = True
            self.on_playback_started(created_at=time.time())
        send_later(self.ws.send_bytes(rest))
        if self.flushed and not self.duration:
            self.schedule_finish()

    def clear_buffer(self):
        send_later(self.ws.send_json({"type": "interrupted"}))
        if self.duration or self.finishing or self.paused_at is not None:
            position = self.position()
            if self.duration:
                super().flush()
            self.cancel_finish()
            if self.started or self.duration or self.flushed:
                # LiveKit waits for this after every cleared segment, even one cleared while paused before it
                # played; without it LiveKit stalls 5 s and then cancels the speech itself.
                self.on_playback_finished(playback_position=position if self.started else 0.0, interrupted=True)
            self.duration = 0.0
            self.flushed = False
        self.paused_at = None
        self.started = False
        self.audio = bytearray()


async def report_early_start(ws, handle):
    """Tell the client whether LiveKit used the early reply. LiveKit decides right after the turn-completed hook,
    before this task first runs: it schedules the reply or cancels it. The loop only covers a decision that is
    still open then."""
    for _ in range(100):
        await asyncio.sleep(0)
        if handle.scheduled or handle.interrupted or handle.done():
            break
        await asyncio.sleep(0.01)
    send_later(ws.send_json({"type": "early_start", "waiting": True, "used": handle.scheduled}))


class BenchmarkAgent(Agent):
    def __init__(self, ws):
        super().__init__(instructions=PROMPT)
        self.ws = ws

    async def on_user_turn_completed(self, turn_ctx, new_message):
        # The user turn is committed and the reply is about to be generated.
        activity = self._activity
        await self.ws.send_json({"type": "turn_end"})
        global options_logged
        if REPORT_EARLY_START and not options_logged:
            options_logged = True
            print(f"early start options: {dict(activity.preemptive_generation_opts)}", flush=True)
        if REPORT_EARLY_START and activity.preemptive_generation_opts["enabled"]:
            # LiveKit decides after this hook whether the early reply answers the committed turn: it schedules
            # that reply, or cancels it and generates a new one. Read only; nothing here changes that decision.
            # These are LiveKit internals: a version without them fails the turn here instead of reporting nothing.
            early = activity._preemptive_generation
            if early is None:
                send_later(self.ws.send_json({"type": "early_start", "waiting": False, "used": False}))
            else:
                task = asyncio.get_running_loop().create_task(report_early_start(self.ws, early.speech_handle))
                report_tasks.add(task)
                task.add_done_callback(report_tasks.discard)


@app.get("/health")
def health():
    return {"status": "ready"}


@app.websocket("/ws")
async def websocket(ws: WebSocket):
    await ws.accept()
    disconnected = asyncio.Event()
    output = PCMOutput(ws)

    transcript_rule = TRANSCRIPT_RULE and not DEFAULTS
    tracker = SegmentTracker() if transcript_rule else None
    delay = SILENCE_S if transcript_rule else MIN_DELAY_S

    recognizer = openai.STT(api_key="local", base_url=AUDIO_API, model="parakeet-tdt-v3-int8", use_realtime=False)
    if transcript_rule:
        recognizer = TrackedSTT(recognizer, tracker)

    matched = {} if DEFAULTS else {
        "vad": load_vad(),
        # The default ignores interruptions for 3 s after the agent starts speaking, to let echo cancellation
        # settle. The benchmark client has no echo path, so disable it as LiveKit does for outbound SIP calls.
        "aec_warmup_duration": None,
        "turn_handling": {
            # "vad": commit at speech end + delay. The detector: the same moment, but no earlier than the
            # last closed segment's final text.
            "turn_detection": TranscriptTurnDetector(tracker) if transcript_rule else "vad",
            "endpointing": {"mode": "fixed", "min_delay": delay, "max_delay": delay},
            "interruption": {"mode": "vad", "min_duration": MIN_INTERRUPTION_S},
            # LiveKit's own default is on.
            "preemptive_generation": {
                "enabled": os.environ.get("LIVEKIT_PREEMPTIVE", "0") == "1",
                **({"max_speech_duration": float(MAX_SPEECH_S)} if MAX_SPEECH_S else {}),
            },
        },
    }

    session = AgentSession(
        stt=recognizer,
        llm=openai.LLM(api_key="local", base_url="http://llm:8080/v1", model="qwen2.5-1.5b-instruct", temperature=0),
        tts=openai.TTS(api_key="local", base_url=AUDIO_API, model="pocket-tts", voice="alba", response_format="pcm"),
        **matched,
    )

    @session.on("user_input_transcribed")
    def transcribed(event):
        # Forward every final as it arrives, like the Pipecat shim. LiveKit transcribes each VAD segment separately
        # and joins the finals into one user turn; keeping only the latest final dropped the earlier segments.
        if event.is_final:
            send_later(ws.send_json({"type": "transcript", "text": event.transcript}))

    @session.on("user_state_changed")
    def user_state(event):
        if event.old_state == "speaking" and event.new_state == "listening":
            if tracker:
                # A VAD segment just closed. Counted here and not in the recogniser because LiveKit emits this
                # from its VAD end-of-speech handler, before it starts the end-of-turn task that asks the detector.
                tracker.closed()
            send_later(ws.send_json({"type": "vad_stop"}))

    @session.on("close")
    def on_close(_):
        disconnected.set()

    session.input.audio = PCMInput(ws, disconnected)
    session.output.audio = output
    try:
        await session.start(BenchmarkAgent(ws), record=False)
        await ws.send_json({"type": "ready", "input_rate": RATE, "output_rate": RATE,
                            **({"pid": os.getpid()} if REPORT_PID else {})})
        await disconnected.wait()
    finally:
        await session.aclose()
