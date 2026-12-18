# Change log

A new version is released when settings change or tests are run again, so that published numbers change. Each release is a git tag. Corrections to text that leave every measured number as it was are listed under the next release.

## 0.2.0 (planned, not yet run)

A LiveKit team member suggested six changes on the [forum thread](https://community.livekit.io/t/review-request-did-we-run-livekit-agents-fairly-in-our-cpu-only-framework-benchmark/2780). This entry was written before the run, and is replaced by what happened once the run is done. Pipecat and Hugging Face Speech-to-Speech are not rerun, and their numbers do not change. Voice Pipes runs unchanged, as a control.

Planned:

- Every LiveKit test rerun on `livekit-agents` 1.9.5. LiveKit 1.9.1 with the published settings and Voice Pipes run in the same jobs on the questions, other speakers, pauses, interruptions and backchannels, and Voice Pipes on the default-settings tests, so that each comparison uses turns from the same day. The 1.9.1 control loads one voice-detection model per process, as the published tests with real models did, with a detector object per session where they shared one. In the tests of simultaneous conversations, the first pass of the one- and two-process tests also runs LiveKit 1.9.1 as published, and the one-process pass Voice Pipes; the other passes, the four-process test and the one-hour test have no control. The 1.9.1 numbers stay beside the new ones.
- Both LiveKit images install every other package at the version in the published 1.9.1 image (`livekit/constraints.txt`), so the 1.9.1 control and 1.9.5 differ only in `livekit-agents` and its OpenAI and Silero plugins. `livekit-agents` 1.9.5 declares the same dependencies as 1.9.1. A fresh install on 2026-12-18 would have picked newer releases of four packages: numpy 2.5.5, openai 3.73.0, livekit-api 2.1.0 and av 19.1.0, where the images have 2.4.6, 3.68.0, 2.0.1 and 18.1.1.
- Early start in the matched test with `max_speech_duration` 60. For every turn we record whether an early reply was still waiting when LiveKit ended the turn, and whether LiveKit used it instead of generating a new one. An early reply that was started and cancelled before the turn ended is not counted. The default-settings row keeps LiveKit's own 10 s, and the same two counts are recorded for it. The published early-start row ran on 1.9.1 with the 10 s limit, so against it the new row changes the version, the limit and the day at once; only early start on against off, on 1.9.5 and the same day, is a clean comparison.
- The Silero voice-detection model loaded once per process when the server starts, with one detector object per session. The one-hour test and one pass of the one-process test also run on 1.9.5 with a model per session, as published, so the effect of the version can be told from the effect of sharing the model in those two tests. In the two- and four-process rows the two effects cannot be separated.
- How sessions were split between processes in the two-process test. This is how our server accepts connections, not LiveKit's worker.
- Our wait-for-transcripts turn detector measured against LiveKit's own voice-detection turn rule, with the same voice detection and the same 600 ms delay.
- The backchannel check with the client listening for 3.5 s after the stop signal, as published.

Not in this version: LiveKit's worker with one process per call, and a memory test that opens and closes calls. Both are new test designs and need all four frameworks. The four-process rows do not become LiveKit's headline, because they use four cores and every other headline uses two. LiveKit's turn detector model stays out of the matched test, where Pipecat's and Voice Pipes' models are off too; it is in the default-settings test.

Rules fixed before the run:

- **Turn detection.** LiveKit's own turn rule replaces our detector in LiveKit's rows of the questions, other speakers and pauses tables if it hears at least as many of the 186 questions as our detector, minus two, and has at least as many of the 137 pauses "heard, and not answered early", minus two (the `ok` counts of the questions and pauses reports; the other speakers test is not part of the rule). The rows are then marked as a different turn rule from the other three frameworks, and the other tests keep our detector. Otherwise ours stays everywhere. Both are published.
- **Session split.** Read from the two-process jobs at 32 conversations: the smaller process's sessions summed over the three passes, out of 96. Under 35%, the split counts as uneven; the two-process rows of LiveKit, published and new, are then marked as such, and a test with an even split, for LiveKit and Pipecat alike, goes to a later version. The split is reported either way.
- **Controls.** If the median reply time (`audible_ms`) of a control on the questions, other speakers or pauses (Voice Pipes, or LiveKit 1.9.1) is more than 50 ms from its published value (the median over heard turns in the published report; for the LiveKit control, the published LiveKit row), then for that test LiveKit's published reply times stay in the main table and the new ones go in a table beside it with the same-day Voice Pipes numbers. Each test is judged on its own. If a test's controls pass, Voice Pipes keeps its published numbers in the main table; the differences between LiveKit and Voice Pipes use the same-day turns, and the same-day Voice Pipes median is shown wherever the two are ranked. The controls on the interruptions, backchannels and default-settings tests are reported and not part of this rule.

Clarified on 2026-12-18 while the run was in progress, before any result of the tests with real models was read:

- In the turn detection rule, "our detector" is the LiveKit 1.9.5 row with our detector from the same run, not the published 1.9.1 row.
- If a test's controls fail, LiveKit's whole published row stays in the main table for that test, outcome counts included, and the whole new row goes in the table beside it. Reply times and counts from different runs are not mixed in one row.
- In the tests of simultaneous conversations, 1.9.5 is compared with its controls on the first pass only, the one they share.
- Results are published whichever way they move.

Corrections:

- 2026-12-18: the peak memory of the questions test is not a per-call figure. It is the highest of ten processes, each of which served about 22 sessions one after another. No number changed.

## 0.1.0 (2026-12-17)

After a first reply from a LiveKit team member ([notes](docs/notes.md#feedback-from-livekit)):

- The default-settings test names the turn detector model LiveKit ran with.
- The one- and two-process rows for LiveKit and Pipecat are labelled as how our servers host sessions.
- Footprint with default settings added beside the matched footprint.
- No test was rerun.

## 0.0.0 (2026-12-17)

First public results. We asked the maintainers of the frameworks we compared to review how we ran them.
