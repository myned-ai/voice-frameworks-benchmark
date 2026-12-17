# Voice framework benchmark

A turn is **ok** when audible reply onset follows the speech boundary and the transcript events captured before the onset contain at least 70% of the reference words. **Fragment** turns replied after the boundary to an incomplete question; **premature** turns were audible before the boundary; **error** covers no audible reply and other failures. Latencies are in milliseconds over ok turns only.

| Framework | Metric | ok / attempted | Unique ok clips | p50 | Mean | Mean 95% CI | SD | p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | audible_ms | 161 / 166 | 161 | 1942.6 | 1996.1 | 1937 to 2058 | 405.5 | 2590.0 |
| Hugging Face Speech-to-Speech | first_pcm_ms | 161 / 166 | 161 | 1785.6 | 1860.5 | 1802 to 1922 | 399.2 | 2519.2 |
| Hugging Face Speech-to-Speech | quiet_start_ms | 161 / 166 | 161 | 130.0 | 135.6 | 117 to 153 | 119.3 | 330.0 |
| Hugging Face Speech-to-Speech | turn_end_ms | 161 / 166 | 161 | 1628.4 | 1693.3 | 1636 to 1754 | 388.3 | 2313.7 |
| Hugging Face Speech-to-Speech | vad_stop_ms | 161 / 166 | 161 | 1628.3 | 1693.1 | 1636 to 1754 | 388.3 | 2313.6 |
| Hugging Face Speech-to-Speech | max_send_lag_ms | 161 / 166 | 161 | 2.1 | 2.1 | 2 to 2 | 0.2 | 2.4 |
| Hugging Face Speech-to-Speech (turn reopening on) | audible_ms | 161 / 166 | 161 | 1943.4 | 1996.9 | 1937 to 2061 | 410.8 | 2575.6 |
| Hugging Face Speech-to-Speech (turn reopening on) | first_pcm_ms | 161 / 166 | 161 | 1814.9 | 1866.5 | 1807 to 1929 | 400.0 | 2495.6 |
| Hugging Face Speech-to-Speech (turn reopening on) | quiet_start_ms | 161 / 166 | 161 | 130.0 | 130.4 | 114 to 147 | 112.5 | 330.0 |
| Hugging Face Speech-to-Speech (turn reopening on) | turn_end_ms | 161 / 166 | 161 | 1642.0 | 1699.2 | 1642 to 1760 | 387.6 | 2313.6 |
| Hugging Face Speech-to-Speech (turn reopening on) | vad_stop_ms | 161 / 166 | 161 | 1641.9 | 1699.1 | 1642 to 1760 | 387.6 | 2313.5 |
| Hugging Face Speech-to-Speech (turn reopening on) | max_send_lag_ms | 161 / 166 | 161 | 2.1 | 2.2 | 2 to 2 | 0.5 | 3.0 |

P95 requires 100 ok turns; the mean interval resamples whole clips and requires 20 distinct clips.

## Turn outcomes

| Framework | ok | ok 95% CI | Fragment | Premature | Error | Pre-boundary PCM | Committed before the end | Committed more than once | ok with onset within 2 s / attempted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | 161 | 93.1% to 98.7% | 3 | 0 | 2 | 0 | 6 | 6 | 93 / 166 |
| Hugging Face Speech-to-Speech (turn reopening on) | 161 | 93.1% to 98.7% | 3 | 0 | 2 | 0 | 6 | 6 | 91 / 166 |

## Paired differences in audible onset

A minus B in ms on clips where both had ok turns (negative: A is faster). Intervals resample clips (2,000 draws, seeded) and require 10 shared clips.

| A | B | Shared clips | Median diff | Median 95% CI | Mean diff | Mean 95% CI |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | Hugging Face Speech-to-Speech (turn reopening on) | 161 | 1.5 | -18 to 31 | -0.8 | -25 to 22 |

## Question heard (70% of words)

Share of measured turns whose concatenated transcript events cover at least 70% of the reference words (integers spelled out on both sides). Word edits compare the same concatenation with the reference.

| Framework | Question heard (70% of words) | Rate | Word edits / reference words | Word error rate |
| --- | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech | 161 / 166 | 97% | 71 / 1383 | 5% |
| Hugging Face Speech-to-Speech (turn reopening on) | 161 / 166 | 97% | 71 / 1383 | 5% |

## Footprint

Memory and CPU come from `docker stats` samples of the framework container during its blocks. Idle is the sample before its first turn; CPU is the mean over samples taken from the start of the question to the first sound, and over the whole turn including the reply when --full-reply is on (100% = one core). Cold start is the wall time of the first `docker compose up --wait` of the framework service, with shared model services already healthy. The adapter columns show the shared OpenAI Audio adapter for the stacks that use it; it stays up across those stacks, so its memory includes their combined history.

| Framework | Image MiB | Cold start s | Idle MiB | Peak MiB | CPU % in turns | CPU % with reply | Adapter idle MiB | Adapter peak MiB | Adapter CPU % in turns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hugging Face Speech-to-Speech (turn reopening on) | 775 | 17.9 | 1544 | 1615 | 5.0 | 5.2 | 51 | 62 | 1.7 |
| Hugging Face Speech-to-Speech | 775 | 17.9 | 1563 | 1623 | 5.1 | 5.2 | 51 | 61 | 1.8 |

Shared model services, sampled across the whole run and excluded from the framework rows:

| Service | Image MiB | Peak MiB | Mean CPU % |
| --- | ---: | ---: | ---: |
| stt | 536 | 1191 | 23.4 |
| llm | 292 | 1345 | 27.5 |
| tts | 361 | 842 | 31.6 |
