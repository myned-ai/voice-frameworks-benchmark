"""Measure client-side time from scripted speech end to returned speech, and optional barge-in signals."""

import asyncio
import base64
import hashlib
import itertools
import json
import math
import struct
import wave
from dataclasses import dataclass
from pathlib import Path

from websockets.asyncio.client import connect

INPUT_RATE = 16_000
FRAME_SECONDS = 0.020
FRAME_BYTES = 640
HEADER = struct.Struct("<BBI")
PROTOCOLS = ("hf-s2s", "voice-pipes", "pcm-websocket")
QUIET_GAP_S = 0.200
REPLY_QUIET_S = 1.0  # a reply is over when its audio would have finished playing and nothing new came for this long
MIN_WATCH_S = 2.0  # keep watching at least this long after the speech, so a second commit is seen


@dataclass(frozen=True)
class Clip:
    id: str
    path: Path
    pcm: bytes
    sha256: str
    reference_transcript: str | None
    speech_start_sample: int = 0
    speech_end: int | None = None  # time zero; the PCM goes on to the cut, a little later

    @property
    def speech_end_sample(self):
        return self.speech_end or len(self.pcm) // 2

    def metadata(self):
        return {
            "clip_id": self.id, "wav_sha256": self.sha256, "speech_end_sample": self.speech_end_sample,
            "cut_sample": len(self.pcm) // 2,
            "reference_transcript": self.reference_transcript,
        }

    def speech(self):
        """PCM from the labelled speech start to the cut."""
        return self.pcm[2 * self.speech_start_sample:]


def load_clips(manifest):
    clips = []
    ids = set()
    for entry in json.loads(manifest.read_text(encoding="utf-8")):
        clip_id = entry["id"]
        if not isinstance(clip_id, str) or not clip_id or clip_id in ids:
            raise ValueError(f"Expected a unique, nonempty clip ID: {clip_id!r}")
        ids.add(clip_id)
        path = manifest.parent / entry["wav"]
        with wave.open(str(path), "rb") as audio:
            if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) != (1, 2, INPUT_RATE):
                raise ValueError(f"{path}: expected mono 16 kHz PCM16")
            end = entry["speech_end_sample"]
            if not isinstance(end, int) or not 0 < end <= audio.getnframes() or end % 320:
                raise ValueError(f"{path}: speech_end_sample must be a positive 20 ms boundary inside the WAV")
            cut = entry.get("cut_sample", end)
            if not isinstance(cut, int) or not end <= cut <= audio.getnframes() or cut % 320:
                raise ValueError(f"{path}: cut_sample must be a 20 ms boundary between the speech end and the WAV end")
            pcm = audio.readframes(cut)
            if len(pcm) != cut * 2:
                raise ValueError(f"{path}: WAV is shorter than its declared length")
        start = entry.get("speech_start_sample", 0)
        if not isinstance(start, int) or not 0 <= start < end or start % 320:
            raise ValueError(f"{path}: speech_start_sample must be a 20 ms boundary before the speech end")
        reference = entry.get("transcript")
        if reference is not None and not isinstance(reference, str):
            raise ValueError(f"{clip_id}: transcript must be text")
        clips.append(Clip(clip_id, path, pcm, hashlib.sha256(path.read_bytes()).hexdigest(), reference, start, end))
    if not clips:
        raise ValueError("The manifest must contain at least one clip")
    return clips


async def configure(socket, args):
    if args.protocol == "pcm-websocket":
        ready = json.loads(await socket.recv())
        if ready.get("type") != "ready" or ready.get("input_rate") != INPUT_RATE or ready.get("output_rate") != args.output_rate:
            raise RuntimeError(f"Unexpected PCM WebSocket handshake: {ready}")
        return ready.get("pid")  # the server process, where the shim reports it
    if args.protocol == "hf-s2s":
        first = json.loads(await socket.recv())
        if first.get("type") != "session.created":
            raise RuntimeError(f"Expected session.created, got {first}")
        audio = ((first.get("session") or {}).get("audio") or {})
        for direction, expected in (("input", INPUT_RATE), ("output", args.output_rate)):
            pcm_format = (audio.get(direction) or {}).get("format") or {"type": "audio/pcm", "rate": 16000}
            if pcm_format.get("type") != "audio/pcm" or pcm_format.get("rate") != expected:
                raise RuntimeError(f"Unexpected Hugging Face {direction} audio format: {pcm_format}")
        return
    await socket.send(json.dumps({"type": "control", "payload": {
        "action": "configure",
        "audio_format": "pcm_i16_le",
        "sample_rate": INPUT_RATE,
        "output_sample_rate": args.output_rate,
        "channels": 1,
        "language": "en-US",
        "mode": "voice",
        "protocol_version": 1,
    }}))
    async for message in socket:
        if isinstance(message, bytes):
            continue
        payload = json.loads(message).get("payload") or {}
        if payload.get("action") == "error":
            raise RuntimeError(str(payload))
        if payload.get("action") == "session_ready":
            audio = payload["negotiated"]
            expected = {"input_sample_rate": INPUT_RATE, "output_sample_rate": args.output_rate,
                        "audio_format": "pcm_i16_le", "channels": 1}
            if any(audio.get(key) != value for key, value in expected.items()):
                raise RuntimeError(f"Unexpected negotiated audio format: {audio}")
            return
    raise RuntimeError("Closed before session_ready")


