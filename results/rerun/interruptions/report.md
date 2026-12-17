# Voice framework benchmark

A turn is **ok** when audible reply onset follows the speech boundary and the transcript events captured before the onset contain at least 70% of the reference words. **Fragment** turns replied after the boundary to an incomplete question; **premature** turns were audible before the boundary; **error** covers no audible reply and other failures. Latencies are in milliseconds over ok turns only.

| Framework | Metric | ok / attempted | Unique ok clips | p50 | Mean | Mean 95% CI | SD | p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | audible_ms | 30 / 30 | 30 | 1955.3 | 2021.3 | 1916 to 2132 | 301.0 | — |
| Hugging Face Speech-to-Speech | first_pcm_ms | 30 / 30 | 30 | 1835.2 | 1839.3 | 1730 to 1952 | 312.4 | — |
| Hugging Face Speech-to-Speech | quiet_start_ms | 30 / 30 | 30 | 190.0 | 182.0 | 157 to 207 | 72.3 | — |
| Hugging Face Speech-to-Speech | turn_end_ms | 30 / 30 | 30 | 1698.0 | 1690.5 | 1582 to 1803 | 312.0 | — |
| Hugging Face Speech-to-Speech | vad_stop_ms | 30 / 30 | 30 | 1698.0 | 1690.3 | 1581 to 1803 | 312.0 | — |
| Hugging Face Speech-to-Speech | max_send_lag_ms | 30 / 30 | 30 | 1.9 | 2.0 | 2 to 2 | 0.8 | — |
| Pipecat | audible_ms | 30 / 30 | 30 | 1947.1 | 1983.0 | 1895 to 2073 | 258.7 | — |
| Pipecat | first_pcm_ms | 30 / 30 | 30 | 1751.4 | 1801.7 | 1728 to 1881 | 219.8 | — |
| Pipecat | quiet_start_ms | 30 / 30 | 30 | 160.0 | 181.3 | 149 to 213 | 92.4 | — |
| Pipecat | turn_end_ms | 30 / 30 | 30 | 940.5 | 978.6 | 930 to 1030 | 145.8 | — |
| Pipecat | vad_stop_ms | 30 / 30 | 30 | 601.1 | 586.9 | 562 to 609 | 67.9 | — |
| Pipecat | max_send_lag_ms | 30 / 30 | 30 | 1.8 | 1.8 | 2 to 2 | 0.4 | — |
| LiveKit Agents | audible_ms | 30 / 30 | 30 | 1729.1 | 1725.9 | 1648 to 1807 | 229.3 | — |
| LiveKit Agents | first_pcm_ms | 30 / 30 | 30 | 1532.5 | 1555.6 | 1485 to 1629 | 203.2 | — |
| LiveKit Agents | quiet_start_ms | 30 / 30 | 30 | 150.0 | 170.3 | 144 to 196 | 75.8 | — |
| LiveKit Agents | turn_end_ms | 30 / 30 | 30 | 939.3 | 926.8 | 883 to 970 | 121.0 | — |
| LiveKit Agents | vad_stop_ms | 30 / 30 | 30 | 582.1 | 569.1 | 540 to 591 | 71.7 | — |
| LiveKit Agents | max_send_lag_ms | 30 / 30 | 30 | 1.8 | 1.9 | 2 to 2 | 0.6 | — |
| LiveKit Agents (500 ms interruption) | audible_ms | 30 / 30 | 30 | 1779.7 | 1739.7 | 1655 to 1823 | 240.5 | — |
| LiveKit Agents (500 ms interruption) | first_pcm_ms | 30 / 30 | 30 | 1540.8 | 1564.3 | 1490 to 1640 | 207.5 | — |
| LiveKit Agents (500 ms interruption) | quiet_start_ms | 30 / 30 | 30 | 155.0 | 175.3 | 144 to 206 | 88.4 | — |
| LiveKit Agents (500 ms interruption) | turn_end_ms | 30 / 30 | 30 | 937.5 | 932.7 | 888 to 978 | 124.8 | — |
| LiveKit Agents (500 ms interruption) | vad_stop_ms | 30 / 30 | 30 | 582.4 | 569.2 | 540 to 591 | 71.4 | — |
| LiveKit Agents (500 ms interruption) | max_send_lag_ms | 30 / 30 | 30 | 1.7 | 1.8 | 2 to 2 | 0.6 | — |
| Voice Pipes | audible_ms | 30 / 30 | 30 | 1757.2 | 1727.6 | 1642 to 1812 | 242.2 | — |
| Voice Pipes | first_pcm_ms | 30 / 30 | 30 | 1521.9 | 1544.0 | 1470 to 1619 | 214.3 | — |
| Voice Pipes | quiet_start_ms | 30 / 30 | 30 | 170.0 | 183.7 | 155 to 211 | 80.9 | — |
| Voice Pipes | turn_end_ms | 30 / 30 | 30 | 884.8 | 882.3 | 825 to 937 | 156.9 | — |
| Voice Pipes | max_send_lag_ms | 30 / 30 | 30 | 1.7 | 1.7 | 1 to 2 | 0.6 | — |

