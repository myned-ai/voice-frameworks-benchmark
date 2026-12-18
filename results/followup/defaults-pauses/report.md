# Voice framework benchmark

A turn is **ok** when audible reply onset follows the speech boundary and the transcript events captured before the onset contain at least 70% of the reference words. **Fragment** turns replied after the boundary to an incomplete question; **premature** turns were audible before the boundary; **error** covers no audible reply and other failures. Latencies are in milliseconds over ok turns only.

| Framework | Metric | ok / attempted | Unique ok clips | p50 | Mean | Mean 95% CI | SD | p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.5 defaults | audible_ms | 111 / 137 | 111 | 1342.3 | 1378.6 | 1295 to 1475 | 476.5 | 2362.2 |
| LiveKit Agents 1.9.5 defaults | first_pcm_ms | 111 / 137 | 111 | 1199.5 | 1228.3 | 1143 to 1328 | 479.7 | 2242.2 |
| LiveKit Agents 1.9.5 defaults | quiet_start_ms | 111 / 137 | 111 | 140.0 | 150.4 | 130 to 172 | 110.2 | 350.0 |
| LiveKit Agents 1.9.5 defaults | turn_end_ms | 111 / 137 | 111 | 671.1 | 652.8 | 555 to 749 | 524.8 | 856.6 |
| LiveKit Agents 1.9.5 defaults | vad_stop_ms | 111 / 137 | 111 | 243.3 | 260.2 | 255 to 266 | 27.5 | 320.8 |
| LiveKit Agents 1.9.5 defaults | max_send_lag_ms | 111 / 137 | 111 | 2.1 | 2.2 | 2 to 2 | 0.5 | 2.7 |
| Voice Pipes defaults + early cancel | audible_ms | 124 / 137 | 124 | 2297.1 | 2126.5 | 2040 to 2211 | 501.0 | 2762.3 |
| Voice Pipes defaults + early cancel | first_pcm_ms | 124 / 137 | 124 | 2239.5 | 2000.9 | 1914 to 2085 | 502.6 | 2609.0 |
| Voice Pipes defaults + early cancel | quiet_start_ms | 124 / 137 | 124 | 130.0 | 125.6 | 107 to 145 | 110.5 | 300.0 |
| Voice Pipes defaults + early cancel | turn_end_ms | 124 / 137 | 124 | 1539.3 | 1190.5 | 1107 to 1274 | 475.4 | 1608.2 |
| Voice Pipes defaults + early cancel | max_send_lag_ms | 124 / 137 | 124 | 2.1 | 2.2 | 2 to 2 | 0.4 | 3.0 |

P95 requires 100 ok turns; the mean interval resamples whole clips and requires 20 distinct clips.

## Turn outcomes

| Framework | ok | ok 95% CI | Fragment | Premature | Error | Pre-boundary PCM | Committed before the end | Committed more than once | ok with onset within 2 s / attempted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.5 defaults | 111 | 73.6% to 86.7% | 16 | 10 | 0 | 10 | 35 | 77 | 105 / 137 |
| Voice Pipes defaults + early cancel | 124 | 84.4% to 94.4% | 9 | 3 | 1 | 4 | 27 | 25 | 46 / 137 |

## Early start

From LiveKit's state when it ended the turn, for the last commit before the reply was heard. Waiting: an early reply had been started and was still pending. Used: LiveKit took that reply instead of generating a new one. An early reply that was started and cancelled before the turn ended is not counted. In brackets: the same counts over ok turns, the ones the reply times come from.

| Framework | Turns reported / attempted | Early reply waiting | Early reply used | Turns with several commits |
| --- | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.5 defaults | 137 / 137 (111 ok) | 113 (88) | 113 (88) | 77 |

## Paired differences in audible onset

A minus B in ms on clips where both had ok turns (negative: A is faster). Intervals resample clips (2,000 draws, seeded) and require 10 shared clips.

| A | B | Shared clips | Median diff | Median 95% CI | Mean diff | Mean 95% CI |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.5 defaults | Voice Pipes defaults + early cancel | 107 | -965.2 | -1049 to -719 | -771.3 | -896 to -640 |

## Question heard (70% of words)

Share of measured turns whose concatenated transcript events cover at least 70% of the reference words (integers spelled out on both sides). Word edits compare the same concatenation with the reference.

| Framework | Question heard (70% of words) | Rate | Word edits / reference words | Word error rate |
| --- | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.5 defaults | 118 / 137 | 86% | 504 / 3465 | 15% |
| Voice Pipes defaults + early cancel | 126 / 137 | 92% | 347 / 3465 | 10% |

## Footprint

Memory and CPU come from `docker stats` samples of the framework container during its blocks. Idle is the sample before its first turn; CPU is the mean over samples taken from the start of the question to the first sound, and over the whole turn including the reply when --full-reply is on (100% = one core). Cold start is the wall time of the first `docker compose up --wait` of the framework service, with shared model services already healthy. The adapter columns show the shared OpenAI Audio adapter for the stacks that use it; it stays up across those stacks, so its memory includes their combined history.

| Framework | Image MiB | Cold start s | Idle MiB | Peak MiB | CPU % in turns | CPU % with reply | Adapter idle MiB | Adapter peak MiB | Adapter CPU % in turns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Voice Pipes defaults + early cancel | 60 | 1.9 | 45 | 173 | 2.6 | 2.5 | — | — | — |
| LiveKit Agents 1.9.5 defaults | 283 | 3.9 | 136 | 520 | 13.4 | 11.1 | 48 | 60 | 1.7 |

Shared model services, sampled across the whole run and excluded from the framework rows:

| Service | Image MiB | Peak MiB | Mean CPU % |
| --- | ---: | ---: | ---: |
| stt | 536 | 1209 | 9.5 |
| llm | 292 | 1376 | 29.5 |
| tts | 361 | 945 | 25.2 |
