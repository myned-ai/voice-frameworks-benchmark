# Concurrency (simulated providers)

Levels [1, 8, 16, 32, 48, 64], 3 passes, 40 measured turns per framework, level and pass, or more (each caller: one warm-up turn, then ceil(turns / N) measured turns, or --turns-per-caller if that is larger). Method and caveats: docs/concurrency.md.

ok = audible onset after the speech boundary, >= 70% of the reference words heard before the onset, and >= 90% of the reply audio received. Onset is pooled over passes (p95 only with >= 100 ok turns). CPU is the mean of `docker stats` samples inside each block's loaded window (all callers in their measured turns), averaged over passes; 100% = one core, the framework limit is 200% (400% in the four-core runs). Peak memory is the maximum over the block. Overlap is the time-weighted number of turns in progress (speech start to reply played out) inside the window.

| Sessions | Framework | ok / attempted | Failures (kind) | ok turns/s | Onset p50 ms | Onset p95 ms | Framework CPU % | Framework peak MiB | Adapter CPU % | Adapter peak MiB | Overlap: active turns mean / max | Open sessions mean | Send lag p50 / max ms |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 32 | LiveKit Agents | 384 / 384 | — | 2.305 | 1665 | 1702 | 143.2 | 943 | 4.3 | 67 | 30.61 / 32 | 32.00 | 1.1 / 3.4 |
| 32 | Pipecat | 384 / 384 | — | 2.307 | 1768 | 1826 | 177.1 | 871 | 4.0 | 61 | 30.60 / 32 | 32.00 | 1.1 / 3.0 |
| 48 | LiveKit Agents | 576 / 576 | — | 3.482 | 1668 | 1702 | 236.9 | 1130 | 5.9 | 65 | 45.87 / 48 | 48.00 | 1.1 / 2.3 |
| 48 | Pipecat | 576 / 576 | — | 3.517 | 1772 | 1836 | 282.0 | 1100 | 5.5 | 68 | 45.86 / 48 | 48.00 | 1.1 / 3.2 |
| 64 | LiveKit Agents | 768 / 768 | — | 4.756 | 1676 | 1721 | 334.8 | 1313 | 7.0 | 66 | 61.08 / 64 | 64.00 | 1.1 / 2.6 |
| 64 | Pipecat | 768 / 768 | — | 4.777 | 1798 | 1937 | 399.9 | 1321 | 7.0 | 68 | 61.08 / 64 | 64.00 | 1.1 / 5.9 |

## Detail

| Sessions | Framework | Passes | Mean window s | Idle MiB | Start s | Turn-end p50 ms | Reply complete p50 ms | Speaking overlap mean | Late speech frames | Sim requests stt / llm / tts | Low-score STT matches | stt / llm / tts CPU % |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |
| 32 | LiveKit Agents | 3 | 35 | 537 | 3.3 | 1060 | 2149 | 20.38 | 0 | 678 / 511 / 511 | 0 | 3.8 / 2.0 / 2.2 |
| 32 | Pipecat | 3 | 34 | 388 | 2.5 | 1060 | 4048 | 20.62 | 0 | 655 / 511 / 480 | 0 | 3.7 / 2.0 / 2.3 |
| 48 | LiveKit Agents | 3 | 33 | 538 | 3.4 | 1060 | 2153 | 31.08 | 0 | 1020 / 765 / 765 | 0 | 4.4 / 2.2 / 2.4 |
| 48 | Pipecat | 3 | 33 | 387 | 2.4 | 1060 | 4053 | 31.37 | 0 | 976 / 765 / 720 | 0 | 4.6 / 2.4 / 2.3 |
| 64 | LiveKit Agents | 3 | 35 | 538 | 3.2 | 1060 | 2161 | 40.96 | 0 | 1373 / 1023 / 1023 | 0 | 5.3 / 2.5 / 2.8 |
| 64 | Pipecat | 3 | 35 | 387 | 2.4 | 1061 | 4081 | 41.25 | 0 | 1305 / 1021 / 960 | 0 | 5.6 / 2.8 / 2.8 |

![Concurrency](concurrency.png)
