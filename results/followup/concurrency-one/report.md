# Concurrency (simulated providers)

Levels [1, 8, 16, 32, 48, 64], 3 passes, 40 measured turns per framework, level and pass, or more (each caller: one warm-up turn, then ceil(turns / N) measured turns, or --turns-per-caller if that is larger). Method and caveats: docs/concurrency.md.

ok = audible onset after the speech boundary, >= 70% of the reference words heard before the onset, and >= 90% of the reply audio received. Onset is pooled over passes (p95 only with >= 100 ok turns). CPU is the mean of `docker stats` samples inside each block's loaded window (all callers in their measured turns), averaged over passes; 100% = one core, the framework limit is 200% (400% in the four-core runs). Peak memory is the maximum over the block. Overlap is the time-weighted number of turns in progress (speech start to reply played out) inside the window.

| Sessions | Framework | ok / attempted | Failures (kind) | ok turns/s | Onset p50 ms | Onset p95 ms | Framework CPU % | Framework peak MiB | Adapter CPU % | Adapter peak MiB | Overlap: active turns mean / max | Open sessions mean | Send lag p50 / max ms |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | LiveKit Agents | 40 / 40 | — | 0.073 | 1666 | — | 5.3 | 166 | 1.5 | 58 | 0.96 / 1 | 1.00 | 1.5 / 2.8 |
| 1 | LiveKit Agents 1.9.5 | 120 / 120 | — | 0.074 | 1665 | 1693 | 5.4 | 166 | 1.5 | 61 | 0.96 / 1 | 1.00 | 1.3 / 3.8 |
| 1 | LiveKit Agents 1.9.5 (one voice-detection model per session) | 40 / 40 | — | 0.073 | 1666 | — | 5.3 | 163 | 1.5 | 58 | 0.96 / 1 | 1.00 | 1.6 / 3.8 |
| 1 | Voice Pipes | 40 / 40 | — | 0.074 | 1644 | — | 1.7 | 58 | — | — | 0.96 / 1 | 1.00 | 1.3 / 3.1 |
| 8 | LiveKit Agents | 40 / 40 | — | 0.594 | 1662 | — | 33.0 | 238 | 2.2 | 60 | 7.67 / 8 | 8.00 | 1.9 / 3.4 |
| 8 | LiveKit Agents 1.9.5 | 120 / 120 | — | 0.578 | 1662 | 1701 | 32.5 | 197 | 2.1 | 61 | 7.66 / 8 | 8.00 | 2.0 / 8.0 |
| 8 | LiveKit Agents 1.9.5 (one voice-detection model per session) | 40 / 40 | — | 0.597 | 1664 | — | 33.2 | 233 | 2.1 | 58 | 7.67 / 8 | 8.00 | 2.0 / 2.1 |
| 8 | Voice Pipes | 40 / 40 | — | 0.610 | 1642 | — | 7.9 | 70 | — | — | 7.67 / 8 | 8.00 | 1.9 / 3.1 |
| 16 | LiveKit Agents | 64 / 64 | — | 1.156 | 1666 | — | 67.2 | 327 | 3.0 | 64 | 15.34 / 16 | 16.00 | 1.1 / 2.1 |
| 16 | LiveKit Agents 1.9.5 | 192 / 192 | — | 1.180 | 1665 | 1691 | 63.3 | 226 | 2.9 | 57 | 15.32 / 16 | 16.00 | 1.1 / 4.3 |
| 16 | LiveKit Agents 1.9.5 (one voice-detection model per session) | 64 / 64 | — | 1.151 | 1667 | — | 66.0 | 320 | 3.3 | 57 | 15.34 / 16 | 16.00 | 1.1 / 2.3 |
| 16 | Voice Pipes | 64 / 64 | — | 1.156 | 1642 | — | 15.2 | 76 | — | — | 15.34 / 16 | 16.00 | 1.1 / 2.3 |
| 32 | LiveKit Agents | 128 / 128 | — | 2.257 | 1681 | 1735 | 135.7 | 505 | 4.4 | 60 | 30.60 / 32 | 32.00 | 1.1 / 2.9 |
| 32 | LiveKit Agents 1.9.5 | 384 / 384 | — | 2.301 | 1675 | 1713 | 122.8 | 295 | 4.0 | 65 | 30.61 / 32 | 32.00 | 1.1 / 3.6 |
| 32 | LiveKit Agents 1.9.5 (one voice-detection model per session) | 128 / 128 | — | 2.255 | 1681 | 1725 | 132.9 | 488 | 4.4 | 62 | 30.61 / 32 | 32.00 | 1.1 / 2.8 |
| 32 | Voice Pipes | 128 / 128 | — | 2.268 | 1642 | 1701 | 27.2 | 92 | — | — | 30.59 / 32 | 32.00 | 1.1 / 2.4 |
| 48 | LiveKit Agents | 192 / 192 | — | 3.227 | 2455 | 2858 | 186.6 | 684 | 5.7 | 60 | 46.05 / 48 | 48.00 | 1.1 / 3.7 |
| 48 | LiveKit Agents 1.9.5 | 576 / 576 | — | 3.431 | 1870 | 2157 | 165.7 | 364 | 5.4 | 67 | 45.92 / 48 | 48.00 | 1.1 / 5.3 |
| 48 | LiveKit Agents 1.9.5 (one voice-detection model per session) | 192 / 192 | — | 3.288 | 2327 | 2755 | 185.7 | 652 | 5.9 | 65 | 46.03 / 48 | 48.00 | 1.1 / 2.0 |
| 48 | Voice Pipes | 192 / 192 | — | 3.436 | 1642 | 1695 | 41.5 | 113 | — | — | 45.94 / 48 | 48.00 | 1.1 / 3.6 |
| 64 | LiveKit Agents | 104 / 256 | error 88, premature 64 | 1.733 | 11087 | 14703 | 195.1 | 897 | 4.8 | 62 | 62.34 / 64 | 64.00 | 1.1 / 3.8 |
| 64 | LiveKit Agents 1.9.5 | 768 / 768 | — | 3.500 | 6523 | 8005 | 178.8 | 442 | 5.3 | 63 | 61.85 / 64 | 64.00 | 1.1 / 4.4 |
| 64 | LiveKit Agents 1.9.5 (one voice-detection model per session) | 107 / 256 | error 85, premature 64 | 1.763 | 11168 | 14581 | 197.2 | 849 | 4.4 | 64 | 62.34 / 64 | 64.00 | 1.1 / 4.2 |
| 64 | Voice Pipes | 256 / 256 | — | 4.914 | 1643 | 1959 | 53.1 | 126 | — | — | 60.97 / 64 | 64.00 | 1.1 / 3.1 |

