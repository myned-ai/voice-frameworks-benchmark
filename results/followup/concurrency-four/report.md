# Concurrency (simulated providers)

Levels [1, 8, 16, 32, 48, 64], 3 passes, 40 measured turns per framework, level and pass, or more (each caller: one warm-up turn, then ceil(turns / N) measured turns, or --turns-per-caller if that is larger). Method and caveats: docs/concurrency.md.

ok = audible onset after the speech boundary, >= 70% of the reference words heard before the onset, and >= 90% of the reply audio received. Onset is pooled over passes (p95 only with >= 100 ok turns). CPU is the mean of `docker stats` samples inside each block's loaded window (all callers in their measured turns), averaged over passes; 100% = one core, the framework limit is 200% (400% in the four-core runs). Peak memory is the maximum over the block. Overlap is the time-weighted number of turns in progress (speech start to reply played out) inside the window.

| Sessions | Framework | ok / attempted | Failures (kind) | ok turns/s | Onset p50 ms | Onset p95 ms | Framework CPU % | Framework peak MiB | Adapter CPU % | Adapter peak MiB | Overlap: active turns mean / max | Open sessions mean | Send lag p50 / max ms |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 32 | LiveKit Agents 1.9.5 | 384 / 384 | — | 2.302 | 1664 | 1699 | 136.0 | 753 | 4.4 | 68 | 30.61 / 32 | 32.00 | 1.1 / 3.5 |
| 48 | LiveKit Agents 1.9.5 | 576 / 576 | — | 3.488 | 1669 | 1704 | 207.6 | 829 | 5.5 | 65 | 45.88 / 48 | 48.00 | 1.1 / 3.1 |
| 64 | LiveKit Agents 1.9.5 | 768 / 768 | — | 4.749 | 1670 | 1704 | 288.9 | 898 | 6.9 | 69 | 61.08 / 64 | 64.00 | 1.1 / 3.4 |

## Detail

| Sessions | Framework | Passes | Mean window s | Idle MiB | Start s | Turn-end p50 ms | Reply complete p50 ms | Speaking overlap mean | Late speech frames | Sim requests stt / llm / tts | Low-score STT matches | stt / llm / tts CPU % |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |
| 32 | LiveKit Agents 1.9.5 | 3 | 35 | 573 | 3.2 | 1060 | 2149 | 20.39 | 0 | 682 / 511 / 511 | 0 | 3.8 / 2.2 / 2.2 |
| 48 | LiveKit Agents 1.9.5 | 3 | 33 | 573 | 3.4 | 1060 | 2154 | 31.07 | 0 | 1021 / 765 / 765 | 0 | 4.3 / 2.5 / 2.4 |
| 64 | LiveKit Agents 1.9.5 | 3 | 35 | 573 | 3.4 | 1060 | 2155 | 40.99 | 0 | 1365 / 1024 / 1024 | 0 | 4.9 / 2.4 / 2.8 |

## Sessions per server process

Sessions each server process accepted, most first, one list per pass.

- LiveKit Agents 1.9.5, 32 sessions: 15 / 9 / 4 / 4; 18 / 6 / 4 / 4; 16 / 11 / 5 / 0
- LiveKit Agents 1.9.5, 48 sessions: 20 / 15 / 13 / 0; 24 / 13 / 6 / 5; 20 / 17 / 8 / 3
- LiveKit Agents 1.9.5, 64 sessions: 21 / 20 / 15 / 8; 21 / 17 / 15 / 11; 23 / 15 / 14 / 12

![Concurrency](concurrency.png)
