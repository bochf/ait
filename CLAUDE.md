# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

@AGENTS.md

The rest of this file adds to AGENTS.md (imported above). Where the two disagree, this file is more recent.

## Running a single test

```bash
uv run pytest tests/fsm/test_explorer.py::<test_name>
```

`mkdir -p logs` first if pytest complains that `logs/pytest-logs.txt` cannot be opened.

## End-to-end pipeline

The modules form one pipeline. Most changes touch one stage, but the data shape passed between stages is the contract:

1. **Model the SUT**: implement `State`, `Event`, `SUT` from `ait.interface`. `tests/fsm/common.py` is the reference implementation (`SAMPLES` dict plus `TestState`/`TestEvent`/`TestApp`).
2. **Get a graph**: either `Explorer(sut).explore(start_state)` discovers it by firing every event from every state, or `FsmImporter` loads it from a dict/CSV. Both produce a `GraphWrapper`.
3. **Choose paths**: a `Strategy` subclass (`NodeCover`, `EdgeCover`) runs `travel(graph, start)` and exposes `tracks: list[list[Arrow]]`. There is one track per endpoint when the graph has several sinks.
4. **Write tests**: `PytestWriter(sut, events, states, transitions, results).write_test_suite(name, dir, tracks)` renders a pytest file. The generated file imports the SUT class by its `__module__`, builds it as `SUTClass(test_environment)` (so the SUT constructor must accept that one argument), embeds the expected states and outputs as literals in `setup_class`, and checks outputs with `ait.matcher.Matcher`.

`Arrow` (`tail`, `head`, `name`) is defined in `graph_wrapper.py` and re-exported from `ait.utils`. Tracks, `shortest_path`, and `Explorer` path replay all use it.

## Generated code gotchas (`case_writer/pytest_writer.py`)

- The output is built with f-strings and then passed through `black.format_str`. Embedded data (env, states, results, step lists) goes through `_literal_source`, which raises `ValueError` unless the repr round-trips with `ast.literal_eval`. Names go in with `!r`, and text in docstrings goes through `_docstring_text`. Never put values inside hand-written quotes.
- `write_test_suite` skips empty tracks and requires the SUT class to be defined at module level, because the script imports it by name.
- `Matcher` is a *partial*, one-way match: `Matcher(expected) == actual`. Dicts match when every expected key is present and its value matches recursively (extra keys in `actual` are fine). Lists and sets must have equal length and match element by element. A scalar compared with a different-typed container matches if `expected in actual` (for a dict, any key). Generated assertions depend on these semantics, so changes to `matcher.py` change every generated suite.
- `tests/fsm/test_pytest_writer.py` renders a suite for a sample SUT, `exec`s the generated source, and runs its test methods. Change it along with any change to the generated output.

## Dependencies

`black` is a runtime dependency in `pyproject.toml` (AGENTS.md says it is only imported). The runtime dependencies are `black`, `cairocffi` (needed for SVG export through igraph) and `python-igraph==0.11.9`.
