# Voice framework benchmark

A turn is **ok** when audible reply onset follows the speech boundary and the transcript events captured before the onset contain at least 70% of the reference words. **Fragment** turns replied after the boundary to an incomplete question; **premature** turns were audible before the boundary; **error** covers no audible reply and other failures. Latencies are in milliseconds over ok turns only.

| Framework | Metric | ok / attempted | Unique ok clips | p50 | Mean | Mean 95% CI | SD | p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.1 (control) | audible_ms | 160 / 166 | 160 | 1752.1 | 1790.3 | 1734 to 1846 | 364.7 | 2316.7 |
| LiveKit Agents 1.9.1 (control) | first_pcm_ms | 160 / 166 | 160 | 1654.4 | 1677.5 | 1623 to 1735 | 363.9 | 2170.1 |
| LiveKit Agents 1.9.1 (control) | quiet_start_ms | 160 / 166 | 160 | 90.0 | 112.9 | 96 to 130 | 109.8 | 290.0 |
| LiveKit Agents 1.9.1 (control) | turn_end_ms | 160 / 166 | 160 | 808.5 | 798.4 | 785 to 812 | 87.7 | 932.2 |
| LiveKit Agents 1.9.1 (control) | vad_stop_ms | 160 / 166 | 160 | 601.0 | 570.1 | 559 to 581 | 69.3 | 622.2 |
| LiveKit Agents 1.9.1 (control) | max_send_lag_ms | 160 / 166 | 160 | 2.1 | 2.1 | 2 to 2 | 0.3 | 2.6 |
| LiveKit Agents 1.9.5 | audible_ms | 160 / 166 | 160 | 1742.4 | 1781.4 | 1729 to 1834 | 339.0 | 2347.4 |
| LiveKit Agents 1.9.5 | first_pcm_ms | 160 / 166 | 160 | 1673.5 | 1669.7 | 1620 to 1721 | 329.8 | 2214.6 |
| LiveKit Agents 1.9.5 | quiet_start_ms | 160 / 166 | 160 | 100.0 | 111.7 | 94 to 130 | 114.1 | 310.0 |
| LiveKit Agents 1.9.5 | turn_end_ms | 160 / 166 | 160 | 814.5 | 805.0 | 791 to 819 | 90.9 | 934.0 |
| LiveKit Agents 1.9.5 | vad_stop_ms | 160 / 166 | 160 | 600.9 | 570.1 | 559 to 581 | 69.3 | 622.4 |
| LiveKit Agents 1.9.5 | max_send_lag_ms | 160 / 166 | 160 | 2.1 | 2.1 | 2 to 2 | 0.3 | 2.6 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | audible_ms | 160 / 166 | 160 | 1760.0 | 1788.2 | 1737 to 1840 | 335.2 | 2339.4 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | first_pcm_ms | 160 / 166 | 160 | 1676.2 | 1668.3 | 1619 to 1718 | 324.8 | 2169.4 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | quiet_start_ms | 160 / 166 | 160 | 110.0 | 119.9 | 102 to 137 | 110.6 | 310.0 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | turn_end_ms | 160 / 166 | 160 | 817.1 | 809.4 | 793 to 827 | 111.2 | 943.1 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | vad_stop_ms | 160 / 166 | 160 | 601.3 | 570.2 | 559 to 581 | 69.3 | 622.6 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | max_send_lag_ms | 160 / 166 | 160 | 2.1 | 2.2 | 2 to 2 | 0.4 | 3.0 |
| Voice Pipes | audible_ms | 157 / 166 | 157 | 1752.3 | 1781.5 | 1731 to 1834 | 330.1 | 2261.3 |
| Voice Pipes | first_pcm_ms | 157 / 166 | 157 | 1648.5 | 1661.4 | 1610 to 1713 | 326.9 | 2199.8 |
| Voice Pipes | quiet_start_ms | 157 / 166 | 157 | 120.0 | 120.1 | 103 to 138 | 110.8 | 310.0 |
| Voice Pipes | turn_end_ms | 157 / 166 | 157 | 792.6 | 784.9 | 772 to 798 | 85.8 | 906.6 |
| Voice Pipes | max_send_lag_ms | 157 / 166 | 157 | 2.1 | 2.1 | 2 to 2 | 0.3 | 2.7 |

