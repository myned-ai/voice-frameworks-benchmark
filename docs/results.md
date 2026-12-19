# Results

The rerun ran on one CPU-only Google Cloud `c3-highcpu-176` on 2026-12-15, with the tests of simultaneous conversations rerun on 2026-12-16, with the same three model servers for every framework and two CPU cores per framework. It follows the [rerun plan](plan-v1-rerun.md), including the deviations listed at its end. LiveKit ran again on 2026-12-18, on version 1.9.5 and on the same machine type, after [feedback from a LiveKit team member](notes.md#feedback-from-livekit). All reports, per-turn records and settings are in [results/rerun](../results/rerun) and [results/followup](../results/followup). [How to reproduce it](reproducing.md)

> [!IMPORTANT]
> We make Voice Pipes and wrote this benchmark. No framework ran exactly as it ships in the matched tests, and our setup affects some numbers: read them with the [notes and caveats](notes.md).

**How to read the tables**

- Frameworks are in alphabetical order. The "Better" column says which direction is better.
- "Heard" means the transcript covered at least 70% of the question's words and the reply started after the question ended. It does not mean the answer was right.
- A count such as `184 (96–100%)` is followed by its 95% Wilson interval as a share of the turns. Where two intervals overlap, the difference may be chance.
- The Hugging Face Speech-to-Speech column is the follow-up run of 2026-12-16 with its turn reopening on, as in the README. The run with the settings first planned is given under each table.
- The LiveKit column is LiveKit Agents 1.9.5, from the run of 2026-12-18. The published 1.9.1 numbers are given under each table. Voice Pipes and LiveKit 1.9.1 ran again in the same jobs as controls ([how they compared](#livekit-191-and-195)).

**Versions in this run**

| Framework | Version |
| --- | --- |
| Hugging Face Speech-to-Speech | `main` at `1b8347d`, 556 commits after 1.1.0 |
| LiveKit Agents | 1.9.5, with its OpenAI and Silero plugins at 1.9.5; 1.9.1 in the main run |
| Pipecat | 1.18.0 |
| Voice Pipes | 0.5.0 plus unreleased commits, at `ace3772` |

The models and their revisions are in the [methodology](methodology.md#real-model-workload).

An earlier run on 2026-12-13 (30 questions) is superseded; the [plan](plan-v1-rerun.md) lists what changed.

## Questions and other speakers

**All four heard almost every question, and the differences are inside the intervals.**

| Measure | Better | HF Speech-to-Speech | LiveKit | Pipecat | Voice Pipes |
| --- | --- | ---: | ---: | ---: | ---: |
| Questions heard, of 186 | higher | 184 (96–100%) | 184 (96–100%) | 186 (98–100%) | 183 (95–99%) |
| Other speakers (CommonEval) heard, of 166 | higher | 161 (93–99%) | 160 (92–98%) | 162 (94–99%) | 157 (90–97%) |

**Other settings**

| Setting | Questions heard, of 186 | Other speakers heard, of 166 |
| --- | ---: | ---: |
| HF Speech-to-Speech, settings first planned (reopening off) | 181 (94–99%) | 161 (93–99%) |
| LiveKit 1.9.5, early start on | 185 (97–100%) | not run |
| LiveKit 1.9.5, voice-detection turn rule | 182 (95–99%) | 160 (92–98%) |
| LiveKit 1.9.1, main run | 185 (97–100%) | 160 (92–98%) |
| LiveKit 1.9.1, early start on, main run | 184 (96–100%) | not run |

"Voice-detection turn rule" is one of LiveKit's built-in options, in place of the detector we wrote ([why ours is in the table](#livekits-voice-detection-turn-rule)).

A same-day control with the planned settings repeated the main run for Hugging Face Speech-to-Speech: 181, 161 and 118 heard, against 181, 161 and 117. On CommonEval's short clips the shared recogniser sometimes returned no text: on 6 clips for Voice Pipes, 3 for LiveKit, 2 for Hugging Face Speech-to-Speech and 1 for Pipecat.

Reports: [questions](../results/rerun/questions/report.md) · [CommonEval](../results/rerun/commoneval/report.md) · LiveKit 1.9.5: [questions](../results/followup/questions/report.md), [CommonEval](../results/followup/commoneval/report.md) · with reopening on: [questions](../results/rerun/questions-hf-reopen/report.md), [CommonEval](../results/rerun/commoneval-hf-reopen/report.md). Caveats: [all four](notes.md#all-four-frameworks) · [Hugging Face Speech-to-Speech](notes.md#hugging-face-speech-to-speech) · [LiveKit](notes.md#livekit-agents)

## Pauses inside the question

**Pipecat and LiveKit handled the most questions with a pause; Hugging Face Speech-to-Speech and Voice Pipes about six fewer, with overlapping intervals.**

137 questions with a pause inside them, synthetic speech. Each row is one outcome, and the four rows add up to 137.

| Measure | Better | HF Speech-to-Speech | LiveKit | Pipecat | Voice Pipes |
| --- | --- | ---: | ---: | ---: | ---: |
| Heard, and not answered early | higher | 125 (85–95%) | 130 (90–98%) | 131 (91–98%) | 124 (84–94%) |
| Reply audible before the question ended | lower | 7 | 5 | 1 | 8 |
| Replied to an incomplete question | lower | 2 | 1 | 5 | 3 |
| No reply | lower | 3 | 1 | 0 | 2 |

With the settings first planned, Hugging Face Speech-to-Speech had 117 (79–90%), 7, 7 and 6 in the four rows, and committed 27 of the 137 questions twice; with reopening on, 7. LiveKit 1.9.1 had the same four numbers in the main run as 1.9.5 here; with LiveKit's voice-detection turn rule, 1.9.5 had 129 (89–97%), 6, 1 and 1.

When the speaker carries on after a pause, Voice Pipes, LiveKit and Pipecat drop a reply that has not started playing. A reply that is already audible is an interruption instead. The faster a framework replies, the more often a long pause lets its reply start before the speaker resumes: most of Voice Pipes' early replies were on clips where LiveKit or Hugging Face Speech-to-Speech also replied early, and Pipecat, among the slowest to reply on this test, was rarely early.

Reports: [pauses](../results/rerun/pauses/report.md) · [LiveKit 1.9.5](../results/followup/pauses/report.md) · [with reopening on](../results/rerun/pauses-hf-reopen/report.md). Caveats: [Hugging Face Speech-to-Speech](notes.md#hugging-face-speech-to-speech) · [Pipecat](notes.md#pipecat)

## Reply time

**LiveKit and Voice Pipes are level. Pipecat and Hugging Face Speech-to-Speech are 0.2 to 0.5 s behind, and part of that gap comes from our setup.**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/reply-turns-dark.svg">
  <img src="images/reply-turns-light.svg" width="800" alt="Reply time of every turn that heard the question, matched settings, one dot per turn. Medians: HF Speech-to-Speech 2.41 s over 184 turns, LiveKit 1.92 s over 184, Pipecat 2.18 s over 186, Voice Pipes 1.93 s over 183.">
</picture>

Median reply times on the questions were 2.41 s for Hugging Face Speech-to-Speech, 1.92 s for LiveKit, 2.18 s for Pipecat and 1.93 s for Voice Pipes, which also had 1.93 s on the day LiveKit 1.9.5 ran. Reply time runs from the end of the question to when a caller would first hear the reply, over turns of the questions test that heard the question. For Hugging Face Speech-to-Speech the median was 2.33 s with the settings first planned, and with reopening on 1.94 s on CommonEval and 2.12 s on the pauses. Because only turns that heard the question count, compare frameworks with the paired differences, which use the clips both handled.

**Paired reply-time differences**

| Other framework minus Voice Pipes | Questions | CommonEval | Pauses |
| --- | ---: | ---: | ---: |
| HF Speech-to-Speech | 445 ms (355 to 514) | 171 ms (144 to 232) | 269 ms (206 to 364) |
| HF Speech-to-Speech, settings first planned | 366 ms (262 to 477) | 220 ms (159 to 300) | 196 ms (153 to 287) |
| LiveKit 1.9.5 | −5 ms (−41 to 28) | −1 ms (−21 to 15) | −13 ms (−48 to 35) |
| LiveKit 1.9.5, early start on | −50 ms (−76 to −6) | not run | not run |
| LiveKit 1.9.5, voice-detection turn rule | 154 ms (89 to 217) | −2 ms (−23 to 19) | 66 ms (10 to 134) |
| LiveKit 1.9.1, main run | 23 ms (−15 to 39) | 17 ms (−12 to 41) | 19 ms (−5 to 67) |
| LiveKit 1.9.1, early start on, main run | −41 ms (−81 to −17) | not run | not run |
| Pipecat | 242 ms (223 to 277) | 250 ms (230 to 287) | 196 ms (171 to 235) |

Median paired difference, with its 95% bootstrap interval over clips. A positive number means Voice Pipes replied sooner, a negative one that the other framework did. The first row is paired by clip with Voice Pipes' turns of the main run; the same-day control with reopening off gave 375, 206 and 218 ms. The LiveKit 1.9.5 rows are paired with Voice Pipes' turns of the same day.

**Run-to-run variation.** Each test ran once, apart from the controls. The control of 2026-12-16 was Hugging Face Speech-to-Speech with the settings first planned: its medians were 2.38 s, 1.94 s and 2.05 s on the three tests, against 2.33 s, 1.93 s and 2.05 s in the main run, a shift of up to about 50 ms. The controls of 2026-12-18, Voice Pipes and LiveKit 1.9.1, moved by up to 26 ms ([table](#livekit-191-and-195)). The intervals above cover the variation between clips, not between runs, so read a difference below about 50 ms as level.

LiveKit is level with Voice Pipes; with early start on, LiveKit is 50 ms faster. Early start ran with `max_speech_duration` at 60 s instead of LiveKit's default 10 s. When LiveKit ended the turn, an early reply was waiting on 168 of the 186 questions, and it used all 168. Against LiveKit 1.9.5 with early start off, on the same questions, it saved 41 ms (29 to 56).

Part of Pipecat's and Hugging Face Speech-to-Speech's gap comes from our setup: Pipecat's voice client collects 0.5 s of audio first, and Hugging Face Speech-to-Speech's final transcript waited a median of 192 ms in our recognition server (155 ms with the settings first planned). All of these differences are small next to the about 1.8 s or more that every framework needs, most of it the 600 ms of silence that ends a turn and the models.

Caveats: [all four](notes.md#all-four-frameworks) · [Hugging Face Speech-to-Speech](notes.md#hugging-face-speech-to-speech) · [Pipecat](notes.md#pipecat)

### LiveKit's voice-detection turn rule

Our LiveKit server ends a turn with a small detector we wrote, which waits for the final transcript. We also ran LiveKit 1.9.5 with its voice-detection turn rule (`turn_detection="vad"`) and the same 600 ms delay. This is one of LiveKit's built-in options. It is not LiveKit's default, and not what the LiveKit team member suggested, which was LiveKit's turn detector model with both delays at the matched value. We did not test that; the model runs only in the [default-settings test](#default-settings).

| LiveKit 1.9.5, median reply time | Questions | CommonEval | Pauses |
| --- | ---: | ---: | ---: |
| Our detector, in the main tables | 1.92 s | 1.74 s | 1.90 s |
| LiveKit's voice-detection turn rule | 2.18 s | 1.76 s | 2.02 s |
| Voice Pipes, same day | 1.93 s | 1.75 s | 1.84 s |

The difference comes from turns that LiveKit ended twice. This rule ends the turn 600 ms after the speech if it has any transcript, even an incomplete one; with none, it waits for the first. Our recogniser sends text only for a finished segment, so on a question with a pause in it the last part can still be missing. When it arrives, LiveKit ends the turn again and starts the reply over. That happened on 75 of the 186 questions (the report's 81 also counts turns ended during a pause). Over the questions heard both ways, the reply came a median 516 ms later than with our detector on the 73 where the turn ended twice, and 7 ms sooner on the other 109. A recogniser that streams its text may not show this; we did not test one.

**The rule we set before the run pointed the other way.** It compared only how many questions and pauses each detector handled. LiveKit's voice-detection rule passed it, so as written it should be in the main tables, where it would have made LiveKit slower. After seeing the results we kept our detector, which is the outcome in LiveKit's favour. The reason is the one we wrote it for: the matched tests compare the frameworks under one rule, which is to reply only once the final transcript is in. LiveKit's voice-detection rule does not wait for it. Ours is not perfect either: in this run a transcript arrived after the reply had started on 1 question and 4 pauses with our detector, and on 3 and 5 with LiveKit's rule. [What we left out of the rule](../CHANGELOG.md#020-run-on-2026-12-18)

### LiveKit 1.9.1 and 1.9.5

**The version alone did not change reply time.** 1.9.1 and 1.9.5 differed by a median of 3 ms on the questions, 1 ms on CommonEval and 5 ms on the pauses, all with intervals that include zero. The two controls show how far a second run on another day moves the numbers:

| Median reply time | Questions | CommonEval | Pauses |
| --- | ---: | ---: | ---: |
| LiveKit 1.9.1, main run | 1,921 ms | 1,753 ms | 1,912 ms |
| LiveKit 1.9.1, 2026-12-18 | 1,941 ms | 1,752 ms | 1,913 ms |
| LiveKit 1.9.5, 2026-12-18 | 1,919 ms | 1,742 ms | 1,901 ms |
| Voice Pipes, main run | 1,929 ms | 1,779 ms | 1,851 ms |
| Voice Pipes, 2026-12-18 | 1,930 ms | 1,752 ms | 1,841 ms |

Both controls stayed within the 50 ms we had set as the limit, and heard as many questions as in the main run, except one pause question fewer for LiveKit 1.9.1. Two images were rebuilt for this run: the speech recogniser's, from the same sources, and LiveKit 1.9.1's, with the same Python packages as the published image and our updated server. The 1.9.1 control gives each session its own detector object on one shared model, where the published tests with real models shared the object too.

## Runtime footprint

**Voice Pipes' own process used about a third of the CPU of the other three and the least memory. Every framework's share is small next to the models.**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/footprint-dark.svg">
  <img src="images/footprint-light.svg" width="800" alt="Runtime CPU during a turn: HF Speech-to-Speech 5.6%, LiveKit 5.2%, Pipecat 5.6%, Voice Pipes 1.7%. Peak runtime memory: HF Speech-to-Speech 1,624 MiB, LiveKit 197 MiB, Pipecat 236 MiB, Voice Pipes 79 MiB. Framework process only.">
</picture>

| Measure | Better | HF Speech-to-Speech | LiveKit | Pipecat | Voice Pipes |
| --- | --- | ---: | ---: | ---: | ---: |
| CPU during a turn | lower | 5.6% | 5.2% | 5.6% | 1.7% |
| Memory at rest | lower | 1,560 MiB | 144 MiB | 96 MiB | 45 MiB |
| Peak memory | lower | 1,624 MiB | 197 MiB | 236 MiB | 79 MiB |
| Image | lower | 775 MiB | 283 MiB | 141 MiB | 60 MiB |
| Time to ready | lower | 17.8 s | 3.9 s | 3.3 s | 1.9 s |

Framework container only, from the questions test; 100% is one core. The shared models used far more: about 21% for recognition, 16% for the language model and 14% for the voice, averaged over the run. Peak memory comes from the questions test, which opens a new session for every question; in one long conversation with stand-in models it was 1,602 MiB for Hugging Face Speech-to-Speech, 166 MiB for LiveKit, 132 MiB for Pipecat and 58 MiB for Voice Pipes ([report](../results/rerun/concurrency-one/report.md), [LiveKit](../results/followup/concurrency-one/report.md)). LiveKit 1.9.1 in the main run used 5.2% CPU, 143 MiB at rest and 198 MiB at its peak, and 168 MiB in one long conversation. [Footprint method](methodology.md#runtime-footprint)

The peak memory in the table is not the memory of a single call. The test ran in ten parts; in each, one process per framework served about 22 sessions one after another, 3 of them warm-ups, and the figure is the highest value over the ten. The default-settings test ran in eight parts of about 26 sessions. The one-conversation figures above are one process serving one call.

These are the matched settings, which turn off the turn-detection models that LiveKit, Pipecat and Voice Pipes run by default. With each framework's default settings, in the same questions test, peak memory was 1,690 MiB for Hugging Face Speech-to-Speech, 526 MiB for LiveKit, 714 MiB for Pipecat and 172 MiB for Voice Pipes, and CPU during a turn 7.2%, 11.5%, 13.5% and 2.5% ([report](../results/rerun/defaults-questions/report.md), [LiveKit](../results/followup/defaults-questions/report.md)). LiveKit 1.9.1 had 522 MiB and 11.7%.

Caveats: [all four](notes.md#all-four-frameworks) · [Hugging Face Speech-to-Speech](notes.md#hugging-face-speech-to-speech) · [Voice Pipes](notes.md#voice-pipes)

## Simultaneous conversations

**With stand-in models, on two cores and one process, Voice Pipes and LiveKit completed every turn at 64 conversations, with a median reply time of 1.64 s and 6.5 s respectively. With four processes on four cores, LiveKit and Pipecat completed every turn at 64 in under 2 s.**

A turn counts as completed if its reply starts within 15 s, so a median of several seconds means an overloaded server, not a usable call. Hugging Face Speech-to-Speech with live transcription off came out much like LiveKit: 763 of 768 turns, 8.1 s.

Stand-in models that answer after a fixed delay, so this measures the frameworks' own overhead and not a deployment with real models; two framework cores unless a row says otherwise, three passes.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/concurrency-dark.svg">
  <img src="images/concurrency-light.svg" width="800" alt="Share of turns completed at 32, 48 and 64 simultaneous conversations with stand-in models. HF Speech-to-Speech, one process on two cores: 99%, 97%, 7%; with live transcription off: 100%, 99%, 99%. LiveKit, one process on two cores: 100% at every level; four processes on four cores: 100% at every level. Pipecat, one process on two cores: 100%, 8%, 0%; four processes on four cores: 100% at every level. Voice Pipes, one process on two cores: 100% at every level.">
</picture>

Turns completed (heard, with at least 90% of the reply delivered) and median reply time. The reply time is given where at least 90% of the turns completed; below that it would describe only the turns that got through.

| Framework and layout | 32 conversations | 48 | 64 |
| --- | ---: | ---: | ---: |
| HF Speech-to-Speech | 381 / 384 · 1.93 s | 558 / 576 · 10.5 s | 57 / 768 |
| HF Speech-to-Speech, live transcription off | 384 / 384 · 1.68 s | 574 / 576 · 1.72 s | 763 / 768 · 8.1 s |
| LiveKit, one process (our server, one voice-detection model for all) | 384 / 384 · 1.68 s | 576 / 576 · 1.87 s | 768 / 768 · 6.5 s |
| LiveKit, two processes (our server) | 384 / 384 · 1.67 s | 576 / 576 · 1.72 s | 700 / 768 · 6.3 s |
| LiveKit, four processes on four cores | 384 / 384 · 1.66 s | 576 / 576 · 1.67 s | 768 / 768 · 1.67 s |
| Pipecat, one process (our server, one voice-detection model each) | 384 / 384 · 2.35 s | 45 / 576 | 0 / 768 |
| Pipecat, two processes (our server) | 384 / 384 · 1.79 s | 319 / 576 | 10 / 768 |
| Pipecat, four processes on four cores | 384 / 384 · 1.77 s | 576 / 576 · 1.77 s | 768 / 768 · 1.80 s |
| Voice Pipes | 384 / 384 · 1.64 s | 576 / 576 · 1.64 s | 768 / 768 · 1.64 s |

More completed turns and a shorter reply time are better. The one- and two-process rows for LiveKit and Pipecat show how our benchmark servers host sessions, all in one or two Python processes, not how either framework is deployed: LiveKit's own worker runs each call in its own process, and Pipecat deployments often run one process per bot. We did not test one process per call.

**What changed for LiveKit.** In the main run's tests of simultaneous conversations our server loaded one voice-detection model per session. It now loads one per process, with a detector for each session, as a LiveKit team member suggested. In the first pass of the one-process test all three forms ran in the same jobs:

| LiveKit, one process, first pass | Turns at 64 | CPU at 32 | Peak memory at 32 |
| --- | ---: | ---: | ---: |
| 1.9.1, one model per session, as published | 104 / 256 | 136% | 505 MiB |
| 1.9.5, one model per session | 107 / 256 | 133% | 488 MiB |
| 1.9.5, one model per process | 256 / 256 | 123% | 295 MiB |

So the gain comes from sharing the model, not from the version. These are single passes. Pipecat's pipelines still load a model each; we did not test sharing it there.

| LiveKit 1.9.1, main run | 32 conversations | 48 | 64 |
| --- | ---: | ---: | ---: |
| One process | 384 / 384 · 1.68 s | 576 / 576 · 2.39 s | 321 / 768 |
| Two processes | 384 / 384 · 1.67 s | 576 / 576 · 2.36 s | 278 / 768 |
| Four processes on four cores | 384 / 384 · 1.66 s | 576 / 576 · 1.67 s | 768 / 768 · 1.68 s |

**How calls were split between LiveKit's two processes.** Sessions each process accepted on 1.9.5, larger first, in our server and not LiveKit's worker:

| Conversations | Pass 1 | Pass 2 | Pass 3 |
| --- | ---: | ---: | ---: |
| 8 | 4 / 4 | 6 / 2 | 8 / 0 |
| 16 | 12 / 4 | 15 / 1 | 14 / 2 |
| 32 | 16 / 16 | 20 / 12 | 23 / 9 |
| 48 | 24 / 24 | 24 / 24 | 25 / 23 |
| 64 | 33 / 31 | 37 / 27 | 33 / 31 |

At 32 conversations the smaller process had 39% of the sessions over the three passes, above the 35% we had set as the limit for an even split, though one pass was 23 to 9. At 8 and 16 it was uneven. We did not record it for LiveKit 1.9.1 or Pipecat.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/concurrency-cpu-dark.svg">
  <img src="images/concurrency-cpu-light.svg" width="800" alt="Framework CPU from 1 to 32 simultaneous conversations with stand-in models, one process on two cores. At 32: HF Speech-to-Speech 199%, Pipecat 141%, LiveKit 123%, Voice Pipes 27%, where 100% is one core.">
</picture>

At 32 conversations Hugging Face Speech-to-Speech used 199% of a core (121% with live transcription off), Pipecat 141%, LiveKit 123% (136% on 1.9.1) and Voice Pipes 27%. Pipecat's single process levelled off at about 1.4 cores; LiveKit's used up to 1.8. A second process on the same two cores helped Pipecat (319 instead of 45 turns at 48). For LiveKit it shortened the reply time at 48 (1.72 s instead of 1.87 s) and completed fewer turns at 64, all of them lost in one of the three passes. This is capacity per two cores under a demanding calling pattern, not the most any framework can serve.

Over one hour with 8 callers, framework memory went from 1,791 to 1,837 MiB for Hugging Face Speech-to-Speech, 191 to 228 MiB for LiveKit 1.9.5, 218 to 221 MiB for Pipecat and 70 to 73 MiB for Voice Pipes. LiveKit 1.9.1 went from 247 to 612 MiB. Here the version appears to make the difference: with one voice-detection model per session, as in the main run, 1.9.5 went from 234 to 271 MiB. Each is a single run, and 1.9.1 ran two days earlier. LiveKit ran inside our WebSocket server and not its own worker. Its sessions keep their history until they close, by design, and these stayed open for the whole hour. Report: [main run](../results/rerun/concurrency-soak/report.md), [LiveKit 1.9.5](../results/followup/concurrency-soak/report.md) · Memory over the hour: [main run](../results/rerun/concurrency-soak/memory.json), [LiveKit 1.9.5](../results/followup/concurrency-soak/memory.json)

Reports: [one process](../results/rerun/concurrency-one/report.md) · [two processes](../results/rerun/concurrency-two/report.md) · [four processes on four cores](../results/rerun/concurrency-four/report.md) · [live transcription off](../results/rerun/concurrency-nolive/report.md) · LiveKit 1.9.5: [one process](../results/followup/concurrency-one/report.md), [two](../results/followup/concurrency-two/report.md), [four](../results/followup/concurrency-four/report.md). Caveats: [all four](notes.md#all-four-frameworks) · [Hugging Face Speech-to-Speech](notes.md#hugging-face-speech-to-speech) · [LiveKit](notes.md#livekit-agents) · [Pipecat](notes.md#pipecat). [Method](concurrency.md)

## Interruptions

**Every framework stopped every reply while it was playing, and none tells a backchannel from an interruption in these settings.**

30 different interruptions, one per question ([report](../results/rerun/interruptions/report.md), [LiveKit 1.9.5](../results/followup/interruptions/report.md)).

| Measure | Better | HF Speech-to-Speech | LiveKit | Pipecat | Voice Pipes |
| --- | --- | ---: | ---: | ---: | ---: |
| Interruptions stopped while the reply played, of 30 | higher | 30 | 30 | 30 | 30 |
| Stop signal, median | lower | 243 ms | 281 ms | 244 ms | 250 ms |
| Reply audio sent after the interruption began, median | not comparable | 530 ms | 555 ms | 200 ms | 330 ms |

The stop signal is timed at our client, from sending the first interrupting frame to receiving the framework's stop message, not at the caller's speaker. The last row counts audio the server sent, not audio a caller heard, so it is not a measure of how fast the reply went quiet. LiveKit interrupts here after 60 ms of speech, the matched setting; with its 500 ms default the two medians were 691 ms and 1,095 ms. On 1.9.1 in the main run they were 282 and 585 ms, and 681 and 1,040 ms with the default.

**Backchannels.** A short "I see" or "uh-huh" while the reply played stopped the reply in every framework, on every clip it reached ([report](../results/rerun/backchannels/report.md), [LiveKit 1.9.5](../results/followup/backchannels/report.md)). LiveKit pauses the reply first; once the backchannel is transcribed it drops the paused reply and answers the backchannel.

Caveats: [LiveKit](notes.md#livekit-agents) · [Pipecat](notes.md#pipecat). [Method](methodology.md#interruptions)

## Default settings

**With its own defaults, each framework picks a different trade-off. On the questions LiveKit and Pipecat reply soonest and Hugging Face Speech-to-Speech waits longest; on the pauses Pipecat waits longest. Hugging Face Speech-to-Speech hears the most on both.**

Each framework with its own turn-taking defaults, the same models and prompt ([questions](../results/rerun/defaults-questions/report.md), [pauses](../results/rerun/defaults-pauses/report.md); LiveKit 1.9.5: [questions](../results/followup/defaults-questions/report.md), [pauses](../results/followup/defaults-pauses/report.md)). Voice Pipes uses what its setup wizard writes, plus `during_processing = true`, so all four cancel a reply nobody has heard yet.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/reply-dark.svg">
  <img src="images/reply-light.svg" width="800" alt="Median reply time on the questions. Matched settings: HF Speech-to-Speech 2.41 s, LiveKit 1.92 s, Pipecat 2.18 s, Voice Pipes 1.93 s. Default settings: HF Speech-to-Speech 2.11 s, LiveKit 1.25 s, Pipecat 1.37 s, Voice Pipes 1.54 s.">
</picture>

| Measure | Better | HF Speech-to-Speech | LiveKit | Pipecat | Voice Pipes |
| --- | --- | ---: | ---: | ---: | ---: |
| Questions heard, of 186 | higher | 185 (97–100%) | 170 (86–95%) | 180 (93–99%) | 170 (86–95%) |
| Questions answered early | lower | 1 | 13 | 2 | 10 |
| Pauses heard and not early, of 137 | higher | 133 (93–99%) | 111 (74–87%) | 124 (84–94%) | 124 (84–94%) |
| Median reply time, questions heard | lower | 2.11 s | 1.25 s | 1.37 s | 1.54 s |
| Median reply time, pauses heard | lower | 2.40 s | 1.34 s | 4.09 s | 2.28 s |

LiveKit 1.9.1 in the main run heard 170 questions, answered 13 early and handled 113 pauses, with median reply times of 1.30 s and 1.34 s. Only Voice Pipes ran beside 1.9.5 as a control here (170 and 124, 1.54 s and 2.30 s), so the step from 1.30 to 1.25 s can be the version or the day. With LiveKit's default 10 s limit on early start, an early reply was waiting and used on 142 of the 186 questions and 113 of the 137 pauses.

LiveKit's defaults here are its bundled voice detection, its turn detector model that runs on the agent's own CPU (`turn-detector-v1-mini`), early start on, and no interruptions in the first 3 s of a reply. Pipecat and Voice Pipes use Smart Turn, and Hugging Face Speech-to-Speech its own voice detection and reply hold. Each default decides differently when to reply, so these reply times mostly show that choice. The order also depends on the test: Pipecat is second fastest on the questions and slowest on the pauses.

Caveats: [all four](notes.md#all-four-frameworks) · [LiveKit](notes.md#livekit-agents)

## Limitations

- One server type, CPU only, one set of models. English only: 186 questions from five speakers, 166 CommonEval clips, and synthetic speech for pauses, interruptions and backchannels.
- We check whether a framework heard at least 70% of the question's words, not whether the answer was right.
- Each framework decides on its own that the speaker has finished. The settings are aligned, the implementations are not. [Endpoint alignment](methodology.md#endpoint-alignment)
- Voice Pipes reaches the speech services directly, and the other three go through our audio adapter. LiveKit runs over our WebSocket server instead of its usual WebRTC room. [Transport differences](methodology.md#transport-and-provider-differences)
- The shared int8 recogniser sometimes returns empty text for short clips, depending on the silence around the speech. It affected Voice Pipes most.
- A few replies counted as early would not have been heard. The framework had told the client to stop 17 to 179 ms before the first sound would have played, and our client counted the reply anyway. In the main tables this is 1 question each for LiveKit and Voice Pipes; 2 pauses for Voice Pipes and 1 each for LiveKit and Hugging Face Speech-to-Speech; and, with default settings, 1 question for Voice Pipes and 1 pause for Pipecat. We left the scores as they are, because the records don't settle whether the caller would then have had a proper reply. It explains LiveKit's 184 questions on 1.9.5 against 185 on 1.9.1. The tests of simultaneous conversations did not save the stop messages, so we could not check them.
- Reply time ends when a client that plays the audio as it arrives would reach the first sound of the reply. It doesn't include a sound card or speaker.
- Each test with real models ran once per framework version and setting, on one machine. The repeated runs moved a median reply time by up to about 50 ms.
- LiveKit 1.9.5 ran three days after Pipecat's main run and two days after Hugging Face Speech-to-Speech's follow-up, and neither was repeated.
- The tests of simultaneous conversations ran three passes on one machine and carry no intervals. LiveKit 1.9.1 and Voice Pipes ran beside LiveKit 1.9.5 in the first pass only.
- Not measured: recovery after a false interruption, tokens spent on cancelled replies, and anything over WebRTC.
