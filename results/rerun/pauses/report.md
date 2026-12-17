# Voice framework benchmark

A turn is **ok** when audible reply onset follows the speech boundary and the transcript events captured before the onset contain at least 70% of the reference words. **Fragment** turns replied after the boundary to an incomplete question; **premature** turns were audible before the boundary; **error** covers no audible reply and other failures. Latencies are in milliseconds over ok turns only.

| Framework | Metric | ok / attempted | Unique ok clips | p50 | Mean | Mean 95% CI | SD | p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | audible_ms | 117 / 137 | 117 | 2052.4 | 2119.7 | 2046 to 2191 | 392.7 | 2933.7 |
| Hugging Face Speech-to-Speech | first_pcm_ms | 117 / 137 | 117 | 1905.4 | 1952.3 | 1883 to 2023 | 375.0 | 2638.9 |
| Hugging Face Speech-to-Speech | quiet_start_ms | 117 / 137 | 117 | 160.0 | 167.4 | 145 to 190 | 118.8 | 360.0 |
| Hugging Face Speech-to-Speech | turn_end_ms | 117 / 137 | 117 | 1742.3 | 1795.1 | 1727 to 1864 | 366.3 | 2454.0 |
| Hugging Face Speech-to-Speech | vad_stop_ms | 117 / 137 | 117 | 1742.2 | 1795.0 | 1727 to 1864 | 366.3 | 2453.9 |
| Hugging Face Speech-to-Speech | max_send_lag_ms | 117 / 137 | 117 | 2.1 | 2.2 | 2 to 2 | 0.4 | 2.9 |
| Pipecat | audible_ms | 131 / 137 | 131 | 2124.8 | 2341.7 | 2166 to 2548 | 1139.1 | 6592.8 |
| Pipecat | first_pcm_ms | 131 / 137 | 131 | 1966.8 | 2201.1 | 2021 to 2411 | 1145.0 | 6572.8 |
| Pipecat | quiet_start_ms | 131 / 137 | 131 | 140.0 | 140.6 | 121 to 159 | 109.9 | 310.0 |
| Pipecat | turn_end_ms | 131 / 137 | 131 | 927.9 | 1187.1 | 1018 to 1389 | 1071.0 | 5602.7 |
| Pipecat | vad_stop_ms | 131 / 137 | 131 | 602.1 | 620.1 | 615 to 625 | 30.9 | 681.5 |
| Pipecat | max_send_lag_ms | 131 / 137 | 131 | 2.1 | 2.2 | 2 to 2 | 0.4 | 3.3 |
| LiveKit Agents | audible_ms | 130 / 137 | 130 | 1912.1 | 1958.4 | 1898 to 2018 | 340.2 | 2632.9 |
| LiveKit Agents | first_pcm_ms | 130 / 137 | 130 | 1767.3 | 1814.7 | 1759 to 1871 | 322.7 | 2601.6 |
| LiveKit Agents | quiet_start_ms | 130 / 137 | 130 | 140.0 | 143.7 | 124 to 163 | 111.9 | 330.0 |
| LiveKit Agents | turn_end_ms | 130 / 137 | 130 | 882.1 | 773.0 | 645 to 885 | 696.7 | 1160.6 |
| LiveKit Agents | vad_stop_ms | 130 / 137 | 130 | 641.1 | 634.3 | 630 to 638 | 24.3 | 681.6 |
| LiveKit Agents | max_send_lag_ms | 130 / 137 | 130 | 2.1 | 2.1 | 2 to 2 | 0.2 | 2.8 |
| Voice Pipes | audible_ms | 124 / 137 | 124 | 1851.1 | 1883.9 | 1833 to 1933 | 282.4 | 2377.4 |
| Voice Pipes | first_pcm_ms | 124 / 137 | 124 | 1735.0 | 1696.1 | 1531 to 1802 | 799.8 | 2227.9 |
| Voice Pipes | quiet_start_ms | 124 / 137 | 124 | 120.0 | 187.7 | 108 to 330 | 734.0 | 310.0 |
| Voice Pipes | turn_end_ms | 124 / 137 | 124 | 840.0 | 888.8 | 866 to 912 | 131.1 | 1121.6 |
| Voice Pipes | max_send_lag_ms | 124 / 137 | 124 | 2.1 | 2.2 | 2 to 2 | 0.5 | 3.2 |

