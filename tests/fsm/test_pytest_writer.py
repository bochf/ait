"""
End-to-end tests for PytestWriter: render a suite, then execute the generated code.
"""

import datetime

import pytest

from ait.case_writer.pytest_writer import PytestWriter
from ait.explorer import Explorer
from ait.interface import SUT, State
from ait.strategy.edge_cover import EdgeCover
from ait.utils import Arrow
from fsm.common import AppTest, EventTest, StateTest


class WriterApp(AppTest):
    """AppTest whose constructor accepts the env argument the generated script passes."""

    def __init__(self, env: dict | None = None):
        super().__init__()


STATES = {name: state.value for name, state in AppTest.state_list.items()}
RESULTS = {
    source: {event: {"success": 0} for event in transitions}
    for source, transitions in AppTest.transition_table.items()
}


def _render_suite(tmp_path, results: dict) -> dict:
    """Explore WriterApp, write an edge-cover suite and exec it; return its namespace."""
    sut = WriterApp()
    events = sut.generate_events()
    explorer = Explorer(sut, events)
    explorer.explore(sut.start())
    strategy = EdgeCover()
    strategy.travel(explorer.state_machine, "Idle")
    assert strategy.tracks

    writer = PytestWriter(sut, events, STATES, AppTest.transition_table, results)
    writer.write_test_suite("generated_suite", str(tmp_path), strategy.tracks)

    source = (tmp_path / "generated_suite.py").read_text(encoding="utf-8")
    namespace: dict = {}
    exec(compile(source, "generated_suite.py", "exec"), namespace)  # pylint: disable=exec-used
    return namespace


def _run_generated_tests(namespace: dict) -> list[str]:
    """Run every generated test method the way pytest would; return their names."""
    (test_class,) = [
        value
        for name, value in namespace.items()
        if name.startswith("Test") and isinstance(value, type)
    ]
    test_class.setup_class()
    names = [name for name in vars(test_class) if name.startswith("test_")]
    for name in names:
        instance = test_class()
        instance.setup_method()
        getattr(instance, name)()
    return names


def test_generated_suite_round_trips_literals(tmp_path):
    """States and results embedded in setup_class must equal the writer's input."""
    namespace = _render_suite(tmp_path, RESULTS)

    test_class = namespace["TestWriterApp"]
    test_class.setup_class()
    assert test_class._states == STATES  # pylint: disable=protected-access
    assert test_class._results == RESULTS  # pylint: disable=protected-access
    assert test_class._test_environment == {}  # pylint: disable=protected-access


def test_generated_suite_passes_against_sut(tmp_path):
    """Every generated test passes when the SUT behaves as modeled."""
    names = _run_generated_tests(_render_suite(tmp_path, RESULTS))
    assert names


def test_generated_suite_fails_on_wrong_expectation(tmp_path):
    """A generated test fails when an expected result disagrees with the SUT."""
    wrong = {
        source: {event: {"success": 1} for event in transitions}
        for source, transitions in RESULTS.items()
    }
    with pytest.raises(AssertionError, match="Test Step: FAILED"):
        _run_generated_tests(_render_suite(tmp_path, wrong))


# Names and values that break naive string interpolation into Python source.
QUIRKY_START = 'Id"le\\'
QUIRKY_END = 'Run"""ning'
QUIRKY_EVENT = 'say "hi" \\'
QUIRKY_RESULT = {"success": 0, "flag": True, "missing": None, "ratio": 0.5}
QUIRKY_ENV = {"path": "C:\\new", "note": 'a """ b'}


class QuirkyApp(SUT):
    """One-transition SUT whose names and env contain quotes and backslashes."""

    def __init__(self, env: dict | None = None):
        super().__init__(env if env is not None else dict(QUIRKY_ENV))
        self._state: State = StateTest(QUIRKY_START, {"state": QUIRKY_START})

    def start(self) -> State:
        self.reset()
        return self._state

    def reset(self):
        self._state = StateTest(QUIRKY_START, {"state": QUIRKY_START})

    @property
    def state(self) -> State:
        return self._state

    def process_request(self, request: dict, **kwargs) -> dict:
        if self._state.name == QUIRKY_START and request["name"] == QUIRKY_EVENT:
            self._state = StateTest(QUIRKY_END, {"state": QUIRKY_END})
            return dict(QUIRKY_RESULT)
        return {"error": -1}

    def update_state(self, **kwargs):
        return

    def generate_events(self) -> dict:
        return {QUIRKY_EVENT: EventTest(QUIRKY_EVENT)}


