"""
Unit tests for Arrow ordering and hashing.
(dump_path was removed as dead code.)
"""

import pytest
from ait.graph_wrapper import Arrow


class TestArrowOrdering:
    def test_lt_by_tail(self):
        assert Arrow("A", "Z", "e") < Arrow("B", "A", "e")

    def test_lt_by_head_when_tail_equal(self):
        assert Arrow("X", "A", "e") < Arrow("X", "B", "e")

    def test_lt_by_name_when_tail_head_equal(self):
        assert Arrow("X", "Y", "e1") < Arrow("X", "Y", "e2")

    def test_equal_arrows_not_lt(self):
        a = Arrow("X", "Y", "e")
        b = Arrow("X", "Y", "e")
        assert not (a < b)
        assert not (b < a)

    def test_sortable(self):
        arrows = [
            Arrow("C", "D", "e3"),
            Arrow("A", "B", "e1"),
            Arrow("A", "B", "e2"),
            Arrow("B", "C", "e1"),
        ]
        sorted_arrows = sorted(arrows)
        assert sorted_arrows[0] == Arrow("A", "B", "e1")
        assert sorted_arrows[1] == Arrow("A", "B", "e2")

    def test_raises_on_non_arrow_comparison(self):
        with pytest.raises(ValueError):
            _ = Arrow("A", "B", "e") < "not an arrow"


class TestArrowHash:
    def test_hashable(self):
        assert hash(Arrow("A", "B", "e")) is not None

    def test_equal_arrows_same_hash(self):
        assert hash(Arrow("A", "B", "e")) == hash(Arrow("A", "B", "e"))

    def test_usable_in_set(self):
        a = Arrow("A", "B", "e")
        b = Arrow("A", "B", "e")
        c = Arrow("X", "Y", "f")
        assert len({a, b, c}) == 2

    def test_usable_as_dict_key(self):
        a = Arrow("A", "B", "e")
        d = {a: "value"}
        assert d[Arrow("A", "B", "e")] == "value"
