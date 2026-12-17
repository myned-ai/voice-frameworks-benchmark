# Plan for the version 1 rerun

**Status: final. The full run started on 2026-12-15 with Voice Pipes `ace3772b5f304cb6a7420a34d92844bc404c602c` on main, including pull requests #40 to #43. This plan was not committed or timestamped before the run; the code and settings that ran are in this repository's history, and the changes made after the pilot and after the run are listed in [Deviations from the plan](#deviations-from-the-plan).**

This plan fixes the settings, the tests, the exclusion rules and the main numbers before the full run. After it starts, settings don't change. If a real bug appears, the change is recorded at the end of this file and every affected framework runs again.

## What changed since the first results

| Change | Reason |
| --- | --- |
| Hugging Face: `--torch_num_threads 2` and `OMP_NUM_THREADS`/`MKL_NUM_THREADS` removed | Our setting, not the project's. With two PyTorch threads the small VAD model cost several times more CPU at one or two conversations. Without it the server uses the one thread that Silero sets. |
| LiveKit: endpointing now waits for final transcripts (rule below) | LiveKit used to commit a turn after a fixed delay with whatever transcript it had. At 600 ms, a question with a pause could be answered from its first part while the last part was still being transcribed. The matched setting now waits until every closed speech segment has its final transcript. |
| LiveKit: a second row, "early start, matched endpointing" | The first results had early start off. LiveKit turns it on by default, but with its own endpointing. That combination is in the default settings (test 3), so this row is not LiveKit's default. The matched endpointing is the transcript rule. |
| LiveKit: matched setting interrupts after 60 ms of speech; an opt-in row keeps LiveKit's 500 ms default in tests 5 and 6 | LiveKit's default needs 500 ms. Voice Pipes needs three 20 ms chunks, so 60 ms compares the two at the same length. LiveKit's own VAD needs 64 ms of speech first. |
| Hugging Face: an extra row without live transcription, at 32, 48 and 64 callers | Live transcription is its default and sends many more recognition requests. The row shows how much of its load comes from that. |
| The recording is no longer cut at the last word's label (rule below) | The label is early. Cut there, the recogniser gets a different last word on 91 of 137 pause clips, 7 of 186 questions and 1 of the 30 questions of the first run, for all four frameworks. |
| One-token request to the language model before every connection, for all four | Voice Pipes sends one at every session start and can't turn it off. The client now gives all four the same head start and counts these requests apart. |
| Voice Pipes: 0.5.0 + unreleased commits pinned at `ace3772b5f304cb6a7420a34d92844bc404c602c` on main | Fixes found during this benchmark, pull requests #40 to #43. One of them is the same fault as LiveKit's at 600 ms: a question with a pause was committed before its last part was transcribed. The same commit runs in every test. |
| Voice Pipes: interruption loudness 1000 instead of 800 | 800 was the first run's value, chosen on the test recordings. The new value comes from recordings in no test (rule below). |
| Warm-up questions come from outside the tests | The old warm-up clips are part of the 186 questions. |
| CPU up to the first sound and over the whole reply, raw samples saved | The first results only covered the wait for the reply. |
| Saved for every run: reply audio, queue wait and decode time of every recognition request, uncertain clip matches of the stand-in recogniser, the gap between the first packet and the first sound, and the exact settings and images of every row | Needed to check a result later without running it again. |
| Adapter timing | Three frameworks reach the speech services through an adapter, Voice Pipes directly. `adapter_timing.py` measures what the adapter adds. Recognition has a unary and a streaming call; the adapter uses the first and Voice Pipes the second, so both are measured directly. |

## Settings chosen by rule

**LiveKit endpointing.** LiveKit keeps its own VAD turn handling with `min_delay = max_delay = 600 ms`. A small turn detector written for this benchmark waits until every closed speech segment has its final transcript. LiveKit answers at the later of 600 ms of silence and the last final transcript, the same rule Hugging Face, Pipecat and Voice Pipes already follow. There is no timeout of its own; a failed recognition leaves the turn unanswered. Set `LIVEKIT_TURN=timer` to use the old fixed delay (`LIVEKIT_MIN_DELAY_MS`, default 1100 ms).

