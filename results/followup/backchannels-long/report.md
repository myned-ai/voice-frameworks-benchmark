# Voice framework benchmark

A turn is **ok** when audible reply onset follows the speech boundary and the transcript events captured before the onset contain at least 70% of the reference words. **Fragment** turns replied after the boundary to an incomplete question; **premature** turns were audible before the boundary; **error** covers no audible reply and other failures. Latencies are in milliseconds over ok turns only.

| Framework | Metric | ok / attempted | Unique ok clips | p50 | Mean | Mean 95% CI | SD | p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.5 | audible_ms | 30 / 30 | 30 | 1757.0 | 1738.9 | 1656 to 1823 | 239.1 | — |
| LiveKit Agents 1.9.5 | first_pcm_ms | 30 / 30 | 30 | 1564.5 | 1582.3 | 1499 to 1660 | 227.6 | — |
| LiveKit Agents 1.9.5 | quiet_start_ms | 30 / 30 | 30 | 155.0 | 156.7 | 130 to 185 | 77.3 | — |
| LiveKit Agents 1.9.5 | turn_end_ms | 30 / 30 | 30 | 968.9 | 941.1 | 887 to 990 | 142.2 | — |
| LiveKit Agents 1.9.5 | vad_stop_ms | 30 / 30 | 30 | 582.2 | 569.1 | 542 to 592 | 71.5 | — |
| LiveKit Agents 1.9.5 | max_send_lag_ms | 30 / 30 | 30 | 2.0 | 2.0 | 2 to 2 | 0.6 | — |

P95 requires 100 ok turns; the mean interval resamples whole clips and requires 20 distinct clips.

## Turn outcomes

| Framework | ok | ok 95% CI | Fragment | Premature | Error | Pre-boundary PCM | Committed before the end | Committed more than once | ok with onset within 2 s / attempted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.5 | 30 | 88.6% to 100.0% | 0 | 0 | 0 | 0 | 3 | 0 | 24 / 30 |

## Question heard (70% of words)

Share of measured turns whose concatenated transcript events cover at least 70% of the reference words (integers spelled out on both sides). Word edits compare the same concatenation with the reference.

| Framework | Question heard (70% of words) | Rate | Word edits / reference words | Word error rate |
| --- | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.5 | 30 / 30 | 100% | 64 / 677 | 9% |

## Barge-in

The client interrupts after a fixed delay of audible reply by streaming a second clip. The signal time runs from the first interruption frame to the framework's stop-playback message as received by the client (Voice Pipes `clear_audio`, Hugging Face `input_audio_buffer.speech_started` or a cancelled `response.done`, Pipecat's `InterruptionFrame` and LiveKit's `AudioOutput.clear_buffer` forwarded by the benchmark shims as `interrupted`). It measures server-side cancellation signalling, not client playback buffers. Failures sent no signal within the timeout although the reply would still have been playing; "Reply already finished" turns would have finished playing (first PCM plus received audio duration) before the interruption; skipped turns had no audible reply after the boundary. Audible after interruption is the median audible audio received after the interruption started.

| Framework | Signalled / attempted | Signal p50 | Signal mean | Signal p95 | Failures | Reply already finished | Skipped | Audible after interruption p50 (ms) | Stopped while playing |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.5 | 30 / 30 | 101.3 | 94.1 | — | 0 | 0 | 0 | 850 | 30 / 30 |

## Footprint

Memory and CPU come from `docker stats` samples of the framework container during its blocks. Idle is the sample before its first turn; CPU is the mean over samples taken from the start of the question to the first sound, and over the whole turn including the reply when --full-reply is on (100% = one core). Cold start is the wall time of the first `docker compose up --wait` of the framework service, with shared model services already healthy. The adapter columns show the shared OpenAI Audio adapter for the stacks that use it; it stays up across those stacks, so its memory includes their combined history.

| Framework | Image MiB | Cold start s | Idle MiB | Peak MiB | CPU % in turns | CPU % with reply | Adapter idle MiB | Adapter peak MiB | Adapter CPU % in turns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.5 | 283 | 3.8 | 144 | 172 | 5.3 | 5.9 | 49 | 58 | 1.5 |

Shared model services, sampled across the whole run and excluded from the framework rows:

| Service | Image MiB | Peak MiB | Mean CPU % |
| --- | ---: | ---: | ---: |
| stt | 536 | 1199 | 9.6 |
| llm | 292 | 1286 | 31.0 |
| tts | 361 | 903 | 32.0 |
