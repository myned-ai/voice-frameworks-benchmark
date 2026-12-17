"""Prepare a small, pinned sample of human-recorded English questions."""

import argparse
import hashlib
import io
import json
import re
import shutil
import struct
import subprocess
import tempfile
import wave
from collections import defaultdict
from pathlib import Path
from urllib.request import urlopen

DATASET = "https://huggingface.co/datasets/Oulasong/Real_Audio_Bench"
REVISION = "d7ef1735a38bce8cc72a20b5f2d606473a76f75f"
SOURCE = f"{DATASET}/resolve/{REVISION}"
FRAME_SAMPLES = 320
SILENCE_THRESHOLD_DBFS = -45


def fetch(relative_path, max_bytes):
    with urlopen(f"{SOURCE}/{relative_path}", timeout=30) as response:
        payload = response.read(max_bytes + 1)
    if len(payload) > max_bytes:
        raise ValueError(f"Download exceeds the expected size limit for {relative_path}")
    return payload


def speech_end_sample(pcm):
    """Energy-rule estimate; label_speech_end.py replaces it with Parakeet alignment for measured runs."""
    frame_bytes = 2 * FRAME_SAMPLES
    frame_count = len(pcm) // frame_bytes
    threshold = FRAME_SAMPLES * (32768 * 10 ** (SILENCE_THRESHOLD_DBFS / 20)) ** 2
    previous_active = False
    for index in range(frame_count - 1, -1, -1):
        frame = pcm[index * frame_bytes:(index + 1) * frame_bytes]
        active = sum(sample * sample for (sample,) in struct.iter_unpack("<h", frame)) >= threshold
        if active and previous_active:
            return (index + 2) * FRAME_SAMPLES
        previous_active = active
    raise ValueError("Recording has no consecutive audible speech frames")


def normalize_recording(source_path, destination, ffmpeg):
    source_wav = fetch(source_path, 4 * 1024 * 1024)
    converted = subprocess.run(
        [ffmpeg, "-hide_banner", "-loglevel", "error", "-i", "pipe:0", "-map_metadata", "-1",
         "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", "-f", "wav", "pipe:1"],
        input=source_wav, stdout=subprocess.PIPE, check=True, timeout=30,
    ).stdout
    with wave.open(io.BytesIO(converted), "rb") as audio:
        pcm = audio.readframes(len(converted) // 2)
    end = speech_end_sample(pcm)
    with wave.open(str(destination), "wb") as audio:
        audio.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        audio.writeframes(pcm)
    return end


def prepare(output, ffmpeg):
    by_reader = defaultdict(list)
    manifest = fetch("real_audio_bench_manifest.jsonl", 1024 * 1024)
    for line in manifest.splitlines():
        if line.strip():
            entry = json.loads(line)
            by_reader[entry["reader"]].append(entry)
    if len(by_reader) != 5 or any(len(rows) < 7 for rows in by_reader.values()):
        raise ValueError("Expected at least seven recordings from each of five readers")

    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(output)
    measured, warmups = [], []
    with tempfile.TemporaryDirectory(prefix="human-audio-", dir=output.parent) as directory:
        staging = Path(directory) / "fixtures"
        staging.mkdir()
        for reader, rows in sorted(by_reader.items()):
            # Select compact clips before hearing framework outputs.
            ordered = sorted(rows, key=lambda row: (float(row["duration"].removesuffix("s")), row["audio_path"]))
            for index, row in enumerate(ordered[:7]):
                source_path = row["audio_path"]
                if not re.fullmatch(r"audio/[a-zA-Z0-9_-]+\.wav", source_path):
                    raise ValueError(f"Unexpected audio path {source_path!r}")
                name = Path(source_path).name
                end = normalize_recording(source_path, staging / name, ffmpeg)
                record = {
                    "id": Path(name).stem, "wav": name, "speech_end_sample": end,
                    "transcript": row["question"], "reference_answer": row["gold_answer"],
                    "reader": reader, "category": row["category"], "source_path": source_path,
                }
                (warmups if index == 6 else measured).append(record)
            print(f"Prepared seven recordings from reader {reader}", flush=True)
        for filename, data in (("clips.json", measured), ("warmups.json", warmups), ("source.json", {
            "dataset": DATASET, "revision": REVISION, "license": "CC BY 4.0",
            "source_manifest_sha256": hashlib.sha256(manifest).hexdigest(),
            "changes": "Resampled to 16 kHz mono PCM16 with estimated 20 ms speech endpoints.",
        })):
            (staging / filename).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        shutil.copytree(staging, output)
    print(f"Next: python label_speech_end.py {output / 'clips.json'} {output / 'warmups.json'}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    prepare(args.output, args.ffmpeg)


if __name__ == "__main__":
    main()
