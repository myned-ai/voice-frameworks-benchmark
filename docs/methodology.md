# Methodology

How the benchmark is set up and what each number means. Measurements are in the [results](results.md); what to know about each framework's run is in the [notes and caveats](notes.md); the tests with stand-in models have [their own page](concurrency.md).

## Terms used on every page

| Term | Meaning | Details |
| --- | --- | --- |
| Heard | The transcript covered at least 70% of the question's words by the time the reply began, and the reply began after the question ended. It does not mean the answer was right. | [Reply time and transcript coverage](#reply-time-and-transcript-coverage) |
| Reply time | From the labelled end of the question to the first sound of the reply, as a client that plays audio on arrival would hear it. | [Reply time and transcript coverage](#reply-time-and-transcript-coverage) |
| Runtime CPU and memory | The framework's own container, sampled with `docker stats`. 100% is one core. The models and the audio adapter are counted separately. | [Runtime footprint](#runtime-footprint) |
| Matched settings | All four end a turn by the same rule: Silero voice detection, about 600 ms of silence and the final transcript. | [Endpoint alignment](#endpoint-alignment) |
| Default settings | Each framework's own turn-taking defaults, with the same models and prompt. | [Results](results.md#default-settings) |
| Stand-in models | Replacements that answer after a fixed delay, used only in the tests of simultaneous conversations. | [Simultaneous conversations](concurrency.md) |
| Intervals | 95% Wilson intervals for counts, and 95% bootstrap intervals over clips for reply-time differences. | [Statistical definitions](#statistical-definitions) |

## Architecture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/setup-dark.svg">
  <img src="images/setup-light.svg" width="800" alt="The benchmark client replays recorded speech in real time to HF Speech-to-Speech, LiveKit, Pipecat and Voice Pipes, which all use the same shared models: Parakeet for recognition, Qwen on llama.cpp as the language model and Pocket TTS for the voice. One Google Cloud c3-highcpu-176, two CPU cores per framework, no GPU. Three frameworks reach recognition and the voice through our audio adapter; Voice Pipes calls them directly.">
</picture>

Simplified. The adapter carries speech recognition and speech synthesis for three of the frameworks; all four call the language model directly. [Transport and provider differences](#transport-and-provider-differences)

## Real-model workload

The client replays one English question in real time on a fresh headless connection. Each stack handles voice activity detection (VAD), turn detection, calls to the shared providers and return audio. The prompt asks for one short, complete sentence. The model services and their caches stay up across blocks.

| Service | Configuration |
| --- | --- |
| Speech recognition | Parakeet TDT 0.6B v3 INT8, decoded by sherpa-onnx. The encoder, decoder, joiner and tokens come from revision `ed5d745623472f97cfc2e6c2916ee248798fc5a8`. [STT Dockerfile](../stt/Dockerfile) |
| Language model | Qwen2.5-1.5B-Instruct Q4_K_M, revision `91cad51170dc346986eccefdc2dd33a9da36ead9`, served by llama.cpp `server-b9994`. The downloader pins and verifies the GGUF checksum. [Checkpoint setup](../prepare_models.py) · [Server settings](../compose.yaml) |
| Speech synthesis | Pocket TTS 3.3.0, Alba voice, 24 kHz PCM. All four stacks resample to the 16 kHz output the client requests. Pipecat's OpenAI service is patched to accept the voice name. The adapter always synthesises Alba. [TTS Dockerfile](../tts/Dockerfile) · [Audio adapter](../speech-api) |

Without `--partition-rounds`, each round repeats the selected questions. A seeded shuffle sets the framework order, which rotates within each cycle. Every stack sees the same question order within a block. The standard local run uses a Williams design. Over four blocks, each framework occupies each position once and immediately follows every other framework once. Each question occurs in one block. Partitioning needs at least one clip per round and a multiple of the number of targets as rounds. With an odd number of targets it needs a multiple of twice that number, and each position and each order then occur twice.

Voice Pipes sends a one-token request to the language model whenever a session starts and has no setting to turn it off. The client therefore sends the same request (the system prompt and ".") before every connection, for all four frameworks, and waits for the answer before it connects. The first run didn't do this. These requests are counted as `harness_llm_warmups` in `summary.json` and are in no framework's numbers. Voice Pipes still sends its own after that.

Warm-up turns stay in the raw records and are excluded from statistics. Use `--warmup-manifest` for a separate corpus. Otherwise the runner prefers unused clips and reuses measured ones when the manifest has no extras. The workload and onset threshold are specific to this project. [LiveKit benchmarking guide](https://docs.livekit.io/reference/agents/benchmarking/) · [NIST on randomized block designs](https://www.itl.nist.gov/div898/handbook/pri/section3/pri332.htm)

## Reply time and transcript coverage

The client sends a 20 ms frame at a time and records send lag. Time zero is the labelled end of the speech. The client goes on sending the recording for up to 200 ms and then sends digital silence, so a label that is a little early doesn't cut the last word. In the first run the recording stopped at time zero, and the label was the end of the Parakeet frame, which is earlier. First PCM is a signed receipt time relative to time zero. Audible onset is the first of two consecutive 10 ms windows at or above −45 dBFS RMS, timed when a client that starts playing at the first PCM would reach it, or when it arrives if that is later. Servers send audio faster than real time, so the arrival time alone would count audio before a listener could hear it. The rerun recorded arrival times; `heard_onset.py` recomputed them from the saved replies. A silent packet can arrive before the boundary without counting as a premature audible reply. [Boundary labelling](running.md#human-fixtures-and-manifests)

| Outcome | Rule for a measured turn |
| --- | --- |
| `ok` | Audible onset at or after the boundary and, for annotated clips, at least 70% of reference words in the transcript events captured by onset. |
| `fragment` | Audible onset after the boundary with coverage below the threshold. The stack answered part of the question. |
| `premature` | Audible reply before the boundary. The client does not take back a reply that the framework stops before its first sound would have played ([how many](results.md#limitations)). |
| `error` | No audible reply or another failure. |

`--coverage-threshold` changes the minimum coverage. The report concatenates transcript events in arrival order, spells out integers below 1000 on both sides and counts matched reference words with their multiplicities. Word edits on the concatenated text remain a secondary measure. It takes complete replies and reference answers to score answer quality.

## Statistical definitions

Latency distributions, paired comparisons and the count of replies within two seconds use only `ok` turns. The report leads with the median (p50) and gives the mean and sample standard deviation. The two-second count is shown against all attempts. The nearest-rank p95 needs at least 100 valid observations.

Per-framework 95% intervals for the mean need at least 20 distinct clips. The seeded percentile bootstrap draws whole clips with replacement 2,000 times, retaining their repeated observations. For paired latency, subtract B from A on the same question in the same round where both turns qualify. Average the differences within each clip, then report the median and mean across clips. Intervals for these two statistics need at least ten shared clips. A negative difference means A replied sooner. [Reporting implementation](../reporting.py)

## Runtime footprint

For Compose-managed targets, the runner starts the shared model services and the target's adapters and waits for health checks. Cold start is the first timed `docker compose up --wait` of each framework service in a run. Framework health checks poll every 500 ms during startup. Image size comes from `docker image inspect`.

A background thread polls `docker stats --no-stream --format json` for the framework, its adapter and the shared services, with a roughly 0.5 s wait between polls. Idle memory is the sample before the first turn, peak memory the maximum sample and turn CPU the mean while turns ran. One fully occupied core is 100%. The adapter stays up across the frameworks that use it, so its memory includes their combined history. Shared services are reported once, below the footprint table. When merging lanes we take the median cold start and idle memory, maximum peak memory and mean CPU.

## Endpoint alignment

All four stacks use Silero VAD. The target rule is speech above 0.5, continuation above 0.35 and about 600 ms of silence to close. The shims keep their native logic and audio chunking, so the effective delays differ. HF, LiveKit and Voice Pipes pin Silero revision `57053ec6ef95ab4704d380e3ff5b98c2f093586c`. Pipecat loads Silero from its pinned package.

| Framework | Settings | Effective behaviour |
| --- | --- | --- |
| Voice Pipes | `[vad] speech_prob = 0.5`, `neg_threshold = 0.35`, `min_silence_ms = 600` and `[turn_detection] silence_timeout_ms = 600`. [Published pipeline](../voice-pipes/pipeline-bargein.toml) · [Pipeline without `during_processing`](../voice-pipes/pipeline.toml) | Onset needs three 20 ms chunks above RMS 60. Committing a turn waits for the final STT result. |
| Pipecat | `VADParams(confidence=0.35, start_secs=0.064, stop_secs=0.6, min_volume=0)` and `SpeechTimeoutUserTurnStopStrategy(user_speech_timeout=0)`. [Shim](../pipecat/server.py) | The silence strategy replaces default Smart Turn. The single 0.35 threshold also governs onset. Nineteen frames give 608 ms of silence. Turn stop waits for the STT final. |
| LiveKit | `silero.VAD.load` activation/deactivation 0.5/0.35, minimum speech/silence durations 0.064/0.6 s. `min_delay = max_delay = 600 ms` and a transcript turn detector written for this benchmark (`TranscriptTurnDetector`, passed through LiveKit's `turn_detection` option). [Shim](../livekit/server.py) | Probabilities are smoothed. The turn completes at the later of 600 ms of silence and the last final transcript, the same rule as Hugging Face, Pipecat and Voice Pipes. There is no timeout of its own; a failed recognition leaves the turn unanswered. Set `LIVEKIT_TURN=timer` for the old fixed delay (`LIVEKIT_MIN_DELAY_MS`, default 1100 ms). The matched settings disable LiveKit's default early start (`preemptive_generation`). The published column is 1.9.5 (`livekit-195` in [compose.yaml](../compose.yaml)), with one Silero model per process. |
| Hugging Face | `--thresh 0.5`, `--min_speech_ms 64`, `--min_speech_continuation_ms 0`, `--min_silence_ms 576`, `--no_smart_turn`, `--speculative_reopen_ms 0`, `--unanswered_reopen_ms 0`. [Compose command](../compose.yaml) | Speech turns off at 0.35. The first quiet 32 ms frame counts separately, giving 608 ms. The 500 ms `speech_pad_ms` is pre-roll. Both reopen windows are disabled (defaults 800 and 7000 ms), so HF cannot revise a turn after its endpoint, which also stops it joining a question across a pause. The follow-up target `hf-s2s-reopen` sets `--unanswered_reopen_ms 7000`; the results report both. |

Change `ENDPOINT_SILENCE_MS` for Voice Pipes, Pipecat and LiveKit (default 600). Set `HF_MIN_SILENCE_MS` separately, one 32 ms frame below the desired effective frame-aligned wait. Keep the table values for the published run. The transcript turn detector in `livekit/server.py` is code written for this benchmark; LiveKit's maintainers are invited to propose a better integration. The Smart Turn variant uses the same VAD thresholds but flushes segments at the plugin default of 350 ms and sets `smart_min_audio_ms = 0` as in Pipecat.

The client stores all endpoint marks in `endpoint_events` and the last mark of each kind before audible onset in `vad_stop_ms` and `turn_end_ms`. Values are milliseconds after the labelled end. Negative values reveal an early split.

- Pipecat and LiveKit forward the VAD's user-stopped event and their respective `on_user_turn_stopped` or `on_user_turn_completed` event.
- Voice Pipes exposes turn end as `state_changed` to `processing`. Its protocol has no VAD-stop event.
- HF delays `input_audio_buffer.speech_stopped` and `committed` until its transcript is ready. The client also records `server_vad_stop_ms` from the event's `audio_end_ms` on the server input-audio clock minus the fixture boundary.

## Transport and provider differences

Voice Pipes streams microphone audio to Parakeet over gRPC during speech and uses Pocket HTTP for synthesis. Parakeet still decodes once per VAD segment. HF, Pipecat and LiveKit upload each final segment through the one-vCPU OpenAI Audio adapter. Its extra HTTP hop, WAV encoding and streaming PCM from the Pocket response are part of the measured path. HF also requests partial transcripts during speech. `adapter_timing.py` sends the same recordings through the adapter and directly to the services: in the rerun the adapter differed by a median of −6 ms for recognition and +1 ms for synthesis, so it adds no measurable time. [Adapter timing](../results/rerun/adapter-timing/summary.json)

Voice Pipes sets `[pipeline.text_chunking] min_soft_split_chars = 100000` to start TTS at a sentence boundary. Other stacks use their own sentence aggregation. HF uses `--stream_batch_sentences 1`. LiveKit uses a custom WebSocket `AudioInput`/`AudioOutput` pair and Pipecat uses FastAPI with a raw PCM serializer. Testing native production media and tuned deployments requires a different workload. Isolating orchestration alone would also require one endpoint policy, matched provider interfaces and a matched combined CPU budget.

## Interruptions

With `--barge-in` the client waits `--barge-in-delay` seconds (default 0.2) after the loud audio arrives, which can be before the reported onset. It replaces trailing silence with the interruption clip in real time. `--barge-in-clip` selects a clip by ID and defaults to the first warm-up clip. Replay starts at `speech_start_sample`, the beginning of the encoder frame that emitted its first word. This excludes leading silence. The primary metric, `barge_in_signal_ms`, times the first interruption frame to the framework's instruction to stop playback.

| Framework | Stop signal and source |
| --- | --- |
| Voice Pipes | Control message with `payload.action = "clear_audio"`. See `ServerControl::ClearAudio` in upstream `voice-pipes/src/transport/mod.rs` and protocol §8 in `docs/reference/vpo-protocol.md`. |
| Hugging Face | `input_audio_buffer.speech_started` or `response.done` with status `cancelled`. At `1b8347d`, `websocket_router.py` discards pending audio and sends `speech_started`. The bundled `audio_client.py` clears playback on that event when `interrupt_response` is on. |
| Pipecat | `{"type": "interrupted"}`. The FastAPI output transport passes an `InterruptionFrame` to the serializer. [Shim](../pipecat/server.py) |
| LiveKit | `{"type": "interrupted"}`. LiveKit calls `AudioOutput.clear_buffer()` and the shim forwards the event. [Shim](../livekit/server.py) |

LiveKit sends PCM as produced and reports playout at real-time speed. Otherwise it would consider a reply finished as soon as the last frame was sent. Its default three-second `aec_warmup_duration` ignores early interruptions. The shim uses `None`, LiveKit's outbound-SIP setting, because the replay client has no echo path. The shim's audio output supports pause, like LiveKit's room output, so LiveKit's default false-interruption handling stays on: speech over a reply pauses it, the client gets the stop signal, and LiveKit resumes the reply if no words follow. If words follow, LiveKit drops the paused reply and answers the new turn. Without pause support LiveKit turns that handling off and cancels the reply.

Voice Pipes needs Silero and loudness together. Its interruption engine is off unless configured and only hears audio that Silero has already accepted as speech. It then needs three 20 ms chunks above an RMS threshold. The threshold is 2000 in the ordinary config. The first run used 800, chosen from the levels of the test recordings. The rerun uses 1000, chosen from recordings that are in no test. The other frameworks use Silero alone. LiveKit in the matched setting interrupts after 60 ms of speech (`LIVEKIT_MIN_INTERRUPTION_MS`, default 60), the length of Voice Pipes' three chunks. The opt-in `livekit-500ms-interruption` row keeps LiveKit's 500 ms default.

All trials of the first run used one interrupting recording, so its loudness matters when comparing signal times. The rerun uses 30. Neither run measures how a framework recovers after a false interruption, or how many tokens a cancelled reply wastes.

The shared recogniser appends half a second of silence to every request before decoding, for every framework. It was added after the pilot, where the int8 Parakeet decoder returned empty text for two clips. It reduced the empty results but did not remove them: whether a short clip comes back empty depends on how much silence surrounds the speech. In the rerun it happened on 6 CommonEval clips for Voice Pipes, 3 for LiveKit, 2 for Hugging Face Speech-to-Speech and 1 for Pipecat, and on none of the 186 questions. Voice Pipes keeps about 0.2 s of audio before speech, the others about 0.5 s; on two of its missed clips its audio was the same as LiveKit's minus that first 0.2 s. [Results](results.md#questions-and-other-speakers) · [Remedies tested after the run](plan-v1-rerun.md#deviations-from-the-plan)

A turn fails if there is no signal within `--barge-in-timeout` seconds (default 5) and the reply would still have been playing. “Reply already finished” means that playback from the first PCM packet would have ended before the interruption. Turns without audible onset after the boundary are skipped. The secondary metric, `barge_in_audible_after_ms`, counts audible audio received after interruption until a signal is followed by 200 ms without audible audio. Later transcript events are stored separately from question coverage. These metrics describe cancellation at the client WebSocket. Device playback buffers can add delay. [Recorded interruption results](../results/rerun/interruptions/report.md)
