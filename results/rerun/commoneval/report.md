# Voice framework benchmark

A turn is **ok** when audible reply onset follows the speech boundary and the transcript events captured before the onset contain at least 70% of the reference words. **Fragment** turns replied after the boundary to an incomplete question; **premature** turns were audible before the boundary; **error** covers no audible reply and other failures. Latencies are in milliseconds over ok turns only.

| Framework | Metric | ok / attempted | Unique ok clips | p50 | Mean | Mean 95% CI | SD | p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | audible_ms | 161 / 166 | 161 | 1927.2 | 1992.4 | 1930 to 2056 | 395.5 | 2567.4 |
| Hugging Face Speech-to-Speech | first_pcm_ms | 161 / 166 | 161 | 1818.5 | 1870.6 | 1810 to 1933 | 388.2 | 2464.7 |
| Hugging Face Speech-to-Speech | quiet_start_ms | 161 / 166 | 161 | 130.0 | 121.8 | 105 to 138 | 109.2 | 300.0 |
| Hugging Face Speech-to-Speech | turn_end_ms | 161 / 166 | 161 | 1649.2 | 1703.3 | 1645 to 1764 | 376.2 | 2286.6 |
| Hugging Face Speech-to-Speech | vad_stop_ms | 161 / 166 | 161 | 1649.1 | 1703.1 | 1644 to 1764 | 376.2 | 2286.4 |
| Hugging Face Speech-to-Speech | max_send_lag_ms | 161 / 166 | 161 | 2.1 | 2.2 | 2 to 2 | 0.3 | 3.0 |
| Pipecat | audible_ms | 162 / 166 | 162 | 1997.2 | 2043.0 | 1989 to 2099 | 359.4 | 2567.0 |
| Pipecat | first_pcm_ms | 162 / 166 | 162 | 1886.8 | 1916.0 | 1865 to 1971 | 347.2 | 2493.6 |
| Pipecat | quiet_start_ms | 162 / 166 | 162 | 120.0 | 127.0 | 109 to 147 | 119.1 | 340.0 |
| Pipecat | turn_end_ms | 162 / 166 | 162 | 857.9 | 854.0 | 837 to 870 | 112.0 | 1006.5 |
| Pipecat | vad_stop_ms | 162 / 166 | 162 | 620.8 | 586.2 | 573 to 598 | 83.3 | 662.3 |
| Pipecat | max_send_lag_ms | 162 / 166 | 162 | 2.1 | 2.2 | 2 to 2 | 0.4 | 3.0 |
| LiveKit Agents | audible_ms | 160 / 166 | 160 | 1752.8 | 1808.9 | 1753 to 1867 | 373.0 | 2451.9 |
| LiveKit Agents | first_pcm_ms | 160 / 166 | 160 | 1669.0 | 1691.1 | 1637 to 1748 | 361.0 | 2266.2 |
| LiveKit Agents | quiet_start_ms | 160 / 166 | 160 | 96.0 | 117.8 | 98 to 136 | 121.7 | 300.0 |
| LiveKit Agents | turn_end_ms | 160 / 166 | 160 | 815.8 | 810.2 | 795 to 824 | 95.9 | 952.8 |
| LiveKit Agents | vad_stop_ms | 160 / 166 | 160 | 601.0 | 570.1 | 559 to 581 | 69.2 | 622.1 |
| LiveKit Agents | max_send_lag_ms | 160 / 166 | 160 | 2.1 | 2.2 | 2 to 2 | 0.3 | 2.9 |
| Voice Pipes | audible_ms | 157 / 166 | 157 | 1778.7 | 1789.3 | 1737 to 1843 | 335.9 | 2294.4 |
| Voice Pipes | first_pcm_ms | 157 / 166 | 157 | 1644.5 | 1666.4 | 1615 to 1718 | 324.9 | 2221.1 |
| Voice Pipes | quiet_start_ms | 157 / 166 | 157 | 120.0 | 122.9 | 105 to 141 | 115.0 | 310.0 |
| Voice Pipes | turn_end_ms | 157 / 166 | 157 | 791.8 | 783.8 | 770 to 797 | 87.6 | 901.0 |
| Voice Pipes | max_send_lag_ms | 157 / 166 | 157 | 2.1 | 2.1 | 2 to 2 | 0.3 | 2.7 |

