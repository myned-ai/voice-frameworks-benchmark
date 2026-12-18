# Voice framework benchmark

A turn is **ok** when audible reply onset follows the speech boundary and the transcript events captured before the onset contain at least 70% of the reference words. **Fragment** turns replied after the boundary to an incomplete question; **premature** turns were audible before the boundary; **error** covers no audible reply and other failures. Latencies are in milliseconds over ok turns only.

| Framework | Metric | ok / attempted | Unique ok clips | p50 | Mean | Mean 95% CI | SD | p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.1 (control) | audible_ms | 129 / 137 | 129 | 1912.7 | 1947.0 | 1888 to 2005 | 326.5 | 2692.7 |
| LiveKit Agents 1.9.1 (control) | first_pcm_ms | 129 / 137 | 129 | 1754.5 | 1803.5 | 1748 to 1860 | 313.0 | 2429.7 |
| LiveKit Agents 1.9.1 (control) | quiet_start_ms | 129 / 137 | 129 | 140.0 | 143.5 | 125 to 163 | 110.3 | 320.0 |
| LiveKit Agents 1.9.1 (control) | turn_end_ms | 129 / 137 | 129 | 863.5 | 781.2 | 657 to 888 | 667.1 | 1135.5 |
| LiveKit Agents 1.9.1 (control) | vad_stop_ms | 129 / 137 | 129 | 641.2 | 634.6 | 630 to 639 | 24.4 | 681.3 |
| LiveKit Agents 1.9.1 (control) | max_send_lag_ms | 129 / 137 | 129 | 2.1 | 2.2 | 2 to 2 | 0.4 | 2.9 |
| LiveKit Agents 1.9.5 | audible_ms | 130 / 137 | 130 | 1901.2 | 1940.4 | 1880 to 1998 | 341.3 | 2622.1 |
| LiveKit Agents 1.9.5 | first_pcm_ms | 130 / 137 | 130 | 1761.9 | 1783.7 | 1699 to 1854 | 443.5 | 2602.4 |
| LiveKit Agents 1.9.5 | quiet_start_ms | 130 / 137 | 130 | 130.0 | 156.7 | 119 to 214 | 287.1 | 330.0 |
| LiveKit Agents 1.9.5 | turn_end_ms | 130 / 137 | 130 | 881.1 | 770.8 | 639 to 882 | 692.8 | 1148.4 |
| LiveKit Agents 1.9.5 | vad_stop_ms | 130 / 137 | 130 | 641.3 | 634.4 | 630 to 638 | 24.3 | 681.4 |
| LiveKit Agents 1.9.5 | max_send_lag_ms | 130 / 137 | 130 | 2.1 | 2.2 | 2 to 2 | 0.4 | 2.9 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | audible_ms | 129 / 137 | 129 | 2022.5 | 2033.6 | 1970 to 2095 | 357.3 | 2689.3 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | first_pcm_ms | 129 / 137 | 129 | 1865.7 | 1891.9 | 1832 to 1949 | 337.8 | 2603.3 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | quiet_start_ms | 129 / 137 | 129 | 130.0 | 141.7 | 121 to 163 | 120.3 | 340.0 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | turn_end_ms | 129 / 137 | 129 | 1019.0 | 908.8 | 774 to 1029 | 722.0 | 1461.4 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | vad_stop_ms | 129 / 137 | 129 | 641.1 | 634.4 | 630 to 638 | 24.3 | 681.4 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | max_send_lag_ms | 129 / 137 | 129 | 2.1 | 2.2 | 2 to 2 | 0.3 | 2.9 |
| Voice Pipes | audible_ms | 124 / 137 | 124 | 1841.1 | 1892.2 | 1840 to 1942 | 283.9 | 2375.9 |
| Voice Pipes | first_pcm_ms | 124 / 137 | 124 | 1727.1 | 1754.2 | 1707 to 1802 | 270.1 | 2261.5 |
| Voice Pipes | quiet_start_ms | 124 / 137 | 124 | 130.0 | 138.0 | 120 to 156 | 104.2 | 310.0 |
| Voice Pipes | turn_end_ms | 124 / 137 | 124 | 833.8 | 892.4 | 869 to 916 | 135.0 | 1131.2 |
| Voice Pipes | max_send_lag_ms | 124 / 137 | 124 | 2.1 | 2.1 | 2 to 2 | 0.3 | 2.7 |

