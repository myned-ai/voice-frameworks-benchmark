# Voice framework benchmark

A turn is **ok** when audible reply onset follows the speech boundary and the transcript events captured before the onset contain at least 70% of the reference words. **Fragment** turns replied after the boundary to an incomplete question; **premature** turns were audible before the boundary; **error** covers no audible reply and other failures. Latencies are in milliseconds over ok turns only.

| Framework | Metric | ok / attempted | Unique ok clips | p50 | Mean | Mean 95% CI | SD | p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | audible_ms | 30 / 30 | 30 | 2029.6 | 2050.8 | 1963 to 2142 | 259.9 | — |
| Hugging Face Speech-to-Speech | first_pcm_ms | 30 / 30 | 30 | 1852.1 | 1857.2 | 1768 to 1951 | 265.2 | — |
| Hugging Face Speech-to-Speech | quiet_start_ms | 30 / 30 | 30 | 180.0 | 193.7 | 164 to 222 | 79.8 | — |
| Hugging Face Speech-to-Speech | turn_end_ms | 30 / 30 | 30 | 1706.9 | 1706.5 | 1618 to 1799 | 263.4 | — |
| Hugging Face Speech-to-Speech | vad_stop_ms | 30 / 30 | 30 | 1706.9 | 1706.3 | 1618 to 1799 | 263.4 | — |
| Hugging Face Speech-to-Speech | max_send_lag_ms | 30 / 30 | 30 | 2.0 | 2.1 | 2 to 2 | 0.6 | — |
| Pipecat | audible_ms | 30 / 30 | 30 | 2001.7 | 1982.7 | 1905 to 2063 | 228.9 | — |
| Pipecat | first_pcm_ms | 30 / 30 | 30 | 1837.4 | 1811.0 | 1735 to 1893 | 229.5 | — |
| Pipecat | quiet_start_ms | 30 / 30 | 30 | 150.0 | 171.7 | 147 to 198 | 72.7 | — |
| Pipecat | turn_end_ms | 30 / 30 | 30 | 938.7 | 981.3 | 929 to 1035 | 152.3 | — |
| Pipecat | vad_stop_ms | 30 / 30 | 30 | 602.0 | 586.9 | 562 to 609 | 68.0 | — |
| Pipecat | max_send_lag_ms | 30 / 30 | 30 | 1.6 | 1.7 | 2 to 2 | 0.5 | — |
| LiveKit Agents | audible_ms | 30 / 30 | 30 | 1730.5 | 1727.8 | 1652 to 1809 | 236.6 | — |
| LiveKit Agents | first_pcm_ms | 30 / 30 | 30 | 1552.0 | 1556.8 | 1486 to 1631 | 202.6 | — |
| LiveKit Agents | quiet_start_ms | 30 / 30 | 30 | 160.0 | 171.0 | 138 to 206 | 100.3 | — |
| LiveKit Agents | turn_end_ms | 30 / 30 | 30 | 909.7 | 923.1 | 872 to 973 | 136.8 | — |
| LiveKit Agents | vad_stop_ms | 30 / 30 | 30 | 583.1 | 569.4 | 540 to 591 | 71.6 | — |
| LiveKit Agents | max_send_lag_ms | 30 / 30 | 30 | 1.7 | 1.7 | 2 to 2 | 0.4 | — |
| LiveKit Agents (500 ms interruption) | audible_ms | 30 / 30 | 30 | 1807.7 | 1751.9 | 1669 to 1835 | 236.2 | — |
| LiveKit Agents (500 ms interruption) | first_pcm_ms | 30 / 30 | 30 | 1559.9 | 1554.9 | 1479 to 1629 | 212.4 | — |
| LiveKit Agents (500 ms interruption) | quiet_start_ms | 30 / 30 | 30 | 220.0 | 197.0 | 163 to 230 | 95.5 | — |
| LiveKit Agents (500 ms interruption) | turn_end_ms | 30 / 30 | 30 | 930.5 | 929.6 | 878 to 977 | 139.2 | — |
| LiveKit Agents (500 ms interruption) | vad_stop_ms | 30 / 30 | 30 | 582.3 | 569.2 | 540 to 591 | 71.6 | — |
| LiveKit Agents (500 ms interruption) | max_send_lag_ms | 30 / 30 | 30 | 1.9 | 2.0 | 2 to 2 | 0.7 | — |
| Voice Pipes | audible_ms | 29 / 30 | 29 | 1728.6 | 1711.9 | 1638 to 1788 | 208.8 | — |
| Voice Pipes | first_pcm_ms | 29 / 30 | 29 | 1503.1 | 1531.9 | 1459 to 1608 | 211.8 | — |
| Voice Pipes | quiet_start_ms | 29 / 30 | 29 | 180.0 | 180.0 | 149 to 212 | 86.2 | — |
| Voice Pipes | turn_end_ms | 29 / 30 | 29 | 908.2 | 883.7 | 825 to 940 | 157.8 | — |
| Voice Pipes | max_send_lag_ms | 29 / 30 | 29 | 1.6 | 1.7 | 1 to 2 | 0.6 | — |

