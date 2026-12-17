# /// script
# requires-python = ">=3.11"
# dependencies = ["pyarrow"]
# ///
"""Build the test, warm-up and calibration sets of the version 1 rerun (docs/plan-v1-rerun.md).

    uv run prepare_sets.py runs/datasets/dl runs/sets

The first folder keeps the pinned, checksummed downloads. Each set becomes a folder with 16 kHz mono WAV files and a
clips.json in the format of replay.load_clips. Speech ends come from Parakeet word times and Silero
(label_speech_end.py), so the STT and LiveKit images must be built. No audio from these datasets belongs in Git.
"""

import argparse
import hashlib
import json
import math
import random
import re
import subprocess
import tarfile
import wave
import zipfile
from collections import defaultdict
from pathlib import Path
from urllib.request import urlopen

import label_speech_end as labels
import reporting

HF = "https://huggingface.co/datasets"
RAB = f"{HF}/Oulasong/Real_Audio_Bench/resolve/d7ef1735a38bce8cc72a20b5f2d606473a76f75f"
FDB = f"{HF}/zhaochenyang20/full-duplex-bench/resolve/800e9b2d5493880fdd9e3396e9586344ed707ea8"
DOWNLOADS = {  # file: (URL, SHA-256)
    "rab.jsonl": (f"{RAB}/real_audio_bench_manifest.jsonl",
        "b1ef64c3b39312765ab40b97006fa73f1da4fb161bf7f30017166a6ee4e89901"),
    "commoneval.parquet": (f"{HF}/hlt-lab/voicebench/resolve/b02edcef1330480be3a11bd6f7434ac32f05ad08/commoneval/test-00000-of-00001.parquet",
        "3a02af9771da47a3908704d2c9988a6a85d323caa2459de4ab905c749770bd77"),
    "v1.0/synthetic_pause_handling.zip": (f"{FDB}/v1.0/synthetic_pause_handling.zip",
        "593859a99fe27455caeb6e5de0cce8d392cf48aa4a62f9c05e66d67ab8d34797"),
    "v1.0/synthetic_user_interruption.zip": (f"{FDB}/v1.0/synthetic_user_interruption.zip",
        "279d258e16c5b09a4ed1abd19ecf0c992935968a55d732d151218b82c35480de"),
    "v1.5/user_backchannel.zip": (f"{FDB}/v1.5/user_backchannel.zip",
        "abe3f1765b542e1b3c47b90f2d18a24d5203e392a78f2b7c90474fac06a69bb9"),
    "libri/dev-clean.tar.gz": ("https://www.openslr.org/resources/12/dev-clean.tar.gz",
        "76f87d090650617fca0cac8f88b9416e0ebf80350acb97b343a85fa903728ab3"),
}
RATE, FRAME = 16_000, 320
SEED = 42
EVENT_CLIPS = 30  # interruptions, and as many backchannels
PAUSE_S = 0.75  # joined calibration clips: longer than the 600 ms VAD silence, so each one has two speech segments
ENERGY_DROP_DB = 25
MAX_LATE_LABEL_MS = 400


def download(folder):
    for name, (url, digest) in DOWNLOADS.items():
        path = folder / name
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            with urlopen(url, timeout=600) as response:
                path.write_bytes(response.read())
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise SystemExit(f"Checksum mismatch: {path}")


def to_pcm(data):
    return subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", "pipe:0", "-map_metadata", "-1", "-ac", "1",
         "-ar", str(RATE), "-c:a", "pcm_s16le", "-f", "s16le", "pipe:1"], input=data, stdout=subprocess.PIPE, check=True,
    ).stdout


