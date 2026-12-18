# Voice framework benchmark

A turn is **ok** when audible reply onset follows the speech boundary and the transcript events captured before the onset contain at least 70% of the reference words. **Fragment** turns replied after the boundary to an incomplete question; **premature** turns were audible before the boundary; **error** covers no audible reply and other failures. Latencies are in milliseconds over ok turns only.

| Framework | Metric | ok / attempted | Unique ok clips | p50 | Mean | Mean 95% CI | SD | p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.5 defaults | audible_ms | 170 / 186 | 170 | 1246.3 | 1277.2 | 1231 to 1325 | 315.2 | 1827.4 |
| LiveKit Agents 1.9.5 defaults | first_pcm_ms | 170 / 186 | 170 | 1052.3 | 1090.5 | 1046 to 1137 | 307.3 | 1647.3 |
| LiveKit Agents 1.9.5 defaults | quiet_start_ms | 170 / 186 | 170 | 180.2 | 186.7 | 175 to 199 | 79.7 | 310.0 |
| LiveKit Agents 1.9.5 defaults | turn_end_ms | 170 / 186 | 170 | 503.0 | 572.1 | 533 to 615 | 267.6 | 848.9 |
| LiveKit Agents 1.9.5 defaults | vad_stop_ms | 170 / 186 | 170 | 241.7 | 220.6 | 209 to 232 | 75.7 | 302.5 |
| LiveKit Agents 1.9.5 defaults | max_send_lag_ms | 170 / 186 | 170 | 2.1 | 2.2 | 2 to 2 | 0.4 | 3.1 |
| Voice Pipes defaults + early cancel | audible_ms | 170 / 186 | 170 | 1543.7 | 1643.3 | 1578 to 1714 | 435.4 | 2652.7 |
| Voice Pipes defaults + early cancel | first_pcm_ms | 170 / 186 | 170 | 1325.1 | 1453.5 | 1387 to 1523 | 429.0 | 2441.6 |
| Voice Pipes defaults + early cancel | quiet_start_ms | 170 / 186 | 170 | 190.0 | 189.8 | 177 to 204 | 90.1 | 330.0 |
| Voice Pipes defaults + early cancel | turn_end_ms | 170 / 186 | 170 | 559.9 | 700.2 | 647 to 759 | 359.7 | 1528.0 |
| Voice Pipes defaults + early cancel | max_send_lag_ms | 170 / 186 | 170 | 2.1 | 2.2 | 2 to 2 | 0.5 | 3.1 |

P95 requires 100 ok turns; the mean interval resamples whole clips and requires 20 distinct clips.

## Turn outcomes

| Framework | ok | ok 95% CI | Fragment | Premature | Error | Pre-boundary PCM | Committed before the end | Committed more than once | ok with onset within 2 s / attempted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.5 defaults | 170 | 86.5% to 94.6% | 3 | 13 | 0 | 13 | 131 | 163 | 167 / 186 |
| Voice Pipes defaults + early cancel | 170 | 86.5% to 94.6% | 6 | 10 | 0 | 10 | 83 | 83 | 141 / 186 |

## Early start

From LiveKit's state when it ended the turn, for the last commit before the reply was heard. Waiting: an early reply had been started and was still pending. Used: LiveKit took that reply instead of generating a new one. An early reply that was started and cancelled before the turn ended is not counted. In brackets: the same counts over ok turns, the ones the reply times come from.

| Framework | Turns reported / attempted | Early reply waiting | Early reply used | Turns with several commits |
| --- | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.5 defaults | 186 / 186 (170 ok) | 142 (128) | 142 (128) | 163 |

## Paired differences in audible onset

A minus B in ms on clips where both had ok turns (negative: A is faster). Intervals resample clips (2,000 draws, seeded) and require 10 shared clips.

| A | B | Shared clips | Median diff | Median 95% CI | Mean diff | Mean 95% CI |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.5 defaults | Voice Pipes defaults + early cancel | 159 | -271.3 | -296 to -235 | -377.6 | -452 to -309 |

## Question heard (70% of words)

Share of measured turns whose concatenated transcript events cover at least 70% of the reference words (integers spelled out on both sides). Word edits compare the same concatenation with the reference.

| Framework | Question heard (70% of words) | Rate | Word edits / reference words | Word error rate |
| --- | ---: | ---: | ---: | ---: |
| LiveKit Agents 1.9.5 defaults | 171 / 186 | 92% | 1010 / 6031 | 17% |
| Voice Pipes defaults + early cancel | 170 / 186 | 91% | 897 / 6031 | 15% |

## Footprint

Memory and CPU come from `docker stats` samples of the framework container during its blocks. Idle is the sample before its first turn; CPU is the mean over samples taken from the start of the question to the first sound, and over the whole turn including the reply when --full-reply is on (100% = one core). Cold start is the wall time of the first `docker compose up --wait` of the framework service, with shared model services already healthy. The adapter columns show the shared OpenAI Audio adapter for the stacks that use it; it stays up across those stacks, so its memory includes their combined history.

| Framework | Image MiB | Cold start s | Idle MiB | Peak MiB | CPU % in turns | CPU % with reply | Adapter idle MiB | Adapter peak MiB | Adapter CPU % in turns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Voice Pipes defaults + early cancel | 60 | 1.8 | 46 | 173 | 2.3 | 2.3 | — | — | — |
| LiveKit Agents 1.9.5 defaults | 283 | 3.9 | 136 | 526 | 11.5 | 10.7 | 49 | 61 | 1.7 |

Shared model services, sampled across the whole run and excluded from the framework rows:

| Service | Image MiB | Peak MiB | Mean CPU % |
| --- | ---: | ---: | ---: |
| stt | 536 | 1212 | 10.5 |
| llm | 292 | 1414 | 26.1 |
| tts | 361 | 967 | 22.1 |