P95 requires 100 ok turns; the mean interval resamples whole clips and requires 20 distinct clips.

## Turn outcomes

| Framework | ok | ok 95% CI | Fragment | Premature | Error | Pre-boundary PCM | Committed before the end | Committed more than once | ok with onset within 2 s / attempted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | 30 | 88.6% to 100.0% | 0 | 0 | 0 | 0 | 1 | 0 | 12 / 30 |
| Pipecat | 30 | 88.6% to 100.0% | 0 | 0 | 0 | 0 | 4 | 0 | 15 / 30 |
| LiveKit Agents | 30 | 88.6% to 100.0% | 0 | 0 | 0 | 0 | 2 | 0 | 26 / 30 |
| LiveKit Agents (500 ms interruption) | 30 | 88.6% to 100.0% | 0 | 0 | 0 | 0 | 4 | 0 | 26 / 30 |
| Voice Pipes | 29 | 83.3% to 99.4% | 0 | 1 | 0 | 1 | 5 | 0 | 27 / 30 |

## Paired differences in audible onset

A minus B in ms on clips where both had ok turns (negative: A is faster). Intervals resample clips (2,000 draws, seeded) and require 10 shared clips.

| A | B | Shared clips | Median diff | Median 95% CI | Mean diff | Mean 95% CI |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | Pipecat | 30 | 64.5 | -48 to 158 | 68.1 | -22 to 165 |
| Hugging Face Speech-to-Speech | LiveKit Agents | 30 | 338.1 | 192 to 436 | 323.1 | 243 to 404 |
| Hugging Face Speech-to-Speech | LiveKit Agents (500 ms interruption) | 30 | 261.1 | 178 to 402 | 298.9 | 211 to 395 |
| Hugging Face Speech-to-Speech | Voice Pipes | 29 | 348.4 | 225 to 429 | 340.0 | 254 to 423 |
| Pipecat | LiveKit Agents | 30 | 263.4 | 230 to 329 | 254.9 | 199 to 303 |
| Pipecat | LiveKit Agents (500 ms interruption) | 30 | 222.0 | 153 to 304 | 230.8 | 184 to 281 |
| Pipecat | Voice Pipes | 29 | 278.7 | 229 to 355 | 269.5 | 203 to 330 |
| LiveKit Agents | LiveKit Agents (500 ms interruption) | 30 | -47.0 | -92 to 41 | -24.2 | -73 to 31 |
| LiveKit Agents | Voice Pipes | 29 | 4.3 | -61 to 55 | 19.4 | -33 to 75 |
| LiveKit Agents (500 ms interruption) | Voice Pipes | 29 | 28.7 | -23 to 82 | 45.7 | -9 to 107 |

## Question heard (70% of words)

