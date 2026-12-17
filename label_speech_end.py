# /// script
# requires-python = ">=3.11"
# ///
"""Label where the speech of each fixture ends, and where the client stops sending the recording.

The script runs the shared STT image once, decodes every clip offline with the same
Parakeet TDT v3 INT8 model the frameworks use, and takes the end of the last token
that contains a letter or digit. A token ends with the 80 ms encoder frame in which it
was emitted. The TDT duration is not used: it is the number of frames skipped before
the next emission, so on the last word it spans the trailing pause up to the
punctuation token. That frame end, rounded up to a 20 ms (320-sample) frame, is the label.

A token is emitted while its word is still being spoken, or even before, so the label alone is early. Two samples
follow from it:
- speech_end_sample, the zero of every reply time: where the speech that goes on from the label ends for Silero, the
  voice detector that all four frameworks use. It is on from 0.5 and off below 0.35, as in their matched settings.
  Speech that starts within 300 ms of the label, or of the end found so far, still belongs to the question. Without any
  such speech the label stays.
- cut_sample, where the client changes from the recording to digital silence: up to 200 ms later, so that a soft last
  sound isn't cut.

The manifest also gets speech_start_sample, the start of the frame that emitted the first
word token, which the barge-in mode uses to skip leading silence in the interrupting clip.
"""

import argparse
import json
import math
import subprocess
import sys
import wave
from pathlib import Path

RATE = 16_000
FRAME_SAMPLES = 320
VAD_WINDOW, VAD_CONTEXT = 512, 64  # samples
VAD_ON, VAD_OFF = 0.5, 0.35
JOIN_GAP = 300 * RATE // 1000
CUT_MARGIN = 200 * RATE // 1000
ENCODER_FRAME_S = 0.08  # Parakeet: 10 ms features, 8x subsampling
IMAGE = "voice-framework-comparison/stt:local"
VAD_IMAGE = "voice-framework-comparison/livekit:local"  # has the pinned Silero model and onnxruntime


def decode(paths):
    """Run inside the STT image and print one JSON line of token timings per WAV."""
    import numpy as np
    import sherpa_onnx

    recognizer = sherpa_onnx.OfflineRecognizer.from_transducer(
        encoder="/models/encoder.int8.onnx", decoder="/models/decoder.int8.onnx",
        joiner="/models/joiner.int8.onnx", tokens="/models/tokens.txt",
        model_type="nemo_transducer", sample_rate=RATE, feature_dim=128, provider="cpu", num_threads=2,
    )
    for path in paths:
        with wave.open(path, "rb") as audio:
            pcm = audio.readframes(audio.getnframes())
        stream = recognizer.create_stream()
        stream.accept_waveform(RATE, np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0)
        recognizer.decode_stream(stream)
        result = stream.result
        print(json.dumps({
            "wav": path, "text": result.text.strip(), "tokens": list(result.tokens),
            "timestamps": [float(t) for t in result.timestamps], "durations": [float(d) for d in result.durations],
        }), flush=True)