P95 requires 100 ok turns; the mean interval resamples whole clips and requires 20 distinct clips.

## Turn outcomes

| Framework | ok | ok 95% CI | Fragment | Premature | Error | Pre-boundary PCM | Committed before the end | Committed more than once | ok with onset within 2 s / attempted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.1 (control) | 129 | 88.9% to 97.0% | 1 | 6 | 1 | 6 | 54 | 47 | 85 / 137 |
| LiveKit Agents 1.9.5 | 130 | 89.8% to 97.5% | 1 | 5 | 1 | 6 | 58 | 51 | 82 / 137 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | 129 | 88.9% to 97.0% | 1 | 6 | 1 | 6 | 54 | 68 | 59 / 137 |
| Voice Pipes | 124 | 84.4% to 94.4% | 3 | 8 | 2 | 8 | 62 | 55 | 83 / 137 |

## Paired differences in audible onset

A minus B in ms on clips where both had ok turns (negative: A is faster). Intervals resample clips (2,000 draws, seeded) and require 10 shared clips.

| A | B | Shared clips | Median diff | Median 95% CI | Mean diff | Mean 95% CI |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.1 (control) | LiveKit Agents 1.9.5 | 129 | 4.9 | -6 to 27 | 3.6 | -20 to 25 |
| LiveKit Agents 1.9.1 (control) | LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | 129 | -39.0 | -69 to 0 | -86.6 | -134 to -41 |
| LiveKit Agents 1.9.1 (control) | Voice Pipes | 124 | 9.6 | -29 to 46 | 44.0 | -6 to 98 |
| LiveKit Agents 1.9.5 | LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | 129 | -37.0 | -58 to 1 | -90.3 | -135 to -44 |
| LiveKit Agents 1.9.5 | Voice Pipes | 124 | -12.8 | -48 to 35 | 39.2 | -11 to 94 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | Voice Pipes | 124 | 66.4 | 10 to 134 | 124.7 | 69 to 184 |

## Question heard (70% of words)

Share of measured turns whose concatenated transcript events cover at least 70% of the reference words (integers spelled out on both sides). Word edits compare the same concatenation with the reference.

| Framework | Question heard (70% of words) | Rate | Word edits / reference words | Word error rate |
| --- | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.1 (control) | 132 / 137 | 96% | 281 / 3465 | 8% |
| LiveKit Agents 1.9.5 | 133 / 137 | 97% | 274 / 3465 | 8% |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | 132 / 137 | 96% | 281 / 3465 | 8% |
| Voice Pipes | 129 / 137 | 94% | 312 / 3465 | 9% |

## Footprint

Memory and CPU come from `docker stats` samples of the framework container during its blocks. Idle is the sample before its first turn; CPU is the mean over samples taken from the start of the question to the first sound, and over the whole turn including the reply when --full-reply is on (100% = one core). Cold start is the wall time of the first `docker compose up --wait` of the framework service, with shared model services already healthy. The adapter columns show the shared OpenAI Audio adapter for the stacks that use it; it stays up across those stacks, so its memory includes their combined history.

| Framework | Image MiB | Cold start s | Idle MiB | Peak MiB | CPU % in turns | CPU % with reply | Adapter idle MiB | Adapter peak MiB | Adapter CPU % in turns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | 283 | 3.8 | 144 | 193 | 5.2 | 5.6 | 51 | 62 | 1.6 |
| LiveKit Agents 1.9.5 | 283 | 3.8 | 144 | 195 | 5.3 | 5.7 | 50 | 63 | 1.6 |
| LiveKit Agents 1.9.1 (control) | 283 | 3.8 | 143 | 189 | 5.3 | 5.7 | 50 | 62 | 1.5 |
| Voice Pipes | 60 | 1.8 | 45 | 82 | 1.6 | 1.7 | — | — | — |

Shared model services, sampled across the whole run and excluded from the framework rows:

| Service | Image MiB | Peak MiB | Mean CPU % |
| --- | ---: | ---: | ---: |
| stt | 536 | 1338 | 7.4 |
| llm | 292 | 1378 | 23.3 |
| tts | 361 | 924 | 23.5 |