QUIRKY_STATES = {name: {"state": name} for name in (QUIRKY_START, QUIRKY_END)}
QUIRKY_RESULTS = {QUIRKY_START: {QUIRKY_EVENT: QUIRKY_RESULT}}
QUIRKY_TRACK = [Arrow(QUIRKY_START, QUIRKY_END, QUIRKY_EVENT)]


def _quirky_writer(sut: SUT | None = None, states=None, results=None) -> PytestWriter:
    sut = sut or QuirkyApp()
    return PytestWriter(
        sut,
        sut.generate_events(),
        QUIRKY_STATES if states is None else states,
        {QUIRKY_START: {QUIRKY_EVENT: QUIRKY_END}},
        QUIRKY_RESULTS if results is None else results,
    )


def _exec_file(path) -> dict:
    namespace: dict = {}
    source = path.read_text(encoding="utf-8")
    exec(compile(source, path.name, "exec"), namespace)  # pylint: disable=exec-used
    return namespace


def test_quoted_names_and_env_produce_runnable_suite(tmp_path):
    """Quotes, backslashes and triple quotes in names and env must not break the script."""
    _quirky_writer().write_test_suite("quirky_suite", str(tmp_path), [QUIRKY_TRACK])
    namespace = _exec_file(tmp_path / "quirky_suite.py")

    test_class = namespace["TestQuirkyApp"]
    test_class.setup_class()
    assert test_class._test_environment == QUIRKY_ENV  # pylint: disable=protected-access
    assert test_class._states == QUIRKY_STATES  # pylint: disable=protected-access
    assert test_class._results == QUIRKY_RESULTS  # pylint: disable=protected-access
    assert _run_generated_tests(namespace) == ["test_0"]
    assert 'say "hi"' in namespace["__doc__"]
    assert "C:\\new" in namespace["__doc__"]


@pytest.mark.parametrize(
    "states, results, env",
    [
        (None, {QUIRKY_START: {QUIRKY_EVENT: {"t": float("nan")}}}, None),
        (None, {QUIRKY_START: {QUIRKY_EVENT: {"t": float("inf")}}}, None),
        ({QUIRKY_START: {"at": datetime.datetime(2026, 1, 1)}}, None, None),
        (None, None, {"when": datetime.date(2026, 1, 1)}),
    ],
)
def test_non_literal_values_are_rejected(tmp_path, states, results, env):
    """Values whose repr is not a Python literal raise instead of writing a broken script."""
    sut = QuirkyApp(env)
    with pytest.raises(ValueError, match="Python literal"):
        _quirky_writer(sut, states, results).write_test_suite(
            "bad_suite", str(tmp_path), [QUIRKY_TRACK]
        )
    assert not (tmp_path / "bad_suite.py").exists()


def test_nested_sut_class_is_rejected(tmp_path):
    """A SUT class that is not importable by its top-level name raises ValueError."""

    class NestedApp(QuirkyApp):
        """defined inside a function, so the generated import cannot reach it"""

    with pytest.raises(ValueError, match="module level"):
        _quirky_writer(NestedApp()).write_test_suite(
            "nested_suite", str(tmp_path), [QUIRKY_TRACK]
        )


def test_empty_tracks_are_skipped(tmp_path):
    """Empty paths are skipped; a suite with only empty paths is not written."""
    writer = _quirky_writer()
    writer.write_test_suite("mixed_suite", str(tmp_path), [[], QUIRKY_TRACK, []])
    assert _run_generated_tests(_exec_file(tmp_path / "mixed_suite.py")) == ["test_0"]

    writer.write_test_suite("empty_suite", str(tmp_path), [[], []])
    assert not (tmp_path / "empty_suite.py").exists()