**Voice Pipes loudness.** Voice Pipes interrupts only on audio that Silero accepts as speech and that is also loud enough. The highest multiple of 100 at which at least 95% of the same 40 speakers trigger an interruption (three 20 ms chunks in a row) within 500 ms of their first word. Result: 1000 (38 of 40; 1100 gives 37).

Everything else in the matched settings is as published. [Endpoint alignment](methodology.md#endpoint-alignment)

**Default settings** (`targets.defaults.json`): each framework with its own turn-taking settings, the same models and the same prompt.

| Framework | What runs |
| --- | --- |
| Hugging Face | No VAD or turn flags: Smart Turn on, its own reopen windows, `stream_batch_sentences 3`. The Smart Turn model is in the image instead of being downloaded at startup. |
| LiveKit | `AgentSession(stt, llm, tts)`: bundled VAD, the turn detector that runs locally without LiveKit's cloud (`turn-detector-v1-mini`), early start on, and no interruptions in the first 3 s of speech. |
| Pipecat | `LLMUserAggregatorParams(vad_analyzer=SileroVADAnalyzer())`: local Smart Turn v3.2. |
| Voice Pipes | What its setup wizard writes when every question keeps the preselected answer: Smart Turn with a 1500 ms fallback, VAD flush after 350 ms, and interruption loudness 1200. One line differs from the wizard: `during_processing = true` (below), so the row is called "Voice Pipes defaults + early cancel". A config written by hand without this setting gets 2000 instead; we use the wizard's value because that is what a new user gets. |

**Cancelling a reply nobody has heard yet.** When the caller speaks again before the first sound, the other three cancel the reply by default. Voice Pipes does it only with `during_processing = true`, which its setup wizard leaves off today. We turn it on in every test, including the default settings, so that all four do the same thing. One difference remains in the matched settings: Hugging Face Speech-to-Speech cancels the reply, but with its reopen windows at 0 it does not join the speech before and after the pause into one turn (see the deviations).

| Framework | Where (versions in this benchmark) |
| --- | --- |
| Hugging Face | `api/openai_realtime/websocket_router.py:1200-1205` cancels a running or a still pending reply when speech starts; `handlers/audio.py:414-424` marks it as cancelled |
| Pipecat | `turns/user_start/base_user_turn_start_strategy.py:69` has interruptions on; `processors/aggregators/llm_response_universal.py:1524-1525` sends the interruption when speech starts |
| LiveKit | `voice/agent_activity.py:2674-2739` interrupts the current reply, heard or not, after 0.5 s of speech |
| Voice Pipes | `config/types.rs:993-996`: off unless set |

## Known limit

Voice Pipes waits at most 4 s after the end of speech for text it is still owed. If the transcript of a first part arrives only after the second part has ended, the turn can still be committed on the first part alone. We look for this at high numbers of callers and report it.

## Tests

Every test splits its clips over balanced rounds, so each framework meets each clip once and the order of frameworks is balanced.

| Test | Clips | Frameworks | Main number |
| --- | --- | --- | --- |
| 1. Questions | All 186 Real Audio Bench recordings (5 readers) | The four, plus LiveKit with "early start, matched endpointing" | Share of questions where each framework heard at least 70% of the question's words (`ok`); median reply time, paired by question |
| 2. Other speakers | VoiceBench CommonEval, 166 of 200 clips | The four | Same |
| 3. Default settings | Tests 1 and 4 again | The four with their defaults | Same |
| 4. Pauses | 137 Full-Duplex-Bench clips with a pause inside the question (synthetic speech) | The four | Share of replies that started before the end of the question |
| 5. Interruptions | 30 different Full-Duplex-Bench interruptions, one per question | The four, plus LiveKit at 500 ms | Replies stopped while still playing; time to the stop signal |
| 6. Backchannels | 30 Full-Duplex-Bench backchannels such as "I see", one per question | The four, plus LiveKit at 500 ms | Replies wrongly stopped |
| 7. Many conversations | 1, 8, 16, 32, 48 and 64 callers, three passes, stand-in models, 2 framework cores. Pipecat and LiveKit also with two server processes at 8 to 64, and with four cores and four server processes at 32 to 64. Hugging Face also without live transcription at 32 to 64. The 30 questions of the first results. | The four | Completed turns per 2 cores; CPU per session at 32 callers; memory |
| 8. One hour | 8 callers for about an hour, stand-in models | The four | Memory at the start and at the end |

A `fragment` in test 4 also counts as a wrong answer, but only a reply heard before the end counts as early. The report gives turns with more than one commit for every framework. Voice Pipes commits are counted by its user messages, one per committed turn, because it reports no new state when a turn replaces one that was not heard yet.

A turn in test 7 also needs at least 90% of the reply audio to count as `ok`. Below that it is an `incomplete_reply`.

Test 7 results are capacity per 2 framework cores, not a framework's ceiling. One Pipecat or LiveKit process runs one Python event loop and saturates at about 1.4 cores (for LiveKit this did not hold after the fix described below; see results); the two- and four-process rows show how far more processes and cores take them. Callers keep calling when a server is overloaded, with no admission control, so an overloaded level shows as failed turns rather than queued ones. Pipecat's WebSocket transport sends reply audio at playback speed, while the others send it as it is made, so its reply-complete time includes playout; reply onset is not affected.

The shared recogniser appends half a second of silence to every request before decoding, for every framework and both of its interfaces. It was added after the pilot, where the int8 Parakeet decoder returned empty text for Voice Pipes on two CommonEval clips and for LiveKit's last segment of pause-024. It reduced empty results but did not remove them; see the deviations below.

Not measured: how a framework recovers after a false interruption, how many tokens cancelled replies waste, and anything over WebRTC.

Memory of one long conversation comes from the one-caller level of test 7 (40 turns on one connection).

## Labels and exclusions

- The end of speech is where Silero stops hearing the last word that Parakeet recognises. Speech that starts within 300 ms of it still counts. All four frameworks use Silero, with the same thresholds. This is the zero of every reply time. The client sends up to 200 ms more of the recording and then silence. Time zero is 60 ms later than in the first run on average for the 30 questions, 56 ms for test 1 and 175 ms for the pause clips. The frameworks now also hear that much more speech, so reply times from the two runs mean the same. The same rule applies to every clip and every framework. [Boundary labelling](running.md#human-fixtures-and-manifests)
- Test 1 keeps all 186 recordings. As a check, the report repeats the main number without the clips whose label is more than 400 ms after the sound ends.
- Test 2 drops a clip when Parakeet recognises less than 70% of its words, when the last word is wrong, or when the label is more than 400 ms after the sound ends (the last two consecutive 20 ms frames within 25 dB of the loud speech). This drops 34 of 200, the same ones as with the first run's labels, listed in `dropped.json` with the reason. It also removes the clips that recognition alone would have failed for every framework. The dataset gives no speaker names, so we can't count the speakers.
- Nothing is dropped after the run. Errors and timeouts count against the framework.
- The parts of Full-Duplex-Bench built from Candor and ICC recordings are not used.

Shares have 95% Wilson intervals. Reply times have paired differences with bootstrap intervals over clips. Test 1 has five readers, so it says little about other voices; test 2 is there for that.

## Data

| Data | Used for | Licence |
| --- | --- | --- |
| [Real Audio Bench](https://huggingface.co/datasets/Oulasong/Real_Audio_Bench) | Tests 1, 3, 5, 6, 7 and 8 | CC BY 4.0 |
| [VoiceBench CommonEval](https://huggingface.co/datasets/hlt-lab/voicebench) | Test 2 | Apache 2.0 |
| [Full-Duplex-Bench](https://huggingface.co/datasets/zhaochenyang20/full-duplex-bench) v1.0 and v1.5 | Tests 3 to 6, warm-ups | MIT |
| [LibriSpeech dev-clean](https://www.openslr.org/12) | Choosing settings only | CC BY 4.0 |

`uv run prepare_sets.py runs/datasets/dl runs/sets` downloads the pinned files, checks their SHA-256 and builds every set. No audio is in this repository.

## Machine

One Google Cloud `c3-highcpu-176` (88 cores), eight lanes of 11 cores on their own NUMA node: two cores for the framework, four for the language model, two each for speech recognition and synthesis, one for the client. For tests 7 and 8 the stand-in models share six cores and the client has three. The lanes take jobs from one queue. Each job runs every framework of its test one after another, except test 8, which runs the four at the same time in four lanes.

## Deviations from the plan

**Changed after the pilot, before the full run.** A one-hour pilot on the same machine type found problems in our own code, fixed for every framework before the full run:

- The recogniser appends half a second of silence to every request (above).
- Our LiveKit audio output now supports pause, like LiveKit's room output, so LiveKit's default false-interruption handling stays on. A first version of this change made LiveKit wait 5 s after some interruptions; it was fixed before the full run.
- Our LiveKit server ignores a message that races the caller's disconnect instead of logging an error.
- Test 7 gained the 48-caller level and the four-core, four-process rows for LiveKit and Pipecat, so that the results show capacity per core rather than a single cut-off at 64.

**Found after the full run.** On CommonEval, the recogniser returned empty text on 6 clips for Voice Pipes, 3 for LiveKit, 2 for Hugging Face Speech-to-Speech and 1 for Pipecat. Those turns got no reply, except Pipecat's, which came after 6.7 s and counts as not heard. We reproduced the Voice Pipes cases locally: on two clips its audio was identical to LiveKit's minus the first 0.2 s, and only LiveKit's version was transcribed. We then tested two remedies on all CommonEval and question clips, with a rule set before looking at the outcome: adopt a remedy only if it removes the empty results without other side effects.

- The full-precision Parakeet model still returned empty text for 3 of the 6 Voice Pipes requests and for other clips, and decoded about twice as slowly. Rejected.
- A second decode with one second of silence on both sides, only when the first is empty, recovered all six. It was chosen while looking at the failing clips, so it would have been tuned in Voice Pipes' favour after seeing the results. Rejected. A check of whether it produces words from noise was inconclusive, because the audio used as noise contained the start of speech.

The results are therefore unchanged and include those turns. Nothing was dropped after the run. The scripts and outputs of these checks are available on request.

**Found in review after the full run, and corrected.**

- Our LiveKit server shared one voice activity detector between all its sessions. Through it, each session received the metrics of every other session and kept them until it closed, so LiveKit's memory and CPU grew with the number of callers. LiveKit's own workers run one process per job and don't share it. We gave each session its own detector and reran all of test 7 and test 8, for all four frameworks, on 2026-12-16 with the same machine type and settings. The published results for those tests come from that rerun. The tests with real models ran one conversation at a time and were not affected.
- The client timed a reply's start when its first loud audio arrived. Servers send audio faster than real time and the voice starts with about 160 ms of quiet, so a server that sends sooner got credit for audio a listener could not yet hear. Reply start is now the moment a client playing from the first audio would reach that loud audio, or its arrival if later. `heard_onset.py` recomputed every turn of the full run from the saved replies; no turn changed outcome, and each turn keeps the shift in `heard_shift_ms`. Medians rose by 14 to 162 ms; in the matched tests they rose most for Voice Pipes. Interruptions are still triggered on arrival, as in the run. Tests 7 and 8 are not affected, because the stand-in voice is loud from its first sample.
- The matched settings turned off both of Hugging Face Speech-to-Speech's reopen windows, which also stopped it joining a question across a pause; it committed 27 of 137 pause questions twice. The other three frameworks do join it. We reran the questions, CommonEval and pauses tests on 2026-12-16 for Hugging Face Speech-to-Speech only, with the planned settings as a control and with `--unanswered_reopen_ms 7000` (target `hf-s2s-reopen`, jobs `questions-hf-reopen`, `commoneval-hf-reopen` and `pauses-hf-reopen`): 181 and 184 of 186, 161 and 161 of 166, 118 and 125 of 137. The README shows the reopening-on results and the results page shows both.
- The backchannel test stopped listening 0.2 s after the stop signal, too soon to see what LiveKit does after it pauses a reply. We repeated it for LiveKit on 2026-12-16 with the client's `QUIET_GAP_S` at 3.5 s and `--barge-in-timeout 8`; the result is in the results.