P95 requires 100 ok turns; the mean interval resamples whole clips and requires 20 distinct clips.

## Turn outcomes

| Framework | ok | ok 95% CI | Fragment | Premature | Error | Pre-boundary PCM | Committed before the end | Committed more than once | ok with onset within 2 s / attempted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | 30 | 88.6% to 100.0% | 0 | 0 | 0 | 0 | 1 | 0 | 16 / 30 |
| Pipecat | 30 | 88.6% to 100.0% | 0 | 0 | 0 | 0 | 4 | 0 | 17 / 30 |
| LiveKit Agents | 30 | 88.6% to 100.0% | 0 | 0 | 0 | 0 | 4 | 0 | 26 / 30 |
| LiveKit Agents (500 ms interruption) | 30 | 88.6% to 100.0% | 0 | 0 | 0 | 0 | 4 | 0 | 27 / 30 |
| Voice Pipes | 30 | 88.6% to 100.0% | 0 | 0 | 0 | 0 | 4 | 0 | 24 / 30 |

## Paired differences in audible onset

A minus B in ms on clips where both had ok turns (negative: A is faster). Intervals resample clips (2,000 draws, seeded) and require 10 shared clips.

| A | B | Shared clips | Median diff | Median 95% CI | Mean diff | Mean 95% CI |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | Pipecat | 30 | 62.1 | -103 to 145 | 38.3 | -50 to 133 |
| Hugging Face Speech-to-Speech | LiveKit Agents | 30 | 297.5 | 214 to 359 | 295.3 | 207 to 383 |
| Hugging Face Speech-to-Speech | LiveKit Agents (500 ms interruption) | 30 | 275.6 | 129 to 373 | 281.6 | 188 to 376 |
| Hugging Face Speech-to-Speech | Voice Pipes | 30 | 285.5 | 175 to 373 | 293.6 | 200 to 391 |
| Pipecat | LiveKit Agents | 30 | 263.2 | 174 to 312 | 257.1 | 216 to 300 |
| Pipecat | LiveKit Agents (500 ms interruption) | 30 | 250.9 | 186 to 309 | 243.3 | 181 to 307 |
| Pipecat | Voice Pipes | 30 | 243.6 | 173 to 333 | 255.4 | 198 to 316 |
| LiveKit Agents | LiveKit Agents (500 ms interruption) | 30 | -15.0 | -67 to 27 | -13.7 | -60 to 30 |
| LiveKit Agents | Voice Pipes | 30 | 4.2 | -34 to 36 | -1.7 | -56 to 51 |
| LiveKit Agents (500 ms interruption) | Voice Pipes | 30 | 8.2 | -31 to 62 | 12.0 | -35 to 62 |

## Question heard (70% of words)

