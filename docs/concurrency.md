# Simultaneous conversations: method

This test asks how many simultaneous conversations each framework's own runtime carries on two CPU cores. The three models are replaced by stand-ins that answer after a fixed delay, calibrated from the real models, so the load on the framework is realistic while the models never queue.

As simultaneous conversations increase, the four runtimes still handle transport, VAD, endpointing, provider calls, resampling and output pacing. The single-session benchmark uses the real models. [Single-session methodology](methodology.md)

What it cannot show: the capacity of a deployment with real models, which would saturate a machine long before the runtimes do; answer or recognition quality; or the most any framework can serve, since production deployments add processes and machines. [Caveats](#caveats) · [Measured results](results.md#simultaneous-conversations)

Reports of the rerun of 2026-12-16, with the fixed LiveKit server ([why](plan-v1-rerun.md#deviations-from-the-plan)): [one process](../results/rerun/concurrency-one/report.md) · [two processes](../results/rerun/concurrency-two/report.md) · [four processes on four cores](../results/rerun/concurrency-four/report.md) · [Hugging Face Speech-to-Speech without live transcription](../results/rerun/concurrency-nolive/report.md) · [one hour](../results/rerun/concurrency-soak/report.md)

LiveKit ran again on 2026-12-18 on 1.9.5, with one voice-detection model per process, and these are the LiveKit rows on the results page: [one process](../results/followup/concurrency-one/report.md) · [two processes](../results/followup/concurrency-two/report.md) · [four processes on four cores](../results/followup/concurrency-four/report.md) · [one hour](../results/followup/concurrency-soak/report.md). LiveKit 1.9.1 as published and Voice Pipes ran beside it in the first pass of the one-process test, and LiveKit 1.9.1 in the first pass of the two-process test. Compare them with 1.9.5 on that pass only: the merged reports pool three passes for 1.9.5 and one for the others.

## Stand-in models

The code and the Compose files call the stand-in models simulated providers or simulators.

All three run in one small image (`voice-framework-comparison/sim-providers:local`, the speech-api image plus
`sim.py`), keep the real services' Compose names, ports and CPU limits (stt 2, llm 4, tts 2), and serve every
request concurrently on an event loop with fixed delays (no jitter). Each request logs a `SIM` line; the report
counts them per block to prove the simulators, not the real models, served the run.

| Provider | Protocol (unchanged) | Behaviour | Calibrated from the real service (median, one request at a time) |
| --- | --- | --- | --- |
| STT | gRPC `SttService` (`Transcribe`, `TranscribeStream`, `GetInfo`) on `stt:50051` | Identifies the fixture clip by normalised cross-correlation of 20 ms log-energy envelopes (digital silence trimmed), returns its reference transcript (or the proportional share of words when a VAD segment covers only part of the question), after a fixed delay | Parakeet decode **435 ms** per utterance |
| LLM | OpenAI chat completions (streaming SSE and non-streaming) on `llm:8080` | Fixed 33-character reply "You have cooked five meals today." in 11 token-sized pieces: first piece after the TTFT, then one per 1/37.7 s; honours `stream_options.include_usage` | Qwen2.5-1.5B Q4: TTFT **250 ms**, **37.7 tok/s**, median reply 11 tokens / 32.5 characters |
| TTS | Pocket TTS `POST /tts` (form `text`, `voice_url`) on `tts:8000` | Streaming 24 kHz mono PCM16 WAV with Pocket's header (nframes = 1e9), 80 ms frames, 73.7 ms of audio per character (30 frames = 2.4 s for the reply), plus Pocket's 200 ms trailing silence. First frame after the TTFB, then frames at 0.209 x real time. The audio is a voiced, syllable-modulated harmonic signal (always above the client's -45 dBFS gate) | Pocket TTS: TTFB **89 ms**, real-time factor **0.209**, **73.7 ms/char**, median reply 2.48 s |

Calibration: [calibration.json](../results/rerun/calibration.json), measured on a development laptop (30 human clips; STT on the speech plus
600 ms of silence, LLM on the reference transcript with the benchmark prompt, TTS on the real LLM reply).

Matching accuracy: offline, the STT simulator identified all 30 clips (whole utterance, with leading/trailing
digital silence) and returned the correct proportional prefix for half-utterances (`test_concurrency.py`).
In the runs, ok turns require >= 70% of the reference words before the onset, so a mismatch would show as a
fragment.

## Framework settings

The concurrency runner uses the main framework images, native endpoint settings, prompts, shims, two-core framework limits and one-core speech-api adapter. It uses the same onset and coverage rules, 30 aligned questions and five warm-up clips. [Endpoint alignment](methodology.md#endpoint-alignment) · [Fixture manifests](running.md#human-fixtures-and-manifests)

### Session caps

| Framework | Change | Why |
| --- | --- | --- |
| Voice Pipes | `[transport] max_sessions = 1` -> `N` (sed in the override's command, checked with grep before serving) | The main config caps it at one session |
| Hugging Face Speech-to-Speech | `--num_pipelines N` (default 1) | Its pool admits at most `num_pipelines` sessions; each pipeline has its own VAD/STT/LLM/TTS handlers, pre-allocated at startup |
| Pipecat | none | One uvicorn process; each WebSocket gets its own pipeline, no cap |
| LiveKit | none | The benchmark shim runs one `AgentSession` per WebSocket inside one uvicorn process, no cap |

The framework container is recreated for every block with `CONC_SESSIONS = N`; the adapter is recreated before
every block that uses it, so its memory is per block.

## Workload

- Levels 1, 8, 16, 32, 48 and 64 concurrent sessions; 3 passes; in each pass every framework runs each level once. The
  framework order is a seeded shuffle rotated by pass and level.
- Per block: N virtual callers. Caller i starts at a seeded uniform offset in [0, 12 s] (0 for N = 1), opens
  **one persistent WebSocket session**, streams 20 ms frames in real time for the whole call (clip speech, then
  digital silence), speaks one warm-up turn (warm-up clips, excluded) and then max(4, ceil(40 / N)) measured turns
  (seeded shuffle of the 30 clips). Clips are sent from the labelled speech start.
- A turn ends when >= 98% of the expected reply audio (2.4 s) has arrived, or 1.5 s pass without reply PCM, or a
  deadline (15 s to onset). The caller then waits until the reply would have finished **playing** at the client
  (first PCM + received audio duration) and thinks for a seeded 0.3-0.9 s before the next question. Sockets are
  therefore held through complete replies, and a framework that streams faster than real time gains no
  throughput by doing so.
- Callers run in up to 4 client processes (spawned, with a system-wide monotonic clock, QPC on Windows) so the
  client is not the bottleneck; send lag is recorded per turn (max lateness of the 20 ms frame schedule while
  the question is being sent) and per session.

Persistent sessions differ from the main benchmark's fresh session per turn. They are closer to real calls and
avoid charging per-connection setup (for example Pipecat building a pipeline and loading Silero per socket, or
HF pipeline-pool release) to every turn.

## Metrics (per framework and level)

- **ok / attempted, failures by kind**: ok = audible onset after the speech boundary, >= 70% of the reference
  words heard before the onset, and >= 90% of the reply audio received. Other kinds: `fragment`, `premature`,
  `incomplete_reply`, timeouts ("No audible response by deadline"), `session_failed`.
- **ok turns/s**: ok turns that finished inside the block's *loaded window* divided by the window length. The
  window runs from the moment every caller has started its measured turns to the moment the first caller
  finishes them. Callers are closed-loop, so turns/s rises with N only as long as cycle time does not inflate.
- **Onset p50/p95**: audible onset after the speech boundary, pooled over the three passes (p95 only with
  >= 100 ok turns).
- **CPU**: mean of `docker stats` samples (about one per 1.5-2 s) inside the loaded window, averaged over passes;
  100% = one core, the framework limit is 200%. **Peak memory**: maximum sample over the block.
- **Adapter** (speech-api, used by HF, Pipecat and LiveKit; Voice Pipes talks to the providers natively) is
  reported separately with the same rules. Simulator CPU is in the detail table to show the providers were not
  a bottleneck.
- **Achieved overlap**: time-weighted mean (and max) number of turns in progress (speech start to reply played)
  and of open sessions inside the window; speaking overlap counts callers sending speech at the same time.
- **`stt.jsonl`**: one line per recognition request, with the clip that the stand-in recogniser matched and its score.
  A score below 0.8 is an uncertain match. `t` is on the clock of the turns, which ties a request to a turn on Linux.
- **Send lag**: per-turn maximum lateness of the client's 20 ms frame schedule (p50 and max over turns).

## Files

| File | Purpose |
| --- | --- |
| `concurrency.py` | Orchestrator and client: staggered persistent callers, docker-stats sampling, per-block analysis |
| `concurrency_report.py` | Aggregates `blocks.jsonl` + `turns.jsonl` into `report.md`, `summary.json`, `concurrency.png` |
| `compose.concurrency.yaml` | Compose override: simulated `stt`/`llm`/`tts`, raised session caps |
| `sim-providers/sim.py`, `sim-providers/Dockerfile` | The three simulators (image built `FROM` the existing speech-api image; nothing downloaded) |
| `sim-providers/calibrate.py` | Times the real providers one request at a time (output in `runs/concurrency-calibration`) |
| `test_concurrency.py` | Unit tests for scheduling, overlap/window analysis and simulated-STT matching |

Use a fresh directory under `runs/` named `concurrency-*`. Add `--build` to build the simulator image first. For an existing run, `python concurrency.py --report-only runs/concurrency-low` regenerates the report. [Setup and published commands](reproducing.md)

## Caveats

- Simulated providers make the per-turn shape realistic (calibrated delays) but remove provider contention and
  model CPU entirely. Results describe the frameworks' own runtime overhead with ideal providers; in a real
  deployment the shared models would saturate a machine long before the runtimes do (the real STT serialises
  decodes behind a lock).
- The reply is the same 33-character sentence on every turn, and the transcript is the reference text, so
  nothing here says anything about answer or recognition quality.
- Hugging Face Speech-to-Speech keeps its default live transcription (as in the main benchmark), so it sends many partial STT
  requests per turn through the adapter; each gets the same fixed 435 ms simulated delay, which a real decoder
  would not charge for short partials. The row without live transcription shows how much of HF's load comes from it.
- By default the LiveKit and Pipecat shims host all sessions in one Python process. Production LiveKit normally runs
  each job in its own worker process, and Pipecat deployments often run one process per bot; those layouts
  would spread across cores (and use more memory) differently. Here every runtime gets the same 2-CPU container,
  so the results are capacity per 2 cores. The rerun adds a row with four cores and four processes for both.
- HF allocates `num_pipelines` pipelines at startup, so session count determines memory before callers arrive.
- `docker stats` samples roughly every 1.5-2 s; short windows (N = 8: about a minute)
  have fewer samples. Each series used one machine and three passes. The reports give no confidence intervals.
