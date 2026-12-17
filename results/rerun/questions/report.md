# Voice framework benchmark

A turn is **ok** when audible reply onset follows the speech boundary and the transcript events captured before the onset contain at least 70% of the reference words. **Fragment** turns replied after the boundary to an incomplete question; **premature** turns were audible before the boundary; **error** covers no audible reply and other failures. Latencies are in milliseconds over ok turns only.

| Framework | Metric | ok / attempted | Unique ok clips | p50 | Mean | Mean 95% CI | SD | p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | audible_ms | 181 / 186 | 181 | 2329.5 | 2396.1 | 2329 to 2463 | 466.0 | 3226.7 |
| Hugging Face Speech-to-Speech | first_pcm_ms | 181 / 186 | 181 | 2169.8 | 2223.3 | 2158 to 2290 | 452.3 | 2992.0 |
| Hugging Face Speech-to-Speech | quiet_start_ms | 181 / 186 | 181 | 160.0 | 172.8 | 162 to 184 | 73.4 | 290.0 |
| Hugging Face Speech-to-Speech | turn_end_ms | 181 / 186 | 181 | 2010.2 | 2069.7 | 2005 to 2136 | 448.5 | 2821.7 |
| Hugging Face Speech-to-Speech | vad_stop_ms | 181 / 186 | 181 | 2010.1 | 2069.5 | 2005 to 2136 | 448.5 | 2821.4 |
| Hugging Face Speech-to-Speech | max_send_lag_ms | 181 / 186 | 181 | 2.1 | 2.2 | 2 to 2 | 0.4 | 3.0 |
| Pipecat | audible_ms | 186 / 186 | 186 | 2183.3 | 2193.6 | 2144 to 2244 | 355.1 | 2832.0 |
| Pipecat | first_pcm_ms | 186 / 186 | 186 | 2000.5 | 2011.9 | 1965 to 2060 | 338.5 | 2656.6 |
| Pipecat | quiet_start_ms | 186 / 186 | 186 | 180.0 | 181.8 | 170 to 194 | 83.0 | 310.0 |
| Pipecat | turn_end_ms | 186 / 186 | 186 | 1021.7 | 1044.8 | 1013 to 1077 | 227.6 | 1379.1 |
| Pipecat | vad_stop_ms | 186 / 186 | 186 | 582.1 | 576.2 | 566 to 587 | 75.6 | 661.4 |
| Pipecat | max_send_lag_ms | 186 / 186 | 186 | 2.1 | 2.2 | 2 to 2 | 0.4 | 3.3 |
| LiveKit Agents | audible_ms | 185 / 186 | 185 | 1920.5 | 1974.4 | 1926 to 2023 | 346.0 | 2613.0 |
| LiveKit Agents | first_pcm_ms | 185 / 186 | 185 | 1764.3 | 1754.0 | 1635 to 1836 | 679.4 | 2427.2 |
| LiveKit Agents | quiet_start_ms | 185 / 186 | 185 | 160.0 | 220.4 | 169 to 317 | 591.0 | 320.0 |
| LiveKit Agents | turn_end_ms | 185 / 186 | 185 | 1013.9 | 1025.6 | 995 to 1057 | 213.6 | 1391.6 |
| LiveKit Agents | vad_stop_ms | 185 / 186 | 185 | 582.0 | 566.1 | 556 to 576 | 69.2 | 622.8 |
| LiveKit Agents | max_send_lag_ms | 185 / 186 | 185 | 2.1 | 2.2 | 2 to 2 | 0.3 | 2.8 |
| LiveKit Agents (early start, matched endpointing) | audible_ms | 184 / 186 | 184 | 1906.8 | 1913.4 | 1864 to 1967 | 356.5 | 2540.8 |
| LiveKit Agents (early start, matched endpointing) | first_pcm_ms | 184 / 186 | 184 | 1728.8 | 1742.6 | 1693 to 1797 | 354.2 | 2374.1 |
| LiveKit Agents (early start, matched endpointing) | quiet_start_ms | 184 / 186 | 184 | 160.0 | 170.7 | 160 to 181 | 77.4 | 310.0 |
| LiveKit Agents (early start, matched endpointing) | turn_end_ms | 184 / 186 | 184 | 1013.7 | 1021.6 | 991 to 1053 | 212.3 | 1352.2 |
| LiveKit Agents (early start, matched endpointing) | vad_stop_ms | 184 / 186 | 184 | 582.0 | 566.0 | 556 to 575 | 69.2 | 623.1 |
| LiveKit Agents (early start, matched endpointing) | max_send_lag_ms | 184 / 186 | 184 | 2.1 | 2.1 | 2 to 2 | 0.3 | 2.7 |
| Voice Pipes | audible_ms | 183 / 186 | 183 | 1928.7 | 1950.0 | 1902 to 1999 | 342.1 | 2487.3 |
| Voice Pipes | first_pcm_ms | 183 / 186 | 183 | 1757.8 | 1723.6 | 1602 to 1806 | 709.3 | 2328.8 |
| Voice Pipes | quiet_start_ms | 183 / 186 | 183 | 160.0 | 226.4 | 172 to 326 | 624.7 | 330.0 |
| Voice Pipes | turn_end_ms | 183 / 186 | 183 | 961.6 | 975.2 | 944 to 1005 | 211.6 | 1280.4 |
| Voice Pipes | max_send_lag_ms | 183 / 186 | 183 | 2.1 | 2.2 | 2 to 2 | 0.5 | 3.2 |

