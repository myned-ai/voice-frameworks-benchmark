# Concurrency (simulated providers)

Levels [8], 1 passes, 40 measured turns per framework, level and pass, or more (each caller: one warm-up turn, then ceil(turns / N) measured turns, or --turns-per-caller if that is larger). Method and caveats: docs/concurrency.md.

ok = audible onset after the speech boundary, >= 70% of the reference words heard before the onset, and >= 90% of the reply audio received. Onset is pooled over passes (p95 only with >= 100 ok turns). CPU is the mean of `docker stats` samples inside each block's loaded window (all callers in their measured turns), averaged over passes; 100% = one core, the framework limit is 200% (400% in the four-core runs). Peak memory is the maximum over the block. Overlap is the time-weighted number of turns in progress (speech start to reply played out) inside the window.

| Sessions | Framework | ok / attempted | Failures (kind) | ok turns/s | Onset p50 ms | Onset p95 ms | Framework CPU % | Framework peak MiB | Adapter CPU % | Adapter peak MiB | Overlap: active turns mean / max | Open sessions mean | Send lag p50 / max ms |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | LiveKit Agents 1.9.5 | 2120 / 2120 | — | 0.585 | 1701 | 1783 | 33.8 | 237 | 2.1 | 65 | 7.64 / 8 | 8.00 | 1.2 / 7.2 |
| 8 | LiveKit Agents 1.9.5 (one voice-detection model per session) | 2120 / 2120 | — | 0.585 | 1702 | 1792 | 34.6 | 281 | 2.1 | 67 | 7.64 / 8 | 8.00 | 1.8 / 8.5 |

## Detail

| Sessions | Framework | Passes | Mean window s | Idle MiB | Start s | Turn-end p50 ms | Reply complete p50 ms | Speaking overlap mean | Late speech frames | Sim requests stt / llm / tts | Low-score STT matches | stt / llm / tts CPU % |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |
| 8 | LiveKit Agents 1.9.5 | 1 | 3604 | 143 | 2.8 | 1045 | 2186 | 5.13 | 0 | 3097 / 2199 / 2199 | 0 | 2.4 / 1.6 / 1.6 |
| 8 | LiveKit Agents 1.9.5 (one voice-detection model per session) | 1 | 3606 | 136 | 2.8 | 1045 | 2186 | 5.13 | 0 | 3093 / 2199 / 2199 | 0 | 2.5 / 1.6 / 1.6 |

## Sessions per server process

Sessions each server process accepted, most first, one list per pass.

- LiveKit Agents 1.9.5, 8 sessions: 8
- LiveKit Agents 1.9.5 (one voice-detection model per session), 8 sessions: 8

![Concurrency](concurrency.png)
