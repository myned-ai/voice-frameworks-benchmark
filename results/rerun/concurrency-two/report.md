# Concurrency (simulated providers)

Levels [1, 8, 16, 32, 48, 64], 3 passes, 40 measured turns per framework, level and pass, or more (each caller: one warm-up turn, then ceil(turns / N) measured turns, or --turns-per-caller if that is larger). Method and caveats: docs/concurrency.md.

ok = audible onset after the speech boundary, >= 70% of the reference words heard before the onset, and >= 90% of the reply audio received. Onset is pooled over passes (p95 only with >= 100 ok turns). CPU is the mean of `docker stats` samples inside each block's loaded window (all callers in their measured turns), averaged over passes; 100% = one core, the framework limit is 200% (400% in the four-core runs). Peak memory is the maximum over the block. Overlap is the time-weighted number of turns in progress (speech start to reply played out) inside the window.

| Sessions | Framework | ok / attempted | Failures (kind) | ok turns/s | Onset p50 ms | Onset p95 ms | Framework CPU % | Framework peak MiB | Adapter CPU % | Adapter peak MiB | Overlap: active turns mean / max | Open sessions mean | Send lag p50 / max ms |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | LiveKit Agents | 120 / 120 | — | 0.578 | 1665 | 1687 | 34.4 | 400 | 2.1 | 56 | 7.66 / 8 | 8.00 | 2.0 / 3.4 |
| 8 | Pipecat | 120 / 120 | — | 0.585 | 1763 | 1824 | 42.2 | 346 | 2.2 | 61 | 7.66 / 8 | 8.00 | 2.0 / 2.8 |
| 16 | LiveKit Agents | 192 / 192 | — | 1.179 | 1664 | 1702 | 72.8 | 497 | 2.8 | 61 | 15.31 / 16 | 16.00 | 1.1 / 2.5 |
| 16 | Pipecat | 192 / 192 | — | 1.188 | 1765 | 1829 | 85.6 | 452 | 2.7 | 60 | 15.31 / 16 | 16.00 | 1.1 / 3.0 |
| 32 | LiveKit Agents | 384 / 384 | — | 2.314 | 1671 | 1713 | 159.9 | 674 | 4.4 | 60 | 30.61 / 32 | 32.00 | 1.1 / 3.6 |
| 32 | Pipecat | 384 / 384 | — | 2.310 | 1787 | 1889 | 196.1 | 678 | 4.3 | 63 | 30.60 / 32 | 32.00 | 1.1 / 4.4 |
| 48 | LiveKit Agents | 576 / 576 | — | 3.214 | 2358 | 4658 | 200.3 | 861 | 5.3 | 66 | 46.04 / 48 | 48.00 | 1.1 / 4.4 |
| 48 | Pipecat | 319 / 576 | error 148, fragment 31, premature 78 | 1.683 | 9776 | 14377 | 200.2 | 948 | 3.7 | 66 | 46.78 / 48 | 48.00 | 1.1 / 3.0 |
| 64 | LiveKit Agents | 278 / 768 | error 288, fragment 51, incomplete_reply 4, premature 147 | 1.389 | 9649 | 14572 | 200.5 | 1094 | 4.4 | 64 | 62.03 / 64 | 64.00 | 1.1 / 3.6 |
| 64 | Pipecat | 10 / 768 | error 416, fragment 180, incomplete_reply 23, premature 139 | 0.013 | 13793 | — | 200.1 | 1238 | 3.3 | 67 | 62.03 / 64 | 64.00 | 1.1 / 3.6 |

## Detail

| Sessions | Framework | Passes | Mean window s | Idle MiB | Start s | Turn-end p50 ms | Reply complete p50 ms | Speaking overlap mean | Late speech frames | Sim requests stt / llm / tts | Low-score STT matches | stt / llm / tts CPU % |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |
| 8 | LiveKit Agents | 3 | 56 | 284 | 3.3 | 1060 | 2149 | 5.09 | 0 | 201 / 152 / 152 | 0 | 2.6 / 1.5 / 1.4 |
| 8 | Pipecat | 3 | 55 | 208 | 2.4 | 1060 | 4044 | 5.14 | 0 | 192 / 152 / 144 | 0 | 2.4 / 1.5 / 1.5 |
| 16 | LiveKit Agents | 3 | 37 | 285 | 3.4 | 1060 | 2149 | 10.30 | 0 | 339 / 255 / 255 | 0 | 3.1 / 1.8 / 1.9 |
| 16 | Pipecat | 3 | 36 | 208 | 2.4 | 1060 | 4047 | 10.41 | 0 | 327 / 255 / 240 | 0 | 2.9 / 1.6 / 1.6 |
| 32 | LiveKit Agents | 3 | 35 | 284 | 3.4 | 1060 | 2156 | 20.40 | 0 | 685 / 511 / 511 | 0 | 3.9 / 1.8 / 2.1 |
| 32 | Pipecat | 3 | 34 | 207 | 2.4 | 1060 | 4070 | 20.57 | 0 | 650 / 511 / 480 | 0 | 4.1 / 2.1 / 2.0 |
| 48 | LiveKit Agents | 3 | 37 | 284 | 3.4 | 1501 | 2853 | 28.61 | 0 | 1020 / 740 / 740 | 0 | 4.3 / 2.2 / 2.3 |
| 48 | Pipecat | 3 | 57 | 208 | 2.2 | 8731 | 13289 | 17.61 | 0 | 884 / 622 / 589 | 53 | 3.3 / 1.8 / 1.9 |
| 64 | LiveKit Agents | 3 | 50 | 284 | 3.4 | 8428 | 10124 | 26.92 | 0 | 1203 / 740 / 731 | 1 | 3.7 / 1.9 / 2.1 |
| 64 | Pipecat | 3 | 52 | 207 | 2.3 | 12679 | 17934 | 27.41 | 0 | 927 / 626 / 588 | 81 | 3.4 / 1.7 / 1.9 |

![Concurrency](concurrency.png)