P95 requires 100 ok turns; the mean interval resamples whole clips and requires 20 distinct clips.

## Turn outcomes

| Framework | ok | ok 95% CI | Fragment | Premature | Error | Pre-boundary PCM | Committed before the end | Committed more than once | ok with onset within 2 s / attempted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | 181 | 93.9% to 98.8% | 4 | 0 | 1 | 0 | 6 | 6 | 39 / 186 |
| Pipecat | 186 | 98.0% to 100.0% | 0 | 0 | 0 | 0 | 17 | 17 | 64 / 186 |
| LiveKit Agents | 185 | 97.0% to 99.9% | 1 | 0 | 0 | 1 | 17 | 17 | 107 / 186 |
| LiveKit Agents (early start, matched endpointing) | 184 | 96.2% to 99.7% | 1 | 1 | 0 | 1 | 14 | 14 | 114 / 186 |
| Voice Pipes | 183 | 95.4% to 99.4% | 1 | 2 | 0 | 3 | 24 | 24 | 105 / 186 |

## Paired differences in audible onset

A minus B in ms on clips where both had ok turns (negative: A is faster). Intervals resample clips (2,000 draws, seeded) and require 10 shared clips.

| A | B | Shared clips | Median diff | Median 95% CI | Mean diff | Mean 95% CI |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | Pipecat | 181 | 127.1 | 42 to 270 | 200.0 | 134 to 268 |
| Hugging Face Speech-to-Speech | LiveKit Agents | 181 | 364.5 | 274 to 479 | 418.6 | 355 to 483 |
| Hugging Face Speech-to-Speech | LiveKit Agents (early start, matched endpointing) | 181 | 388.1 | 308 to 537 | 480.0 | 410 to 551 |
| Hugging Face Speech-to-Speech | Voice Pipes | 179 | 365.7 | 262 to 477 | 439.9 | 375 to 505 |
| Pipecat | LiveKit Agents | 185 | 226.5 | 201 to 249 | 218.6 | 192 to 245 |
| Pipecat | LiveKit Agents (early start, matched endpointing) | 184 | 271.0 | 254 to 294 | 279.9 | 252 to 306 |
| Pipecat | Voice Pipes | 183 | 241.9 | 223 to 277 | 247.5 | 215 to 283 |
| LiveKit Agents | LiveKit Agents (early start, matched endpointing) | 184 | 46.6 | 31 to 74 | 61.2 | 41 to 81 |
| LiveKit Agents | Voice Pipes | 182 | 22.7 | -15 to 39 | 28.9 | -0 to 59 |
| LiveKit Agents (early start, matched endpointing) | Voice Pipes | 182 | -40.8 | -81 to -17 | -32.3 | -64 to 1 |

## Question heard (70% of words)

Share of measured turns whose concatenated transcript events cover at least 70% of the reference words (integers spelled out on both sides). Word edits compare the same concatenation with the reference.

| Framework | Question heard (70% of words) | Rate | Word edits / reference words | Word error rate |
| --- | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | 181 / 186 | 97% | 753 / 6031 | 12% |
| Pipecat | 186 / 186 | 100% | 715 / 6031 | 12% |
| LiveKit Agents | 185 / 186 | 99% | 675 / 6031 | 11% |
| LiveKit Agents (early start, matched endpointing) | 184 / 186 | 99% | 692 / 6031 | 11% |
| Voice Pipes | 183 / 186 | 98% | 704 / 6031 | 12% |

## Footprint

Memory and CPU come from `docker stats` samples of the framework container during its blocks. Idle is the sample before its first turn; CPU is the mean over samples taken from the start of the question to the first sound, and over the whole turn including the reply when --full-reply is on (100% = one core). Cold start is the wall time of the first `docker compose up --wait` of the framework service, with shared model services already healthy. The adapter columns show the shared OpenAI Audio adapter for the stacks that use it; it stays up across those stacks, so its memory includes their combined history.

| Framework | Image MiB | Cold start s | Idle MiB | Peak MiB | CPU % in turns | CPU % with reply | Adapter idle MiB | Adapter peak MiB | Adapter CPU % in turns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents (early start, matched endpointing) | 283 | 3.9 | 143 | 199 | 5.3 | 5.5 | 52 | 62 | 1.6 |
| Pipecat | 141 | 3.3 | 96 | 236 | 5.6 | 5.9 | 52 | 61 | 1.5 |
| Hugging Face Speech-to-Speech | 775 | 17.8 | 1560 | 1624 | 5.6 | 5.5 | 52 | 64 | 1.9 |
| LiveKit Agents | 283 | 3.9 | 143 | 198 | 5.2 | 5.5 | 52 | 62 | 1.6 |
| Voice Pipes | 60 | 1.9 | 45 | 79 | 1.7 | 1.7 | — | — | — |

Shared model services, sampled across the whole run and excluded from the framework rows:

| Service | Image MiB | Peak MiB | Mean CPU % |
| --- | ---: | ---: | ---: |
| stt | 536 | 1534 | 20.9 |
| llm | 292 | 1470 | 16.0 |
| tts | 361 | 856 | 13.5 |
