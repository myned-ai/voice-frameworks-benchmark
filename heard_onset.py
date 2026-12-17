"""Recompute the reply onset of runs recorded before replay.py timed it at playback.

Earlier runs stamped the onset when the first loud audio arrived. Servers send audio faster than real time, so
that could be before a client playing from the first PCM would reach it. This rewrites each turn's onset as the
later of the two, from the saved reply recording, using the same 10 ms windows and threshold as replay.py.

    python heard_onset.py runs/rerun/questions-r01 [more run folders...]

Then run `lanes.py merge` again to rebuild the merged reports.
"""
import argparse
import json
import wave
from pathlib import Path

import numpy as np


def loud_onset(path, threshold_dbfs):
    """Seconds into the recording of the first two consecutive loud 10 ms windows, or None."""
    with wave.open(str(path)) as audio:
        rate = audio.getframerate()
        pcm = np.frombuffer(audio.readframes(audio.getnframes()), "<i2").astype(np.float64)
    size = rate // 100
    windows = pcm[:len(pcm) // size * size].reshape(-1, size)
    loud = (windows ** 2).sum(axis=1) >= (32768 * 10 ** (threshold_dbfs / 20)) ** 2 * size
    pairs = np.flatnonzero(loud[:-1] & loud[1:])
    return pairs[0] / 100 if len(pairs) else None


def fix_row(row, folder, threshold_dbfs):
    if "reply_wav" not in row or "audible_ms" not in row or "heard_shift_ms" in row:
        return row
    onset = loud_onset(folder / row["reply_wav"], threshold_dbfs)
    if onset is None:
        return row
    shift = max(0.0, row["first_pcm_ms"] + 1000 * onset - row["audible_ms"])
    row["heard_shift_ms"] = round(shift, 3) if shift >= 0.01 else 0.0  # below that is rounding
    if row["heard_shift_ms"]:
        row["audible_ms"] = round(row["audible_ms"] + shift, 3)
        if "audible_t" in row:
            row["audible_t"] = round(row["audible_t"] + shift / 1000, 3)
        row["quiet_start_ms"] = round(row["audible_ms"] - row["first_pcm_ms"], 3)
        for kind in ("vad_stop", "turn_end"):  # the endpoint is the last mark before the onset, as in replay.py
            marks = [at for at, mark in row.get("endpoint_events", []) if mark == kind and at <= row["audible_ms"]]
            if marks:
                row[f"{kind}_ms"] = marks[-1]
        # An interruption turn was never attempted on a premature reply, so it cannot become ok here.
        if row.get("error_kind") == "premature_audible" and row["audible_ms"] >= 0 and "barge_in_status" not in row:
            for field in ("error", "error_kind"):
                row.pop(field)
            row["status"] = "ok"
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folders", nargs="+", type=Path)
    for folder in parser.parse_args().folders:
        threshold = json.loads((folder / "run.json").read_text(encoding="utf-8"))["options"]["threshold_dbfs"]
        path = folder / "turns.jsonl"
        rows = [fix_row(json.loads(line), folder, threshold) for line in path.read_text(encoding="utf-8").splitlines() if line]
        path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        moved = [row["heard_shift_ms"] for row in rows if row.get("heard_shift_ms")]
        print(f"{folder}: {len(moved)} of {len(rows)} onsets moved, median {np.median(moved) if moved else 0:.0f} ms")


if __name__ == "__main__":
    main()
