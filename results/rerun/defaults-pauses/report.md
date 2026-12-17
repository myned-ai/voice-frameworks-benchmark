# Voice framework benchmark

A turn is **ok** when audible reply onset follows the speech boundary and the transcript events captured before the onset contain at least 70% of the reference words. **Fragment** turns replied after the boundary to an incomplete question; **premature** turns were audible before the boundary; **error** covers no audible reply and other failures. Latencies are in milliseconds over ok turns only.

| Framework | Metric | ok / attempted | Unique ok clips | p50 | Mean | Mean 95% CI | SD | p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| HF Speech-to-Speech defaults | audible_ms | 133 / 137 | 133 | 2403.7 | 2377.5 | 2306 to 2448 | 426.3 | 3031.2 |
| HF Speech-to-Speech defaults | first_pcm_ms | 133 / 137 | 133 | 2177.7 | 2198.8 | 2130 to 2267 | 413.6 | 2845.8 |
| HF Speech-to-Speech defaults | quiet_start_ms | 133 / 137 | 133 | 190.0 | 178.6 | 158 to 200 | 122.7 | 390.0 |
| HF Speech-to-Speech defaults | turn_end_ms | 133 / 137 | 133 | 2102.4 | 2077.0 | 2009 to 2143 | 403.1 | 2692.6 |
| HF Speech-to-Speech defaults | vad_stop_ms | 133 / 137 | 133 | 2102.4 | 2076.8 | 2009 to 2143 | 403.1 | 2692.5 |
| HF Speech-to-Speech defaults | max_send_lag_ms | 133 / 137 | 133 | 2.1 | 2.2 | 2 to 2 | 0.4 | 3.3 |
| Pipecat defaults | audible_ms | 124 / 137 | 124 | 4092.8 | 3110.8 | 2866 to 3365 | 1465.5 | 4600.5 |
| Pipecat defaults | first_pcm_ms | 124 / 137 | 124 | 3901.7 | 2887.3 | 2581 to 3184 | 1695.0 | 4436.1 |
| Pipecat defaults | quiet_start_ms | 124 / 137 | 124 | 140.0 | 223.5 | 139 to 369 | 686.0 | 350.0 |
| Pipecat defaults | turn_end_ms | 124 / 137 | 124 | 3181.1 | 2000.4 | 1759 to 2243 | 1394.2 | 3222.4 |
| Pipecat defaults | vad_stop_ms | 124 / 137 | 124 | 181.6 | 188.9 | 178 to 196 | 51.7 | 241.7 |
| Pipecat defaults | max_send_lag_ms | 124 / 137 | 124 | 2.1 | 2.3 | 2 to 2 | 0.5 | 3.5 |
| LiveKit Agents defaults | audible_ms | 113 / 137 | 113 | 1338.4 | 1397.9 | 1309 to 1492 | 498.5 | 2423.2 |
| LiveKit Agents defaults | first_pcm_ms | 113 / 137 | 113 | 1177.7 | 1245.2 | 1161 to 1336 | 480.5 | 2243.2 |
| LiveKit Agents defaults | quiet_start_ms | 113 / 137 | 113 | 140.0 | 152.7 | 130 to 176 | 125.7 | 340.8 |
| LiveKit Agents defaults | turn_end_ms | 113 / 137 | 113 | 653.7 | 649.3 | 560 to 742 | 504.7 | 859.1 |
| LiveKit Agents defaults | vad_stop_ms | 113 / 137 | 113 | 261.0 | 260.5 | 256 to 265 | 27.0 | 320.5 |
| LiveKit Agents defaults | max_send_lag_ms | 113 / 137 | 113 | 2.1 | 2.3 | 2 to 2 | 0.6 | 3.7 |
| Voice Pipes defaults + early cancel | audible_ms | 124 / 137 | 124 | 2276.6 | 2110.9 | 2018 to 2202 | 528.8 | 2766.7 |
| Voice Pipes defaults + early cancel | first_pcm_ms | 124 / 137 | 124 | 2214.9 | 1961.7 | 1848 to 2066 | 618.7 | 2631.9 |
| Voice Pipes defaults + early cancel | quiet_start_ms | 124 / 137 | 124 | 130.0 | 149.2 | 110 to 212 | 300.5 | 320.0 |
| Voice Pipes defaults + early cancel | turn_end_ms | 124 / 137 | 124 | 1526.0 | 1184.5 | 1099 to 1269 | 475.1 | 1601.5 |
| Voice Pipes defaults + early cancel | max_send_lag_ms | 124 / 137 | 124 | 2.1 | 2.2 | 2 to 2 | 0.5 | 3.2 |