P95 requires 100 ok turns; the mean interval resamples whole clips and requires 20 distinct clips.

## Turn outcomes

| Framework | ok | ok 95% CI | Fragment | Premature | Error | Pre-boundary PCM | Committed before the end | Committed more than once | ok with onset within 2 s / attempted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | 117 | 78.5% to 90.3% | 7 | 7 | 6 | 7 | 27 | 27 | 46 / 137 |
| Pipecat | 131 | 90.8% to 98.0% | 5 | 1 | 0 | 1 | 57 | 57 | 50 / 137 |
| LiveKit Agents | 130 | 89.8% to 97.5% | 1 | 5 | 1 | 5 | 55 | 47 | 84 / 137 |
| Voice Pipes | 124 | 84.4% to 94.4% | 3 | 8 | 2 | 9 | 62 | 55 | 80 / 137 |

## Paired differences in audible onset

A minus B in ms on clips where both had ok turns (negative: A is faster). Intervals resample clips (2,000 draws, seeded) and require 10 shared clips.

| A | B | Shared clips | Median diff | Median 95% CI | Mean diff | Mean 95% CI |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | Pipecat | 115 | -25.7 | -126 to 81 | -186.9 | -385 to -5 |
| Hugging Face Speech-to-Speech | LiveKit Agents | 116 | 144.2 | 84 to 241 | 165.3 | 86 to 245 |
| Hugging Face Speech-to-Speech | Voice Pipes | 114 | 195.6 | 153 to 287 | 228.9 | 154 to 308 |
| Pipecat | LiveKit Agents | 127 | 188.8 | 157 to 227 | 354.5 | 214 to 529 |
| Pipecat | Voice Pipes | 122 | 195.7 | 171 to 235 | 443.6 | 272 to 647 |
| LiveKit Agents | Voice Pipes | 124 | 19.1 | -5 to 67 | 62.5 | 15 to 113 |

## Question heard (70% of words)

Share of measured turns whose concatenated transcript events cover at least 70% of the reference words (integers spelled out on both sides). Word edits compare the same concatenation with the reference.

| Framework | Question heard (70% of words) | Rate | Word edits / reference words | Word error rate |
| --- | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | 123 / 137 | 90% | 449 / 3465 | 13% |
| Pipecat | 132 / 137 | 96% | 255 / 3465 | 7% |
| LiveKit Agents | 133 / 137 | 97% | 272 / 3465 | 8% |
| Voice Pipes | 129 / 137 | 94% | 316 / 3465 | 9% |

## Footprint

Memory and CPU come from `docker stats` samples of the framework container during its blocks. Idle is the sample before its first turn; CPU is the mean over samples taken from the start of the question to the first sound, and over the whole turn including the reply when --full-reply is on (100% = one core). Cold start is the wall time of the first `docker compose up --wait` of the framework service, with shared model services already healthy. The adapter columns show the shared OpenAI Audio adapter for the stacks that use it; it stays up across those stacks, so its memory includes their combined history.

| Framework | Image MiB | Cold start s | Idle MiB | Peak MiB | CPU % in turns | CPU % with reply | Adapter idle MiB | Adapter peak MiB | Adapter CPU % in turns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents | 283 | 3.8 | 142 | 192 | 5.4 | 5.8 | 50 | 61 | 1.6 |
| Pipecat | 141 | 3.1 | 96 | 233 | 5.7 | 6.2 | 50 | 62 | 1.6 |
| Hugging Face Speech-to-Speech | 775 | 17.8 | 1555 | 1630 | 5.7 | 5.6 | 52 | 63 | 1.9 |
| Voice Pipes | 60 | 1.8 | 45 | 87 | 1.7 | 1.8 | — | — | — |

Shared model services, sampled across the whole run and excluded from the framework rows:

| Service | Image MiB | Peak MiB | Mean CPU % |
| --- | ---: | ---: | ---: |
| stt | 536 | 1269 | 18.0 |
| llm | 292 | 1447 | 22.1 |
| tts | 361 | 891 | 22.5 |