def input_frame(pcm, seq, protocol):
    if protocol == "pcm-websocket":
        return pcm
    if protocol == "voice-pipes":
        return HEADER.pack(1, 0, seq) + pcm
    return json.dumps({"type": "input_audio_buffer.append", "audio": base64.b64encode(pcm).decode("ascii")})


def record_transcript(timeline, text, item_id=None):
    if isinstance(text, str):
        timeline["transcript"] = text
        event = {"text": text}
        if item_id is not None:
            event["item_id"] = item_id
        timeline.setdefault("transcript_events", []).append(event)


def output_pcm(message, protocol, timeline):
    if isinstance(message, bytes):
        if protocol == "pcm-websocket":
            return message
        if protocol == "voice-pipes" and len(message) > HEADER.size and message[0] == 1:
            return message[HEADER.size:]
        return b""
    event = json.loads(message)
    if protocol == "pcm-websocket":
        if event.get("type") == "error":
            raise RuntimeError(str(event.get("message")))
        if event.get("type") == "transcript":
            record_transcript(timeline, event.get("text"), event.get("item_id"))
        if event.get("type") == "assistant_first_fragment":
            timeline.setdefault("assistant_first_fragment", event.get("text"))
        if event.get("type") in ("vad_stop", "turn_end"):
            # Endpoint marks forwarded by the Pipecat and LiveKit shims.
            timeline["mark"] = event["type"]
        if event.get("type") == "interrupted":
            # Forwarded by the Pipecat (InterruptionFrame) and LiveKit (AudioOutput.clear_buffer) shims.
            timeline["signal"] = "interrupted"
        if event.get("type") == "early_start":
            # LiveKit shim with LIVEKIT_REPORT_EARLY_START=1, once per commit: was an early reply waiting when
            # LiveKit ended the turn, and did LiveKit use it instead of generating a new one.
            timeline["early"] = (bool(event.get("waiting")), bool(event.get("used")))
    elif protocol == "hf-s2s":
        if event.get("type") == "error":
            raise RuntimeError(str(event.get("error")))
        if event.get("type") == "response.output_audio.delta":
            return base64.b64decode(event["delta"], validate=True)
        if event.get("type") == "conversation.item.input_audio_transcription.completed":
            record_transcript(timeline, event.get("transcript"), event.get("item_id"))
        if event.get("type") == "response.done" and "audible" not in timeline:
            raise RuntimeError("Response ended before audible audio")
        if event.get("type") == "input_audio_buffer.speech_stopped":
            # HF holds speech_stopped until the turn's transcript is ready, so its arrival time is late. The
            # event's audio_end_ms is the VAD decision on the server's input-audio clock; keep it as well.
            timeline["mark"] = "vad_stop"
            if isinstance(event.get("audio_end_ms"), (int, float)):
                timeline.setdefault("server_vad_stop_audio_ms", []).append(event["audio_end_ms"])
        if event.get("type") == "input_audio_buffer.committed":
            timeline["mark"] = "turn_end"
        # The pinned Realtime client clears playback on speech_started when interrupt_response is on.
        if event.get("type") == "input_audio_buffer.speech_started":
            timeline["signal"] = "input_audio_buffer.speech_started"
        if event.get("type") == "response.done" and (event.get("response") or {}).get("status") == "cancelled":
            timeline["signal"] = "response.done:cancelled"
    else:
        kind = event.get("type")
        payload = event.get("payload") or {}
        if kind == "control" and payload.get("action") == "error" and payload.get("severity") != "warning":
            raise RuntimeError(str(payload))
        if kind == "message" and payload.get("kind") == "text" and payload.get("role") == "user":
            record_transcript(timeline, payload.get("text"), payload.get("id"))
        if kind == "audio_meta" and payload.get("text"):
            timeline.setdefault("assistant_first_fragment", payload["text"])
        if kind == "control" and payload.get("action") == "state_changed" and payload.get("state") == "processing":
            timeline["mark"] = "turn_end"
        if kind == "control" and payload.get("action") == "clear_audio":
            timeline["signal"] = f"clear_audio:{payload.get('reason')}"
    return b""