Share of measured turns whose concatenated transcript events cover at least 70% of the reference words (integers spelled out on both sides). Word edits compare the same concatenation with the reference.

| Framework | Question heard (70% of words) | Rate | Word edits / reference words | Word error rate |
| --- | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | 30 / 30 | 100% | 53 / 677 | 8% |
| Pipecat | 30 / 30 | 100% | 64 / 677 | 9% |
| LiveKit Agents | 30 / 30 | 100% | 64 / 677 | 9% |
| LiveKit Agents (500 ms interruption) | 30 / 30 | 100% | 64 / 677 | 9% |
| Voice Pipes | 29 / 30 | 97% | 63 / 677 | 9% |

## Barge-in

The client interrupts after a fixed delay of audible reply by streaming a second clip. The signal time runs from the first interruption frame to the framework's stop-playback message as received by the client (Voice Pipes `clear_audio`, Hugging Face `input_audio_buffer.speech_started` or a cancelled `response.done`, Pipecat's `InterruptionFrame` and LiveKit's `AudioOutput.clear_buffer` forwarded by the benchmark shims as `interrupted`). It measures server-side cancellation signalling, not client playback buffers. Failures sent no signal within the timeout although the reply would still have been playing; "Reply already finished" turns would have finished playing (first PCM plus received audio duration) before the interruption; skipped turns had no audible reply after the boundary. Audible after interruption is the median audible audio received after the interruption started.

| Framework | Signalled / attempted | Signal p50 | Signal mean | Signal p95 | Failures | Reply already finished | Skipped | Audible after interruption p50 (ms) | Stopped while playing |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | 30 / 30 | 62.6 | 62.2 | — | 0 | 0 | 0 | 155 | 30 / 30 |
| Pipecat | 30 / 30 | 63.6 | 64.3 | — | 0 | 0 | 0 | 40 | 30 / 30 |
| LiveKit Agents | 30 / 30 | 100.7 | 92.6 | — | 0 | 0 | 0 | 200 | 30 / 30 |
| LiveKit Agents (500 ms interruption) | 30 / 30 | 520.7 | 598.8 | — | 0 | 0 | 0 | 1045 | 30 / 30 |
| Voice Pipes | 29 / 29 | 61.8 | 90.2 | — | 0 | 0 | 1 | 100 | 29 / 29 |

## Footprint

Memory and CPU come from `docker stats` samples of the framework container during its blocks. Idle is the sample before its first turn; CPU is the mean over samples taken from the start of the question to the first sound, and over the whole turn including the reply when --full-reply is on (100% = one core). Cold start is the wall time of the first `docker compose up --wait` of the framework service, with shared model services already healthy. The adapter columns show the shared OpenAI Audio adapter for the stacks that use it; it stays up across those stacks, so its memory includes their combined history.

| Framework | Image MiB | Cold start s | Idle MiB | Peak MiB | CPU % in turns | CPU % with reply | Adapter idle MiB | Adapter peak MiB | Adapter CPU % in turns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents (500 ms interruption) | 283 | 3.8 | 143 | 171 | 5.3 | 5.5 | 50 | 60 | 1.5 |
| Pipecat | 141 | 3.3 | 96 | 173 | 5.7 | 5.9 | 50 | 60 | 1.5 |
| Hugging Face Speech-to-Speech | 775 | 17.8 | 1556 | 1633 | 5.7 | 5.8 | 51 | 60 | 1.9 |
| LiveKit Agents | 283 | 3.9 | 143 | 175 | 5.4 | 5.5 | 51 | 61 | 1.4 |
| Voice Pipes | 60 | 1.9 | 45 | 71 | 1.7 | 1.7 | — | — | — |

Shared model services, sampled across the whole run and excluded from the framework rows:

| Service | Image MiB | Peak MiB | Mean CPU % |
| --- | ---: | ---: | ---: |
| stt | 536 | 1248 | 20.2 |
| llm | 292 | 1364 | 27.3 |
| tts | 361 | 894 | 32.6 |
