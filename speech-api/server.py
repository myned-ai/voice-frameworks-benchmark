"""OpenAI Audio API adapter for the shared Parakeet and Pocket TTS providers."""

import struct
import wave
from contextlib import asynccontextmanager
from typing import Literal

import grpc
import httpx
import numpy as np
import soxr
import stt_pb2 as pb
import stt_pb2_grpc as rpc
from fastapi import FastAPI, Form, HTTPException, UploadFile
from fastapi.responses import PlainTextResponse, StreamingResponse
from pydantic import BaseModel, Field

STT_RATE = 16_000
TTS_RATE = 24_000


@asynccontextmanager
async def lifespan(app):
    async with grpc.aio.insecure_channel("stt:50051") as channel, httpx.AsyncClient(timeout=30) as client:
        app.state.recognizer = rpc.SttServiceStub(channel)
        app.state.client = client
        yield


app = FastAPI(lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ready"}


def pcm16(file):
    with wave.open(file, "rb") as audio:
        channels, width, rate = audio.getnchannels(), audio.getsampwidth(), audio.getframerate()
        if channels not in (1, 2) or width != 2 or not 8_000 <= rate <= 48_000:
            raise ValueError("Expected mono or stereo PCM16 WAV at 8 to 48 kHz")
        if audio.getnframes() > rate * 60:
            raise ValueError("Expected at most 60 seconds of audio")
        pcm = audio.readframes(audio.getnframes())
    if channels == 1 and rate == STT_RATE:
        return pcm
    waveform = np.frombuffer(pcm, dtype="<i2").reshape(-1, channels).astype(np.float32).mean(axis=1)
    if rate != STT_RATE:
        waveform = soxr.resample(waveform, rate, STT_RATE)
    return np.clip(np.rint(waveform), -32768, 32767).astype("<i2").tobytes()


@app.post("/v1/audio/transcriptions")
async def transcribe(file: UploadFile, response_format: str = Form("json")):
    try:
        pcm = pcm16(file.file)
        result = await app.state.recognizer.Transcribe(
            pb.TranscribeRequest(samples_i16=pcm, sample_rate=STT_RATE, channels=1), timeout=20,
        )
    except (EOFError, ValueError, wave.Error) as exc:
        raise HTTPException(400, str(exc)) from exc
    except grpc.RpcError as exc:
        raise HTTPException(502, "Shared STT failed") from exc
    if response_format == "text":
        return PlainTextResponse(result.text)
    return {"text": result.text}


class SpeechRequest(BaseModel):
    input: str = Field(min_length=1, max_length=2000)
    response_format: Literal["pcm", "wav"] = "pcm"


async def wav_pcm(chunks):
    """Strip RIFF metadata without buffering synthesized PCM or odd bytes."""
    buffer = bytearray()

    async def read(size):
        while len(buffer) < size:
            buffer.extend(await anext(chunks))
        data = bytes(buffer[:size])
        del buffer[:size]
        return data

    header = await read(12)
    if header[:4] != b"RIFF" or header[8:] != b"WAVE":
        raise ValueError("Pocket TTS did not return a WAV stream")
    fmt_seen = False
    while True:
        name, size = struct.unpack("<4sI", await read(8))
        if name == b"data":
            if not fmt_seen:
                raise ValueError("Pocket TTS WAV is missing format metadata")
            break
        if size > 65_536:
            raise ValueError("Pocket TTS WAV metadata is too large")
        chunk = await read(size + (size % 2))
        if name == b"fmt ":
            kind, channels, rate, _, _, bits = struct.unpack_from("<HHIIHH", chunk)
            if (kind, channels, rate, bits) != (1, 1, TTS_RATE, 16):
                raise ValueError("Expected mono PCM16 Pocket TTS audio at 24 kHz")
            fmt_seen = True

    even = len(buffer) & ~1
    if even:
        yield bytes(buffer[:even])
    tail = bytes(buffer[even:])
    async for chunk in chunks:
        data = tail + chunk
        even = len(data) & ~1
        if even:
            yield data[:even]
        tail = data[even:]


@app.post("/v1/audio/speech")
async def speech(request: SpeechRequest):
    client = app.state.client
    upstream = await client.send(
        client.build_request("POST", "http://tts:8000/tts", data={"text": request.input, "voice_url": "alba"}),
        stream=True,
    )
    if upstream.is_error:
        await upstream.aclose()
        raise HTTPException(502, f"Shared TTS returned HTTP {upstream.status_code}")

    async def stream():
        try:
            chunks = upstream.aiter_bytes()
            if request.response_format == "pcm":
                chunks = wav_pcm(chunks)
            async for chunk in chunks:
                yield chunk
        finally:
            await upstream.aclose()

    media_type = "audio/wav" if request.response_format == "wav" else "application/octet-stream"
    return StreamingResponse(stream(), media_type=media_type)
