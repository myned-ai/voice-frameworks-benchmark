"""Time the real shared providers one request at a time, to calibrate the simulated ones.

Runs inside the speech-api image on the benchmark Compose network (it has grpc, httpx and the STT stubs):

    docker compose run --rm --no-deps -v <clips>:/clips:ro -v <this dir>:/calib speech-api \
        python /calib/calibrate.py /clips/clips.aligned.json

Prints one JSON document with per-request timings and their medians.
"""

import json
import statistics
import sys
import time
import wave
from pathlib import Path

import grpc
import httpx
import stt_pb2 as pb
import stt_pb2_grpc as rpc

PROMPT = "Answer the question in one short, complete sentence."
TAIL = b"\0" * (16000 * 2 * 6 // 10)  # 600 ms of trailing silence, like a VAD-closed segment


def clip_pcm(entry, root):
    with wave.open(str(root / entry["wav"]), "rb") as audio:
        pcm = audio.readframes(entry.get("cut_sample", entry["speech_end_sample"]))
    return pcm[2 * entry.get("speech_start_sample", 0):] + TAIL


def stt(stub, pcm):
    started = time.perf_counter()
    result = stub.Transcribe(pb.TranscribeRequest(samples_i16=pcm, sample_rate=16000, channels=1), timeout=30)
    return time.perf_counter() - started, result.text


def llm(client, text):
    started = time.perf_counter()
    first = None
    chunks = []
    usage = None
    body = {"model": "qwen2.5-1.5b-instruct", "temperature": 0, "max_tokens": 64, "stream": True,
            "stream_options": {"include_usage": True},
            "messages": [{"role": "system", "content": PROMPT}, {"role": "user", "content": text}]}
    with client.stream("POST", "http://llm:8080/v1/chat/completions", json=body) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if not line.startswith("data: ") or line == "data: [DONE]":
                continue
            event = json.loads(line[6:])
            usage = event.get("usage") or usage
            for choice in event.get("choices") or []:
                content = (choice.get("delta") or {}).get("content")
                if content:
                    first = first or time.perf_counter()
                    chunks.append(content)
    end = time.perf_counter()
    tokens = (usage or {}).get("completion_tokens") or len(chunks)
    return {"ttft_s": first - started, "total_s": end - started, "tokens": tokens,
            "decode_tok_s": (tokens - 1) / (end - first) if tokens > 1 and end > first else None,
            "text": "".join(chunks)}


def tts(client, text):
    started = time.perf_counter()
    first = None
    received = 0
    with client.stream("POST", "http://tts:8000/tts", data={"text": text, "voice_url": "alba"}) as response:
        response.raise_for_status()
        for chunk in response.iter_bytes():
            received += len(chunk)
            if first is None and received > 44:
                first = time.perf_counter()
    end = time.perf_counter()
    audio_s = (received - 44) / (2 * 24000)
    speech_s = audio_s - 0.2  # Pocket appends 200 ms of silence
    return {"ttfb_s": first - started, "total_s": end - started, "audio_s": audio_s, "chars": len(text),
            "ms_per_char": 1000 * speech_s / len(text), "rtf": (end - first) / audio_s}


def main():
    manifest = Path(sys.argv[1])
    entries = json.loads(manifest.read_text(encoding="utf-8"))
    stub = rpc.SttServiceStub(grpc.insecure_channel("stt:50051"))
    rows = []
    with httpx.Client(timeout=60) as client:
        # Warm every provider once.
        stt(stub, clip_pcm(entries[0], manifest.parent))
        tts(client, llm(client, entries[0]["transcript"])["text"])
        for entry in entries:
            stt_s, text = stt(stub, clip_pcm(entry, manifest.parent))
            reply = llm(client, entry["transcript"])
            speech = tts(client, reply["text"])
            rows.append({"clip": entry["id"], "clip_s": entry["speech_end_sample"] / 16000, "stt_s": stt_s,
                         "stt_text": text, "llm": reply, "tts": speech})
            print(f"{entry['id']}: stt {stt_s:.3f}s llm ttft {reply['ttft_s']:.3f}s {reply['tokens']} tok "
                  f"tts ttfb {speech['ttfb_s']:.3f}s audio {speech['audio_s']:.2f}s", file=sys.stderr, flush=True)

    def med(values):
        values = [value for value in values if value is not None]
        return round(statistics.median(values), 4)

    summary = {
        "stt_s": med(r["stt_s"] for r in rows),
        "llm_ttft_s": med(r["llm"]["ttft_s"] for r in rows),
        "llm_tokens": med(r["llm"]["tokens"] for r in rows),
        "llm_decode_tok_s": med(r["llm"]["decode_tok_s"] for r in rows),
        "llm_reply_chars": med(len(r["llm"]["text"]) for r in rows),
        "tts_ttfb_s": med(r["tts"]["ttfb_s"] for r in rows),
        "tts_rtf": med(r["tts"]["rtf"] for r in rows),
        "tts_ms_per_char": med(r["tts"]["ms_per_char"] for r in rows),
        "tts_audio_s": med(r["tts"]["audio_s"] for r in rows),
    }
    print(json.dumps({"summary": summary, "rows": rows}, indent=2))


if __name__ == "__main__":
    main()
