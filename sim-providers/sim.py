"""Simulated STT, LLM and TTS providers behind the same protocols as the real shared services.

    python -u sim.py stt   # gRPC SttService on :50051, returns the fixture's reference transcript
    python -u sim.py llm   # OpenAI-compatible chat completions on :8080, fixed tokens at a fixed rate
    python -u sim.py tts   # Pocket TTS /tts on :8000, fixed-pace synthetic 24 kHz PCM16 in a streaming WAV

Every delay is fixed (no jitter) and comes from the environment; the defaults are the medians measured on the
real services one request at a time (runs/concurrency-calibration). The providers never serialize requests:
each request sleeps on the event loop, so they do not queue under concurrent load. Each request logs one line
starting with "SIM " so a run can prove the simulated providers served it.
"""

import asyncio
import json
import math
import os
import struct
import sys
import time
import uuid
import wave
from pathlib import Path

import numpy as np

STT_DELAY_S = float(os.environ.get("SIM_STT_DELAY_S", "0.435"))
LLM_TTFT_S = float(os.environ.get("SIM_LLM_TTFT_S", "0.250"))
LLM_TOKENS_PER_S = float(os.environ.get("SIM_LLM_TOKENS_PER_S", "37.7"))
# 33 characters in 11 token-sized pieces, like the real model's median reply (32.5 characters, 11 tokens).
LLM_PIECES = json.loads(os.environ.get(
    "SIM_LLM_PIECES", '["You", " have", " co", "oked", " f", "ive", " me", "als", " to", "day", "."]',
))
TTS_TTFB_S = float(os.environ.get("SIM_TTS_TTFB_S", "0.089"))
TTS_RTF = float(os.environ.get("SIM_TTS_RTF", "0.209"))
TTS_MS_PER_CHAR = float(os.environ.get("SIM_TTS_MS_PER_CHAR", "73.7"))
TTS_RATE = 24_000
TTS_CHUNK_SAMPLES = 1920  # Pocket's 80 ms Mimi frame
TTS_TAIL_S = 0.2  # Pocket appends 200 ms of silence
STT_RATE = 16_000
HOP = 320  # 20 ms envelope frames


def log(kind, **fields):
    print("SIM " + kind + " " + json.dumps(fields, separators=(",", ":")), flush=True)


# ── STT ─────────────────────────────────────────────────────


def envelope(pcm):
    samples = np.frombuffer(bytes(pcm[: len(pcm) & ~1]), dtype="<i2")
    frames = len(samples) // HOP
    if not frames:
        return np.zeros(0, dtype=np.float64)
    block = samples[: frames * HOP].reshape(frames, HOP).astype(np.float64)
    return np.log10((block * block).mean(axis=1) + 1.0)


class Fixture:
    def __init__(self, entry, root):
        with wave.open(str(root / entry["wav"]), "rb") as audio:
            pcm = audio.readframes(entry.get("cut_sample", entry["speech_end_sample"]))
        self.id = entry["id"]
        self.words = (entry.get("transcript") or "").split()
        self.env = envelope(pcm)
        self.speech = (entry.get("speech_start_sample", 0) / HOP, entry["speech_end_sample"] / HOP)


def load_fixtures():
    fixtures = []
    for name in os.environ.get("SIM_MANIFESTS", "").split(","):
        if name.strip():
            path = Path(name.strip())
            fixtures += [Fixture(entry, path.parent) for entry in json.loads(path.read_text(encoding="utf-8"))]
    if not fixtures:
        raise SystemExit("SIM_MANIFESTS lists no fixtures")
    return fixtures


def match(fixtures, env):
    """Best normalized cross-correlation of the received envelope against each zero-padded fixture envelope."""
    m = len(env)
    centered = env - env.mean()
    norm = math.sqrt(float((centered * centered).sum()))
    best = (-2.0, None, 0)
    if m < 5 or norm == 0:
        return best
    for fixture in fixtures:
        padded = np.concatenate([np.zeros(m), fixture.env, np.zeros(m)])
        size = 1 << (len(padded) + m).bit_length()
        corr = np.fft.irfft(np.fft.rfft(padded, size) * np.conj(np.fft.rfft(centered, size)), size)[: len(padded) - m + 1]
        sums = np.concatenate([[0.0], np.cumsum(padded)])
        squares = np.concatenate([[0.0], np.cumsum(padded * padded)])
        window = sums[m:] - sums[:-m]
        variance = (squares[m:] - squares[:-m]) - window * window / m
        with np.errstate(divide="ignore", invalid="ignore"):
            score = np.where(variance > 1e-6, corr / (norm * np.sqrt(np.maximum(variance, 1e-12))), -2.0)
        lag = int(np.argmax(score))
        if score[lag] > best[0]:
            best = (float(score[lag]), fixture, lag - m)  # segment starts at this fixture frame
    return best


