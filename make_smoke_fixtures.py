"""Make a small synthetic corpus for verifying the benchmark end to end."""

import argparse
import json
import subprocess
import wave
from pathlib import Path

QUESTIONS = (
    "What planet is known as the Red Planet?",
    "How many sides does a triangle have?",
    "Which ocean is the largest?",
    "What is the capital of Japan?",
    "What is nine times seven?",
    "Which gas do plants absorb from the air?",
    "What is the freezing point of water in Celsius?",
    "Why does the Moon appear to change shape?",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory for fixtures and their manifest")
    parser.add_argument("--ffmpeg", default="ffmpeg", help="Path to an FFmpeg executable with the Flite filter")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    clips = []
    for index, question in enumerate(QUESTIONS, start=1):
        clip_id = f"question-{index:02d}"
        wav = args.output / f"{clip_id}.wav"
        subprocess.run(
            [
                args.ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error",
                "-f", "lavfi", "-i", f"flite=text={question}:voice=slt",
                "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav),
            ],
            check=True,
        )
        with wave.open(str(wav), "rb") as audio:
            end = audio.getnframes() // 320 * 320
        clips.append({"id": clip_id, "wav": wav.name, "speech_end_sample": end, "transcript": question})
    (args.output / "clips.json").write_text(json.dumps(clips, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
