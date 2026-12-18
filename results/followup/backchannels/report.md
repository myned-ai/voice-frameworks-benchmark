# Voice framework benchmark

A turn is **ok** when audible reply onset follows the speech boundary and the transcript events captured before the onset contain at least 70% of the reference words. **Fragment** turns replied after the boundary to an incomplete question; **premature** turns were audible before the boundary; **error** covers no audible reply and other failures. Latencies are in milliseconds over ok turns only.

| Framework | Metric | ok / attempted | Unique ok clips | p50 | Mean | Mean 95% CI | SD | p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.1 (control) | audible_ms | 30 / 30 | 30 | 1714.3 | 1736.2 | 1657 to 1815 | 232.0 | — |
| LiveKit Agents 1.9.1 (control) | first_pcm_ms | 30 / 30 | 30 | 1556.2 | 1556.6 | 1485 to 1632 | 213.8 | — |
| LiveKit Agents 1.9.1 (control) | quiet_start_ms | 30 / 30 | 30 | 180.0 | 179.7 | 151 to 208 | 82.6 | — |
| LiveKit Agents 1.9.1 (control) | turn_end_ms | 30 / 30 | 30 | 917.7 | 925.7 | 876 to 973 | 135.5 | — |
| LiveKit Agents 1.9.1 (control) | vad_stop_ms | 30 / 30 | 30 | 582.6 | 569.3 | 540 to 591 | 71.6 | — |
| LiveKit Agents 1.9.1 (control) | max_send_lag_ms | 30 / 30 | 30 | 1.6 | 1.7 | 2 to 2 | 0.4 | — |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | audible_ms | 30 / 30 | 30 | 1716.2 | 1733.0 | 1667 to 1801 | 195.4 | — |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | first_pcm_ms | 30 / 30 | 30 | 1545.3 | 1553.3 | 1483 to 1624 | 202.3 | — |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | quiet_start_ms | 30 / 30 | 30 | 170.0 | 179.7 | 157 to 201 | 64.4 | — |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | turn_end_ms | 30 / 30 | 30 | 928.2 | 921.1 | 875 to 964 | 125.6 | — |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | vad_stop_ms | 30 / 30 | 30 | 582.2 | 569.3 | 540 to 591 | 71.6 | — |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | max_send_lag_ms | 30 / 30 | 30 | 1.8 | 1.9 | 2 to 2 | 0.7 | — |
| LiveKit Agents 1.9.5 | audible_ms | 30 / 30 | 30 | 1729.3 | 1727.6 | 1645 to 1814 | 249.7 | — |
| LiveKit Agents 1.9.5 | first_pcm_ms | 30 / 30 | 30 | 1524.8 | 1557.2 | 1482 to 1633 | 219.1 | — |
| LiveKit Agents 1.9.5 | quiet_start_ms | 30 / 30 | 30 | 155.0 | 170.3 | 138 to 206 | 95.3 | — |
| LiveKit Agents 1.9.5 | turn_end_ms | 30 / 30 | 30 | 934.2 | 933.4 | 884 to 981 | 137.5 | — |
| LiveKit Agents 1.9.5 | vad_stop_ms | 30 / 30 | 30 | 582.7 | 569.2 | 540 to 591 | 71.6 | — |
| LiveKit Agents 1.9.5 | max_send_lag_ms | 30 / 30 | 30 | 1.9 | 2.0 | 2 to 2 | 0.6 | — |
| LiveKit Agents 1.9.5 (500 ms interruption) | audible_ms | 30 / 30 | 30 | 1760.1 | 1729.8 | 1654 to 1806 | 218.1 | — |
| LiveKit Agents 1.9.5 (500 ms interruption) | first_pcm_ms | 30 / 30 | 30 | 1547.4 | 1562.8 | 1493 to 1633 | 197.8 | — |
| LiveKit Agents 1.9.5 (500 ms interruption) | quiet_start_ms | 30 / 30 | 30 | 160.0 | 167.0 | 137 to 197 | 85.7 | — |
| LiveKit Agents 1.9.5 (500 ms interruption) | turn_end_ms | 30 / 30 | 30 | 954.5 | 929.1 | 884 to 973 | 123.7 | — |
| LiveKit Agents 1.9.5 (500 ms interruption) | vad_stop_ms | 30 / 30 | 30 | 582.0 | 569.2 | 540 to 591 | 71.6 | — |
| LiveKit Agents 1.9.5 (500 ms interruption) | max_send_lag_ms | 30 / 30 | 30 | 1.8 | 1.8 | 2 to 2 | 0.4 | — |
| Voice Pipes | audible_ms | 30 / 30 | 30 | 1765.1 | 1724.8 | 1642 to 1808 | 240.1 | — |
| Voice Pipes | first_pcm_ms | 30 / 30 | 30 | 1527.7 | 1539.8 | 1467 to 1613 | 211.4 | — |
| Voice Pipes | quiet_start_ms | 30 / 30 | 30 | 155.0 | 185.0 | 155 to 215 | 87.1 | — |
| Voice Pipes | turn_end_ms | 30 / 30 | 30 | 880.2 | 885.7 | 829 to 941 | 163.0 | — |
| Voice Pipes | max_send_lag_ms | 30 / 30 | 30 | 1.7 | 1.8 | 2 to 2 | 0.7 | — |