Share of measured turns whose concatenated transcript events cover at least 70% of the reference words (integers spelled out on both sides). Word edits compare the same concatenation with the reference.

| Framework | Question heard (70% of words) | Rate | Word edits / reference words | Word error rate |
| --- | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | 30 / 30 | 100% | 53 / 677 | 8% |
| Pipecat | 30 / 30 | 100% | 64 / 677 | 9% |
| LiveKit Agents | 30 / 30 | 100% | 64 / 677 | 9% |
| LiveKit Agents (500 ms interruption) | 30 / 30 | 100% | 64 / 677 | 9% |
| Voice Pipes | 30 / 30 | 100% | 58 / 677 | 9% |

## Barge-in

The client interrupts after a fixed delay of audible reply by streaming a second clip. The signal time runs from the first interruption frame to the framework's stop-playback message as received by the client (Voice Pipes `clear_audio`, Hugging Face `input_audio_buffer.speech_started` or a cancelled `response.done`, Pipecat's `InterruptionFrame` and LiveKit's `AudioOutput.clear_buffer` forwarded by the benchmark shims as `interrupted`). It measures server-side cancellation signalling, not client playback buffers. Failures sent no signal within the timeout although the reply would still have been playing; "Reply already finished" turns would have finished playing (first PCM plus received audio duration) before the interruption; skipped turns had no audible reply after the boundary. Audible after interruption is the median audible audio received after the interruption started.

| Framework | Signalled / attempted | Signal p50 | Signal mean | Signal p95 | Failures | Reply already finished | Skipped | Audible after interruption p50 (ms) | Stopped while playing |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | 30 / 30 | 243.0 | 221.7 | — | 0 | 0 | 0 | 530 | 30 / 30 |
| Pipecat | 30 / 30 | 243.5 | 227.4 | — | 0 | 0 | 0 | 200 | 30 / 30 |
| LiveKit Agents | 30 / 30 | 281.6 | 255.3 | — | 0 | 0 | 0 | 585 | 30 / 30 |
| LiveKit Agents (500 ms interruption) | 30 / 30 | 681.2 | 671.9 | — | 0 | 0 | 0 | 1040 | 30 / 30 |
| Voice Pipes | 30 / 30 | 250.4 | 235.2 | — | 0 | 0 | 0 | 330 | 30 / 30 |

## Footprint

Memory and CPU come from `docker stats` samples of the framework container during its blocks. Idle is the sample before its first turn; CPU is the mean over samples taken from the start of the question to the first sound, and over the whole turn including the reply when --full-reply is on (100% = one core). Cold start is the wall time of the first `docker compose up --wait` of the framework service, with shared model services already healthy. The adapter columns show the shared OpenAI Audio adapter for the stacks that use it; it stays up across those stacks, so its memory includes their combined history.

| Framework | Image MiB | Cold start s | Idle MiB | Peak MiB | CPU % in turns | CPU % with reply | Adapter idle MiB | Adapter peak MiB | Adapter CPU % in turns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents (500 ms interruption) | 283 | 3.9 | 143 | 168 | 5.3 | 5.6 | 50 | 60 | 1.4 |
| Pipecat | 141 | 3.3 | 96 | 180 | 5.8 | 5.9 | 50 | 60 | 1.7 |
| Hugging Face Speech-to-Speech | 775 | 17.8 | 1551 | 1625 | 5.8 | 6.0 | 51 | 55 | 1.9 |
| LiveKit Agents | 283 | 3.9 | 143 | 170 | 5.2 | 5.5 | 50 | 58 | 1.6 |
| Voice Pipes | 60 | 1.8 | 45 | 70 | 1.6 | 1.7 | — | — | — |

Shared model services, sampled across the whole run and excluded from the framework rows:

| Service | Image MiB | Peak MiB | Mean CPU % |
| --- | ---: | ---: | ---: |
| stt | 536 | 1270 | 19.2 |
| llm | 292 | 1364 | 30.2 |
| tts | 361 | 829 | 31.2 |
