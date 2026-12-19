# Change log

A new version is released when settings change or tests are run again, so that published numbers change. Each release is a git tag. Corrections to text that leave every measured number as it was are listed under the next release.

## 0.2.0 (run on 2026-12-18)

A LiveKit team member suggested six changes on the [forum thread](https://community.livekit.io/t/review-request-did-we-run-livekit-agents-fairly-in-our-cpu-only-framework-benchmark/2780). We ran every LiveKit test again on `livekit-agents` 1.9.5, with LiveKit 1.9.1 and Voice Pipes as controls. Pipecat and Hugging Face Speech-to-Speech were not rerun, and their numbers do not change. [Each point and what we did](docs/notes.md#feedback-from-livekit) · This entry [before the run](https://github.com/myned-ai/voice-frameworks-cpu-benchmark/blob/411a32f/CHANGELOG.md) and [with the clarifications made during it](https://github.com/myned-ai/voice-frameworks-cpu-benchmark/blob/04af568/CHANGELOG.md)

What changed in the results:

- The LiveKit column is now 1.9.5. The 1.9.1 numbers stay beside it on the results page.
- One voice-detection model per process instead of one per session. At 64 conversations one LiveKit process completes 768 of 768 turns instead of 321, with a median reply time of 6.5 s.
- Over one hour LiveKit's memory goes from 191 to 228 MiB instead of 247 to 612 MiB. The smaller growth appears to come from the version, not from the shared model; each is a single run.
- Reply time with the matched settings did not change. With early start on and its limit at 60 s, an early reply was waiting and used on 168 of 186 questions, and LiveKit is 50 ms faster than Voice Pipes.
- The controls passed on all three tests; the largest shift was 26 ms.
- The split between LiveKit's two processes counts as even by the rule below: the smaller process had 37 of 96 sessions, though one pass was 23 to 9.

**We did not follow our own turn detection rule.** It was ours, not one of the suggestions: the LiveKit team member suggested LiveKit's turn detector model, and we compared our detector with LiveKit's plain voice-detection rule instead. LiveKit's voice-detection rule passed: 182 questions heard against 184 with our detector, and 129 pauses against 130. As written, it should have replaced our detector in LiveKit's rows.

- The rule we committed left out a condition from our plan, an unpublished draft: that LiveKit's rule never replies before the final transcript. We dropped it because our own detector did not meet it either, on 4 pauses in the published run, and put nothing about replies that start before the final transcript, or about reply time, in its place.
- In this run a transcript arrived after the reply had started on 3 questions and 5 pauses with LiveKit's rule, and on 1 and 4 with our detector. With the condition, LiveKit's rule would not have replaced ours.
- Applying the rule as written would have made LiveKit slower in the main tables: 2.18 s instead of 1.92 s on the questions and 2.02 s instead of 1.90 s on the pauses.
- We kept our detector, which is the outcome in LiveKit's favour. We decided this after seeing the results. Both are published. [The numbers and the reason](docs/results.md#livekits-voice-detection-turn-rule)

How it ran:

- Both LiveKit images install every other Python package at the version in the published 1.9.1 image (`livekit/constraints.txt`), so the 1.9.1 control and 1.9.5 differ only in `livekit-agents` and its OpenAI and Silero plugins. `livekit-agents` 1.9.5 declares the same dependencies as 1.9.1. A fresh install on 2026-12-18 would have picked newer releases of four packages: numpy 2.5.5, openai 3.73.0, livekit-api 2.1.0 and av 19.1.0, where the images have 2.4.6, 3.68.0, 2.0.1 and 18.1.1.
- The speech recogniser's image was rebuilt from the same sources, and LiveKit 1.9.1's with the same Python packages and our updated server. In the tests with real models this control has a detector object per session on one shared model, where the published tests shared the object too; in the tests of simultaneous conversations it loads one model per session, as published. The other images are the published ones.
- The default-settings tests had Voice Pipes as the only control, so a change there can be the version or the day.
- Found after the run: our client counts a reply as early even if the framework stopped it before its first sound would have played. It affects at most 2 turns per framework in any of the main tables, and Voice Pipes most. The scores are unchanged. [Counts](docs/results.md#limitations)
- The 50 ms limit for the controls is about as large as the shift we had seen between two runs, so it only catches a larger one.

Not in this version: LiveKit's worker with one process per call, and a memory test that opens and closes calls. Both are new test designs and need all four frameworks. The four-process rows did not become LiveKit's headline, because they use four cores and every other headline uses two. LiveKit's turn detector model stayed out of the matched test, where Pipecat's and Voice Pipes' models are off too; it is in the default-settings test.

Rules fixed before the run:

- **Turn detection.** LiveKit's own turn rule replaces our detector in LiveKit's rows of the questions, other speakers and pauses tables if it hears at least as many of the 186 questions as our detector, minus two, and has at least as many of the 137 pauses "heard, and not answered early", minus two (the `ok` counts of the questions and pauses reports; the other speakers test is not part of the rule). The rows are then marked as a different turn rule from the other three frameworks, and the other tests keep our detector. Otherwise ours stays everywhere. Both are published.
- **Session split.** Read from the two-process jobs at 32 conversations: the smaller process's sessions summed over the three passes, out of 96. Under 35%, the split counts as uneven; the two-process rows of LiveKit, published and new, are then marked as such, and a test with an even split, for LiveKit and Pipecat alike, goes to a later version. The split is reported either way.
- **Controls.** If the median reply time (`audible_ms`) of a control on the questions, other speakers or pauses (Voice Pipes, or LiveKit 1.9.1) is more than 50 ms from its published value (the median over heard turns in the published report; for the LiveKit control, the published LiveKit row), then for that test LiveKit's published reply times stay in the main table and the new ones go in a table beside it with the same-day Voice Pipes numbers. Each test is judged on its own. If a test's controls pass, Voice Pipes keeps its published numbers in the main table; the differences between LiveKit and Voice Pipes use the same-day turns, and the same-day Voice Pipes median is shown wherever the two are ranked. The controls on the interruptions, backchannels and default-settings tests are reported and not part of this rule.
- Results are published whichever way they move.

Clarified on 2026-12-18 while the run was in progress, before any result of the tests with real models was read (50 of the 89 jobs had finished):

- In the turn detection rule, "our detector" is the LiveKit 1.9.5 row with our detector from the same run, not the published 1.9.1 row.
- If a test's controls fail, LiveKit's whole published row stays in the main table for that test, outcome counts included, and the whole new row goes in the table beside it. Reply times and counts from different runs are not mixed in one row.
- In the tests of simultaneous conversations, 1.9.5 is compared with its controls on the first pass only, the one they share.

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