async def replay(socket, pcm, args, timeline, speech_finished, interruption=b"", speech_end=None):
    """Send the clip in real time, then silence; splice in the interruption once barge-in is requested.

    speech_end is the sample of the clip that is time zero, by default its end.
    """
    loop = asyncio.get_running_loop()
    started = loop.time()
    clip_frames = len(pcm) // FRAME_BYTES
    speech_frames = clip_frames if speech_end is None else 2 * speech_end // FRAME_BYTES
    timeline["speech_start"] = started
    timeline["speech_end_audio_ms"] = speech_frames * FRAME_SECONDS * 1000
    barge_in_seq = None
    for seq in itertools.count():
        scheduled = started + seq * FRAME_SECONDS
        await asyncio.sleep(max(0.0, scheduled - loop.time()))
        now = loop.time()
        lag_ms = (now - scheduled) * 1000
        timeline["max_send_lag_ms"] = max(timeline["max_send_lag_ms"], lag_ms)
        if seq == speech_frames:
            timeline["speech_end"] = now
            speech_finished.set()
        if seq < clip_frames and lag_ms >= FRAME_SECONDS * 1000:
            timeline["speech_frames_late"] += 1
        if seq < clip_frames:
            chunk = pcm[seq * FRAME_BYTES:(seq + 1) * FRAME_BYTES]
        else:
            if barge_in_seq is None and timeline.get("barge_in_requested"):
                barge_in_seq = seq
                timeline["barge_in_start"] = now
                timeline["barge_in_events"] = len(timeline.get("transcript_events", []))
            offset = seq - barge_in_seq if barge_in_seq is not None else -1
            chunk = interruption[offset * FRAME_BYTES:(offset + 1) * FRAME_BYTES] if offset >= 0 else b""
        await socket.send(input_frame(chunk or bytes(FRAME_BYTES), seq, args.protocol))


async def receive_audio(socket, args, timeline, recording, audible, keep_listening=False):
    """Detect audible onset; with keep_listening, track the last audible window for barge-in."""
    loop = asyncio.get_running_loop()
    pending = bytearray()
    samples_per_window = args.output_rate // 100
    window_bytes = 2 * samples_per_window
    threshold = (32768 * 10 ** (args.threshold_dbfs / 20)) ** 2 * samples_per_window
    first_loud_at = None
    windows = 0  # windows checked so far, to place each one in the reply
    async for message in socket:
        at = loop.time()
        pcm = output_pcm(message, args.protocol, timeline)
        if signal := timeline.pop("signal", None):
            timeline.setdefault("signal_events", []).append((at, signal))
        if mark := timeline.pop("mark", None):
            timeline.setdefault("endpoint_events", []).append((at, mark))
        if early := timeline.pop("early", None):
            timeline.setdefault("early_start_events", []).append((at, *early))
        if not pcm:
            continue
        timeline.setdefault("first_pcm", at)
        timeline["last_pcm"] = at
        timeline["pcm_bytes"] = timeline.get("pcm_bytes", 0) + len(pcm)
        if recording is not None:
            recording.extend(pcm)
        if "audible" in timeline and not keep_listening:
            continue
        pending.extend(pcm)
        while len(pending) >= window_bytes:
            samples = struct.unpack(f"<{samples_per_window}h", pending[:window_bytes])
            del pending[:window_bytes]
            windows += 1
            if sum(sample * sample for sample in samples) < threshold:
                first_loud_at = None
                continue
            timeline["last_audible"] = at
            if at >= timeline.get("barge_in_start", math.inf):
                timeline["audible_windows_after"] = timeline.get("audible_windows_after", 0) + 1
            if "audible" in timeline:
                continue
            if first_loud_at is None:
                # Heard when a client playing from the first PCM reaches this window, or when it arrives if later.
                first_loud_at = max(at, timeline["first_pcm"] + (windows - 1) / 100)
            else:
                timeline["audible"] = first_loud_at
                timeline["onset_events"] = len(timeline.get("transcript_events", []))
                audible.set()
                if on_audible := getattr(args, "on_audible", None):
                    on_audible()
                if recording is None and not keep_listening:
                    return
    if "audible" not in timeline:
        raise RuntimeError("Connection closed before audible audio")


