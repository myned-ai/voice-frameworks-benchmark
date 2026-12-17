"""Pipecat's pipeline with its FastAPI WebSocket transport and raw PCM frames."""

import json
import os

from fastapi import FastAPI, WebSocket
from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.audio.vad.vad_analyzer import VADParams
from pipecat.frames.frames import (
    InputAudioRawFrame,
    InterruptionFrame,
    OutputAudioRawFrame,
    TranscriptionFrame,
    VADUserStoppedSpeakingFrame,
)
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineParams, PipelineWorker
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import LLMContextAggregatorPair, LLMUserAggregatorParams
from pipecat.processors.frame_processor import FrameProcessor
from pipecat.serializers.base_serializer import FrameSerializer
from pipecat.services.openai import tts as openai_tts
from pipecat.services.openai.llm import OpenAILLMService
from pipecat.services.openai.stt import OpenAISTTService
from pipecat.services.openai.tts import OpenAITTSService
from pipecat.transports.websocket.fastapi import FastAPIWebsocketParams, FastAPIWebsocketTransport
from pipecat.turns.user_stop.speech_timeout_user_turn_stop_strategy import SpeechTimeoutUserTurnStopStrategy
from pipecat.turns.user_turn_strategies import UserTurnStrategies
from pipecat.workers.runner import WorkerRunner

RATE = 16000
# Aligned endpointing (docs/methodology.md "Endpoint alignment"). Pipecat has one Silero threshold for onset and hangover,
# so it uses the 0.35 that the other stacks need to stay active; no volume gate; 2 x 32 ms frames to start;
# round(0.6 / 0.032) = 19 quiet frames = 608 ms to stop.
SILENCE_S = int(os.environ.get("ENDPOINT_SILENCE_MS", "600")) / 1000
VAD_CONFIDENCE = 0.35
VAD_START_S = 0.064
MIN_VOLUME = 0.0
# 1: Pipecat's own VAD parameters and turn strategies (local Smart Turn).
DEFAULTS = os.environ.get("FRAMEWORK_DEFAULTS", "0") == "1"
AUDIO_API = "http://speech-api:8080/v1"
PROMPT = "Answer the question in one short, complete sentence."
app = FastAPI()
# Pipecat only accepts OpenAI voice names. Allow Pocket's Alba so the request names the same voice as the other
# stacks. The adapter always synthesizes Alba; Pocket returns 24 kHz PCM and the transport resamples to 16 kHz.
openai_tts.VALID_VOICES.setdefault("alba", "alba")


class PCMSerializer(FrameSerializer):
    async def serialize(self, frame):
        if isinstance(frame, InterruptionFrame):
            # The output transport writes Pipecat's own interruption frame; forward it as the stop-playback signal.
            return json.dumps({"type": "interrupted"})
        return frame.audio if isinstance(frame, OutputAudioRawFrame) else None

    async def deserialize(self, data):
        if isinstance(data, bytes) and len(data) == 640:
            return InputAudioRawFrame(audio=data, sample_rate=RATE, num_channels=1)
        return None


class Transcript(FrameProcessor):
    def __init__(self, ws):
        super().__init__()
        self.ws = ws

    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        if isinstance(frame, TranscriptionFrame):
            await self.ws.send_json({"type": "transcript", "text": frame.text})
        if isinstance(frame, VADUserStoppedSpeakingFrame):
            await self.ws.send_json({"type": "vad_stop"})
        await self.push_frame(frame, direction)


@app.get("/health")
def health():
    return {"status": "ready"}


@app.websocket("/ws")
async def websocket(ws: WebSocket):
    await ws.accept()
    transport = FastAPIWebsocketTransport(ws, FastAPIWebsocketParams(
        audio_in_enabled=True, audio_out_enabled=True, audio_in_sample_rate=RATE,
        audio_out_sample_rate=RATE, serializer=PCMSerializer(),
    ))
    stt = OpenAISTTService(
        api_key="local", base_url=AUDIO_API, settings=OpenAISTTService.Settings(model="parakeet-tdt-v3-int8"),
    )
    llm = OpenAILLMService(
        api_key="local", base_url="http://llm:8080/v1",
        settings=OpenAILLMService.Settings(model="qwen2.5-1.5b-instruct", temperature=0, max_completion_tokens=64),
    )
    tts = OpenAITTSService(
        api_key="local", base_url=AUDIO_API, sample_rate=24_000,
        settings=OpenAITTSService.Settings(model="pocket-tts", voice="alba"),
    )
    user_params = LLMUserAggregatorParams(vad_analyzer=SileroVADAnalyzer()) if DEFAULTS else LLMUserAggregatorParams(
        vad_analyzer=SileroVADAnalyzer(params=VADParams(
            confidence=VAD_CONFIDENCE, start_secs=VAD_START_S, stop_secs=SILENCE_S, min_volume=MIN_VOLUME,
        )),
        user_turn_strategies=UserTurnStrategies(stop=[SpeechTimeoutUserTurnStopStrategy(user_speech_timeout=0)]),
    )
    user, assistant = LLMContextAggregatorPair(
        LLMContext([{"role": "system", "content": PROMPT}]),
        user_params=user_params,
    )
    pipeline = Pipeline([transport.input(), stt, Transcript(ws), user, llm, tts, transport.output(), assistant])
    worker = PipelineWorker(pipeline, enable_rtvi=False, params=PipelineParams(
        audio_in_sample_rate=RATE, audio_out_sample_rate=RATE,
    ))

    @user.event_handler("on_user_turn_stopped")
    async def turn_stopped(*_):
        # The user turn is committed and the context goes to the LLM.
        await ws.send_json({"type": "turn_end"})

    @transport.event_handler("on_client_connected")
    async def ready(*_):
        await ws.send_json({"type": "ready", "input_rate": RATE, "output_rate": RATE})

    @transport.event_handler("on_client_disconnected")
    async def disconnected(*_):
        await worker.cancel()

    await WorkerRunner(handle_sigint=False, handle_sigterm=False).run(worker)
