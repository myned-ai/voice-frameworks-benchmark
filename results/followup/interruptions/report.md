# Voice framework benchmark

A turn is **ok** when audible reply onset follows the speech boundary and the transcript events captured before the onset contain at least 70% of the reference words. **Fragment** turns replied after the boundary to an incomplete question; **premature** turns were audible before the boundary; **error** covers no audible reply and other failures. Latencies are in milliseconds over ok turns only.

| Framework | Metric | ok / attempted | Unique ok clips | p50 | Mean | Mean 95% CI | SD | p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.1 (control) | audible_ms | 30 / 30 | 30 | 1740.7 | 1718.2 | 1643 to 1791 | 213.2 | — |
| LiveKit Agents 1.9.1 (control) | first_pcm_ms | 30 / 30 | 30 | 1527.1 | 1550.5 | 1475 to 1627 | 216.5 | — |
| LiveKit Agents 1.9.1 (control) | quiet_start_ms | 30 / 30 | 30 | 180.0 | 167.7 | 142 to 192 | 71.8 | — |
| LiveKit Agents 1.9.1 (control) | turn_end_ms | 30 / 30 | 30 | 935.5 | 930.2 | 882 to 979 | 134.2 | — |
| LiveKit Agents 1.9.1 (control) | vad_stop_ms | 30 / 30 | 30 | 581.8 | 569.1 | 540 to 591 | 71.6 | — |
| LiveKit Agents 1.9.1 (control) | max_send_lag_ms | 30 / 30 | 30 | 1.9 | 1.9 | 2 to 2 | 0.5 | — |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | audible_ms | 30 / 30 | 30 | 1715.7 | 1733.7 | 1643 to 1826 | 261.3 | — |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | first_pcm_ms | 30 / 30 | 30 | 1520.7 | 1564.4 | 1486 to 1644 | 229.3 | — |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | quiet_start_ms | 30 / 30 | 30 | 150.0 | 169.3 | 139 to 199 | 85.2 | — |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | turn_end_ms | 30 / 30 | 30 | 942.1 | 937.5 | 881 to 993 | 162.1 | — |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | vad_stop_ms | 30 / 30 | 30 | 582.1 | 568.9 | 540 to 590 | 71.5 | — |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | max_send_lag_ms | 30 / 30 | 30 | 1.8 | 2.0 | 2 to 2 | 0.6 | — |
| LiveKit Agents 1.9.5 | audible_ms | 30 / 30 | 30 | 1701.7 | 1708.1 | 1628 to 1790 | 238.6 | — |
| LiveKit Agents 1.9.5 | first_pcm_ms | 30 / 30 | 30 | 1529.9 | 1551.5 | 1476 to 1628 | 217.6 | — |
| LiveKit Agents 1.9.5 | quiet_start_ms | 30 / 30 | 30 | 155.0 | 156.7 | 133 to 180 | 67.8 | — |
| LiveKit Agents 1.9.5 | turn_end_ms | 30 / 30 | 30 | 923.1 | 921.2 | 874 to 966 | 130.0 | — |
| LiveKit Agents 1.9.5 | vad_stop_ms | 30 / 30 | 30 | 582.0 | 569.0 | 540 to 590 | 71.4 | — |
| LiveKit Agents 1.9.5 | max_send_lag_ms | 30 / 30 | 30 | 1.8 | 1.7 | 2 to 2 | 0.5 | — |
| LiveKit Agents 1.9.5 (500 ms interruption) | audible_ms | 30 / 30 | 30 | 1696.1 | 1714.3 | 1635 to 1799 | 237.5 | — |
| LiveKit Agents 1.9.5 (500 ms interruption) | first_pcm_ms | 30 / 30 | 30 | 1521.3 | 1553.3 | 1481 to 1629 | 207.2 | — |
| LiveKit Agents 1.9.5 (500 ms interruption) | quiet_start_ms | 30 / 30 | 30 | 155.0 | 161.0 | 134 to 186 | 74.9 | — |
| LiveKit Agents 1.9.5 (500 ms interruption) | turn_end_ms | 30 / 30 | 30 | 925.3 | 930.4 | 886 to 977 | 126.7 | — |
| LiveKit Agents 1.9.5 (500 ms interruption) | vad_stop_ms | 30 / 30 | 30 | 582.8 | 569.2 | 540 to 591 | 71.3 | — |
| LiveKit Agents 1.9.5 (500 ms interruption) | max_send_lag_ms | 30 / 30 | 30 | 1.8 | 1.8 | 2 to 2 | 0.6 | — |
| Voice Pipes | audible_ms | 30 / 30 | 30 | 1751.2 | 1750.0 | 1670 to 1827 | 218.8 | — |
| Voice Pipes | first_pcm_ms | 30 / 30 | 30 | 1545.9 | 1553.0 | 1479 to 1627 | 208.8 | — |
| Voice Pipes | quiet_start_ms | 30 / 30 | 30 | 170.0 | 197.0 | 161 to 234 | 107.7 | — |
| Voice Pipes | turn_end_ms | 30 / 30 | 30 | 905.2 | 893.9 | 835 to 953 | 165.3 | — |
| Voice Pipes | max_send_lag_ms | 30 / 30 | 30 | 1.6 | 1.7 | 2 to 2 | 0.6 | — |

P95 requires 100 ok turns; the mean interval resamples whole clips and requires 20 distinct clips.