P95 requires 100 ok turns; the mean interval resamples whole clips and requires 20 distinct clips.

## Turn outcomes

| Framework | ok | ok 95% CI | Fragment | Premature | Error | Pre-boundary PCM | Committed before the end | Committed more than once | ok with onset within 2 s / attempted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | 161 | 93.1% to 98.7% | 3 | 0 | 2 | 0 | 6 | 6 | 88 / 166 |
| Pipecat | 162 | 94.0% to 99.1% | 4 | 0 | 0 | 0 | 1 | 1 | 82 / 166 |
| LiveKit Agents | 160 | 92.3% to 98.3% | 3 | 0 | 3 | 0 | 0 | 0 | 120 / 166 |
| Voice Pipes | 157 | 90.0% to 97.1% | 3 | 0 | 6 | 0 | 1 | 1 | 122 / 166 |

## Paired differences in audible onset

A minus B in ms on clips where both had ok turns (negative: A is faster). Intervals resample clips (2,000 draws, seeded) and require 10 shared clips.

| A | B | Shared clips | Median diff | Median 95% CI | Mean diff | Mean 95% CI |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | Pipecat | 160 | -39.0 | -119 to 11 | -50.0 | -113 to 19 |
| Hugging Face Speech-to-Speech | LiveKit Agents | 159 | 197.6 | 120 to 255 | 189.1 | 121 to 258 |
| Hugging Face Speech-to-Speech | Voice Pipes | 155 | 220.0 | 159 to 300 | 209.9 | 145 to 278 |
| Pipecat | LiveKit Agents | 159 | 228.1 | 203 to 257 | 238.5 | 209 to 266 |
| Pipecat | Voice Pipes | 156 | 249.8 | 230 to 287 | 251.9 | 221 to 288 |
| LiveKit Agents | Voice Pipes | 154 | 17.2 | -12 to 41 | 19.9 | -13 to 59 |

## Question heard (70% of words)

Share of measured turns whose concatenated transcript events cover at least 70% of the reference words (integers spelled out on both sides). Word edits compare the same concatenation with the reference.

| Framework | Question heard (70% of words) | Rate | Word edits / reference words | Word error rate |
| --- | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | 161 / 166 | 97% | 71 / 1383 | 5% |
| Pipecat | 162 / 166 | 98% | 58 / 1383 | 4% |
| LiveKit Agents | 160 / 166 | 96% | 70 / 1383 | 5% |
| Voice Pipes | 157 / 166 | 95% | 99 / 1383 | 7% |

## Footprint

Memory and CPU come from `docker stats` samples of the framework container during its blocks. Idle is the sample before its first turn; CPU is the mean over samples taken from the start of the question to the first sound, and over the whole turn including the reply when --full-reply is on (100% = one core). Cold start is the wall time of the first `docker compose up --wait` of the framework service, with shared model services already healthy. The adapter columns show the shared OpenAI Audio adapter for the stacks that use it; it stays up across those stacks, so its memory includes their combined history.

| Framework | Image MiB | Cold start s | Idle MiB | Peak MiB | CPU % in turns | CPU % with reply | Adapter idle MiB | Adapter peak MiB | Adapter CPU % in turns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents | 283 | 3.8 | 143 | 192 | 5.2 | 5.8 | 50 | 60 | 1.5 |
| Pipecat | 141 | 3.3 | 96 | 242 | 5.7 | 6.3 | 50 | 60 | 1.5 |
| Hugging Face Speech-to-Speech | 775 | 17.8 | 1560 | 1632 | 5.1 | 5.3 | 50 | 61 | 2.0 |
| Voice Pipes | 60 | 2.1 | 46 | 80 | 1.6 | 1.8 | — | — | — |

Shared model services, sampled across the whole run and excluded from the framework rows:

| Service | Image MiB | Peak MiB | Mean CPU % |
| --- | ---: | ---: | ---: |
| stt | 536 | 1166 | 10.6 |
| llm | 292 | 1406 | 23.7 |
| tts | 361 | 869 | 27.8 |
