# Concurrency (simulated providers)

Levels [1, 8, 16, 32, 48, 64], 3 passes, 40 measured turns per framework, level and pass, or more (each caller: one warm-up turn, then ceil(turns / N) measured turns, or --turns-per-caller if that is larger). Method and caveats: docs/concurrency.md.

ok = audible onset after the speech boundary, >= 70% of the reference words heard before the onset, and >= 90% of the reply audio received. Onset is pooled over passes (p95 only with >= 100 ok turns). CPU is the mean of `docker stats` samples inside each block's loaded window (all callers in their measured turns), averaged over passes; 100% = one core, the framework limit is 200% (400% in the four-core runs). Peak memory is the maximum over the block. Overlap is the time-weighted number of turns in progress (speech start to reply played out) inside the window.

| Sessions | Framework | ok / attempted | Failures (kind) | ok turns/s | Onset p50 ms | Onset p95 ms | Framework CPU % | Framework peak MiB | Adapter CPU % | Adapter peak MiB | Overlap: active turns mean / max | Open sessions mean | Send lag p50 / max ms |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 32 | Hugging Face Speech-to-Speech (live transcription off) | 384 / 384 | — | 2.315 | 1679 | 1733 | 121.3 | 2131 | 4.4 | 62 | 30.60 / 32 | 32.00 | 1.1 / 3.4 |
| 48 | Hugging Face Speech-to-Speech (live transcription off) | 574 / 576 | fragment 2 | 3.467 | 1724 | 1828 | 190.2 | 2375 | 5.8 | 67 | 45.88 / 48 | 48.00 | 1.1 / 3.9 |
| 64 | Hugging Face Speech-to-Speech (live transcription off) | 763 / 768 | fragment 4, incomplete_reply 1 | 3.192 | 8056 | 10539 | 199.7 | 2675 | 5.4 | 64 | 62.04 / 64 | 64.00 | 1.1 / 6.7 |

## Detail

| Sessions | Framework | Passes | Mean window s | Idle MiB | Start s | Turn-end p50 ms | Reply complete p50 ms | Speaking overlap mean | Late speech frames | Sim requests stt / llm / tts | Low-score STT matches | stt / llm / tts CPU % |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |
| 32 | Hugging Face Speech-to-Speech (live transcription off) | 3 | 35 | 1774 | 54.9 | 1573 | 2166 | 20.41 | 0 | 798 / 607 / 576 | 96 | 4.2 / 1.7 / 2.1 |
| 48 | Hugging Face Speech-to-Speech (live transcription off) | 3 | 33 | 1878 | 74.8 | 1610 | 2212 | 30.89 | 0 | 1200 / 908 / 864 | 144 | 4.6 / 2.4 / 2.4 |
| 64 | Hugging Face Speech-to-Speech (live transcription off) | 3 | 53 | 1997 | 94.3 | 7838 | 8602 | 28.66 | 0 | 1556 / 1225 / 1158 | 192 | 4.5 / 2.0 / 2.3 |

![Concurrency](concurrency.png)
