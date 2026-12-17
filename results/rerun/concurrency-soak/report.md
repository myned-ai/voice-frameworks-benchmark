# Concurrency (simulated providers)

Levels [8], 1 passes, 40 measured turns per framework, level and pass, or more (each caller: one warm-up turn, then ceil(turns / N) measured turns, or --turns-per-caller if that is larger). Method and caveats: docs/concurrency.md.

ok = audible onset after the speech boundary, >= 70% of the reference words heard before the onset, and >= 90% of the reply audio received. Onset is pooled over passes (p95 only with >= 100 ok turns). CPU is the mean of `docker stats` samples inside each block's loaded window (all callers in their measured turns), averaged over passes; 100% = one core, the framework limit is 200% (400% in the four-core runs). Peak memory is the maximum over the block. Overlap is the time-weighted number of turns in progress (speech start to reply played out) inside the window.

| Sessions | Framework | ok / attempted | Failures (kind) | ok turns/s | Onset p50 ms | Onset p95 ms | Framework CPU % | Framework peak MiB | Adapter CPU % | Adapter peak MiB | Overlap: active turns mean / max | Open sessions mean | Send lag p50 / max ms |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | Hugging Face Speech-to-Speech | 2116 / 2120 | fragment 4 | 0.586 | 1687 | 1717 | 43.6 | 1840 | 4.5 | 71 | 7.64 / 8 | 8.00 | 1.7 / 4.9 |
| 8 | LiveKit Agents | 2120 / 2120 | — | 0.585 | 1702 | 1787 | 34.7 | 628 | 2.1 | 64 | 7.64 / 8 | 8.00 | 1.7 / 6.7 |
| 8 | Pipecat | 2120 / 2120 | — | 0.591 | 1812 | 1914 | 41.2 | 230 | 2.1 | 66 | 7.64 / 8 | 8.00 | 1.9 / 7.2 |
| 8 | Voice Pipes | 2120 / 2120 | — | 0.598 | 1642 | 1664 | 7.3 | 81 | — | — | 7.64 / 8 | 8.00 | 1.1 / 6.8 |

## Detail

| Sessions | Framework | Passes | Mean window s | Idle MiB | Start s | Turn-end p50 ms | Reply complete p50 ms | Speaking overlap mean | Late speech frames | Sim requests stt / llm / tts | Low-score STT matches | stt / llm / tts CPU % |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |
| 8 | Hugging Face Speech-to-Speech | 1 | 3594 | 1640 | 25.8 | 1584 | 2172 | 5.14 | 0 | 38660 / 4104 / 2136 | 15 | 6.3 / 1.6 / 1.6 |
| 8 | LiveKit Agents | 1 | 3608 | 134 | 2.8 | 1045 | 2187 | 5.12 | 0 | 3097 / 2200 / 2200 | 0 | 2.5 / 1.6 / 1.6 |
| 8 | Pipecat | 1 | 3570 | 96 | 1.9 | 1045 | 4096 | 5.18 | 0 | 2964 / 2199 / 2128 | 0 | 2.5 / 1.6 / 1.6 |
| 8 | Voice Pipes | 1 | 3529 | 45 | 1.3 | 1020 | 2942 | 5.24 | 0 | 3228 / 2207 / 2129 | 0 | 4.7 / 1.5 / 1.6 |

![Concurrency](concurrency.png)
