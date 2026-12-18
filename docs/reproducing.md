# Reproducing the results

The published runs used Google Cloud CPU-only machines with Intel Xeon Platinum 8481C processors. The current results come from the rerun. Start from the repository root. Build or load the four default framework images, shared model images and audio adapter, verify the Qwen checkpoint, then prepare and align the human fixtures. The smoke test builds the real-model images. The fixture commands create `runs/human-questions/clips.aligned.json` and `warmups.aligned.json`. [Image builds and pinned targets](running.md) · [Fixture and benchmark commands](running.md#standard-local-benchmark)

Use a Linux shell for the commands below. The main lane records identify Python 3.12.3. The lane runner launches children with its own interpreter, so install the client and report dependencies in that environment. Build the simulator from the existing speech-api image before launching concurrency lanes. Leave endpoint and process settings at their Compose defaults except where explicitly set below.

```sh
uv venv --python 3.12.3 .venv
. .venv/bin/activate
uv pip install websockets==15.0.1 numpy matplotlib
docker compose -f compose.yaml -f compose.concurrency.yaml build stt
```

## The rerun, 2026-12-15

One `c3-highcpu-176` (88 physical cores, four NUMA nodes) ran the 85 jobs of the [rerun plan](plan-v1-rerun.md) in about 4 hours 20 minutes, on eight lanes of 11 cores. [Reports, per-turn records and settings](../results/rerun) · [Run log](../results/rerun/rerun.log)

```sh
python prepare_models.py
uv run prepare_sets.py runs/datasets/dl runs/sets      # downloads the pinned datasets and checks their SHA-256
python prepare_human_fixtures.py runs/human-questions  # the 30 questions used by the concurrency tests
python label_speech_end.py runs/human-questions/clips.json runs/human-questions/warmups.json
docker compose --profile "*" -f compose.yaml build
docker compose -f compose.yaml -f compose.concurrency.yaml build stt
python -m unittest -q test_lanes
python lanes.py run --output runs/rerun --only '^(?!.*hf-reopen)'   # the 85 jobs of the main run
python lanes.py merge --output runs/rerun
```

Run `lanes.py` as a user who can reach Docker, from the virtual environment above. `lanes.py run --only REGEX` runs a subset of jobs, for example `--only '^(questions|commoneval)'`. The merge writes one `merged-*` report per test under the output root.

Two corrections followed, described in the [plan's deviations](plan-v1-rerun.md#deviations-from-the-plan). The full run recorded reply start on arrival; `heard_onset.py` moves it to when a caller would hear it, from the saved replies. A fresh run with the current client already records it this way; the step is only needed for the saved records of 2026-12-15. On 2026-12-16 the same machine type reran tests 7 and 8 with the fixed LiveKit server. [Run log](../results/rerun/rerun2.log)

```sh
python heard_onset.py runs/rerun/{questions,commoneval,pauses,defaults-questions,defaults-pauses,interruptions,backchannels}-r*/
python lanes.py run --output runs/rerun2 --only '^concurrency-'
python lanes.py merge --output runs/rerun
python lanes.py merge --output runs/rerun2
```

A follow-up on 2026-12-16 ran Hugging Face Speech-to-Speech with turn reopening on, next to the planned settings as a control (26 jobs):

```sh
python lanes.py run --output runs/hfreopen --only 'hf-reopen'
python lanes.py merge --output runs/hfreopen
```

The LiveKit long-window backchannel check is not a `lanes.py` job. We ran the ten backchannel rounds for `--framework livekit` only, with `QUIET_GAP_S` in `replay.py` changed from 0.2 to 3.5 and `--barge-in-timeout 8`; only its `turns.jsonl` is published.

## LiveKit 1.9.5, 2026-12-18

The same machine type ran the 89 jobs of the follow-up in about 3 hours 5 minutes: every LiveKit test on 1.9.5, with LiveKit 1.9.1 and Voice Pipes as controls. The rules are in the [change log](../CHANGELOG.md#020-run-on-2026-12-18). [Reports, per-turn records and settings](../results/followup) · [Run log](../results/followup/followup.log)

```sh
docker compose --profile livekit --profile livekit-195 -f compose.yaml build livekit livekit-195
python lanes.py run --plan followup --output runs/followup
python lanes.py merge --plan followup --output runs/followup
```

Both LiveKit images install the Python packages of the published 1.9.1 image from [constraints.txt](../livekit/constraints.txt); their package lists are in [pip-freeze-livekit.txt](../results/followup/pip-freeze-livekit.txt) and [pip-freeze-livekit-195.txt](../results/followup/pip-freeze-livekit-195.txt), and all image IDs in [images.txt](../results/followup/images.txt). The speech recogniser's image was rebuilt from the same sources as the published one. The run used the code of commit `411a32f`. The settings files are those of the first part of each test.

## Comparing artefacts

Each test folder has the report, the summary and the raw turns (`turns.jsonl`); `adapter-timing` has its requests and summary, and `backchannels-livekit-long-window` only the turns. The concurrency folders also have the per-block CPU and memory samples (`blocks.jsonl`). Every figure is drawn from these files by one script, `python docs/images/panels.py`. [Figure script](images/panels.py)
