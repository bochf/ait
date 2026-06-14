# AGENTS.md

Guidance for agents working in this repository.

## Project Overview

AIT is a Python package for finite-state-machine-based integration test generation. The core package lives in `src/ait`; tests and sample FSM data live in `tests/fsm`.

Primary concepts:

- `State`, `Event`, `SUT`, `Transition`, `Validator`, and `CaseWriter` are defined in `src/ait/interface.py`.
- `Explorer` in `src/ait/explorer.py` discovers an FSM by applying known events to a `SUT`.
- `GraphWrapper` in `src/ait/graph_wrapper.py` wraps `igraph.Graph` with state/event-oriented helpers.
- `FsmImporter` and `FsmExporter` import/export FSMs from dictionaries, CSV transition matrices, and SVG plots.
- Coverage strategies are under `src/ait/strategy`: `NodeCover` and `EdgeCover`.
- `PytestWriter` generates executable pytest scripts from traversal tracks.

## Environment And Commands

This project uses `uv` and requires Python `>=3.13`.

Common commands:

```bash
uv run pytest
uv run pytest tests/fsm/test_explorer.py
uv run pytest tests/fsm/test_fsm_importer_exporter.py
```

Pytest is configured in `pyproject.toml` with:

- `pythonpath = "src"`
- `testpaths = ["tests"]`
- log file output at `logs/pytest-logs.txt`

Tests and exporters may write generated CSV/SVG/log output under `logs/`. Treat these as generated artifacts unless the user explicitly asks to keep or inspect them.

## Architecture Notes

`SUT` implementations must provide:

- `start() -> State`
- `reset()`
- `state`
- `process_request(request: dict, **kwargs) -> dict`
- `update_state(**kwargs)`
- `generate_events() -> dict`

`generate_events()` should return fresh `Event` instances. Generated pytest suites call it in setup and rely on event objects being safe for isolated execution.

`State` equality is domain-defined. `InvalidState` compares equal to other `InvalidState` instances and is skipped when adding valid graph states.

`Event.fire(sut)` is expected to mutate or query the SUT through `process_request`, then return the transition output dictionary. The SUT's current state is read from `sut.state` after the event fires.

`Explorer` assumes deterministic behavior: the same source state plus event must not produce conflicting targets. Conflicts raise `RuntimeError`; unknown states/events raise exceptions from `src/ait/errors.py`.

`GraphWrapper.add_arc()` stores:

- state names as vertex `name`
- state details as vertex `detail`
- event names as edge `name`
- event details as edge `detail`
- transition output as edge `output`

Import/export CSV conventions:

- Transition matrix header starts with `S_source`.
- Event columns are prefixed with `E_`.
- Optional detail files use `Name,Detail`; `Detail` is parsed as JSON when possible.
- Optional transition output files mirror the transition matrix format.

## Testing Guidance

Prefer focused pytest runs for the area being changed, then run the full suite when behavior touches shared graph, importer/exporter, explorer, or strategy logic.

Useful test files:

- `tests/fsm/test_interface.py`: interface contracts, `InvalidState`, `generate_events`.
- `tests/fsm/test_explorer.py`: event firing, invalid transitions, exploration, strategy integration.
- `tests/fsm/test_state_graph.py`: `GraphWrapper`, import/export basics.
- `tests/fsm/test_fsm_importer_exporter.py`: CSV/dict import-export edge cases.
- `tests/fsm/test_traveler.py`: node and edge coverage strategies.
- `tests/fsm/test_matcher.py`: partial matching semantics for generated tests.

Some tests create files under `logs/`; create the directory if a local run fails because it is missing.

## Coding Conventions

Keep changes small and aligned with the current code style:

- Use standard library types and existing package helpers before adding new abstractions.
- Keep FSM data structured as dictionaries, `Arrow` instances, and `GraphWrapper` APIs rather than ad hoc strings.
- Preserve deterministic FSM assumptions in `Explorer` and strategies.
- Maintain CSV compatibility when changing importer/exporter behavior.
- Add or update tests with any behavior change, especially around graph traversal, invalid transitions, or generated output.

The codebase currently uses type hints but does not enforce a separate type-check command in project config. Match the surrounding style and avoid broad formatting-only churn.

## Dependency Notes

Runtime dependencies in `pyproject.toml` are `cairocffi` and `python-igraph==0.11.9`; dev dependencies include pytest tooling.

`src/ait/case_writer/pytest_writer.py` imports `black` for formatting generated tests. If working on generated pytest output, verify the environment has `black` available or update project dependencies as part of the change.

## Generated Output

Do not commit or preserve newly generated files in `logs/` unless requested. If a command produces CSV/SVG files for debugging, mention them in the final response only when they matter to the task.
