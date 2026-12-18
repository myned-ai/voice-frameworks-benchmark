# Running locally

Start in the repository root. The [smoke test](../README.md#quickstart) checks the full path with synthetic speech. The [standard local benchmark](#standard-local-benchmark) uses human recordings. For the published workload and hardware, follow the [reproduction guide](reproducing.md).

## Installation and image builds

Use `python3` where that is your interpreter name. uv installs the runner's Python dependencies. With Python 3.13 and `websockets==15.0.1` installed, `python -B benchmark.py` accepts the same runner arguments. Check synthesis support with `ffmpeg -hide_banner -h filter=flite`. Ordinary FFmpeg suffices for the human fixtures. [Install uv](https://docs.astral.sh/uv/)

`prepare_models.py` verifies the 1.1 GB Qwen checkpoint and reuses it if the SHA-256 matches. Docker downloads the other dependencies and weights on first use. Allow space on Docker's storage drive for Python packages, model layers and temporary build data. To build in stages, check free space after each image.

```sh
docker compose build stt
docker compose build tts
docker compose pull llm
docker compose --profile hf-s2s build speech-api
docker compose --profile hf-s2s build hf-s2s
docker compose --profile pipecat build pipecat
docker compose --profile livekit build livekit
docker compose --profile voice-pipes-bargein build voice-pipes-bargein
```

Omit `--build` once the images exist. Each profile reuses the shared model services and Pocket TTS volume. The runner removes its containers and network at the end. Images, model caches and the fixture directory remain available for the next run. Git ignores generated audio under `runs/`, local runs and model weights.

## Standard local benchmark

Reuse the smoke-test images. Prepare and label the human recordings, then ask each question once per framework. Four balanced blocks split the 30 questions across the run. [How the blocks are balanced](methodology.md#real-model-workload)

```sh
python prepare_human_fixtures.py runs/human-questions
python label_speech_end.py runs/human-questions/clips.json runs/human-questions/warmups.json
uv run --python 3.13 benchmark.py --manifest runs/human-questions/clips.aligned.json --warmup-manifest runs/human-questions/warmups.aligned.json --output runs/four-way-human-balanced --tasks 30 --rounds 4 --partition-rounds --warmups 1 --seed 42 --timeout 10 --startup-timeout 90 --between-turns 1
```

## Framework targets

[targets.matched.json](../targets.matched.json) is the default config. Its default selection is `hf-s2s`, `pipecat`, `livekit` and `voice-pipes-bargein`. The runner skips targets with an `excluded` reason unless explicitly selected. Repeat `--framework` to select multiple IDs, for example `--framework hf-s2s --framework voice-pipes`.

| Target ID | Source and transport |
| --- | --- |
| `hf-s2s` | Hugging Face Speech-to-Speech, main at `1b8347d` (556 commits after 1.1.0). Realtime WebSocket with OpenAI-compatible STT and TTS. [Pinned source](https://github.com/huggingface/speech-to-speech/tree/1b8347d18ecbced7d2dccbc9f8f8750a8da8998d) |
| `pipecat` | Pipecat pipeline with the FastAPI WebSocket transport and a raw PCM serializer. [Pipecat 1.18.0](https://pypi.org/project/pipecat-ai/1.18.0/) |
| `livekit` | LiveKit Agents `AgentSession` with custom PCM WebSocket audio I/O. [LiveKit Agents 1.9.1](https://pypi.org/project/livekit-agents/1.9.1/) |
| `livekit-early-start` | Opt-in: early start, with the matched endpointing. LiveKit's own defaults are `livekit-defaults` in `targets.defaults.json`. |
| `livekit-500ms-interruption` | Opt-in: interrupts after 500 ms of speech, LiveKit's default. |
| `livekit-timer` | Opt-in: fixed endpoint delay instead of the transcript rule (`LIVEKIT_TURN=timer`, `LIVEKIT_MIN_DELAY_MS` default 1100). |
| `livekit-195` | Opt-in: LiveKit Agents 1.9.5, the LiveKit column of the results, with one Silero model per process. Variants: `livekit-195-early-start` (60 s limit), `livekit-195-vad-endpointing` (LiveKit's voice-detection turn rule), `livekit-195-500ms-interruption`, `livekit-195-model-per-session`, and `livekit-195-defaults` in `targets.defaults.json`. |
| `livekit-191-control` | Opt-in: LiveKit Agents 1.9.1 as the control of that run; also `livekit-191-500ms-interruption-control`. |
| `hf-s2s-no-live` | Opt-in: Hugging Face without live transcription. |
| `hf-s2s-reopen` | Opt-in: Hugging Face with turn reopening on (`--unanswered_reopen_ms 7000`), used by the follow-up runs. |
| `voice-pipes-bargein` | **Voice Pipes** in the published comparison. Compose builds `voice-framework-comparison/voice-pipes-bargein:local` from the commit set as `VOICE_PIPES_REF` in [compose.yaml](../compose.yaml). The native WebSocket worker can reopen a turn during reply preparation with `[barge_in] during_processing = true`. [Pipeline](../voice-pipes/pipeline-bargein.toml) |
| `voice-pipes` | Opt-in Voice Pipes at the same commit, with 600 ms silence detection and without `during_processing`. [Pipeline](../voice-pipes/pipeline.toml) |
| `voice-pipes-smart-turn` | Opt-in Smart Turn v3.2 CPU target with its own pinned image. [Pipeline](../voice-pipes/pipeline-smart-turn.toml) |

## Human fixtures and manifests

The human-fixture command selects the seven shortest recordings by reported duration from each of five readers, breaking ties by filename. The first six per reader form the measurement corpus. The seventh is available for warm-up. The download is about 12 MiB. `source.json` records the dataset revision and licence. [Real Audio Bench, revision d7ef1735, CC BY 4.0](https://huggingface.co/datasets/Oulasong/Real_Audio_Bench/tree/d7ef1735a38bce8cc72a20b5f2d606473a76f75f)

The script resamples to 16 kHz mono PCM16. Its first estimate of speech end uses the last pair of consecutive 20 ms frames at or above −45 dBFS RMS. Trailing noise can make this estimate late. `label_speech_end.py` decodes each clip offline in the built `stt` image with the benchmark's sherpa-onnx Parakeet TDT v3 INT8 recogniser. It takes the 80 ms encoder frame that emitted the last token containing a letter or digit. The token's TDT duration includes the pause before punctuation, so the script doesn't use it. A token is emitted while its word is still being spoken, or even before, so that frame can end before the word does. From there the script follows the voice with Silero, the detector that all four frameworks use, with their matched thresholds (on from 0.5, off below 0.35). Speech that starts within 300 ms still belongs to the question. Where it ends is `speech_end_sample`, the zero of every reply time. The script runs Silero in the built `livekit` image. Loudness alone doesn't work here, because many recordings end with background noise, clicks or bumps.

The client sends the recording up to `cut_sample`, at most 200 ms later, and then silence. The first run used the end of the frame for both. That changed the last word that the recogniser hears on 1 of its 30 questions, but on 91 of the 137 pause clips of the rerun.

Inspect `clips.aligned.json`, `warmups.aligned.json` and the `*.aligned-diff.md` tables before using the boundaries to validate turn-taking. The aligned manifests retain the energy estimate as `energy_speech_end_sample`.

The runner uses [replay.py](../replay.py) as a library. Supply a JSON array with a unique clip ID, a WAV path relative to the manifest and a speech end on a 320-sample boundary. Include the reference transcript for coverage scoring. Below, speech ends at 0.8 s. The client sends samples up to that boundary, or up to the optional `cut_sample` after it, and then sends silence.

```json
[{"id": "question-01", "wav": "audio/question-01.wav", "speech_end_sample": 12800, "transcript": "What time is it?"}]
```

## Repeated timing and listening checks

Reuse the smoke manifest for these two synthetic workloads. The first schedules four measured turns per framework. The second schedules 16, with each framework in every run-order position once.

```sh
uv run benchmark.py --config targets.matched.json --manifest runs/fixtures/clips.json --output runs/matched-smoke --tasks 2 --rounds 2 --warmups 1 --build
uv run benchmark.py --config targets.matched.json --manifest runs/fixtures/clips.json --output runs/four-way-first-audio --tasks 4 --rounds 4 --warmups 1 --seed 42 --timeout 12 --startup-timeout 90
```

For a listening check, add `--capture-replies`. The runner writes measured WebSocket PCM to `replies/` and adds the file path and audio duration to `turns.jsonl`. With `--full-reply` the recording ends with the reply. Without it, the recording ends at `--timeout` and can truncate a long reply.

## Troubleshooting and output

- Use a new output directory on every run. Reuse the checkpoint and the fixture manifest. Free the framework ports listed in the target config before starting a Compose-managed run.
- For builds, startup and cleanup, inspect `docker.log`. For a missing or early reply, inspect that turn in `turns.jsonl`. Compare its send lag with its reply time, especially when frameworks are close.
- Read `report.md` for medians, means and failure counts. The same run produces `summary.csv` and `summary.json`. Check `run.json` for the exact options, workload order, source and configuration hashes, and Compose image IDs. `settings/` has the resolved settings, image IDs and build files of each target. `stt.jsonl` has the queue wait and the decode time of every recognition request. `samples.jsonl` has the raw CPU and memory samples.
- A completed schedule exits 0 even with failed turns. Startup or cleanup failure exits 1. Invalid options or setup exit 2. Use `--strict` to exit 1 if any measured turn has an outcome other than `ok`.

To debug the opt-in Voice Pipes service after model setup, start its profile and inspect the framework and provider logs. The Smart Turn variant has its own profile and image.

```sh
docker compose --profile voice-pipes up --build -d --wait --wait-timeout 180
docker compose --profile voice-pipes logs stt llm tts voice-pipes
docker compose --profile voice-pipes stop
```

The unit suite uses simulated WebSockets, a local PCM WebSocket server and fake Docker statistics. It can run without Docker or model weights.

```sh
uv run --with websockets==15.0.1 python -B -m unittest -q
```

## Add a framework

1. Use a supported client protocol (`hf-s2s`, `voice-pipes` or `pcm-websocket`), or implement the transport in [replay.py](../replay.py). For a PCM shim, send a JSON `ready` message with input and output rates, exchange binary PCM and forward transcript, endpoint and interruption events. [Pipecat shim](../pipecat/server.py) · [LiveKit shim](../livekit/server.py)
2. Pin the framework in a Dockerfile. Add a service with a health check, two CPUs and its own Compose profile. Connect the shared providers, align the prompt, voice and endpoint settings, and document any unavoidable differences. [Compose services](../compose.yaml) · [Endpoint alignment](methodology.md#endpoint-alignment)
3. Add a target with a unique `name`, an `id` for selection, a `protocol`, WebSocket `url` and matching `output_rate` (16000, 24000 or 48000). The runner derives a missing ID from the name. Keep credentials in the environment because the config is recorded.
4. For Compose, set `compose.file`, `service` and optionally `profile`, `adapters` and `stop_with`. The top-level `shared_services` lists the model services that stay up across rounds. Each run gets its own project. The runner waits for healthy services, starts adapters before timing the framework and stops the framework between targets. List sidecars that should stop with it in `stop_with`. To benchmark existing endpoints, omit `compose` from every selected target and start them with equivalent settings. External endpoints yield timing and turn outcomes only.

## Benchmarking your own voice pipelines

This repository compares frameworks under controlled conditions. To compare models, providers or settings inside one framework, use that framework's own tools. [Pipecat](https://docs.pipecat.ai/pipecat/evals/overview), [LiveKit](https://docs.livekit.io/testing/) and [Hugging Face Speech-to-Speech](https://github.com/huggingface/speech-to-speech/blob/main/docs/vibe-checks.md) each have them. [Voice Pipes](https://github.com/myned-ai/voice-pipes) runs pipeline variants against the same test suite and shows them side by side in its Admin Console. [Voice Pipes benchmarking guide](https://github.com/myned-ai/voice-pipes/blob/main/docs/guides/benchmarking-and-evals.md)
