# Voice framework benchmark

A turn is **ok** when audible reply onset follows the speech boundary and the transcript events captured before the onset contain at least 70% of the reference words. **Fragment** turns replied after the boundary to an incomplete question; **premature** turns were audible before the boundary; **error** covers no audible reply and other failures. Latencies are in milliseconds over ok turns only.

| Framework | Metric | ok / attempted | Unique ok clips | p50 | Mean | Mean 95% CI | SD | p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.1 (control) | audible_ms | 185 / 186 | 185 | 1940.9 | 1956.4 | 1907 to 2005 | 333.1 | 2553.6 |
| LiveKit Agents 1.9.1 (control) | first_pcm_ms | 185 / 186 | 185 | 1756.2 | 1737.4 | 1620 to 1816 | 670.9 | 2402.4 |
| LiveKit Agents 1.9.1 (control) | quiet_start_ms | 185 / 186 | 185 | 160.0 | 218.9 | 167 to 316 | 594.5 | 310.0 |
| LiveKit Agents 1.9.1 (control) | turn_end_ms | 185 / 186 | 185 | 1001.8 | 1016.5 | 986 to 1046 | 207.0 | 1342.4 |
| LiveKit Agents 1.9.1 (control) | vad_stop_ms | 185 / 186 | 185 | 582.0 | 566.2 | 556 to 576 | 69.2 | 622.7 |
| LiveKit Agents 1.9.1 (control) | max_send_lag_ms | 185 / 186 | 185 | 2.1 | 2.2 | 2 to 2 | 0.4 | 3.4 |
| LiveKit Agents 1.9.5 | audible_ms | 184 / 186 | 184 | 1918.9 | 1965.7 | 1916 to 2017 | 345.4 | 2565.0 |
| LiveKit Agents 1.9.5 | first_pcm_ms | 184 / 186 | 184 | 1753.2 | 1780.1 | 1732 to 1833 | 336.4 | 2388.3 |
| LiveKit Agents 1.9.5 | quiet_start_ms | 184 / 186 | 184 | 180.0 | 185.6 | 173 to 198 | 84.2 | 340.0 |
| LiveKit Agents 1.9.5 | turn_end_ms | 184 / 186 | 184 | 1009.2 | 1016.6 | 987 to 1048 | 209.3 | 1327.6 |
| LiveKit Agents 1.9.5 | vad_stop_ms | 184 / 186 | 184 | 582.1 | 565.9 | 556 to 575 | 69.2 | 622.7 |
| LiveKit Agents 1.9.5 | max_send_lag_ms | 184 / 186 | 184 | 2.1 | 2.2 | 2 to 2 | 0.6 | 3.0 |
| LiveKit Agents 1.9.5 (early start, 60 s limit) | audible_ms | 185 / 186 | 185 | 1868.4 | 1917.4 | 1863 to 1973 | 365.5 | 2610.0 |
| LiveKit Agents 1.9.5 (early start, 60 s limit) | first_pcm_ms | 185 / 186 | 185 | 1691.1 | 1700.9 | 1584 to 1786 | 682.9 | 2407.3 |
| LiveKit Agents 1.9.5 (early start, 60 s limit) | quiet_start_ms | 185 / 186 | 185 | 160.0 | 216.5 | 164 to 315 | 595.4 | 320.0 |
| LiveKit Agents 1.9.5 (early start, 60 s limit) | turn_end_ms | 185 / 186 | 185 | 1010.4 | 1022.8 | 992 to 1053 | 214.9 | 1366.1 |
| LiveKit Agents 1.9.5 (early start, 60 s limit) | vad_stop_ms | 185 / 186 | 185 | 582.1 | 566.2 | 556 to 576 | 69.2 | 622.5 |
| LiveKit Agents 1.9.5 (early start, 60 s limit) | max_send_lag_ms | 185 / 186 | 185 | 2.1 | 2.2 | 2 to 2 | 0.5 | 3.3 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | audible_ms | 182 / 186 | 182 | 2182.6 | 2171.0 | 2124 to 2219 | 336.0 | 2669.1 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | first_pcm_ms | 182 / 186 | 182 | 1948.9 | 1963.9 | 1916 to 2011 | 329.7 | 2477.4 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | quiet_start_ms | 182 / 186 | 182 | 165.0 | 207.0 | 181 to 241 | 203.0 | 350.0 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | turn_end_ms | 182 / 186 | 182 | 1278.9 | 1265.0 | 1232 to 1297 | 231.6 | 1610.9 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | vad_stop_ms | 182 / 186 | 182 | 582.0 | 567.3 | 558 to 577 | 67.9 | 622.6 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | max_send_lag_ms | 182 / 186 | 182 | 2.1 | 2.2 | 2 to 2 | 0.7 | 3.1 |
| Voice Pipes | audible_ms | 183 / 186 | 183 | 1930.4 | 1951.7 | 1903 to 2002 | 348.7 | 2527.8 |
| Voice Pipes | first_pcm_ms | 183 / 186 | 183 | 1754.8 | 1722.3 | 1599 to 1806 | 710.6 | 2360.5 |
| Voice Pipes | quiet_start_ms | 183 / 186 | 183 | 170.0 | 229.4 | 175 to 329 | 621.5 | 330.0 |
| Voice Pipes | turn_end_ms | 183 / 186 | 183 | 961.0 | 983.4 | 952 to 1015 | 222.6 | 1341.2 |
| Voice Pipes | max_send_lag_ms | 183 / 186 | 183 | 2.1 | 2.2 | 2 to 2 | 0.6 | 3.1 |

P95 requires 100 ok turns; the mean interval resamples whole clips and requires 20 distinct clips.

## Turn outcomes