P95 requires 100 ok turns; the mean interval resamples whole clips and requires 20 distinct clips.

## Turn outcomes

| Framework | ok | ok 95% CI | Fragment | Premature | Error | Pre-boundary PCM | Committed before the end | Committed more than once | ok with onset within 2 s / attempted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.1 (control) | 160 | 92.3% to 98.3% | 3 | 0 | 3 | 0 | 0 | 0 | 124 / 166 |
| LiveKit Agents 1.9.5 | 160 | 92.3% to 98.3% | 3 | 0 | 3 | 0 | 0 | 0 | 124 / 166 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | 160 | 92.3% to 98.3% | 3 | 0 | 3 | 0 | 0 | 2 | 130 / 166 |
| Voice Pipes | 157 | 90.0% to 97.1% | 3 | 0 | 6 | 0 | 2 | 2 | 119 / 166 |

## Paired differences in audible onset

A minus B in ms on clips where both had ok turns (negative: A is faster). Intervals resample clips (2,000 draws, seeded) and require 10 shared clips.

| A | B | Shared clips | Median diff | Median 95% CI | Mean diff | Mean 95% CI |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.1 (control) | LiveKit Agents 1.9.5 | 160 | 0.9 | -8 to 16 | 8.9 | -15 to 36 |
| LiveKit Agents 1.9.1 (control) | LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | 160 | 2.7 | -16 to 17 | 2.1 | -25 to 30 |
| LiveKit Agents 1.9.1 (control) | Voice Pipes | 154 | 3.0 | -16 to 31 | 9.2 | -24 to 47 |
| LiveKit Agents 1.9.5 | LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | 160 | 7.4 | -9 to 24 | -6.8 | -29 to 12 |
| LiveKit Agents 1.9.5 | Voice Pipes | 154 | -1.1 | -21 to 15 | -0.3 | -27 to 28 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | Voice Pipes | 154 | -1.6 | -23 to 19 | 7.2 | -18 to 35 |

## Question heard (70% of words)

Share of measured turns whose concatenated transcript events cover at least 70% of the reference words (integers spelled out on both sides). Word edits compare the same concatenation with the reference.

| Framework | Question heard (70% of words) | Rate | Word edits / reference words | Word error rate |
| --- | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.1 (control) | 160 / 166 | 96% | 70 / 1383 | 5% |
| LiveKit Agents 1.9.5 | 160 / 166 | 96% | 70 / 1383 | 5% |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | 160 / 166 | 96% | 70 / 1383 | 5% |
| Voice Pipes | 157 / 166 | 95% | 99 / 1383 | 7% |

## Footprint

Memory and CPU come from `docker stats` samples of the framework container during its blocks. Idle is the sample before its first turn; CPU is the mean over samples taken from the start of the question to the first sound, and over the whole turn including the reply when --full-reply is on (100% = one core). Cold start is the wall time of the first `docker compose up --wait` of the framework service, with shared model services already healthy. The adapter columns show the shared OpenAI Audio adapter for the stacks that use it; it stays up across those stacks, so its memory includes their combined history.

| Framework | Image MiB | Cold start s | Idle MiB | Peak MiB | CPU % in turns | CPU % with reply | Adapter idle MiB | Adapter peak MiB | Adapter CPU % in turns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | 283 | 3.8 | 144 | 196 | 5.1 | 5.7 | 50 | 61 | 1.4 |
| LiveKit Agents 1.9.5 | 283 | 3.9 | 144 | 198 | 5.1 | 5.8 | 50 | 61 | 1.7 |
| LiveKit Agents 1.9.1 (control) | 283 | 3.8 | 143 | 189 | 4.9 | 5.7 | 49 | 60 | 1.6 |
| Voice Pipes | 60 | 1.8 | 45 | 83 | 1.5 | 1.7 | — | — | — |

Shared model services, sampled across the whole run and excluded from the framework rows:

| Service | Image MiB | Peak MiB | Mean CPU % |
| --- | ---: | ---: | ---: |
| stt | 536 | 1170 | 5.6 |
| llm | 292 | 1342 | 22.5 |
| tts | 361 | 867 | 26.9 |