P95 requires 100 ok turns; the mean interval resamples whole clips and requires 20 distinct clips.

## Turn outcomes

| Framework | ok | ok 95% CI | Fragment | Premature | Error | Pre-boundary PCM | Committed before the end | Committed more than once | ok with onset within 2 s / attempted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.1 (control) | 30 | 88.6% to 100.0% | 0 | 0 | 0 | 0 | 3 | 0 | 28 / 30 |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | 30 | 88.6% to 100.0% | 0 | 0 | 0 | 0 | 3 | 0 | 27 / 30 |
| LiveKit Agents 1.9.5 | 30 | 88.6% to 100.0% | 0 | 0 | 0 | 0 | 3 | 0 | 24 / 30 |
| LiveKit Agents 1.9.5 (500 ms interruption) | 30 | 88.6% to 100.0% | 0 | 0 | 0 | 0 | 4 | 0 | 27 / 30 |
| Voice Pipes | 30 | 88.6% to 100.0% | 0 | 0 | 0 | 0 | 3 | 0 | 27 / 30 |

## Paired differences in audible onset

A minus B in ms on clips where both had ok turns (negative: A is faster). Intervals resample clips (2,000 draws, seeded) and require 10 shared clips.

| A | B | Shared clips | Median diff | Median 95% CI | Mean diff | Mean 95% CI |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.1 (control) | LiveKit Agents 1.9.1 (500 ms interruption, control) | 30 | -6.1 | -42 to 22 | 3.2 | -28 to 41 |
| LiveKit Agents 1.9.1 (control) | LiveKit Agents 1.9.5 | 30 | 35.9 | -35 to 65 | 8.7 | -29 to 43 |
| LiveKit Agents 1.9.1 (control) | LiveKit Agents 1.9.5 (500 ms interruption) | 30 | 14.3 | -48 to 45 | 6.4 | -31 to 46 |
| LiveKit Agents 1.9.1 (control) | Voice Pipes | 30 | 18.7 | -37 to 66 | 11.4 | -49 to 76 |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | LiveKit Agents 1.9.5 | 30 | 5.0 | -42 to 73 | 5.5 | -39 to 47 |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | LiveKit Agents 1.9.5 (500 ms interruption) | 30 | 2.1 | -63 to 72 | 3.2 | -34 to 38 |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | Voice Pipes | 30 | 4.8 | -54 to 93 | 8.2 | -50 to 68 |
| LiveKit Agents 1.9.5 | LiveKit Agents 1.9.5 (500 ms interruption) | 30 | 6.5 | -55 to 56 | -2.3 | -44 to 39 |
| LiveKit Agents 1.9.5 | Voice Pipes | 30 | 4.0 | -91 to 80 | 2.7 | -57 to 68 |
| LiveKit Agents 1.9.5 (500 ms interruption) | Voice Pipes | 30 | -2.8 | -78 to 47 | 5.0 | -59 to 76 |