| Framework | ok | ok 95% CI | Fragment | Premature | Error | Pre-boundary PCM | Committed before the end | Committed more than once | ok with onset within 2 s / attempted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.1 (control) | 185 | 97.0% to 99.9% | 1 | 0 | 0 | 1 | 16 | 16 | 105 / 186 |
| LiveKit Agents 1.9.5 | 184 | 96.2% to 99.7% | 1 | 1 | 0 | 1 | 17 | 17 | 106 / 186 |
| LiveKit Agents 1.9.5 (early start, 60 s limit) | 185 | 97.0% to 99.9% | 1 | 0 | 0 | 1 | 17 | 17 | 111 / 186 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | 182 | 94.6% to 99.2% | 3 | 1 | 0 | 1 | 29 | 81 | 54 / 186 |
| Voice Pipes | 183 | 95.4% to 99.4% | 1 | 2 | 0 | 3 | 25 | 25 | 103 / 186 |

## Early start

From LiveKit's state when it ended the turn, for the last commit before the reply was heard. Waiting: an early reply had been started and was still pending. Used: LiveKit took that reply instead of generating a new one. An early reply that was started and cancelled before the turn ended is not counted. In brackets: the same counts over ok turns, the ones the reply times come from.

| Framework | Turns reported / attempted | Early reply waiting | Early reply used | Turns with several commits |
| --- | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.5 (early start, 60 s limit) | 186 / 186 (185 ok) | 168 (167) | 168 (167) | 17 |

## Paired differences in audible onset

A minus B in ms on clips where both had ok turns (negative: A is faster). Intervals resample clips (2,000 draws, seeded) and require 10 shared clips.

| A | B | Shared clips | Median diff | Median 95% CI | Mean diff | Mean 95% CI |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.1 (control) | LiveKit Agents 1.9.5 | 184 | -3.1 | -18 to 14 | -9.8 | -28 to 7 |
| LiveKit Agents 1.9.1 (control) | LiveKit Agents 1.9.5 (early start, 60 s limit) | 185 | 34.3 | 11 to 50 | 39.0 | 19 to 60 |
| LiveKit Agents 1.9.1 (control) | LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | 182 | -127.9 | -190 to -71 | -214.4 | -256 to -174 |
| LiveKit Agents 1.9.1 (control) | Voice Pipes | 182 | -0.7 | -25 to 17 | 7.3 | -23 to 37 |
| LiveKit Agents 1.9.5 | LiveKit Agents 1.9.5 (early start, 60 s limit) | 184 | 41.0 | 29 to 56 | 49.2 | 29 to 69 |
| LiveKit Agents 1.9.5 | LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | 182 | -110.5 | -194 to -57 | -206.5 | -251 to -165 |
| LiveKit Agents 1.9.5 | Voice Pipes | 182 | -5.4 | -41 to 28 | 16.5 | -19 to 50 |
| LiveKit Agents 1.9.5 (early start, 60 s limit) | LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | 182 | -123.7 | -217 to -77 | -253.9 | -305 to -204 |
| LiveKit Agents 1.9.5 (early start, 60 s limit) | Voice Pipes | 182 | -50.3 | -76 to -6 | -30.7 | -65 to 3 |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | Voice Pipes | 180 | 154.4 | 89 to 217 | 217.5 | 169 to 270 |

## Question heard (70% of words)

Share of measured turns whose concatenated transcript events cover at least 70% of the reference words (integers spelled out on both sides). Word edits compare the same concatenation with the reference.

| Framework | Question heard (70% of words) | Rate | Word edits / reference words | Word error rate |
| --- | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.1 (control) | 185 / 186 | 99% | 675 / 6031 | 11% |
| LiveKit Agents 1.9.5 | 184 / 186 | 99% | 692 / 6031 | 11% |
| LiveKit Agents 1.9.5 (early start, 60 s limit) | 185 / 186 | 99% | 675 / 6031 | 11% |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | 182 / 186 | 98% | 745 / 6031 | 12% |
| Voice Pipes | 183 / 186 | 98% | 704 / 6031 | 12% |

## Footprint

Memory and CPU come from `docker stats` samples of the framework container during its blocks. Idle is the sample before its first turn; CPU is the mean over samples taken from the start of the question to the first sound, and over the whole turn including the reply when --full-reply is on (100% = one core). Cold start is the wall time of the first `docker compose up --wait` of the framework service, with shared model services already healthy. The adapter columns show the shared OpenAI Audio adapter for the stacks that use it; it stays up across those stacks, so its memory includes their combined history.

| Framework | Image MiB | Cold start s | Idle MiB | Peak MiB | CPU % in turns | CPU % with reply | Adapter idle MiB | Adapter peak MiB | Adapter CPU % in turns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.5 (LiveKit's VAD turn detection, matched delay) | 283 | 3.9 | 144 | 201 | 5.2 | 5.4 | 51 | 62 | 1.5 |
| LiveKit Agents 1.9.5 | 283 | 3.9 | 144 | 197 | 5.2 | 5.4 | 51 | 64 | 1.5 |
| LiveKit Agents 1.9.1 (control) | 283 | 3.8 | 143 | 203 | 5.2 | 5.5 | 51 | 64 | 1.6 |
| LiveKit Agents 1.9.5 (early start, 60 s limit) | 283 | 3.9 | 144 | 200 | 5.2 | 5.5 | 51 | 63 | 1.5 |
| Voice Pipes | 60 | 1.8 | 45 | 79 | 1.6 | 1.7 | — | — | — |

Shared model services, sampled across the whole run and excluded from the framework rows:

| Service | Image MiB | Peak MiB | Mean CPU % |
| --- | ---: | ---: | ---: |
| stt | 536 | 1485 | 8.0 |
| llm | 292 | 1406 | 15.6 |
| tts | 361 | 831 | 13.9 |
