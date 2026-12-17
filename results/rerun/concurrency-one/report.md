# Concurrency (simulated providers)

Levels [1, 8, 16, 32, 48, 64], 3 passes, 40 measured turns per framework, level and pass, or more (each caller: one warm-up turn, then ceil(turns / N) measured turns, or --turns-per-caller if that is larger). Method and caveats: docs/concurrency.md.

ok = audible onset after the speech boundary, >= 70% of the reference words heard before the onset, and >= 90% of the reply audio received. Onset is pooled over passes (p95 only with >= 100 ok turns). CPU is the mean of `docker stats` samples inside each block's loaded window (all callers in their measured turns), averaged over passes; 100% = one core, the framework limit is 200% (400% in the four-core runs). Peak memory is the maximum over the block. Overlap is the time-weighted number of turns in progress (speech start to reply played out) inside the window.

| Sessions | Framework | ok / attempted | Failures (kind) | ok turns/s | Onset p50 ms | Onset p95 ms | Framework CPU % | Framework peak MiB | Adapter CPU % | Adapter peak MiB | Overlap: active turns mean / max | Open sessions mean | Send lag p50 / max ms |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Hugging Face Speech-to-Speech | 120 / 120 | — | 0.074 | 1662 | 1693 | 5.6 | 1602 | 1.9 | 62 | 0.96 / 1 | 1.00 | 1.9 / 3.3 |
| 1 | LiveKit Agents | 120 / 120 | — | 0.074 | 1668 | 1693 | 5.2 | 168 | 1.5 | 62 | 0.96 / 1 | 1.00 | 1.5 / 4.4 |
| 1 | Pipecat | 120 / 120 | — | 0.074 | 1765 | 1831 | 5.9 | 132 | 1.5 | 65 | 0.96 / 1 | 1.00 | 1.4 / 5.4 |
| 1 | Voice Pipes | 120 / 120 | — | 0.075 | 1644 | 1665 | 1.7 | 58 | — | — | 0.96 / 1 | 1.00 | 1.4 / 2.8 |
| 8 | Hugging Face Speech-to-Speech | 120 / 120 | — | 0.581 | 1659 | 1684 | 42.2 | 1775 | 4.7 | 66 | 7.66 / 8 | 8.00 | 2.0 / 3.2 |
| 8 | LiveKit Agents | 120 / 120 | — | 0.578 | 1663 | 1700 | 32.9 | 241 | 2.1 | 61 | 7.66 / 8 | 8.00 | 1.9 / 2.1 |
| 8 | Pipecat | 120 / 120 | — | 0.585 | 1763 | 1823 | 38.6 | 218 | 2.1 | 59 | 7.66 / 8 | 8.00 | 2.0 / 2.6 |
| 8 | Voice Pipes | 120 / 120 | — | 0.591 | 1642 | 1663 | 7.6 | 79 | — | — | 7.66 / 8 | 8.00 | 2.0 / 3.4 |
| 16 | Hugging Face Speech-to-Speech | 192 / 192 | — | 1.175 | 1670 | 1717 | 91.1 | 1947 | 8.0 | 75 | 15.32 / 16 | 16.00 | 1.1 / 3.9 |
| 16 | LiveKit Agents | 192 / 192 | — | 1.181 | 1665 | 1700 | 65.0 | 332 | 2.8 | 58 | 15.32 / 16 | 16.00 | 1.1 / 3.3 |
| 16 | Pipecat | 192 / 192 | — | 1.188 | 1769 | 1830 | 78.4 | 330 | 2.7 | 59 | 15.31 / 16 | 16.00 | 1.1 / 3.1 |
| 16 | Voice Pipes | 192 / 192 | — | 1.192 | 1642 | 1663 | 13.6 | 81 | — | — | 15.31 / 16 | 16.00 | 1.1 / 2.1 |
| 32 | Hugging Face Speech-to-Speech | 381 / 384 | fragment 3 | 2.202 | 1926 | 2396 | 198.8 | 2308 | 14.5 | 88 | 30.67 / 32 | 32.00 | 1.1 / 4.2 |
| 32 | LiveKit Agents | 384 / 384 | — | 2.301 | 1682 | 1732 | 136.0 | 509 | 4.3 | 63 | 30.61 / 32 | 32.00 | 1.1 / 3.7 |
| 32 | Pipecat | 384 / 384 | — | 2.124 | 2355 | 2575 | 140.8 | 557 | 4.0 | 62 | 30.72 / 32 | 32.00 | 1.1 / 4.2 |
| 32 | Voice Pipes | 384 / 384 | — | 2.338 | 1641 | 1672 | 27.5 | 100 | — | — | 30.59 / 32 | 32.00 | 1.1 / 3.0 |
| 48 | Hugging Face Speech-to-Speech | 558 / 576 | error 8, fragment 5, incomplete_reply 1, premature 4 | 2.007 | 10524 | 13745 | 198.2 | 2677 | 10.2 | 85 | 46.76 / 48 | 48.00 | 1.1 / 4.3 |
| 48 | LiveKit Agents | 576 / 576 | — | 3.342 | 2394 | 2884 | 185.0 | 688 | 5.5 | 69 | 45.96 / 48 | 48.00 | 1.1 / 3.9 |
| 48 | Pipecat | 45 / 576 | error 287, fragment 112, incomplete_reply 5, premature 127 | 0.244 | 13673 | — | 144.8 | 843 | 3.0 | 66 | 46.47 / 48 | 48.00 | 1.1 / 3.9 |
| 48 | Voice Pipes | 576 / 576 | — | 3.568 | 1642 | 1797 | 40.9 | 124 | — | — | 45.84 / 48 | 48.00 | 1.1 / 3.4 |
| 64 | Hugging Face Speech-to-Speech | 57 / 768 | error 227, fragment 45, incomplete_reply 1, premature 144, session_closed 125, session_failed 169 | 0.000 | 1689 | — | 199.1 | 3181 | 9.1 | 110 | 61.98 / 64 | 64.00 | 1.1 / 4.2 |
| 64 | LiveKit Agents | 321 / 768 | error 261, premature 186 | 1.698 | 11071 | 14627 | 194.2 | 906 | 4.4 | 70 | 62.31 / 64 | 64.00 | 1.1 / 5.7 |
| 64 | Pipecat | 0 / 768 | error 450, fragment 193, incomplete_reply 8, premature 117 | 0.000 | — | — | 144.3 | 1165 | 2.6 | 63 | 62.27 / 64 | 64.00 | 1.1 / 3.3 |
| 64 | Voice Pipes | 768 / 768 | — | 4.853 | 1643 | 1953 | 53.1 | 128 | — | — | 61.06 / 64 | 64.00 | 1.1 / 7.0 |

