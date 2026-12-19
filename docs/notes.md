# Notes and caveats

We make Voice Pipes and wrote this benchmark, including the small servers that connect the other three frameworks to the test client. This page lists what to know before attributing a number in the [results](results.md) to a framework: how each one ran, which numbers that affects, and what we did not test. Measurements are on the results page; definitions are in the [methodology](methodology.md).

If a framework here could be configured faster or more fairly, [open an issue](https://github.com/myned-ai/voice-frameworks-cpu-benchmark/issues) or a pull request, and we'll publish what changes.

- [At a glance](#at-a-glance)
- [All four frameworks](#all-four-frameworks)
- [Hugging Face Speech-to-Speech](#hugging-face-speech-to-speech)
- [LiveKit Agents](#livekit-agents)
- [Pipecat](#pipecat)
- [Voice Pipes](#voice-pipes)

## At a glance

Each line is one way our setup, not the framework, moves a published number. The sections below give the detail.

| What we did | Numbers it affects | Who it works against | Size |
| --- | --- | --- | --- |
| Turned Hugging Face Speech-to-Speech's turn reopening off in the settings first planned | Its questions, pauses and reply time | Hugging Face Speech-to-Speech, in that run only; the tables show the follow-up run with it on | 181 → 184 questions, 117 → 125 pauses |
| Ran a recognition server that decodes one request at a time | Hugging Face Speech-to-Speech's reply time | Hugging Face Speech-to-Speech | A median 192 ms per question (155 ms with reopening off) |
| Called remote models from Hugging Face Speech-to-Speech, which is built to hold them in its process | Its memory | Hugging Face Speech-to-Speech | Not broken down |
| Turned LiveKit's early start off in the matched settings | LiveKit's reply time | LiveKit | With it on, 50 ms sooner than Voice Pipes instead of level |
| Ended LiveKit's turns with a detector we wrote | LiveKit's reply time | Works for LiveKit | Questions 1.92 s, instead of 2.18 s with LiveKit's voice-detection rule |
| Ran LiveKit inside our WebSocket server, not its own worker | Every LiveKit number, most of all simultaneous conversations | LiveKit | Not measured |
| Loaded one voice-detection model per process for LiveKit, and one per pipeline for Pipecat | Simultaneous conversations: CPU, memory and turns completed | Pipecat | For LiveKit, 295 instead of 488 MiB at 32 conversations; not tested for Pipecat. Hugging Face Speech-to-Speech also loads one per pipeline, as it ships |
| Set LiveKit to interrupt after 60 ms instead of its default 500 ms | Its stop signal | Works for LiveKit | 281 ms instead of 691 ms |
| Used Pipecat's OpenAI HTTP speech client, which collects 0.5 s of audio first | Pipecat's reply time | Pipecat | About 0.1 s behind LiveKit with stand-in models |
| Hosted every LiveKit and Pipecat caller in one process | Simultaneous conversations | LiveKit and Pipecat | With four processes on four cores both complete every turn at 64 |
| Sent the other three through our audio adapter, and left it out of the footprint | Reply time and footprint | Reply time: nobody, within a few ms. Footprint: works for the other three | −6 and +1 ms; 1.5–1.9% CPU and about 60 MiB left out |
| Used a shared recogniser that returns no text on some short clips | Other speakers (CommonEval) heard | Voice Pipes most | 6, 3, 2 and 1 clips |
| Built the Voice Pipes image with only the features the benchmark uses | Its image size and memory | Works for Voice Pipes | Not measured |
| Ran Voice Pipes from a commit with fixes found during this benchmark | All of its numbers | Works for Voice Pipes | Not measured |

## All four frameworks

**Matched settings.** No framework ran exactly as it ships in the matched tests, because the four had to end a turn by the same rule. The settings are aligned, the implementations are not: each framework still decides on its own that the speaker has finished. The [default-settings tests](results.md#default-settings) show each framework without these changes. [Every setting](methodology.md#endpoint-alignment) · [What changed and why](plan-v1-rerun.md#what-changed-since-the-first-results)

**The shared recogniser.** On CommonEval's short one-sentence clips, the shared recogniser (Parakeet TDT v3, int8) sometimes returned no text at all; on the 186 longer questions it never happened. The result depends on how much silence surrounds the speech. Voice Pipes keeps about 0.2 s of audio before speech and the adapter-based frameworks about 0.5 s; on two of the clips Voice Pipes missed, its audio was bit-identical to LiveKit's minus that first 0.2 s, and only LiveKit's version was transcribed. We tested two remedies after the run, the full-precision model and a second decode with added silence, and kept neither; the [plan](plan-v1-rerun.md) explains why. All runs use the same recogniser for all four frameworks.

**The audio adapter.** Voice Pipes reaches the speech services directly. The other three reach them through our audio adapter. Sending the same audio through it and directly differed by a median of −6 ms for recognition and +1 ms for synthesis ([adapter timing](../results/rerun/adapter-timing/summary.json)), so the reply-time gaps are not the adapter. It adds another 1.5–1.9% CPU and about 60 MiB, which the footprint numbers leave out. [Transport differences](methodology.md#transport-and-provider-differences)

**Reply times with default settings.** Each default decides differently when to reply, so those reply times mostly show that choice. Hugging Face Speech-to-Speech holds its first reply text for 800 ms and sends three sentences at a time. Pipecat and Voice Pipes use Smart Turn, which judged many of the synthetic pause clips unfinished and fell back to a silence timer: Pipecat's turn ended about 3 s after the speech on 67 of 137 turns, Voice Pipes' about 1.5 s after it on 84.

**Overload.** In the tests of simultaneous conversations, callers keep calling when a server is overloaded, with nothing turning them away, so overload shows as failed turns rather than queued ones. The numbers are capacity per two cores under a demanding calling pattern, not the most any framework can serve. Production deployments add processes and machines. [Concurrency method and caveats](concurrency.md)

## Hugging Face Speech-to-Speech

**How it ran**

- Pinned to `main` at `1b8347d`, not a release.
- Smart Turn off and voice-detection thresholds set to the shared values.
- Live transcription on, as it ships.
- One process, as it ships.
- Turn reopening off in the settings first planned, then on in a follow-up run (below).

**Numbers this affects**

- **Turn reopening.** The settings first planned set both of its reopen windows to 0, so it could not join the speech before and after a pause into one turn, which the other three do. After review we reran its tests on 2026-12-16 with `unanswered_reopen_ms` at its default of 7000 and everything else unchanged (`speculative_reopen_ms` stays at 0, so its default 800 ms hold of the first reply text stays off). It then heard 184 questions instead of 181 and handled 125 pause questions instead of 117. The tables and the reply-time figures show the follow-up run; the interruption, footprint and concurrency tests are from the main run. [Results](results.md#questions-and-other-speakers)
- **Reply time.** Hugging Face Speech-to-Speech transcribes while the caller speaks, about 23 requests per question, and our recognition server decodes one request at a time. Its final transcript therefore waited behind its own earlier requests, a median of 155 ms per question (192 ms with reopening on); the other frameworks send one request per turn and never waited. With stand-in models and one conversation, it replied as fast as LiveKit (1.66 s and 1.67 s). [Results](results.md#reply-time)
- **Memory.** It is built to run its models in the same process; here it called remote models. Its memory includes a language detector that it loads at startup; we have not broken the rest down.
- **Simultaneous conversations.** Live transcription sends many requests per turn; the rows with live transcription off show how much of its load that is.

**Not tested**

- A recognition service that decodes requests in parallel.
- Several instances instead of one process.
- `min_interruption_words`, off by default, which could let it ignore a backchannel.

## LiveKit Agents

**How it ran**

- Version 1.9.5, run on 2026-12-18. The main run used 1.9.1, and its numbers are beside the new ones on the results page.
- One `AgentSession` per caller inside a WebSocket server we wrote, not a WebRTC room or LiveKit's own worker.
- One Silero voice-detection model per process, loaded at startup, with a detector for each session. Sharing the loaded model is what LiveKit's prewarm does; giving each session its own detector on it is our code, not a LiveKit option. The main run's tests of simultaneous conversations loaded a model per session.
- A small turn detector we wrote makes it wait for the final transcript.
- Early start (`preemptive_generation`), on by default, is off in the matched settings.
- It interrupts after 60 ms of speech, the length Voice Pipes needs, instead of its default 500 ms.
- In the default-settings tests it ran as `AgentSession(stt, llm, tts)` with nothing else set: its bundled voice detection, its turn detector model on the local CPU (`turn-detector-v1-mini`), its default endpointing delays and early start on. The container logs of both runs show no failed prediction from the turn detector.

**Numbers this affects**

- **Early start.** With it on and its limit at 60 s, LiveKit heard 185 of 186 questions, its median reply time was 1.87 s, and it replied a median 50 ms sooner than Voice Pipes (95% interval 6 to 76 ms). An early reply was waiting on 168 of the 186 questions when LiveKit ended the turn, and it used every one. By default LiveKit skips the early start once the caller has spoken for more than 10 s (`max_speech_duration`); in the default-settings test one was waiting and used on 142 questions. An early reply that was started and cancelled before the turn ended is not counted.
- **Turn rule.** With its voice-detection turn rule instead of our detector, LiveKit's median reply time was 2.18 s instead of 1.92 s. The main tables keep our detector, against the rule we had set before the run. [Why](results.md#livekits-voice-detection-turn-rule)
- **Interruptions.** Its 500 ms default is given under the [interruption table](results.md#interruptions).
- **Backchannels.** LiveKit pauses the reply first and resumes it if no words follow. Our client stopped listening 0.2 s after the stop signal, so a follow-up run listened for 3.5 s, on 1.9.1 and again on 1.9.5. Both times, on all 30 clips, the backchannel was transcribed, LiveKit ended a new caller turn and sent a second stop signal, then sent new reply audio ([1.9.1](../results/rerun/backchannels-livekit-long-window/turns.jsonl), [1.9.5](../results/followup/backchannels-long/report.md)). It dropped the paused reply and answered the backchannel. We did not repeat the longer window for the other three.
- **Memory over one hour.** With 8 sessions open for the whole hour, 1.9.5 grew from 191 to 228 MiB, and 1.9.1 from 247 to 612 MiB. With a voice-detection model per session, as 1.9.1 ran, 1.9.5 grew from 234 to 271 MiB, so the difference appears to be the version (one run each). 1.9.1 keeps every session event until the session closes; 1.9.5 leaves out the usage and metrics events (`agent_session.py`). We take that to be the reason but did not profile it. In LiveKit's own worker each call has its own process, which ends with the call.
- **Peak memory.** The questions test opens a new session for every question, but its peak is not the memory of a single call. The 197 MiB with the matched settings is the highest of ten processes, each of which served about 22 sessions one after another, 3 of them warm-ups. The 526 MiB with LiveKit's defaults, which load its turn detector, is the highest of eight processes, each with about 26 sessions. The closest figure for one call is the one-conversation test with stand-in models, where one process served one call of 40 turns: 166 MiB.
- **Simultaneous conversations.** The one- and two-process rows are how our server hosts sessions, not a LiveKit configuration: LiveKit's worker runs each call in its own process from a pre-warmed pool. The four-process row is closer to that, and completed every turn at every level. How the calls were split between two processes is in the results ([table](results.md#simultaneous-conversations)).

**Not tested**

- A WebRTC room and LiveKit's own worker.
- One process per call.
- Its adaptive interruption handling. It sends the caller's audio to LiveKit's hosted inference service, so it is not local CPU inference and is outside this benchmark.
- Memory after a session closes.

### Feedback from LiveKit

**First reply, 2026-12-17.** We asked for a review on the [LiveKit community forum](https://community.livekit.io/t/review-request-did-we-run-livekit-agents-fairly-in-our-cpu-only-framework-benchmark/2780) on 2026-12-17, and a LiveKit team member replied the same day. LiveKit has not reviewed or endorsed this benchmark; the reply points out where our setup differs from how LiveKit Agents runs in production.

LiveKit ran here inside our WebSocket server, not its own worker. That applies to every LiveKit figure on these pages, including CPU, memory and time to ready, and not only to the simultaneous conversations.

| Point raised | What we did |
| --- | --- |
| Custom audio input and output in place of a room is supported. | No change needed; this is how LiveKit ran here. |
| LiveKit's worker gives each session its own process. Many sessions in one process is our configuration, not LiveKit's. | The single-process rows are labelled as our server's configuration, for LiveKit and Pipecat alike. The four-process rows were already there. One process per call was not tested. |
| Use LiveKit's turn detector model with its endpointing delays, and show it next to the matched setting. | The default-settings run already used it: `turn-detector-v1-mini`, running locally, with default delays and early start on. The results page now says so. The matched test keeps a fixed rule so that all four frameworks end a turn the same way. |
| Memory growth over an hour is conversation history kept until the session closes, not a leak. A per-call measurement reflects production. | Stated beside the one-hour figure. The questions test opens a new session per question, but its peaks (198 MiB in the matched run, 522 MiB in the default run with the turn detector loaded) are the highest of ten and of eight processes, which each served about 22 and about 26 sessions one after another; not a single call. The closest figure for one call is 168 MiB, from one process serving one call with stand-in models. In LiveKit's worker the process ends with the call. |
| Show early generation, matched and default side by side. | Already shown: LiveKit has the lowest default reply time of the four (1.30 s), and with early start on in the matched test it replied 41 ms sooner than Voice Pipes. |
| Include adaptive interruption handling. | Not tested: it runs on LiveKit's inference service, so it is outside a benchmark of local CPU inference. |
| The audio adapter gives three frameworks an extra hop. | Already reported separately: 1.5–1.9% CPU and about 60 MiB, left out of the framework figures, and a delay of −6 ms and +1 ms. |
| Note the differences beside the numbers, and that the authors make one of the frameworks. | The disclosure opens the README and the results page, and the labels above put the differences beside the numbers. |

The numbers in this table are those of 1.9.1, the version published at the time.

**Second reply, 2026-12-18.** A LiveKit team member then suggested six changes. We ran LiveKit 1.9.5 the same day, with the rules fixed before the run in the [change log](../CHANGELOG.md#020-run-on-2026-12-18).

| Point raised | What we did |
| --- | --- |
| Rerun on `livekit-agents` 1.9.5. | Done for every LiveKit test, with 1.9.1 beside it on the matched questions, other speakers, pauses, interruptions and backchannels, and in one pass of the one- and two-process tests. Reply time with matched settings did not change; memory over one hour now grows by 37 MiB instead of 365. |
| Early start in the matched test with `max_speech_duration` at 60, and how often it fired. | Done. An early reply was waiting and used on 168 of 186 questions, and it saved 41 ms. |
| One process per call through LiveKit's worker, or the four-process numbers as LiveKit's headline; check whether the second process received calls. | The second process received calls at every level, apart from one pass at 8 conversations. At 32 conversations it had 39% of them over three passes, at 8 and 16 much less ([table](results.md#simultaneous-conversations)). The worker needs a new test design for all four frameworks and goes to a later version. The four-process rows stay labelled and are not the headline, because they use four cores and every other headline uses two. |
| Load the voice-detection model once per process and share the turn detector. | Done for voice detection, and it is the largest change: one process completes every turn at 64 conversations instead of 321 of 768. The matched tests don't run the turn detector model. In the default-settings test `AgentSession` loads its own, and we did not change or check how it is shared. |
| Drop our detector that waits for transcripts; use LiveKit's turn detector model, with both endpointing delays at the matched value. | Not done as suggested. The model stays out of the matched test because Pipecat's and Voice Pipes' are off there too; it runs in the default-settings test. On our own initiative we compared our detector with LiveKit's plain voice-detection rule, which was slower. [Results](results.md#livekits-voice-detection-turn-rule) |
| A memory test that opens and closes calls. | Not done. It is a new test for all four frameworks and goes to a later version. |

## Pipecat

**How it ran**

- A pipeline per caller inside a WebSocket server we wrote.
- A silence rule replaces its default Smart Turn, and its volume gate is off.
- It reaches the voice through its OpenAI HTTP speech client, deprecated in Pipecat 1.18.0.
- Each pipeline loads its own Silero voice-detection model.

**Numbers this affects**

- **Reply time.** That speech client collects 0.5 s of audio before passing the first piece on (`chunk_size`). With stand-in models and one conversation, Pipecat replied about 0.1 s later than LiveKit.
- **Empty transcripts.** When the recogniser returned no text on a CommonEval clip, Pipecat replied after 6.7 s: its 5 s `user_turn_stop_timeout` ended the turn, and its default handling of an empty turn then asked the caller to repeat. That counts as not heard. None of the other frameworks' empty turns got a reply.
- **Pauses.** On 7 clips that count as heard for Pipecat, the recogniser returned nothing for the speech after the pause, and Pipecat replied about 7 s after the question, once the same timeout had ended the turn.
- **Interruptions and time to finish.** Pipecat sends reply audio at playback speed and the others as it is made. Its time to finish a reply therefore includes playout, and how much reply audio it has sent when an interruption begins is not comparable with the others. Reply onset is not affected.
- **Simultaneous conversations.** The one- and two-process rows are how our server hosts sessions, not a Pipecat configuration: Pipecat deployments often run one process per bot. The four-process row is closer to that, and completed every turn at every level. An overloaded server falls behind instead of answering early: each of Pipecat's 127 turns counted as answered early at 48 followed a turn of the same caller that got no reply within the 15 s deadline, so the reply was a late one.

**Not tested**

- Its speech client passing audio on in smaller pieces.
- One voice-detection model shared by all pipelines of a process, which helped LiveKit.

## Voice Pipes

**How it ran**

- A commit with fixes found during this benchmark, not a release.
- An image built with only the features the benchmark uses.
- `during_processing = true`, which its setup wizard leaves off, in the matched and the default-settings tests. Like the other three, it then cancels a reply nobody has heard yet.
- It reaches the speech models directly; the other three go through our audio adapter, whose delay we measured ([above](#all-four-frameworks)).
- It interrupts after 60 ms of speech that also passes a loudness threshold.

**Numbers this affects**

- **Footprint.** The image size and memory are those of the reduced build.
- **Empty transcripts.** The recogniser returned no text on 6 of its CommonEval clips, more than for any other framework. It keeps less audio before the speech, and the recogniser's result depends on that. It drops an utterance with an empty transcript and waits for more speech.
- **Early replies.** On the pause questions its reply was audible before the question ended on 8 clips, the most of the four, and with its default settings it answered 10 of 186 questions early.

**Not tested**

- A released version, and a full-feature image.
