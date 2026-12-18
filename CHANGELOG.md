# Change log

The last number changes for corrections to text that leave every measured number as it was. The middle number changes when settings change or tests are run again, so that published numbers change. Only those versions are tagged as releases.

## 0.2.0 (planned, not yet run)

A LiveKit team member suggested six changes on the [forum thread](https://community.livekit.io/t/review-request-did-we-run-livekit-agents-fairly-in-our-cpu-only-framework-benchmark/2780). This entry was written before the run, and is replaced by what happened once the run is done. Pipecat, Hugging Face Speech-to-Speech and Voice Pipes run as before.

Planned:

- Every LiveKit test rerun on `livekit-agents` 1.9.5, with the 1.9.1 setup and Voice Pipes rerun the same day as controls. The 1.9.1 numbers stay beside the new ones.
- Early start in the matched test with `max_speech_duration` 60, and how often early start fired and was reused. The default-settings row keeps LiveKit's own 10 s.
- The Silero voice-detection model loaded once per process, with one detector object per session.
- How calls were split between processes in the two-process test.
- Our wait-for-transcripts turn detector measured against LiveKit's own voice-detection endpointing at 600 ms.

Not in this version: LiveKit's worker with one process per call, and a memory test that opens and closes calls. Both are new test designs and need all four frameworks. The four-process rows do not become LiveKit's headline, because they use four cores and every other headline uses two. LiveKit's turn detector model stays out of the matched test, where Pipecat's and Voice Pipes' models are off too; it is in the default-settings test.

Rules fixed before the run:

- **Turn detection.** LiveKit's own endpointing replaces our detector in LiveKit's matched column if it hears at least as many questions as our detector, minus two, and has at least as many pauses "heard, and not answered early", minus two. Otherwise ours stays. Both are published.
- **Call split.** Checked before the run with two LiveKit processes at 32 conversations. If either process takes under 35% of the calls, the split is made even for LiveKit and Pipecat alike, and Pipecat's two- and four-process rows are rerun too.
- **Controls.** If the median reply time of a control (Voice Pipes on questions, other speakers and pauses; LiveKit 1.9.1 on questions) is more than 50 ms from its published value, LiveKit's published reply times stay in the main tables and the new ones go in a table beside them with the same-day Voice Pipes numbers.
- Results are published whichever way they move.

## 0.1.1 (2026-12-18)

- Correction: the peak memory of the questions test is not a per-call figure. It is the highest of ten processes, each of which served about 22 sessions one after another. No number changed.

## 0.1.0 (2026-12-17)

After a first reply from a LiveKit team member ([notes](docs/notes.md#feedback-from-livekit)):

- The default-settings test names the turn detector model LiveKit ran with.
- The one- and two-process rows for LiveKit and Pipecat are labelled as how our servers host sessions.
- Footprint with default settings added beside the matched footprint.
- No test was rerun.

## 0.0.0 (2026-12-17)

First public results. We asked the maintainers of the frameworks we compared to review how we ran them.