## Detail

| Sessions | Framework | Passes | Mean window s | Idle MiB | Start s | Turn-end p50 ms | Reply complete p50 ms | Speaking overlap mean | Late speech frames | Sim requests stt / llm / tts | Low-score STT matches | stt / llm / tts CPU % |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |
| 1 | LiveKit Agents | 1 | 548 | 134 | 2.8 | 1044 | 2150 | 0.65 | 0 | 61 / 43 / 43 | 0 | 2.2 / 1.4 / 1.4 |
| 1 | LiveKit Agents 1.9.5 | 3 | 544 | 143 | 2.8 | 1044 | 2150 | 0.65 | 0 | 177 / 128 / 128 | 0 | 2.1 / 1.4 / 1.4 |
| 1 | LiveKit Agents 1.9.5 (one voice-detection model per session) | 1 | 547 | 136 | 2.3 | 1044 | 2151 | 0.65 | 0 | 61 / 43 / 43 | 0 | 2.1 / 1.4 / 1.4 |
| 1 | Voice Pipes | 1 | 538 | 45 | 1.3 | 1020 | 2944 | 0.66 | 0 | 61 / 44 / 42 | 0 | 2.6 / 1.4 / 1.5 |
| 8 | LiveKit Agents | 1 | 52 | 134 | 2.8 | 1044 | 2147 | 5.09 | 0 | 66 / 50 / 50 | 0 | 2.3 / 1.5 / 1.3 |
| 8 | LiveKit Agents 1.9.5 | 3 | 56 | 144 | 2.8 | 1043 | 2146 | 5.09 | 0 | 203 / 152 / 152 | 0 | 2.5 / 1.4 / 1.5 |
| 8 | LiveKit Agents 1.9.5 (one voice-detection model per session) | 1 | 52 | 136 | 2.9 | 1045 | 2149 | 5.09 | 0 | 66 / 50 / 50 | 0 | 2.7 / 1.3 / 1.4 |
| 8 | Voice Pipes | 1 | 51 | 45 | 1.3 | 1019 | 2942 | 5.19 | 0 | 70 / 58 / 49 | 0 | 5.1 / 1.3 / 1.6 |
| 16 | LiveKit Agents | 1 | 32 | 135 | 2.9 | 1045 | 2150 | 10.16 | 0 | 115 / 85 / 85 | 0 | 3.1 / 1.6 / 1.7 |
| 16 | LiveKit Agents 1.9.5 | 3 | 37 | 143 | 2.9 | 1045 | 2150 | 10.30 | 0 | 341 / 255 / 255 | 0 | 3.3 / 1.5 / 1.5 |
| 16 | LiveKit Agents 1.9.5 (one voice-detection model per session) | 1 | 32 | 136 | 2.9 | 1046 | 2152 | 10.15 | 0 | 112 / 85 / 85 | 0 | 2.8 / 2.1 / 2.0 |
| 16 | Voice Pipes | 1 | 31 | 44 | 1.4 | 1020 | 2942 | 10.35 | 0 | 119 / 101 / 81 | 0 | 7.3 / 1.3 / 1.7 |
| 32 | LiveKit Agents | 1 | 37 | 134 | 2.3 | 1049 | 2166 | 20.45 | 0 | 227 / 171 / 171 | 0 | 4.1 / 1.9 / 2.2 |
| 32 | LiveKit Agents 1.9.5 | 3 | 35 | 144 | 2.9 | 1048 | 2160 | 20.35 | 0 | 683 / 511 / 511 | 0 | 3.7 / 1.9 / 2.2 |
| 32 | LiveKit Agents 1.9.5 (one voice-detection model per session) | 1 | 37 | 136 | 2.8 | 1051 | 2166 | 20.43 | 0 | 231 / 171 / 171 | 0 | 3.8 / 1.7 / 2.1 |
| 32 | Voice Pipes | 1 | 36 | 45 | 1.3 | 1020 | 2942 | 20.89 | 0 | 238 / 203 / 161 | 0 | 11.5 / 1.8 / 2.2 |
| 48 | LiveKit Agents | 1 | 33 | 134 | 2.9 | 1390 | 2933 | 29.41 | 0 | 337 / 247 / 247 | 0 | 4.6 / 2.4 / 2.0 |
| 48 | LiveKit Agents 1.9.5 | 3 | 34 | 143 | 2.9 | 1122 | 2353 | 30.53 | 0 | 1025 / 759 / 759 | 0 | 4.3 / 2.1 / 2.2 |
| 48 | LiveKit Agents 1.9.5 (one voice-detection model per session) | 1 | 33 | 136 | 2.9 | 1344 | 2795 | 29.57 | 0 | 342 / 249 / 249 | 0 | 4.7 / 1.6 / 1.8 |
| 48 | Voice Pipes | 1 | 31 | 44 | 1.4 | 1020 | 2942 | 31.65 | 0 | 358 / 303 / 241 | 0 | 15.7 / 2.1 / 2.3 |
| 64 | LiveKit Agents | 1 | 48 | 135 | 2.9 | 9469 | 11598 | 23.65 | 0 | 385 / 253 / 252 | 0 | 3.5 / 1.8 / 1.9 |
| 64 | LiveKit Agents 1.9.5 | 3 | 49 | 143 | 2.9 | 5240 | 6982 | 30.44 | 0 | 1373 / 967 / 967 | 0 | 4.4 / 2.0 / 2.2 |
| 64 | LiveKit Agents 1.9.5 (one voice-detection model per session) | 1 | 48 | 136 | 2.9 | 9612 | 11682 | 23.50 | 0 | 392 / 253 / 252 | 0 | 3.7 / 1.9 / 1.9 |
| 64 | Voice Pipes | 1 | 32 | 46 | 1.3 | 1020 | 2943 | 41.70 | 0 | 483 / 406 / 321 | 0 | 18.9 / 2.8 / 2.4 |

## Sessions per server process

Sessions each server process accepted, most first, one list per pass.

- LiveKit Agents 1.9.5, 1 sessions: 1; 1; 1
- LiveKit Agents 1.9.5 (one voice-detection model per session), 1 sessions: 1
- LiveKit Agents 1.9.5, 8 sessions: 8; 8; 8
- LiveKit Agents 1.9.5 (one voice-detection model per session), 8 sessions: 8
- LiveKit Agents 1.9.5, 16 sessions: 16; 16; 16
- LiveKit Agents 1.9.5 (one voice-detection model per session), 16 sessions: 16
- LiveKit Agents 1.9.5, 32 sessions: 32; 32; 32
- LiveKit Agents 1.9.5 (one voice-detection model per session), 32 sessions: 32
- LiveKit Agents 1.9.5, 48 sessions: 48; 48; 48
- LiveKit Agents 1.9.5 (one voice-detection model per session), 48 sessions: 48
- LiveKit Agents 1.9.5, 64 sessions: 64; 64; 64
- LiveKit Agents 1.9.5 (one voice-detection model per session), 64 sessions: 64

![Concurrency](concurrency.png)
