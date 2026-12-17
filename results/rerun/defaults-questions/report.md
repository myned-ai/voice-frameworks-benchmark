# Voice framework benchmark

A turn is **ok** when audible reply onset follows the speech boundary and the transcript events captured before the onset contain at least 70% of the reference words. **Fragment** turns replied after the boundary to an incomplete question; **premature** turns were audible before the boundary; **error** covers no audible reply and other failures. Latencies are in milliseconds over ok turns only.

| Framework | Metric | ok / attempted | Unique ok clips | p50 | Mean | Mean 95% CI | SD | p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| HF Speech-to-Speech defaults | audible_ms | 185 / 186 | 185 | 2114.8 | 2096.0 | 2012 to 2179 | 601.2 | 3116.2 |
| HF Speech-to-Speech defaults | first_pcm_ms | 185 / 186 | 185 | 1899.4 | 1904.2 | 1822 to 1988 | 593.5 | 2869.6 |
| HF Speech-to-Speech defaults | quiet_start_ms | 185 / 186 | 185 | 190.0 | 191.8 | 180 to 204 | 79.1 | 320.0 |
| HF Speech-to-Speech defaults | turn_end_ms | 185 / 186 | 185 | 1739.7 | 1771.6 | 1690 to 1856 | 594.9 | 2718.2 |
| HF Speech-to-Speech defaults | vad_stop_ms | 185 / 186 | 185 | 1739.6 | 1771.5 | 1690 to 1855 | 594.9 | 2717.9 |
| HF Speech-to-Speech defaults | max_send_lag_ms | 185 / 186 | 185 | 2.1 | 2.2 | 2 to 2 | 0.4 | 3.1 |
| Pipecat defaults | audible_ms | 180 / 186 | 180 | 1370.0 | 1628.9 | 1510 to 1760 | 856.3 | 4094.9 |
| Pipecat defaults | first_pcm_ms | 180 / 186 | 180 | 1157.5 | 1339.4 | 1169 to 1503 | 1127.3 | 3934.9 |
| Pipecat defaults | quiet_start_ms | 180 / 186 | 180 | 170.0 | 289.5 | 201 to 411 | 723.2 | 350.0 |
| Pipecat defaults | turn_end_ms | 180 / 186 | 180 | 349.3 | 588.0 | 469 to 713 | 829.0 | 3161.0 |
| Pipecat defaults | vad_stop_ms | 180 / 186 | 180 | 161.3 | 139.1 | 128 to 149 | 74.3 | 202.1 |
| Pipecat defaults | max_send_lag_ms | 180 / 186 | 180 | 2.1 | 2.2 | 2 to 2 | 0.4 | 3.1 |
| LiveKit Agents defaults | audible_ms | 170 / 186 | 170 | 1301.9 | 1299.8 | 1257 to 1342 | 286.2 | 1797.5 |
| LiveKit Agents defaults | first_pcm_ms | 170 / 186 | 170 | 1082.9 | 1108.1 | 1068 to 1149 | 274.3 | 1617.1 |
| LiveKit Agents defaults | quiet_start_ms | 170 / 186 | 170 | 190.0 | 191.6 | 180 to 204 | 81.3 | 320.0 |
| LiveKit Agents defaults | turn_end_ms | 170 / 186 | 170 | 554.1 | 578.8 | 545 to 613 | 226.4 | 827.2 |
| LiveKit Agents defaults | vad_stop_ms | 170 / 186 | 170 | 241.9 | 222.6 | 212 to 234 | 75.3 | 302.1 |
| LiveKit Agents defaults | max_send_lag_ms | 170 / 186 | 170 | 2.1 | 2.2 | 2 to 2 | 0.4 | 3.1 |
| Voice Pipes defaults + early cancel | audible_ms | 170 / 186 | 170 | 1536.6 | 1635.1 | 1573 to 1700 | 432.5 | 2619.0 |
| Voice Pipes defaults + early cancel | first_pcm_ms | 170 / 186 | 170 | 1338.1 | 1450.5 | 1391 to 1513 | 423.4 | 2452.0 |
| Voice Pipes defaults + early cancel | quiet_start_ms | 170 / 186 | 170 | 170.0 | 184.6 | 172 to 197 | 85.3 | 350.0 |
| Voice Pipes defaults + early cancel | turn_end_ms | 170 / 186 | 170 | 560.4 | 694.6 | 643 to 749 | 354.5 | 1540.6 |
| Voice Pipes defaults + early cancel | max_send_lag_ms | 170 / 186 | 170 | 2.1 | 2.2 | 2 to 2 | 0.5 | 3.1 |

