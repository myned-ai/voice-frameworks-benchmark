"""Compare the speech-api adapter with direct calls to the shared speech services.

Hugging Face, Pipecat and LiveKit reach Parakeet and Pocket TTS through speech-api. Voice Pipes calls them directly.
This script sends the same audio and the same text over both paths, one request at a time:

    python adapter_timing.py --manifest runs/sets/rab/clips.json --clips 40 --output runs/adapter-timing

Recognition has three paths: the adapter (which uses the unary call), the direct unary call, and the direct streaming
call that Voice Pipes uses. The audio is complete before each request, so a time runs from the request to the text.
For synthesis it runs from the request to the first audio byte; WAV headers don't count.
"""

import argparse
import io
import json
import math
import random
import statistics
import subprocess
import sys
import time
import wave
from pathlib import Path
from uuid import uuid4

HERE = Path(__file__).resolve().parent
RATE = 16_000
CHUNK = 2 * RATE // 10  # 100 ms per streamed message
TAIL = bytes(2 * RATE * 6 // 10)  # the 600 ms of silence that closes a turn
TEXTS = (
    "You should go to gate five.", "The total is forty five dollars.", "Yes, the meeting starts at three in the afternoon.",
    "You have nine towels left.", "The second train is faster, so take that one.", "It will take about twenty minutes by bus.",
    "Tokyo is the capital of Japan.", "Please bring the blue folder to the front desk before noon.",
)
WAV_HEADER = 44


def measure(manifest, count, repeats):
    """Runs inside the speech-api image, which has the gRPC stubs."""
    import grpc
    import httpx
    import stt_pb2 as pb
    import stt_pb2_grpc as rpc

    rng = random.Random(42)
    entries = json.loads(Path(manifest).read_text(encoding="utf-8"))
    clips = []
    for entry in rng.sample(entries, min(count, len(entries))):
        with wave.open(str(Path(manifest).parent / entry["wav"]), "rb") as audio:
            clips.append((entry["id"], audio.readframes(entry["cut_sample"]) + TAIL))
    stub = rpc.SttServiceStub(grpc.insecure_channel("stt:50051"))
    client = httpx.Client(timeout=60)

    def adapter_stt(pcm):
        file = io.BytesIO()
        with wave.open(file, "wb") as audio:
            audio.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            audio.writeframes(pcm)
        started = time.perf_counter()
        response = client.post("http://speech-api:8080/v1/audio/transcriptions", data={"model": "parakeet"},
                               files={"file": ("audio.wav", file.getvalue(), "audio/wav")})
        response.raise_for_status()
        return time.perf_counter() - started, response.json()["text"]

    def unary_stt(pcm):
        started = time.perf_counter()
        text = stub.Transcribe(pb.TranscribeRequest(samples_i16=pcm, sample_rate=RATE, channels=1), timeout=60).text
        return time.perf_counter() - started, text

    def streaming_stt(pcm):
        started = time.perf_counter()
        chunks = (pb.AudioChunk(samples_i16=pcm[at:at + CHUNK], sample_rate=RATE, is_last=at + CHUNK >= len(pcm))
                  for at in range(0, len(pcm), CHUNK))
        text = " ".join(result.text for result in stub.TranscribeStream(chunks, timeout=60))
        return time.perf_counter() - started, text

    def first_byte(url, header, **body):
        started = time.perf_counter()
        received, first = 0, None
        with client.stream("POST", url, **body) as response:
            response.raise_for_status()
            for chunk in response.iter_bytes():
                received += len(chunk)
                if first is None and received > header:
                    first = time.perf_counter() - started
        return first, received - header

    def adapter_tts(text):
        return first_byte("http://speech-api:8080/v1/audio/speech", 0, json={
            "model": "pocket-tts", "voice": "alba", "input": text, "response_format": "pcm"})

    def direct_tts(text):
        return first_byte("http://tts:8000/tts", WAV_HEADER, data={"text": text, "voice_url": "alba"})

    tests = (("recognition", clips, {"adapter": adapter_stt, "direct unary": unary_stt, "direct streaming": streaming_stt}),
             ("synthesis", [(text, text) for text in TEXTS], {"adapter": adapter_tts, "direct": direct_tts}))
    for test, items, paths in tests:
        for path in paths.values():
            path(items[0][1])  # opens the connections
        for repeat in range(repeats):
            for index, (name, item) in enumerate(items):
                order = list(paths)
                shift = (index + repeat) % len(order)
                for path in order[shift:] + order[:shift]:
                    seconds, result = paths[path](item)
                    print(json.dumps({"test": test, "item": name, "repeat": repeat, "path": path,
                                      "ms": round(1000 * seconds, 3), "result": result}), flush=True)


def summarize(rows):
    results = {}
    for test in dict.fromkeys(row["test"] for row in rows):
        found = {}
        for row in rows:
            if row["test"] == test:
                found.setdefault(row["path"], {})[(row["item"], row["repeat"])] = row["ms"]
        for path, times in found.items():
            ordered = sorted(times.values())
            extra = sorted(found["adapter"][key] - value for key, value in times.items())
            at = lambda values, share: values[max(0, math.ceil(share * len(values)) - 1)]  # noqa: E731
            results.setdefault(test, {})[path] = {
                "n": len(ordered), "median_ms": statistics.median(ordered), "p10_ms": at(ordered, 0.1), "p90_ms": at(ordered, 0.9),
                "adapter_minus_this_ms": None if path == "adapter" else {
                    "median": statistics.median(extra), "p10": at(extra, 0.1), "p90": at(extra, 0.9)},
            }
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--clips", type=int, default=40)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--output", type=Path, help="New folder")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.inside:
        return measure(args.manifest, args.clips, args.repeats)
    args.output.mkdir(parents=True)
    folder = args.manifest.resolve().parent
    compose = ["docker", "compose", "--project-name", "adapter-timing-" + uuid4().hex[:8], "-f", str(HERE / "compose.yaml")]
    with (args.output / "docker.log").open("w", encoding="utf-8") as log:
        try:
            subprocess.run([*compose, "up", "-d", "--wait", "--no-build", "stt", "tts", "speech-api"], stdout=log, stderr=log,
                           check=True, timeout=600)
            output = subprocess.run(
                [*compose, "run", "--rm", "--no-deps", "-T", "-v", f"{folder}:/clips:ro", "-v", f"{HERE / 'adapter_timing.py'}:/bench/adapter_timing.py:ro",
                 "-e", "PYTHONPATH=/app", "speech-api", "python", "/bench/adapter_timing.py", "--inside",
                 "--manifest", f"/clips/{args.manifest.name}", "--clips", str(args.clips), "--repeats", str(args.repeats)],
                stdout=subprocess.PIPE, stderr=log, check=True, timeout=3600).stdout.decode()
        finally:
            subprocess.run([*compose, "--profile", "*", "down"], stdout=log, stderr=log, timeout=180)
    rows = [json.loads(line) for line in output.splitlines() if line.startswith("{")]
    (args.output / "requests.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    results = summarize(rows)
    (args.output / "summary.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    sys.exit(main())