P95 requires 100 ok turns; the mean interval resamples whole clips and requires 20 distinct clips.

## Turn outcomes

| Framework | ok | ok 95% CI | Fragment | Premature | Error | Pre-boundary PCM | Committed before the end | Committed more than once | ok with onset within 2 s / attempted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| HF Speech-to-Speech defaults | 133 | 92.7% to 98.9% | 0 | 4 | 0 | 4 | 4 | 3 | 19 / 137 |
| Pipecat defaults | 124 | 84.4% to 94.4% | 3 | 10 | 0 | 13 | 70 | 70 | 51 / 137 |
| LiveKit Agents defaults | 113 | 75.3% to 87.9% | 16 | 8 | 0 | 8 | 36 | 77 | 106 / 137 |
| Voice Pipes defaults + early cancel | 124 | 84.4% to 94.4% | 9 | 3 | 1 | 5 | 27 | 25 | 48 / 137 |

## Paired differences in audible onset

A minus B in ms on clips where both had ok turns (negative: A is faster). Intervals resample clips (2,000 draws, seeded) and require 10 shared clips.

| A | B | Shared clips | Median diff | Median 95% CI | Mean diff | Mean 95% CI |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| HF Speech-to-Speech defaults | Pipecat defaults | 123 | -1479.0 | -1676 to -313 | -747.6 | -985 to -493 |
| HF Speech-to-Speech defaults | LiveKit Agents defaults | 112 | 1037.1 | 953 to 1165 | 980.3 | 856 to 1100 |
| HF Speech-to-Speech defaults | Voice Pipes defaults + early cancel | 122 | 170.6 | 52 to 305 | 262.8 | 176 to 365 |
| Pipecat defaults | LiveKit Agents defaults | 107 | 2297.6 | 1280 to 2824 | 1717.4 | 1441 to 2011 |
| Pipecat defaults | Voice Pipes defaults + early cancel | 115 | 1617.4 | 736 to 1738 | 1012.1 | 790 to 1239 |
| LiveKit Agents defaults | Voice Pipes defaults + early cancel | 108 | -947.5 | -1040 to -670 | -735.0 | -860 to -607 |

## Question heard (70% of words)

Share of measured turns whose concatenated transcript events cover at least 70% of the reference words (integers spelled out on both sides). Word edits compare the same concatenation with the reference.

| Framework | Question heard (70% of words) | Rate | Word edits / reference words | Word error rate |
| --- | ---: | ---: | ---: | ---: |
| HF Speech-to-Speech defaults | 135 / 137 | 99% | 205 / 3465 | 6% |
| Pipecat defaults | 129 / 137 | 94% | 331 / 3465 | 10% |
| LiveKit Agents defaults | 118 / 137 | 86% | 492 / 3465 | 14% |
| Voice Pipes defaults + early cancel | 126 / 137 | 92% | 347 / 3465 | 10% |

## Footprint

Memory and CPU come from `docker stats` samples of the framework container during its blocks. Idle is the sample before its first turn; CPU is the mean over samples taken from the start of the question to the first sound, and over the whole turn including the reply when --full-reply is on (100% = one core). Cold start is the wall time of the first `docker compose up --wait` of the framework service, with shared model services already healthy. The adapter columns show the shared OpenAI Audio adapter for the stacks that use it; it stays up across those stacks, so its memory includes their combined history.

| Framework | Image MiB | Cold start s | Idle MiB | Peak MiB | CPU % in turns | CPU % with reply | Adapter idle MiB | Adapter peak MiB | Adapter CPU % in turns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents defaults | 283 | 3.8 | 135 | 525 | 12.2 | 10.3 | 50 | 61 | 1.7 |
| Pipecat defaults | 141 | 3.3 | 96 | 602 | 13.9 | 11.7 | 50 | 61 | 1.7 |
| HF Speech-to-Speech defaults | 775 | 18.3 | 1613 | 1694 | 7.2 | 6.5 | 51 | 62 | 1.8 |
| Voice Pipes defaults + early cancel | 60 | 1.8 | 45 | 175 | 2.7 | 2.6 | — | — | — |

Shared model services, sampled across the whole run and excluded from the framework rows:

| Service | Image MiB | Peak MiB | Mean CPU % |
| --- | ---: | ---: | ---: |
| stt | 536 | 1276 | 17.7 |
| llm | 292 | 1463 | 26.1 |
| tts | 361 | 936 | 23.6 |