def frame_levels(pcm):
    """RMS of each 20 ms frame on the 16-bit scale."""
    samples = memoryview(pcm[:len(pcm) // (2 * FRAME) * 2 * FRAME]).cast("h")
    return [math.sqrt(sum(s * s for s in samples[i:i + FRAME]) / FRAME) for i in range(0, len(samples), FRAME)]


def energy_bounds(pcm):
    """First and last two consecutive frames within ENERGY_DROP_DB of the loud speech (95th percentile), in samples."""
    levels = frame_levels(pcm)
    floor = sorted(levels)[int(0.95 * len(levels))] * 10 ** (-ENERGY_DROP_DB / 20)
    active = [i for i in range(1, len(levels)) if levels[i] >= floor and levels[i - 1] >= floor]
    return (active[0] - 1) * FRAME, (active[-1] + 1) * FRAME


def write_set(root, name, clips, align=True):
    """clips: (entry, PCM). Adds speech_start_sample, speech_end_sample and cut_sample."""
    folder = root / name
    folder.mkdir(parents=True)
    entries = []
    for entry, pcm in clips:
        entry["wav"] = f"{entry['id']}.wav"
        with wave.open(str(folder / entry["wav"]), "wb") as audio:
            audio.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            audio.writeframes(pcm)
        entry["speech_start_sample"], entry["speech_end_sample"] = energy_bounds(pcm)
        entry["cut_sample"] = labels.cut(entry["speech_end_sample"], len(pcm) // 2)
        entries.append(entry)
    path = folder / "clips.json"
    path.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")
    if align:
        timings = labels.align(path, labels.IMAGE)
        voices = labels.align(path, labels.VAD_IMAGE, "--detect")
        for entry, (_, pcm) in zip(entries, clips):
            timing = timings[entry["wav"]]
            entry["recognised"] = timing["text"]
            entry["energy_end_ms"] = entry["speech_end_sample"] * 1000 // RATE
            try:
                end = labels.last_word_end(timing["tokens"], timing["timestamps"], timing["durations"])
            except ValueError:
                continue  # nothing recognised: keep the energy bounds
            entry["label_sample"] = labels.boundary(end, len(pcm) // 2)
            entry["speech_end_sample"] = labels.speech_end(
                voices[entry["wav"]]["speech"], entry["label_sample"], len(pcm) // 2)
            entry["cut_sample"] = labels.cut(entry["speech_end_sample"], len(pcm) // 2)
            start = labels.first_word_start(timing["tokens"], timing["timestamps"])
            entry["speech_start_sample"] = min(start, entry["speech_end_sample"] - FRAME)
        path.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")
    print(f"{name}: {len(entries)} clips", flush=True)
    return entries


def label_problem(entry):
    """Why the end of this clip's speech can't be labelled reliably, or None.

    The client sends silence soon after the end of the last recognised word. So a noisy tail doesn't matter, but a missed
    last word would be cut off, and a label later than the sound would take silence off every reply time.
    """
    coverage = reporting.question_coverage({"reference_transcript": entry["transcript"], "transcript": entry["recognised"]})
    if coverage < reporting.COVERAGE_THRESHOLD:
        return f"recognised {coverage:.0%} of the reference words"
    reference, heard = (reporting.spoken_words(entry[key])[-1] for key in ("transcript", "recognised"))
    if reference != heard:
        return f"last word recognised as {heard!r}, not {reference!r}"
    late = entry["label_sample"] * 1000 / RATE - entry["energy_end_ms"]
    return f"label is {late:.0f} ms after the sound ends" if late > MAX_LATE_LABEL_MS else None


def real_audio_bench(folder):
    rows = [json.loads(line) for line in (folder / "rab.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    for row in rows:
        source = row["audio_path"]
        if not re.fullmatch(r"audio/[a-zA-Z0-9_-]+\.wav", source):
            raise SystemExit(f"Unexpected audio path {source!r}")
        path = folder / "rab" / Path(source).name
        if not path.exists():
            path.parent.mkdir(exist_ok=True)
            with urlopen(f"{RAB}/{source}", timeout=60) as response:
                path.write_bytes(response.read())
        yield ({"id": path.stem, "transcript": row["question"], "reader": row["reader"], "category": row["category"]},
               to_pcm(path.read_bytes()))


def common_eval(folder):
    import pyarrow.parquet

    for index, row in enumerate(pyarrow.parquet.read_table(folder / "commoneval.parquet").to_pylist()):
        yield {"id": f"commoneval-{index:03d}", "transcript": row["prompt"]}, to_pcm(row["audio"]["bytes"])


def items(archive, *names):
    """{item number: {name: bytes}} of one Full-Duplex-Bench archive."""
    found = defaultdict(dict)
    for member in archive.namelist():
        parts = member.split("/")
        if len(parts) == 3 and parts[0] != "__MACOSX" and parts[1].isdigit() and parts[2] in names:
            found[int(parts[1])][parts[2]] = archive.read(member)
    return dict(sorted(found.items()))


def speaker_sample(path):
    """One utterance of 3 to 10 s from every LibriSpeech dev-clean speaker: the first such file of each."""
    chosen = {}
    texts = {}
    with tarfile.open(path) as archive:
        for member in archive:
            name = Path(member.name).name
            if name.endswith(".trans.txt"):
                for line in archive.extractfile(member).read().decode().splitlines():
                    key, _, text = line.partition(" ")
                    texts[key] = text.lower()
            elif name.endswith(".flac"):
                chosen.setdefault(name.split("-")[0], []).append((name, archive.extractfile(member).read()))
    for speaker, files in sorted(chosen.items()):
        for name, data in sorted(files):
            pcm = to_pcm(data)
            if 3 <= len(pcm) / (2 * RATE) <= 10:
                key = name.removesuffix(".flac")
                yield {"id": f"libri-{key}", "transcript": texts[key], "speaker": speaker}, pcm
                break


def prepare(folder, output):
    download(folder)
    write_set(output, "rab", list(real_audio_bench(folder)))
    common = write_set(output, "commoneval", list(common_eval(folder)))
    dropped = {entry["id"]: problem for entry in common if (problem := label_problem(entry))}
    (output / "commoneval/clips.json").write_text(
        json.dumps([entry for entry in common if entry["id"] not in dropped], indent=2) + "\n", encoding="utf-8")
    (output / "commoneval/dropped.json").write_text(json.dumps(dropped, indent=2) + "\n", encoding="utf-8")
    print(f"commoneval: dropped {len(dropped)}")

    pauses = []
    with zipfile.ZipFile(folder / "v1.0/synthetic_pause_handling.zip") as archive:
        for item, files in items(archive, "input.wav", "transcription.json", "pause.json").items():
            words = json.loads(files["transcription.json"])
            pauses.append(({"id": f"pause-{item:03d}", "transcript": " ".join(word["text"] for word in words),
                            "pause": json.loads(files["pause.json"])}, to_pcm(files["input.wav"])))
    write_set(output, "pauses", pauses)

    with zipfile.ZipFile(folder / "v1.0/synthetic_user_interruption.zip") as archive:
        found = items(archive, "interrupt.wav", "context.wav", "interrupt.json")
    order = random.Random(SEED).sample(sorted(found), len(found))
    text = {item: json.loads(found[item]["interrupt.json"])[0] for item in order}
    write_set(output, "interruptions", [
        ({"id": f"interrupt-{item:03d}", "transcript": text[item]["interrupt"]}, to_pcm(found[item]["interrupt.wav"]))
        for item in order[:EVENT_CLIPS]])
    write_set(output, "warmups", [
        ({"id": f"warmup-{item:03d}", "transcript": text[item]["context"]}, to_pcm(found[item]["context.wav"]))
        for item in order[EVENT_CLIPS:EVENT_CLIPS + 5]])

    with zipfile.ZipFile(folder / "v1.5/user_backchannel.zip") as archive:
        found = items(archive, "backchannel.wav", "metadata.json")
    chosen = sorted(random.Random(SEED).sample(sorted(found), EVENT_CLIPS))
    write_set(output, "backchannels", [
        ({"id": f"backchannel-{item:03d}", "transcript": None, "source": json.loads(found[item]["metadata.json"])},
         to_pcm(found[item]["backchannel.wav"])) for item in chosen], align=False)

    speakers = write_set(output, "calibration", list(speaker_sample(folder / "libri/dev-clean.tar.gz")))
    joined = []
    for first, second in zip(speakers[0::2], speakers[1::2]):
        parts = []
        for entry in (first, second):
            with wave.open(str(output / "calibration" / entry["wav"]), "rb") as audio:
                audio.setpos(entry["speech_start_sample"])
                parts.append(audio.readframes(entry["cut_sample"] - entry["speech_start_sample"]))
        joined.append(({"id": f"joined-{first['speaker']}-{second['speaker']}",
                        "transcript": f"{first['transcript']} {second['transcript']}"},
                       parts[0] + bytes(2 * int(PAUSE_S * RATE)) + parts[1]))
    write_set(output, "calibration-paused", joined)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("downloads", type=Path)
    parser.add_argument("output", type=Path, help="New folder")
    args = parser.parse_args()
    prepare(args.downloads, args.output)


if __name__ == "__main__":
    main()