def transcript_for(fixture, start, frames):
    """The reference transcript, or its proportional share when the segment covers only part of the speech."""
    speech_start, speech_end = fixture.speech
    span = max(speech_end - speech_start, 1.0)
    first = min(max((start - speech_start) / span, 0.0), 1.0)
    last = min(max((start + frames - speech_start) / span, 0.0), 1.0)
    if first <= 0.05 and last >= 0.95:
        return " ".join(fixture.words), 1.0
    count = len(fixture.words)
    return " ".join(fixture.words[round(first * count): round(last * count)]), last - first


def serve_stt():
    import grpc
    import stt_pb2 as pb
    import stt_pb2_grpc as rpc

    fixtures = load_fixtures()

    class Recognizer(rpc.SttServiceServicer):
        async def decode(self, pcm, path):
            started = time.monotonic()
            if not pcm:
                return pb.TranscriptionResult(is_final=True)
            env = envelope(pcm)
            # Drop digital silence (the client sends exact zeros between turns) around the speech before matching.
            voiced = np.flatnonzero(env > 0.05)
            env = env[voiced[0]: voiced[-1] + 1] if len(voiced) else env[:0]
            score, fixture, start = match(fixtures, env)
            text, share = transcript_for(fixture, start, len(env)) if fixture else ("", 0.0)
            compute_ms = 1000 * (time.monotonic() - started)
            await asyncio.sleep(max(0.0, STT_DELAY_S - (time.monotonic() - started)))
            log("stt", t=round(started, 3), path=path, clip=fixture.id if fixture else None, score=round(score, 3),
                share=round(share, 2), audio_ms=len(pcm) // 32, compute_ms=round(compute_ms, 1))
            return pb.TranscriptionResult(text=text, is_final=True)

        async def GetInfo(self, request, context):
            return pb.SttInfo(expected_sample_rate=STT_RATE, provider_name="simulated-fixture-stt")

        async def Transcribe(self, request, context):
            if (request.sample_rate, request.channels) != (STT_RATE, 1):
                await context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Expected 16 kHz mono input")
            return await self.decode(request.samples_i16, "unary")

        async def TranscribeStream(self, request_iterator, context):
            pcm = bytearray()
            async for chunk in request_iterator:
                if chunk.sample_rate not in (0, STT_RATE) or len(chunk.samples_i16) % 2:
                    await context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Expected 16 kHz PCM16")
                pcm.extend(chunk.samples_i16)
                if chunk.is_last:
                    yield await self.decode(pcm, "stream")
                    pcm.clear()
            if pcm:
                yield await self.decode(pcm, "stream")

    async def main():
        server = grpc.aio.server()
        rpc.add_SttServiceServicer_to_server(Recognizer(), server)
        server.add_insecure_port("[::]:50051")
        await server.start()
        print(f"Simulated STT ready with {len(fixtures)} fixtures, {STT_DELAY_S * 1000:.0f} ms per utterance", flush=True)
        await server.wait_for_termination()

    asyncio.run(main())


# ── LLM ─────────────────────────────────────────────────────


def llm_app():
    from fastapi import FastAPI, Request
    from fastapi.responses import JSONResponse, StreamingResponse

    app = FastAPI()

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/v1/models")
    def models():
        return {"object": "list", "data": [{"id": "qwen2.5-1.5b-instruct", "object": "model", "owned_by": "sim"}]}

    @app.post("/v1/chat/completions")
    async def chat(request: Request):
        body = await request.json()
        started = time.monotonic()
        completion = "chatcmpl-" + uuid.uuid4().hex[:16]
        model = body.get("model") or "qwen2.5-1.5b-instruct"
        usage = {"prompt_tokens": 30, "completion_tokens": len(LLM_PIECES), "total_tokens": 30 + len(LLM_PIECES)}
        log("llm", stream=bool(body.get("stream")), messages=len(body.get("messages") or []))

        def at(index):
            return started + LLM_TTFT_S + index / LLM_TOKENS_PER_S

        if not body.get("stream"):
            await asyncio.sleep(max(0.0, at(len(LLM_PIECES) - 1) - time.monotonic()))
            return JSONResponse({
                "id": completion, "object": "chat.completion", "created": int(time.time()), "model": model,
                "choices": [{"index": 0, "finish_reason": "stop",
                             "message": {"role": "assistant", "content": "".join(LLM_PIECES)}}],
                "usage": usage,
            })

        def event(delta, finish=None, **extra):
            chunk = {"id": completion, "object": "chat.completion.chunk", "created": int(time.time()), "model": model,
                     "choices": [{"index": 0, "delta": delta, "finish_reason": finish}], **extra}
            return "data: " + json.dumps(chunk) + "\n\n"

        async def stream():
            for index, piece in enumerate(LLM_PIECES):
                await asyncio.sleep(max(0.0, at(index) - time.monotonic()))
                yield event({"role": "assistant", "content": piece} if index == 0 else {"content": piece})
            yield event({}, "stop")
            if (body.get("stream_options") or {}).get("include_usage"):
                yield "data: " + json.dumps({"id": completion, "object": "chat.completion.chunk",
                                             "created": int(time.time()), "model": model, "choices": [],
                                             "usage": usage}) + "\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(stream(), media_type="text/event-stream")

    return app


# ── TTS ─────────────────────────────────────────────────────


def speech_like(seconds):
    """Voiced, syllable-modulated harmonics: always above the client's -45 dBFS audibility gate."""
    t = np.arange(int(seconds * TTS_RATE)) / TTS_RATE
    f0 = 140 + 20 * np.sin(2 * np.pi * 0.7 * t)
    phase = 2 * np.pi * np.cumsum(f0) / TTS_RATE
    voice = sum(np.sin(k * phase) / k for k in range(1, 9))
    syllables = 0.35 + 0.65 * np.abs(np.sin(np.pi * 4 * t))
    wave_ = 0.25 * voice / np.max(np.abs(voice)) * syllables
    return (wave_ * 32767).astype("<i2").tobytes()


def wav_header():
    # Pocket streams with Python's wave module on an unseekable stream: nframes is set to 1e9 up front.
    data = 1_000_000_000 * 2
    return b"RIFF" + struct.pack("<I", 36 + data) + b"WAVE" + b"fmt " + struct.pack(
        "<IHHIIHH", 16, 1, 1, TTS_RATE, TTS_RATE * 2, 2, 16) + b"data" + struct.pack("<I", data)


def tts_app():
    from fastapi import FastAPI, Form, HTTPException
    from fastapi.responses import StreamingResponse

    app = FastAPI()
    voice = speech_like(60)
    chunk_bytes = 2 * TTS_CHUNK_SAMPLES
    chunk_s = TTS_CHUNK_SAMPLES / TTS_RATE

    @app.get("/health")
    def health():
        return {"status": "healthy"}

    @app.post("/tts")
    async def tts(text: str = Form(...), voice_url: str | None = Form(None)):
        if not text.strip():
            raise HTTPException(400, "Text cannot be empty")
        started = time.monotonic()
        chunks = max(1, round(len(text.strip()) * TTS_MS_PER_CHAR / 1000 / chunk_s))
        log("tts", chars=len(text.strip()), audio_ms=round(1000 * (chunks * chunk_s + TTS_TAIL_S)))

        async def stream():
            for index in range(chunks):
                await asyncio.sleep(max(0.0, started + TTS_TTFB_S + index * chunk_s * TTS_RTF - time.monotonic()))
                offset = (index * chunk_bytes) % (len(voice) - chunk_bytes)
                pcm = voice[offset: offset + chunk_bytes]
                yield wav_header() + pcm if index == 0 else pcm
            yield bytes(int(TTS_TAIL_S * TTS_RATE) * 2)

        return StreamingResponse(stream(), media_type="audio/wav",
                                 headers={"Content-Disposition": "attachment; filename=generated_speech.wav"})

    return app


if __name__ == "__main__":
    role = sys.argv[1] if len(sys.argv) > 1 else ""
    if role == "stt":
        serve_stt()
    elif role in ("llm", "tts"):
        import uvicorn

        uvicorn.run(llm_app() if role == "llm" else tts_app(), host="0.0.0.0",
                    port=8080 if role == "llm" else 8000, log_level="warning", access_log=False)
    else:
        raise SystemExit("usage: sim.py stt|llm|tts")