def playback_end(timeline, args):
    """When a client that started playing at the first PCM would finish the audio received so far."""
    return timeline["first_pcm"] + timeline["pcm_bytes"] / (2 * args.output_rate)


async def reply_finished(timeline, args):
    """Wait until the whole reply has been received and played, at most the turn timeout after its onset."""
    loop = asyncio.get_running_loop()
    while loop.time() - timeline["audible"] < args.timeout:
        if loop.time() >= max(playback_end(timeline, args), timeline["last_pcm"] + REPLY_QUIET_S,
                              timeline["speech_end"] + MIN_WATCH_S):
            return
        await asyncio.sleep(FRAME_SECONDS)


async def barge_in(timeline, args):
    """Interrupt shortly after audible onset and time the framework's stop-playback signal."""
    loop = asyncio.get_running_loop()
    await asyncio.sleep(args.barge_in_delay)
    timeline["barge_in_requested"] = True
    while "barge_in_start" not in timeline:
        await asyncio.sleep(FRAME_SECONDS / 4)
    start = timeline["barge_in_start"]
    quiet_gap = getattr(args, "quiet_gap", QUIET_GAP_S)
    signal = None
    while True:
        now = loop.time()
        if signal is None:
            signal = next((event for event in timeline.get("signal_events", []) if event[0] >= start), None)
            # A server that paces audio in real time is never more than a frame ahead, so allow a short gap.
            playing = signal is not None and signal[0] < playback_end(timeline, args) + quiet_gap
        # After the signal, keep counting leftover audio until quiet_gap passes without an audible window.
        if signal and now - max(timeline.get("last_audible", start), signal[0]) >= quiet_gap:
            break
        if now - start >= args.barge_in_timeout:
            break
        await asyncio.sleep(0.005)
    finish = playback_end(timeline, args)
    result = {
        "barge_in_audible_after_ms": 10 * timeline.get("audible_windows_after", 0),
        "barge_in_playback_remaining_ms": round((finish - start) * 1000, 3),
    }
    if signal:
        return {**result, "barge_in_status": "ok", "barge_in_signal_ms": round((signal[0] - start) * 1000, 3),
                "barge_in_signal": signal[1], "barge_in_while_playing": playing}
    if finish <= start:
        return {**result, "barge_in_status": "n/a", "barge_in_error": "Reply had already finished playing"}
    return {**result, "barge_in_status": "timeout", "barge_in_error": "No interruption signal within the barge-in timeout"}