P95 requires 100 ok turns; the mean interval resamples whole clips and requires 20 distinct clips.

## Turn outcomes

| Framework | ok | ok 95% CI | Fragment | Premature | Error | Pre-boundary PCM | Committed before the end | Committed more than once | ok with onset within 2 s / attempted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| HF Speech-to-Speech defaults | 185 | 97.0% to 99.9% | 0 | 1 | 0 | 1 | 1 | 0 | 81 / 186 |
| Pipecat defaults | 180 | 93.1% to 98.5% | 4 | 2 | 0 | 6 | 175 | 175 | 162 / 186 |
| LiveKit Agents defaults | 170 | 86.5% to 94.6% | 3 | 13 | 0 | 13 | 132 | 162 | 169 / 186 |
| Voice Pipes defaults + early cancel | 170 | 86.5% to 94.6% | 6 | 10 | 0 | 10 | 85 | 85 | 142 / 186 |

## Paired differences in audible onset

A minus B in ms on clips where both had ok turns (negative: A is faster). Intervals resample clips (2,000 draws, seeded) and require 10 shared clips.

| A | B | Shared clips | Median diff | Median 95% CI | Mean diff | Mean 95% CI |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| HF Speech-to-Speech defaults | Pipecat defaults | 180 | 584.5 | 445 to 704 | 469.9 | 334 to 599 |
| HF Speech-to-Speech defaults | LiveKit Agents defaults | 169 | 720.4 | 552 to 806 | 757.3 | 673 to 842 |
| HF Speech-to-Speech defaults | Voice Pipes defaults + early cancel | 170 | 398.5 | 335 to 501 | 482.4 | 393 to 566 |
| Pipecat defaults | LiveKit Agents defaults | 165 | 61.9 | 15 to 125 | 331.7 | 203 to 477 |
| Pipecat defaults | Voice Pipes defaults + early cancel | 166 | -123.0 | -169 to -61 | 11.6 | -97 to 133 |
| LiveKit Agents defaults | Voice Pipes defaults + early cancel | 158 | -234.2 | -275 to -168 | -333.5 | -407 to -264 |

## Question heard (70% of words)

Share of measured turns whose concatenated transcript events cover at least 70% of the reference words (integers spelled out on both sides). Word edits compare the same concatenation with the reference.

| Framework | Question heard (70% of words) | Rate | Word edits / reference words | Word error rate |
| --- | ---: | ---: | ---: | ---: |
| HF Speech-to-Speech defaults | 185 / 186 | 99% | 592 / 6031 | 10% |
| Pipecat defaults | 180 / 186 | 97% | 872 / 6031 | 14% |
| LiveKit Agents defaults | 172 / 186 | 92% | 975 / 6031 | 16% |
| Voice Pipes defaults + early cancel | 170 / 186 | 91% | 897 / 6031 | 15% |

## Footprint

Memory and CPU come from `docker stats` samples of the framework container during its blocks. Idle is the sample before its first turn; CPU is the mean over samples taken from the start of the question to the first sound, and over the whole turn including the reply when --full-reply is on (100% = one core). Cold start is the wall time of the first `docker compose up --wait` of the framework service, with shared model services already healthy. The adapter columns show the shared OpenAI Audio adapter for the stacks that use it; it stays up across those stacks, so its memory includes their combined history.

| Framework | Image MiB | Cold start s | Idle MiB | Peak MiB | CPU % in turns | CPU % with reply | Adapter idle MiB | Adapter peak MiB | Adapter CPU % in turns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents defaults | 283 | 3.8 | 135 | 522 | 11.7 | 10.7 | 50 | 63 | 1.7 |
| Pipecat defaults | 141 | 3.3 | 96 | 714 | 13.5 | 12.3 | 51 | 63 | 1.5 |
| HF Speech-to-Speech defaults | 775 | 18.3 | 1609 | 1690 | 7.2 | 6.8 | 51 | 66 | 2.0 |
| Voice Pipes defaults + early cancel | 60 | 1.8 | 45 | 172 | 2.5 | 2.5 | — | — | — |

Shared model services, sampled across the whole run and excluded from the framework rows:

| Service | Image MiB | Peak MiB | Mean CPU % |
| --- | ---: | ---: | ---: |
| stt | 536 | 1510 | 27.6 |
| llm | 292 | 1540 | 24.2 |
| tts | 361 | 978 | 18.5 |
