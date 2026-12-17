# Voice framework benchmark

A turn is **ok** when audible reply onset follows the speech boundary and the transcript events captured before the onset contain at least 70% of the reference words. **Fragment** turns replied after the boundary to an incomplete question; **premature** turns were audible before the boundary; **error** covers no audible reply and other failures. Latencies are in milliseconds over ok turns only.

| Framework | Metric | ok / attempted | Unique ok clips | p50 | Mean | Mean 95% CI | SD | p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | audible_ms | 181 / 186 | 181 | 2378.5 | 2403.7 | 2337 to 2467 | 455.7 | 3220.2 |
| Hugging Face Speech-to-Speech | first_pcm_ms | 181 / 186 | 181 | 2156.1 | 2208.2 | 2143 to 2271 | 449.2 | 3017.3 |
| Hugging Face Speech-to-Speech | quiet_start_ms | 181 / 186 | 181 | 180.0 | 195.5 | 182 to 210 | 97.3 | 370.0 |
| Hugging Face Speech-to-Speech | turn_end_ms | 181 / 186 | 181 | 1994.6 | 2054.7 | 1990 to 2117 | 443.8 | 2839.9 |
| Hugging Face Speech-to-Speech | vad_stop_ms | 181 / 186 | 181 | 1994.5 | 2054.6 | 1990 to 2116 | 443.8 | 2839.8 |
| Hugging Face Speech-to-Speech | max_send_lag_ms | 181 / 186 | 181 | 2.1 | 2.1 | 2 to 2 | 0.3 | 2.8 |
| Hugging Face Speech-to-Speech (turn reopening on) | audible_ms | 184 / 186 | 184 | 2414.8 | 2442.5 | 2379 to 2511 | 464.5 | 3213.6 |
| Hugging Face Speech-to-Speech (turn reopening on) | first_pcm_ms | 184 / 186 | 184 | 2235.9 | 2251.8 | 2191 to 2318 | 450.9 | 2997.8 |
| Hugging Face Speech-to-Speech (turn reopening on) | quiet_start_ms | 184 / 186 | 184 | 180.0 | 190.7 | 179 to 203 | 82.1 | 350.0 |
| Hugging Face Speech-to-Speech (turn reopening on) | turn_end_ms | 184 / 186 | 184 | 2085.4 | 2099.7 | 2039 to 2165 | 447.0 | 2843.8 |
| Hugging Face Speech-to-Speech (turn reopening on) | vad_stop_ms | 184 / 186 | 184 | 2085.3 | 2099.5 | 2039 to 2165 | 447.0 | 2843.5 |
| Hugging Face Speech-to-Speech (turn reopening on) | max_send_lag_ms | 184 / 186 | 184 | 2.1 | 2.2 | 2 to 2 | 0.5 | 3.0 |

P95 requires 100 ok turns; the mean interval resamples whole clips and requires 20 distinct clips.

## Turn outcomes

| Framework | ok | ok 95% CI | Fragment | Premature | Error | Pre-boundary PCM | Committed before the end | Committed more than once | ok with onset within 2 s / attempted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | 181 | 93.9% to 98.8% | 4 | 0 | 1 | 0 | 6 | 6 | 32 / 186 |
| Hugging Face Speech-to-Speech (turn reopening on) | 184 | 96.2% to 99.7% | 1 | 0 | 1 | 0 | 1 | 1 | 30 / 186 |

## Paired differences in audible onset

A minus B in ms on clips where both had ok turns (negative: A is faster). Intervals resample clips (2,000 draws, seeded) and require 10 shared clips.

| A | B | Shared clips | Median diff | Median 95% CI | Mean diff | Mean 95% CI |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | Hugging Face Speech-to-Speech (turn reopening on) | 181 | -8.1 | -58 to 21 | -29.4 | -68 to 9 |

## Question heard (70% of words)

Share of measured turns whose concatenated transcript events cover at least 70% of the reference words (integers spelled out on both sides). Word edits compare the same concatenation with the reference.

| Framework | Question heard (70% of words) | Rate | Word edits / reference words | Word error rate |
| --- | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | 181 / 186 | 97% | 753 / 6031 | 12% |
| Hugging Face Speech-to-Speech (turn reopening on) | 184 / 186 | 99% | 674 / 6031 | 11% |

## Footprint

Memory and CPU come from `docker stats` samples of the framework container during its blocks. Idle is the sample before its first turn; CPU is the mean over samples taken from the start of the question to the first sound, and over the whole turn including the reply when --full-reply is on (100% = one core). Cold start is the wall time of the first `docker compose up --wait` of the framework service, with shared model services already healthy. The adapter columns show the shared OpenAI Audio adapter for the stacks that use it; it stays up across those stacks, so its memory includes their combined history.

| Framework | Image MiB | Cold start s | Idle MiB | Peak MiB | CPU % in turns | CPU % with reply | Adapter idle MiB | Adapter peak MiB | Adapter CPU % in turns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech (turn reopening on) | 775 | 17.9 | 1551 | 1639 | 5.6 | 5.5 | 51 | 63 | 1.9 |
| Hugging Face Speech-to-Speech | 775 | 17.9 | 1549 | 1642 | 5.6 | 5.6 | 50 | 64 | 1.9 |

Shared model services, sampled across the whole run and excluded from the framework rows:

| Service | Image MiB | Peak MiB | Mean CPU % |
| --- | ---: | ---: | ---: |
| stt | 536 | 1533 | 70.0 |
| llm | 292 | 1353 | 16.8 |
| tts | 361 | 812 | 14.6 |
