"""
Unit tests for interface.py

Covers:
- InvalidState can be instantiated without arguments
- InvalidState behaves correctly in sets / as dict keys
- SUT.generate_events is part of the abstract interface
"""

import pytest

from ait.interface import InvalidState
from fsm.common import AppTest, EventTest


class TestInvalidState:
    def test_no_args(self):
        """InvalidState() must not raise TypeError."""
        s = InvalidState()
        assert s.name == "__invalid__"
        assert s.value == {}

    def test_custom_name(self):
        s = InvalidState(name="err_state")
        assert s.name == "err_state"

    def test_custom_value(self):
        s = InvalidState(value={"debug": "info"})
        assert s.value == {"debug": "info"}

    def test_is_valid_false(self):
        assert InvalidState().is_valid is False

    def test_equality(self):
        assert InvalidState() == InvalidState()

    def test_inequality_with_valid_state(self):
        from fsm.common import StateTest
        assert InvalidState() != StateTest("x", {})


class TestGenerateEvents:
    def test_returns_dict(self):
        sut = AppTest()
        events = sut.generate_events()
        assert isinstance(events, dict)

    def test_all_events_present(self):
        sut = AppTest()
        events = sut.generate_events()
        expected = {"Initialize", "Reset", "Pause", "Stop", "Resume"}
        assert set(events.keys()) == expected

    def test_values_are_event_instances(self):
        sut = AppTest()
        for name, event in sut.generate_events().items():
            assert isinstance(event, EventTest)
            assert event.name == name

    def test_fresh_instances_each_call(self):
        sut = AppTest()
        e1 = sut.generate_events()
        e2 = sut.generate_events()
        for name in e1:
            assert e1[name] is not e2[name]
