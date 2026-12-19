<div align="center">

<img src="docs/images/logo.svg" width="56" alt="">

# Voice Frameworks CPU Benchmark

A reproducible, CPU-only benchmark of four voice-agent frameworks, by the makers of Voice Pipes.

<a href="LICENSE"><img src="docs/images/badge-apache.svg" alt="Licence: Apache-2.0"></a> <a href="docs/running.md"><img src="docs/images/badge-python.svg" alt="Python"></a> <a href="docs/running.md#installation-and-image-builds"><img src="docs/images/badge-docker.svg" alt="Docker"></a> <a href="docs/methodology.md"><img src="docs/images/badge-cpu.svg" alt="CPU inference"></a>

[Results](docs/results.md) · [Documentation](#documentation) · [Contributing](#contributing)

</div>

---

> [!IMPORTANT]
> We make Voice Pipes, one of the four frameworks compared, and we wrote this benchmark. Read the results with the [notes and caveats](docs/notes.md).

## Why this benchmark

Comparisons of voice-agent frameworks usually change the models and the hardware along with the framework, so they cannot say what the framework itself costs. This one replays the same recorded questions through [Hugging Face Speech-to-Speech](https://github.com/huggingface/speech-to-speech), [LiveKit Agents](https://github.com/livekit/agents), [Pipecat](https://github.com/pipecat-ai/pipecat) and [Voice Pipes](https://github.com/myned-ai/voice-pipes), with the same three models on one CPU-only machine type: 3,734 measured turns in the main run.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/setup-dark.svg">
  <img src="docs/images/setup-light.svg" width="800" alt="The test client replays recorded speech to HF Speech-to-Speech, LiveKit, Pipecat and Voice Pipes, which all use the same shared models: Parakeet for recognition, Qwen on llama.cpp as the language model and Pocket TTS for the voice. HF Speech-to-Speech, LiveKit and Pipecat reach recognition and the voice through our audio adapter; Voice Pipes calls them directly. One Google Cloud c3-highcpu-176, two CPU cores per framework, no GPU.">
</picture>

## Findings

The four frameworks are level on hearing the question and on interruptions, close on reply time, and far apart on the CPU and memory their own process uses.

December 2026, one Google Cloud `c3-highcpu-176`, two CPU cores per framework. All four end a turn by the same rule here, so none ran exactly as it ships. The LiveKit column is LiveKit Agents 1.9.5, run on 2026-12-18 after feedback from a LiveKit team member; the [results page](docs/results.md) gives the 1.9.1 numbers beside it. LiveKit has not reviewed or endorsed these results.

| Measure | Better | HF Speech-to-Speech | LiveKit | Pipecat | Voice Pipes |
| --- | --- | ---: | ---: | ---: | ---: |
| Questions heard, of 186 | higher | 184† | 184 | 186 | 183 |
| Other speakers (CommonEval) heard, of 166 | higher | 161† | 160 | 162 | 157 |
| Questions with a pause, heard and not answered early, of 137 | higher | 125† | 130 | 131 | 124 |
| Interruptions stopped while the reply played, of 30 | higher | 30 | 30 | 30 | 30 |
| Median reply time, questions | lower | 2.41 s† | 1.92 s† | 2.18 s† | 1.93 s |
| Runtime CPU during a turn, one conversation | lower | 5.6% | 5.2% | 5.6% | 1.7%† |
| Peak runtime memory, questions test | lower | 1,624 MiB† | 197 MiB | 236 MiB | 79 MiB† |

† Affected by how we ran that framework; the notes and caveats say how. LiveKit and Pipecat also ran inside servers we wrote, which applies to all their numbers.

"Heard" means the transcript covered at least 70% of the question's words, not that the answer was right.

### Runtime CPU and memory

Voice Pipes' own process used about a third of the CPU of the other three and the least memory. Every framework is small next to the models, which used about 51% of a core between them.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/footprint-dark.svg">
  <img src="docs/images/footprint-light.svg" width="800" alt="Runtime CPU during a turn: HF Speech-to-Speech 5.6%, LiveKit 5.2%, Pipecat 5.6%, Voice Pipes 1.7%. Peak runtime memory: HF Speech-to-Speech 1,624 MiB, LiveKit 197 MiB, Pipecat 236 MiB, Voice Pipes 79 MiB. Framework process only.">
</picture>

### Reply time

With matched settings LiveKit and Voice Pipes are level. With each framework's own defaults, on the questions LiveKit and Pipecat reply soonest, and Hugging Face Speech-to-Speech waits longest and hears the most questions.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/reply-dark.svg">
  <img src="docs/images/reply-light.svg" width="800" alt="Median reply time on the questions. Matched settings: HF Speech-to-Speech 2.41 s, LiveKit 1.92 s, Pipecat 2.18 s, Voice Pipes 1.93 s. Default settings: HF Speech-to-Speech 2.11 s, LiveKit 1.25 s, Pipecat 1.37 s, Voice Pipes 1.54 s.">
</picture>

### Simultaneous conversations

With the models replaced by stand-ins, one Voice Pipes process and one LiveKit process on two cores both completed every turn at 64 conversations, with a median reply time of 1.6 s for Voice Pipes and 6.5 s for LiveKit. A turn counts if its reply starts within 15 s, so 6.5 s means an overloaded server, not a usable call. LiveKit's conversations share one voice-detection model in this run; in the main run they loaded one each, and it completed 321 of 768 turns. Pipecat's still load one each, and we did not test sharing it there. With four processes on four cores, LiveKit and Pipecat completed every turn at 64 in 1.7 s and 1.8 s. The single-process LiveKit and Pipecat rows are how our benchmark servers host sessions; LiveKit's own worker runs each call in its own process, which we did not test.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/concurrency-dark.svg">
  <img src="docs/images/concurrency-light.svg" width="800" alt="Share of turns completed at 32, 48 and 64 simultaneous conversations with stand-in models. HF Speech-to-Speech, one process on two cores: 99%, 97%, 7%; with live transcription off: 100%, 99%, 99%. LiveKit, one process on two cores: 100% at every level; four processes on four cores: 100% at every level. Pipecat, one process on two cores: 100%, 8%, 0%; four processes on four cores: 100% at every level. Voice Pipes, one process on two cores: 100% at every level.">
</picture>

## Quickstart

Install [uv](https://docs.astral.sh/uv/), Python 3.11 or later, Docker with Compose, and FFmpeg with the Flite filter. Then download the models and run a small smoke test with synthetic speech:

```sh
python prepare_models.py
python make_smoke_fixtures.py runs/fixtures
uv run benchmark.py --manifest runs/fixtures/clips.json --output runs/quick-check --tasks 2 --rounds 1 --warmups 1 --build
```

Open `runs/quick-check/report.md` and look for two successful measured turns per framework. The first run takes longer because it builds the images.

## Documentation

| Page | What it answers |
| --- | --- |
| [Results](docs/results.md) | Every table and figure, with intervals and limitations |
| [Notes and caveats](docs/notes.md) | How each framework ran, and which numbers our setup affects |
| [Methodology](docs/methodology.md) | The setup, the definitions, the settings and the statistics |
| [Simultaneous conversations](docs/concurrency.md) | The stand-in models, the callers and the load metrics |
| [Running locally](docs/running.md) | Installation, targets, fixtures, troubleshooting and adding a framework |
| [Reproducing the results](docs/reproducing.md) | Exact commands, versions and hardware |
| [Rerun plan](docs/plan-v1-rerun.md) | The settings and tests fixed for this run, and the deviations from them |

## Contributing

Maintainers and users of every framework here are welcome. If one could be configured faster or more fairly, tell us: we rerun what the change affects and publish the result, whichever way it moves. [How to contribute](CONTRIBUTING.md)

Version 2 will run the same tests over WebRTC, with packet loss and delay.

---

We thank the authors of the frameworks and models, and Oulasong for the [Real Audio Bench](https://huggingface.co/datasets/Oulasong/Real_Audio_Bench) recordings (CC BY 4.0).

Maintained by [Myned AI](https://github.com/myned-ai). The harness is [Apache-2.0](LICENSE). Voice Pipes is source-available under [BUSL-1.1](https://github.com/myned-ai/voice-pipes/blob/ace3772b5f304cb6a7420a34d92844bc404c602c/LICENSE). Models and recordings keep their own licences.