## Question heard (70% of words)

Share of measured turns whose concatenated transcript events cover at least 70% of the reference words (integers spelled out on both sides). Word edits compare the same concatenation with the reference.

| Framework | Question heard (70% of words) | Rate | Word edits / reference words | Word error rate |
| --- | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.1 (control) | 30 / 30 | 100% | 64 / 677 | 9% |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | 30 / 30 | 100% | 64 / 677 | 9% |
| LiveKit Agents 1.9.5 | 30 / 30 | 100% | 64 / 677 | 9% |
| LiveKit Agents 1.9.5 (500 ms interruption) | 30 / 30 | 100% | 64 / 677 | 9% |
| Voice Pipes | 30 / 30 | 100% | 58 / 677 | 9% |

## Barge-in

The client interrupts after a fixed delay of audible reply by streaming a second clip. The signal time runs from the first interruption frame to the framework's stop-playback message as received by the client (Voice Pipes `clear_audio`, Hugging Face `input_audio_buffer.speech_started` or a cancelled `response.done`, Pipecat's `InterruptionFrame` and LiveKit's `AudioOutput.clear_buffer` forwarded by the benchmark shims as `interrupted`). It measures server-side cancellation signalling, not client playback buffers. Failures sent no signal within the timeout although the reply would still have been playing; "Reply already finished" turns would have finished playing (first PCM plus received audio duration) before the interruption; skipped turns had no audible reply after the boundary. Audible after interruption is the median audible audio received after the interruption started.

| Framework | Signalled / attempted | Signal p50 | Signal mean | Signal p95 | Failures | Reply already finished | Skipped | Audible after interruption p50 (ms) | Stopped while playing |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.1 (control) | 30 / 30 | 101.1 | 94.7 | — | 0 | 0 | 0 | 200 | 30 / 30 |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | 30 / 30 | 521.0 | 597.9 | — | 0 | 0 | 0 | 1005 | 30 / 30 |
| LiveKit Agents 1.9.5 | 30 / 30 | 101.0 | 96.1 | — | 0 | 0 | 0 | 200 | 30 / 30 |
| LiveKit Agents 1.9.5 (500 ms interruption) | 30 / 30 | 521.0 | 597.5 | — | 0 | 0 | 0 | 1045 | 30 / 30 |
| Voice Pipes | 30 / 30 | 80.5 | 92.7 | — | 0 | 0 | 0 | 100 | 30 / 30 |

## Footprint

Memory and CPU come from `docker stats` samples of the framework container during its blocks. Idle is the sample before its first turn; CPU is the mean over samples taken from the start of the question to the first sound, and over the whole turn including the reply when --full-reply is on (100% = one core). Cold start is the wall time of the first `docker compose up --wait` of the framework service, with shared model services already healthy. The adapter columns show the shared OpenAI Audio adapter for the stacks that use it; it stays up across those stacks, so its memory includes their combined history.

| Framework | Image MiB | Cold start s | Idle MiB | Peak MiB | CPU % in turns | CPU % with reply | Adapter idle MiB | Adapter peak MiB | Adapter CPU % in turns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.5 (500 ms interruption) | 283 | 3.8 | 144 | 170 | 5.2 | 5.5 | 49 | 59 | 1.4 |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | 283 | 3.9 | 143 | 174 | 5.3 | 5.6 | 49 | 61 | 1.5 |
| LiveKit Agents 1.9.1 (control) | 283 | 3.8 | 142 | 174 | 5.4 | 5.6 | 50 | 60 | 1.6 |
| LiveKit Agents 1.9.5 | 283 | 3.8 | 144 | 172 | 5.4 | 5.6 | 50 | 58 | 1.6 |
| Voice Pipes | 60 | 1.9 | 45 | 69 | 1.8 | 1.8 | — | — | — |

Shared model services, sampled across the whole run and excluded from the framework rows:

| Service | Image MiB | Peak MiB | Mean CPU % |
| --- | ---: | ---: | ---: |
| stt | 536 | 1242 | 10.3 |
| llm | 292 | 1300 | 25.2 |
| tts | 361 | 825 | 31.7 |