## Turn outcomes

| Framework | ok | ok 95% CI | Fragment | Premature | Error | Pre-boundary PCM | Committed before the end | Committed more than once | ok with onset within 2 s / attempted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.1 (control) | 30 | 88.6% to 100.0% | 0 | 0 | 0 | 0 | 4 | 0 | 27 / 30 |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | 30 | 88.6% to 100.0% | 0 | 0 | 0 | 0 | 3 | 0 | 25 / 30 |
| LiveKit Agents 1.9.5 | 30 | 88.6% to 100.0% | 0 | 0 | 0 | 0 | 4 | 0 | 26 / 30 |
| LiveKit Agents 1.9.5 (500 ms interruption) | 30 | 88.6% to 100.0% | 0 | 0 | 0 | 0 | 4 | 0 | 27 / 30 |
| Voice Pipes | 30 | 88.6% to 100.0% | 0 | 0 | 0 | 0 | 3 | 0 | 26 / 30 |

## Paired differences in audible onset

A minus B in ms on clips where both had ok turns (negative: A is faster). Intervals resample clips (2,000 draws, seeded) and require 10 shared clips.

| A | B | Shared clips | Median diff | Median 95% CI | Mean diff | Mean 95% CI |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.1 (control) | LiveKit Agents 1.9.1 (500 ms interruption, control) | 30 | 5.2 | -36 to 38 | -15.5 | -62 to 29 |
| LiveKit Agents 1.9.1 (control) | LiveKit Agents 1.9.5 | 30 | 45.7 | -17 to 64 | 10.1 | -30 to 45 |
| LiveKit Agents 1.9.1 (control) | LiveKit Agents 1.9.5 (500 ms interruption) | 30 | 20.1 | -29 to 38 | 3.9 | -33 to 32 |
| LiveKit Agents 1.9.1 (control) | Voice Pipes | 30 | -15.3 | -66 to 33 | -31.8 | -82 to 16 |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | LiveKit Agents 1.9.5 | 30 | 27.5 | -8 to 42 | 25.6 | -13 to 68 |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | LiveKit Agents 1.9.5 (500 ms interruption) | 30 | -16.5 | -35 to 33 | 19.5 | -19 to 62 |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | Voice Pipes | 30 | -30.7 | -84 to 67 | -16.2 | -72 to 41 |
| LiveKit Agents 1.9.5 | LiveKit Agents 1.9.5 (500 ms interruption) | 30 | -0.2 | -41 to 42 | -6.1 | -36 to 21 |
| LiveKit Agents 1.9.5 | Voice Pipes | 30 | -19.1 | -115 to 38 | -41.8 | -104 to 21 |
| LiveKit Agents 1.9.5 (500 ms interruption) | Voice Pipes | 30 | -17.3 | -96 to 6 | -35.7 | -90 to 19 |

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
| LiveKit Agents 1.9.1 (control) | 30 / 30 | 271.1 | 254.6 | — | 0 | 0 | 0 | 555 | 30 / 30 |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | 30 / 30 | 700.6 | 686.5 | — | 0 | 0 | 0 | 1120 | 30 / 30 |
| LiveKit Agents 1.9.5 | 30 / 30 | 280.9 | 255.8 | — | 0 | 0 | 0 | 555 | 30 / 30 |
| LiveKit Agents 1.9.5 (500 ms interruption) | 30 / 30 | 690.8 | 670.5 | — | 0 | 0 | 0 | 1095 | 30 / 30 |
| Voice Pipes | 30 / 30 | 250.5 | 231.9 | — | 0 | 0 | 0 | 345 | 30 / 30 |

## Footprint

Memory and CPU come from `docker stats` samples of the framework container during its blocks. Idle is the sample before its first turn; CPU is the mean over samples taken from the start of the question to the first sound, and over the whole turn including the reply when --full-reply is on (100% = one core). Cold start is the wall time of the first `docker compose up --wait` of the framework service, with shared model services already healthy. The adapter columns show the shared OpenAI Audio adapter for the stacks that use it; it stays up across those stacks, so its memory includes their combined history.

| Framework | Image MiB | Cold start s | Idle MiB | Peak MiB | CPU % in turns | CPU % with reply | Adapter idle MiB | Adapter peak MiB | Adapter CPU % in turns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.5 (500 ms interruption) | 283 | 3.9 | 144 | 172 | 5.1 | 5.4 | 49 | 58 | 1.6 |
| LiveKit Agents 1.9.1 (500 ms interruption, control) | 283 | 3.9 | 143 | 171 | 5.2 | 5.5 | 50 | 53 | 1.5 |
| LiveKit Agents 1.9.1 (control) | 283 | 3.9 | 142 | 173 | 5.0 | 5.4 | 49 | 61 | 1.6 |
| LiveKit Agents 1.9.5 | 283 | 3.8 | 144 | 170 | 5.1 | 5.4 | 50 | 59 | 1.5 |
| Voice Pipes | 60 | 1.8 | 45 | 68 | 1.6 | 1.7 | — | — | — |

Shared model services, sampled across the whole run and excluded from the framework rows:

| Service | Image MiB | Peak MiB | Mean CPU % |
| --- | ---: | ---: | ---: |
| stt | 536 | 1203 | 10.0 |
| llm | 292 | 1298 | 27.9 |
| tts | 361 | 831 | 29.7 |
