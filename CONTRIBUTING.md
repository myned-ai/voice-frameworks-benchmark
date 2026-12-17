# Contributing

This benchmark is maintained by [Myned AI](https://github.com/myned-ai), which also makes Voice Pipes, one of the four frameworks compared. That is a reason to make corrections easy. Maintainers and users of every framework here are welcome, and so is anyone who wants to reproduce a number.

## Challenge a setting or a number

If a framework could be configured faster or more fairly, or a number looks wrong, [open an issue](https://github.com/myned-ai/voice-frameworks-cpu-benchmark/issues) or a pull request. It helps to say:

- which framework and which table or figure;
- the setting or code you would change, and why it is closer to how the framework is meant to run;
- if you have run it, the report folder or the command.

What we do with it:

1. We rerun the tests the change affects, for every framework it touches, on the same machine type.
2. We publish the result whichever way it moves, with the date, and keep the earlier numbers beside it where they differ. The Hugging Face Speech-to-Speech [turn-reopening run](docs/notes.md#hugging-face-speech-to-speech) is an example.
3. If we do not adopt a change, we say why in the issue.

The pages to read first are the [notes and caveats](docs/notes.md), which list how each framework ran, and [endpoint alignment](docs/methodology.md#endpoint-alignment), which lists every matched setting.

## Reproduce the results

[Reproducing the results](docs/reproducing.md) has the exact commands, versions and hardware. A report from different hardware is useful too; open an issue with the report folder.

## Add a framework

You need a client protocol or a small WebSocket shim, a pinned Dockerfile, a Compose profile and a target entry. [Add a framework](docs/running.md#add-a-framework) has the steps. Document every setting that differs from the framework's defaults, as the existing four do.

## Change the harness or the pages

- Run the tests before you open a pull request: `uv run --with websockets==15.0.1 python -B -m unittest -q`.
- Numbers in the pages come from `results/rerun`. If a pull request changes a number, include the report it comes from.
- Figures are drawn by `python docs/images/panels.py` from the same files. Do not edit an SVG by hand, and do not add a figure from another tool: one script and one palette keep the pages consistent.
- Tables list the frameworks in alphabetical order, with a "Better" column where a direction applies.
- A caveat goes on the [notes](docs/notes.md) page once, and other pages link to it.

## Licence

Contributions are accepted under the repository's [Apache-2.0](LICENSE) licence.