async def measure(clip, args, reply_path=None, interruption=None):
    timeline = {"max_send_lag_ms": 0.0, "speech_frames_late": 0}
    speech_finished = asyncio.Event()
    audible = asyncio.Event()
    recording = bytearray() if reply_path is not None else None
    full_reply = False
    row = clip.metadata()
    if interruption is not None:
        row.update(barge_in_status="skipped", barge_in_clip_id=interruption.id)
    try:
        async with connect(args.url, compression=None, open_timeout=args.timeout) as socket:
            await asyncio.wait_for(configure(socket, args), args.timeout)
            await asyncio.sleep(args.session_settle)
            sender = asyncio.create_task(replay(
                socket, clip.pcm, args, timeline, speech_finished, interruption.speech() if interruption else b"",
                clip.speech_end_sample,
            ))
            full_reply = getattr(args, "full_reply", False) and interruption is None
            stay = interruption is not None or full_reply
            receiver = asyncio.create_task(receive_audio(socket, args, timeline, recording, audible, keep_listening=stay))
            # Barge-in reacts to the onset; otherwise a recording keeps the full response window.
            onset = asyncio.create_task(audible.wait())
            try:
                done, _ = await asyncio.wait(
                    {sender, receiver} | ({onset} if stay else set()),
                    timeout=len(clip.pcm) / (2 * INPUT_RATE) + args.timeout, return_when=asyncio.FIRST_COMPLETED,
                )
                if receiver in done:
                    receiver.result()
                elif sender in done:
                    sender.result()
                if "audible" not in timeline:
                    raise TimeoutError("No audible response by deadline")
                if not speech_finished.is_set():
                    # Finish sending the utterance so even a premature reply has an observed boundary.
                    boundary = asyncio.create_task(speech_finished.wait())
                    try:
                        finished, _ = await asyncio.wait(
                            {sender, boundary}, timeout=len(clip.pcm) / (2 * INPUT_RATE) + args.timeout,
                            return_when=asyncio.FIRST_COMPLETED,
                        )
                        if sender in finished:
                            sender.result()
                        if not speech_finished.is_set():
                            raise TimeoutError("Input replay ended before the speech boundary")
                    finally:
                        boundary.cancel()
                        await asyncio.gather(boundary, return_exceptions=True)
                if recording is not None:
                    row["reply_capture_end"] = "connection_closed" if receiver in done else "reply_finished" if stay else "window_elapsed"
                if interruption is not None and timeline["audible"] >= timeline["speech_end"]:
                    row.update(await barge_in(timeline, args))
                if full_reply:
                    await reply_finished(timeline, args)
            finally:
                for task in (sender, receiver, onset):
                    task.cancel()
                await asyncio.gather(sender, receiver, onset, return_exceptions=True)
            if timeline["audible"] < timeline["speech_end"]:
                row.update(status="error", error="Audible reply before speech boundary", error_kind="premature_audible")
            else:
                row["status"] = "ok"
    except Exception as exc:
        row.update(status="error", error=f"{type(exc).__name__}: {exc}")
    for field in ("speech_start", "audible", "last_pcm"):
        if field in timeline:
            row[f"{field}_t"] = round(timeline[field], 3)  # monotonic clock, shared with samples.jsonl
    if (speech_end := timeline.get("speech_end")) is not None:
        for field in ("first_pcm", "audible"):
            if field in timeline:
                row[f"{field}_ms"] = round((timeline[field] - speech_end) * 1000, 3)
        if "audible" in timeline:
            row["quiet_start_ms"] = round((timeline["audible"] - timeline["first_pcm"]) * 1000, 3)
        # The endpoint that produced the reply: the last mark of each kind received before audible onset.
        for kind in ("vad_stop", "turn_end"):
            marks = [at for at, mark in timeline.get("endpoint_events", []) if mark == kind and at <= timeline.get("audible", math.inf)]
            if marks:
                row[f"{kind}_ms"] = round((marks[-1] - speech_end) * 1000, 3)
        if "server_vad_stop_audio_ms" in timeline:
            # Server-side VAD decisions relative to the speech boundary on the input-audio clock (HF only).
            row["server_vad_stop_ms"] = [
                round(at - timeline["speech_end_audio_ms"], 3) for at in timeline["server_vad_stop_audio_ms"]
            ]
        if "endpoint_events" in timeline:
            row["endpoint_events"] = [[round((at - speech_end) * 1000, 3), kind] for at, kind in timeline["endpoint_events"]]
        if "signal_events" in timeline:
            row["signal_events"] = [[round((at - speech_end) * 1000, 3), kind] for at, kind in timeline["signal_events"]]
        if "early_start_events" in timeline:
            row["early_start"] = [[round((at - speech_end) * 1000, 3), waiting, used]
                                  for at, waiting, used in timeline["early_start_events"]]
    if interruption is None:
        # Voice Pipes sends one user message per committed turn, but no new state when a turn replaces one that has not
        # been heard yet. The others send one endpoint mark per commit.
        row["commits"] = len(timeline.get("transcript_events", [])) if args.protocol == "voice-pipes" else sum(
            kind == "turn_end" for _, kind in timeline.get("endpoint_events", []))
    cut = timeline.get("barge_in_events", timeline.get("onset_events") if full_reply else None)
    if cut is not None:
        # Keep what was transcribed after the reply started, or during the interruption, out of the coverage check.
        events = timeline.get("transcript_events", [])
        later = "barge_in_transcript_events" if interruption is not None else "late_transcript_events"
        timeline["transcript_events"], row[later] = events[:cut], events[cut:]
        if events[:cut]:
            timeline["transcript"] = events[cut - 1]["text"]
        else:
            timeline.pop("transcript", None)
    for field in ("transcript", "transcript_events", "assistant_first_fragment", "speech_frames_late"):
        if field in timeline:
            row[field] = timeline[field]
    if recording:
        try:
            if len(recording) % 2:
                raise ValueError("Received a partial PCM sample")
            with wave.open(str(reply_path), "wb") as audio:
                audio.setparams((1, 2, args.output_rate, 0, "NONE", "not compressed"))
                audio.writeframes(recording)
            row["reply_wav"] = f"replies/{reply_path.name}"
            row["reply_audio_ms"] = round(1000 * len(recording) / (2 * args.output_rate), 3)
        except (OSError, ValueError, wave.Error) as exc:
            row.update(status="error", capture_error=str(exc))
            row.setdefault("error", f"Reply capture: {exc}")
    row["max_send_lag_ms"] = round(timeline["max_send_lag_ms"], 3)
    return row