def detect(paths):
    """Run inside the LiveKit image and print the Silero probability of every 32 ms window of each WAV."""
    import numpy as np
    import onnxruntime

    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = options.inter_op_num_threads = 1
    model = onnxruntime.InferenceSession("/models/silero_vad.onnx", options, providers=["CPUExecutionProvider"])
    for path in paths:
        with wave.open(path, "rb") as audio:
            samples = np.frombuffer(audio.readframes(audio.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
        samples = np.concatenate([np.zeros(VAD_CONTEXT, np.float32), samples, np.zeros(RATE, np.float32)])
        state, found = np.zeros((2, 1, 128), np.float32), []
        for start in range(0, len(samples) - VAD_WINDOW - VAD_CONTEXT + 1, VAD_WINDOW):
            window = samples[None, start:start + VAD_WINDOW + VAD_CONTEXT]
            probability, state = model.run(None, {"input": window, "state": state, "sr": np.array(RATE, np.int64)})
            found.append(round(float(probability[0][0]), 3))
        print(json.dumps({"wav": path, "speech": found}), flush=True)


def last_word_end(tokens, timestamps, durations):
    if not (len(tokens) == len(timestamps) == len(durations)):
        raise ValueError("The recognizer did not return a start and duration for every token")
    ends = [start + ENCODER_FRAME_S for token, start in zip(tokens, timestamps) if any(char.isalnum() for char in token)]
    if not ends:
        raise ValueError("No recognised word tokens")
    return max(ends)


def first_word_start(tokens, timestamps):
    """Start of the encoder frame that emitted the first word token; used to trim an interruption clip."""
    starts = [start for token, start in zip(tokens, timestamps) if any(char.isalnum() for char in token)]
    if not starts:
        raise ValueError("No recognised word tokens")
    return round(min(starts) * RATE) // FRAME_SAMPLES * FRAME_SAMPLES


def next_emission(timing):
    """Last word start + TDT duration, kept in the diff to show why it is not the speech end."""
    words = [(t, d) for token, t, d in zip(timing["tokens"], timing["timestamps"], timing["durations"])
             if any(char.isalnum() for char in token)]
    return words[-1][0] + words[-1][1]


def boundary(word_end_s, frames):
    sample = math.ceil(round(word_end_s * RATE, 6) / FRAME_SAMPLES) * FRAME_SAMPLES
    return min(sample, frames // FRAME_SAMPLES * FRAME_SAMPLES)


def speech_end(probabilities, label, frames):
    """The sample where the speech that goes on from the label ends (see the top of this file)."""
    segments, start = [], None
    for index, probability in enumerate([*probabilities, 0.0]):
        if start is None and probability >= VAD_ON:
            start = index
        elif start is not None and probability < VAD_OFF:
            segments.append((start * VAD_WINDOW, index * VAD_WINDOW))
            start = None
    end = label
    for first, last in segments:
        if first <= end + JOIN_GAP:
            end = max(end, last)
    return boundary(end / RATE, frames)


def cut(end, frames):
    return min(end + CUT_MARGIN, frames // FRAME_SAMPLES * FRAME_SAMPLES)


def align(manifest, image, mode="--decode"):
    root = manifest.parent.resolve()
    entries = json.loads(manifest.read_text(encoding="utf-8"))
    script = Path(__file__).resolve()
    command = [
        "docker", "run", "--rm", "--network", "none",
        "-v", f"{root}:/clips:ro", "-v", f"{script}:/bench/{script.name}:ro",
        "--entrypoint", "python", image, f"/bench/{script.name}", mode, *(f"/clips/{entry['wav']}" for entry in entries),
    ]
    output = subprocess.run(command, stdout=subprocess.PIPE, check=True, timeout=1800).stdout
    return {Path(row["wav"]).name: row for row in map(json.loads, output.decode().splitlines())}


def relabel(manifest, output, image=IMAGE):
    entries = json.loads(manifest.read_text(encoding="utf-8"))
    timings = align(manifest, image)
    voices = align(manifest, VAD_IMAGE, "--detect")
    updated, diff = [], []
    for entry in entries:
        timing = timings[Path(entry["wav"]).name]
        with wave.open(str(manifest.parent / entry["wav"]), "rb") as audio:
            frames = audio.getnframes()
        word_end = last_word_end(timing["tokens"], timing["timestamps"], timing["durations"])
        label = boundary(word_end, frames)
        new = speech_end(voices[Path(entry["wav"]).name]["speech"], label, frames)
        old = entry["speech_end_sample"]
        start = first_word_start(timing["tokens"], timing["timestamps"])
        updated.append({
            **entry, "speech_start_sample": min(start, new - FRAME_SAMPLES), "speech_end_sample": new,
            "cut_sample": cut(new, frames), "label_sample": label, "energy_speech_end_sample": old,
        })
        diff.append({
            "id": entry["id"], "old_sample": old, "label_sample": label, "new_sample": new, "delta_ms": (new - old) * 1000 / RATE,
            "last_word_end_ms": round(word_end * 1000, 1), "last_word_next_emission_ms": round(1000 * next_emission(timing), 1), "wav_ms": frames * 1000 / RATE,
            "recognised": timing["text"],
        })
    output.write_text(json.dumps(updated, indent=2) + "\n", encoding="utf-8")
    return diff


def diff_report(diffs):
    deltas = sorted(row["delta_ms"] for row in diffs)
    lines = [
        "# Speech-end relabelling",
        "",
        "New boundary: where the speech ends after the label of the last word (see label_speech_end.py). "
        "Negative deltas move the boundary earlier.",
        "",
        f"Clips: {len(deltas)}; median delta {deltas[len(deltas) // 2]:+.0f} ms; "
        f"min {deltas[0]:+.0f} ms; max {deltas[-1]:+.0f} ms; "
        f"moved earlier by ≥ 200 ms: {sum(d <= -200 for d in deltas)}; later by ≥ 200 ms: {sum(d >= 200 for d in deltas)}.",
        "",
        "| Clip | Energy end (ms) | Speech end (ms) | Delta (ms) | Label of the last word (ms) | WAV (ms) |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in diffs:
        lines.append(
            f"| {row['id']} | {row['old_sample'] / 16:.0f} | {row['new_sample'] / 16:.0f} | {row['delta_ms']:+.0f} | "
            f"{row['label_sample'] / 16:.0f} | {row['wav_ms']:.0f} |"
        )
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--decode", nargs="+", help=argparse.SUPPRESS)
    parser.add_argument("--detect", nargs="+", help=argparse.SUPPRESS)
    parser.add_argument("manifests", nargs="*", type=Path, help="Fixture manifests such as clips.json and warmups.json")
    parser.add_argument("--image", default=IMAGE, help="Built STT image that holds the Parakeet model")
    args = parser.parse_args()
    if args.decode:
        return decode(args.decode)
    if args.detect:
        return detect(args.detect)
    if not args.manifests:
        parser.error("Pass at least one manifest")
    for manifest in args.manifests:
        output = manifest.with_name(f"{manifest.stem}.aligned.json")
        if output.exists():
            parser.error(f"{output} already exists")
        diffs = relabel(manifest, output, args.image)
        (manifest.with_name(f"{manifest.stem}.aligned-diff.json")).write_text(json.dumps(diffs, indent=2) + "\n", encoding="utf-8")
        (manifest.with_name(f"{manifest.stem}.aligned-diff.md")).write_text(diff_report(diffs), encoding="utf-8")
        print(f"Wrote {output}", file=sys.stderr)


if __name__ == "__main__":
    main()
