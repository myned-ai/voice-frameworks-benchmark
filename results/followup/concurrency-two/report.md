# Concurrency (simulated providers)

Levels [1, 8, 16, 32, 48, 64], 3 passes, 40 measured turns per framework, level and pass, or more (each caller: one warm-up turn, then ceil(turns / N) measured turns, or --turns-per-caller if that is larger). Method and caveats: docs/concurrency.md.

ok = audible onset after the speech boundary, >= 70% of the reference words heard before the onset, and >= 90% of the reply audio received. Onset is pooled over passes (p95 only with >= 100 ok turns). CPU is the mean of `docker stats` samples inside each block's loaded window (all callers in their measured turns), averaged over passes; 100% = one core, the framework limit is 200% (400% in the four-core runs). Peak memory is the maximum over the block. Overlap is the time-weighted number of turns in progress (speech start to reply played out) inside the window.

| Sessions | Framework | ok / attempted | Failures (kind) | ok turns/s | Onset p50 ms | Onset p95 ms | Framework CPU % | Framework peak MiB | Adapter CPU % | Adapter peak MiB | Overlap: active turns mean / max | Open sessions mean | Send lag p50 / max ms |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | LiveKit Agents | 40 / 40 | — | 0.595 | 1663 | — | 34.5 | 399 | 1.8 | 58 | 7.67 / 8 | 8.00 | 1.2 / 2.1 |
| 8 | LiveKit Agents 1.9.5 | 120 / 120 | — | 0.579 | 1662 | 1686 | 34.1 | 358 | 2.1 | 59 | 7.66 / 8 | 8.00 | 1.9 / 2.4 |
| 16 | LiveKit Agents | 64 / 64 | — | 1.152 | 1664 | — | 73.3 | 489 | 3.2 | 65 | 15.34 / 16 | 16.00 | 1.1 / 2.1 |
| 16 | LiveKit Agents 1.9.5 | 192 / 192 | — | 1.180 | 1663 | 1689 | 66.1 | 401 | 2.8 | 58 | 15.32 / 16 | 16.00 | 1.1 / 6.2 |
| 32 | LiveKit Agents | 128 / 128 | — | 2.264 | 1667 | 1702 | 162.0 | 670 | 4.1 | 61 | 30.61 / 32 | 32.00 | 1.1 / 3.1 |
| 32 | LiveKit Agents 1.9.5 | 384 / 384 | — | 2.305 | 1670 | 1704 | 140.4 | 465 | 4.2 | 62 | 30.61 / 32 | 32.00 | 1.1 / 6.3 |
| 48 | LiveKit Agents | 192 / 192 | — | 3.107 | 2042 | 5028 | 198.9 | 854 | 5.8 | 63 | 46.12 / 48 | 48.00 | 1.1 / 2.1 |
| 48 | LiveKit Agents 1.9.5 | 576 / 576 | — | 3.458 | 1716 | 1908 | 200.5 | 540 | 5.6 | 66 | 45.88 / 48 | 48.00 | 1.1 / 5.5 |
| 64 | LiveKit Agents | 78 / 256 | error 109, fragment 10, incomplete_reply 1, premature 58 | 1.228 | 11981 | — | 200.3 | 1080 | 4.4 | 63 | 61.96 / 64 | 64.00 | 1.1 / 4.2 |
| 64 | LiveKit Agents 1.9.5 | 700 / 768 | error 39, premature 29 | 3.251 | 6317 | 11967 | 199.9 | 629 | 5.1 | 66 | 61.95 / 64 | 64.00 | 1.1 / 4.1 |

## Detail

| Sessions | Framework | Passes | Mean window s | Idle MiB | Start s | Turn-end p50 ms | Reply complete p50 ms | Speaking overlap mean | Late speech frames | Sim requests stt / llm / tts | Low-score STT matches | stt / llm / tts CPU % |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |
| 8 | LiveKit Agents | 1 | 52 | 284 | 3.3 | 1060 | 2148 | 5.09 | 0 | 68 / 50 / 50 | 0 | 2.5 / 1.3 / 1.2 |
| 8 | LiveKit Agents 1.9.5 | 3 | 56 | 302 | 3.3 | 1060 | 2146 | 5.09 | 0 | 198 / 152 / 152 | 0 | 2.6 / 1.6 / 1.5 |
| 16 | LiveKit Agents | 1 | 32 | 284 | 3.4 | 1060 | 2148 | 10.16 | 0 | 114 / 85 / 85 | 0 | 2.8 / 1.1 / 1.7 |
| 16 | LiveKit Agents 1.9.5 | 3 | 37 | 302 | 3.4 | 1060 | 2148 | 10.30 | 0 | 342 / 255 / 255 | 0 | 2.7 / 1.8 / 1.7 |
| 32 | LiveKit Agents | 1 | 37 | 284 | 3.4 | 1060 | 2151 | 20.49 | 0 | 226 / 171 / 171 | 0 | 4.0 / 2.1 / 2.1 |
| 32 | LiveKit Agents 1.9.5 | 3 | 35 | 302 | 3.3 | 1060 | 2154 | 20.39 | 0 | 682 / 511 / 511 | 0 | 3.7 / 1.9 / 2.0 |
| 48 | LiveKit Agents | 1 | 32 | 284 | 3.4 | 1291 | 2532 | 27.97 | 0 | 341 / 244 / 244 | 0 | 5.0 / 2.0 / 2.1 |
| 48 | LiveKit Agents 1.9.5 | 3 | 33 | 302 | 3.4 | 1061 | 2207 | 30.87 | 0 | 1031 / 764 / 764 | 0 | 4.2 / 2.0 / 2.5 |
| 64 | LiveKit Agents | 1 | 48 | 284 | 3.4 | 10533 | 12513 | 26.19 | 0 | 391 / 236 / 233 | 1 | 3.5 / 2.2 / 2.2 |
| 64 | LiveKit Agents 1.9.5 | 3 | 44 | 302 | 3.4 | 5053 | 6800 | 29.21 | 0 | 1365 / 944 / 944 | 0 | 4.3 / 2.0 / 2.3 |

## Sessions per server process

Sessions each server process accepted, most first, one list per pass.

- LiveKit Agents 1.9.5, 8 sessions: 4 / 4; 6 / 2; 8 / 0
- LiveKit Agents 1.9.5, 16 sessions: 12 / 4; 15 / 1; 14 / 2
- LiveKit Agents 1.9.5, 32 sessions: 16 / 16; 20 / 12; 23 / 9
- LiveKit Agents 1.9.5, 48 sessions: 24 / 24; 24 / 24; 25 / 23
- LiveKit Agents 1.9.5, 64 sessions: 33 / 31; 37 / 27; 33 / 31

![Concurrency](concurrency.png)