## Detail

| Sessions | Framework | Passes | Mean window s | Idle MiB | Start s | Turn-end p50 ms | Reply complete p50 ms | Speaking overlap mean | Late speech frames | Sim requests stt / llm / tts | Low-score STT matches | stt / llm / tts CPU % |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |
| 1 | Hugging Face Speech-to-Speech | 3 | 543 | 1548 | 16.8 | 1561 | 2147 | 0.65 | 0 | 2245 / 167 / 126 | 3 | 2.6 / 1.4 / 1.4 |
| 1 | LiveKit Agents | 3 | 544 | 135 | 2.7 | 1045 | 2153 | 0.65 | 0 | 177 / 128 / 128 | 0 | 2.1 / 1.4 / 1.4 |
| 1 | Pipecat | 3 | 538 | 96 | 2.0 | 1043 | 4046 | 0.65 | 0 | 171 / 128 / 123 | 0 | 2.1 / 1.4 / 1.4 |
| 1 | Voice Pipes | 3 | 535 | 45 | 1.3 | 1020 | 2943 | 0.66 | 0 | 187 / 131 / 126 | 0 | 2.6 / 1.4 / 1.4 |
| 8 | Hugging Face Speech-to-Speech | 3 | 56 | 1602 | 25.4 | 1558 | 2144 | 5.10 | 0 | 2627 / 176 / 168 | 25 | 6.7 / 1.5 / 1.5 |
| 8 | LiveKit Agents | 3 | 56 | 135 | 2.8 | 1045 | 2148 | 5.09 | 0 | 205 / 152 / 152 | 0 | 2.6 / 1.4 / 1.5 |
| 8 | Pipecat | 3 | 55 | 95 | 1.8 | 1044 | 4044 | 5.14 | 0 | 193 / 152 / 144 | 0 | 2.4 / 1.5 / 1.7 |
| 8 | Voice Pipes | 3 | 55 | 45 | 1.3 | 1020 | 2942 | 5.18 | 0 | 210 / 176 / 147 | 0 | 4.9 / 1.5 / 1.5 |
| 16 | Hugging Face Speech-to-Speech | 3 | 37 | 1654 | 35.1 | 1565 | 2155 | 10.32 | 0 | 4445 / 303 / 288 | 49 | 10.7 / 1.6 / 1.9 |
| 16 | LiveKit Agents | 3 | 37 | 135 | 2.9 | 1045 | 2150 | 10.29 | 0 | 341 / 255 / 255 | 0 | 2.8 / 1.8 / 1.5 |
| 16 | Pipecat | 3 | 36 | 96 | 2.2 | 1046 | 4050 | 10.41 | 0 | 326 / 255 / 240 | 0 | 3.1 / 1.8 / 1.7 |
| 16 | Voice Pipes | 3 | 36 | 45 | 1.4 | 1020 | 2942 | 10.50 | 0 | 355 / 303 / 243 | 0 | 7.1 / 1.7 / 1.7 |
| 32 | Hugging Face Speech-to-Speech | 3 | 36 | 1752 | 54.6 | 1776 | 2411 | 19.79 | 0 | 8416 / 593 / 576 | 97 | 17.1 / 2.0 / 2.1 |
| 32 | LiveKit Agents | 3 | 35 | 135 | 2.8 | 1050 | 2167 | 20.34 | 0 | 684 / 511 / 511 | 0 | 4.0 / 1.6 / 1.9 |
| 32 | Pipecat | 3 | 38 | 95 | 2.0 | 1390 | 5159 | 19.04 | 0 | 655 / 494 / 480 | 0 | 3.8 / 1.8 / 2.1 |
| 32 | Voice Pipes | 3 | 34 | 45 | 1.3 | 1020 | 2942 | 20.77 | 0 | 716 / 607 / 483 | 0 | 11.5 / 2.0 / 2.1 |
| 48 | Hugging Face Speech-to-Speech | 3 | 63 | 1869 | 74.9 | 10177 | 11114 | 18.25 | 0 | 8560 / 897 / 864 | 144 | 11.4 / 1.9 / 2.1 |
| 48 | LiveKit Agents | 3 | 35 | 135 | 2.9 | 1367 | 2870 | 29.36 | 0 | 1020 / 739 / 739 | 0 | 4.4 / 2.2 / 2.4 |
| 48 | Pipecat | 3 | 53 | 95 | 2.0 | 12567 | 17682 | 21.01 | 0 | 741 / 506 / 453 | 20 | 3.0 / 1.7 / 1.7 |
| 48 | Voice Pipes | 3 | 32 | 45 | 1.4 | 1020 | 2942 | 31.59 | 0 | 1080 / 909 / 723 | 0 | 15.9 / 2.2 / 2.6 |
| 64 | Hugging Face Speech-to-Speech | 3 | 27 | 1971 | 94.4 | 1583 | 2174 | 23.44 | 0 | 7477 / 679 / 642 | 455 | 10.4 / 1.7 / 1.5 |
| 64 | LiveKit Agents | 3 | 54 | 135 | 2.9 | 9413 | 11575 | 23.86 | 0 | 1193 / 762 / 760 | 0 | 3.6 / 1.9 / 2.1 |
| 64 | Pipecat | 3 | 65 | 96 | 2.2 | — | — | 26.40 | 0 | 710 / 505 / 477 | 24 | 2.7 / 1.7 / 1.7 |
| 64 | Voice Pipes | 3 | 34 | 45 | 1.4 | 1020 | 2943 | 41.49 | 0 | 1442 / 1217 / 963 | 0 | 19.4 / 2.4 / 2.5 |

![Concurrency](concurrency.png)
