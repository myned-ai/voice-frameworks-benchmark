# Voice framework benchmark

A turn is **ok** when audible reply onset follows the speech boundary and the transcript events captured before the onset contain at least 70% of the reference words. **Fragment** turns replied after the boundary to an incomplete question; **premature** turns were audible before the boundary; **error** covers no audible reply and other failures. Latencies are in milliseconds over ok turns only.

| Framework | Metric | ok / attempted | Unique ok clips | p50 | Mean | Mean 95% CI | SD | p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | audible_ms | 118 / 137 | 118 | 2054.7 | 2089.4 | 2026 to 2155 | 362.1 | 2794.9 |
| Hugging Face Speech-to-Speech | first_pcm_ms | 118 / 137 | 118 | 1910.5 | 1925.6 | 1862 to 1990 | 352.5 | 2647.2 |
| Hugging Face Speech-to-Speech | quiet_start_ms | 118 / 137 | 118 | 160.0 | 163.8 | 144 to 183 | 109.3 | 370.0 |
| Hugging Face Speech-to-Speech | turn_end_ms | 118 / 137 | 118 | 1761.0 | 1768.4 | 1708 to 1831 | 343.4 | 2471.9 |
| Hugging Face Speech-to-Speech | vad_stop_ms | 118 / 137 | 118 | 1760.9 | 1768.3 | 1707 to 1831 | 343.4 | 2471.7 |
| Hugging Face Speech-to-Speech | max_send_lag_ms | 118 / 137 | 118 | 2.1 | 2.2 | 2 to 2 | 0.3 | 2.7 |
| Hugging Face Speech-to-Speech (turn reopening on) | audible_ms | 125 / 137 | 125 | 2118.1 | 2184.3 | 2116 to 2248 | 378.7 | 2911.2 |
| Hugging Face Speech-to-Speech (turn reopening on) | first_pcm_ms | 125 / 137 | 125 | 1958.9 | 2010.3 | 1947 to 2071 | 361.7 | 2715.2 |
| Hugging Face Speech-to-Speech (turn reopening on) | quiet_start_ms | 125 / 137 | 125 | 160.0 | 174.0 | 153 to 196 | 121.3 | 380.0 |
| Hugging Face Speech-to-Speech (turn reopening on) | turn_end_ms | 125 / 137 | 125 | 1775.6 | 1854.2 | 1792 to 1913 | 352.5 | 2562.1 |
| Hugging Face Speech-to-Speech (turn reopening on) | vad_stop_ms | 125 / 137 | 125 | 1775.5 | 1854.1 | 1792 to 1913 | 352.5 | 2562.0 |
| Hugging Face Speech-to-Speech (turn reopening on) | max_send_lag_ms | 125 / 137 | 125 | 2.1 | 2.2 | 2 to 2 | 0.4 | 2.9 |

P95 requires 100 ok turns; the mean interval resamples whole clips and requires 20 distinct clips.

## Turn outcomes

| Framework | ok | ok 95% CI | Fragment | Premature | Error | Pre-boundary PCM | Committed before the end | Committed more than once | ok with onset within 2 s / attempted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | 118 | 79.4% to 90.9% | 5 | 7 | 7 | 7 | 26 | 26 | 51 / 137 |
| Hugging Face Speech-to-Speech (turn reopening on) | 125 | 85.3% to 94.9% | 2 | 7 | 3 | 7 | 7 | 7 | 36 / 137 |

## Paired differences in audible onset

A minus B in ms on clips where both had ok turns (negative: A is faster). Intervals resample clips (2,000 draws, seeded) and require 10 shared clips.

| A | B | Shared clips | Median diff | Median 95% CI | Mean diff | Mean 95% CI |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | Hugging Face Speech-to-Speech (turn reopening on) | 118 | -37.3 | -76 to 15 | -74.3 | -120 to -31 |

## Question heard (70% of words)

Share of measured turns whose concatenated transcript events cover at least 70% of the reference words (integers spelled out on both sides). Word edits compare the same concatenation with the reference.

| Framework | Question heard (70% of words) | Rate | Word edits / reference words | Word error rate |
| --- | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | 124 / 137 | 91% | 411 / 3465 | 12% |
| Hugging Face Speech-to-Speech (turn reopening on) | 129 / 137 | 94% | 287 / 3465 | 8% |

## Footprint

Memory and CPU come from `docker stats` samples of the framework container during its blocks. Idle is the sample before its first turn; CPU is the mean over samples taken from the start of the question to the first sound, and over the whole turn including the reply when --full-reply is on (100% = one core). Cold start is the wall time of the first `docker compose up --wait` of the framework service, with shared model services already healthy. The adapter columns show the shared OpenAI Audio adapter for the stacks that use it; it stays up across those stacks, so its memory includes their combined history.

| Framework | Image MiB | Cold start s | Idle MiB | Peak MiB | CPU % in turns | CPU % with reply | Adapter idle MiB | Adapter peak MiB | Adapter CPU % in turns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech (turn reopening on) | 775 | 17.9 | 1555 | 1626 | 5.6 | 5.6 | 51 | 62 | 2.0 |
| Hugging Face Speech-to-Speech | 775 | 17.9 | 1551 | 1647 | 5.7 | 5.6 | 51 | 61 | 2.0 |

Shared model services, sampled across the whole run and excluded from the framework rows:

| Service | Image MiB | Peak MiB | Mean CPU % |
| --- | ---: | ---: | ---: |
| stt | 536 | 1430 | 48.2 |
| llm | 292 | 1355 | 25.0 |
| tts | 361 | 813 | 24.5 |
