"""
Unit tests for Matcher

Verifies the partial-match semantics documented in matcher.py:
- A ⊆ B passes; B ⊆ A may not
- dict, list, set, and scalar types
- mixed-type comparisons (str key lookup in dict)
"""

from ait.matcher import Matcher


class TestMatcherScalars:
    def test_int_equal(self):
        assert Matcher(1) == 1

    def test_int_not_equal(self):
        assert Matcher(1) != 2

    def test_float_equal(self):
        assert Matcher(3.14) == 3.14

    def test_bool_equal(self):
        assert Matcher(True) == True  # noqa: E712

    def test_str_equal(self):
        assert Matcher("hello") == "hello"

    def test_str_not_equal(self):
        assert Matcher("hello") != "world"


class TestMatcherDict:
    def test_exact_match(self):
        assert Matcher({"a": 1}) == {"a": 1}

    def test_subset_passes(self):
        """A ⊆ B — Matcher(A) == B should be True."""
        assert Matcher({"a": 1}) == {"a": 1, "b": 2}

    def test_superset_fails(self):
        """B ⊆ A — Matcher(B) == A should be False when B has extra keys."""
        assert Matcher({"a": 1, "b": 2}) != {"a": 1}

    def test_nested_dict_subset(self):
        a = {"outer": {"inner": 1}}
        b = {"outer": {"inner": 1, "extra": 99}}
        assert Matcher(a) == b

    def test_nested_dict_mismatch(self):
        a = {"outer": {"inner": 1}}
        b = {"outer": {"inner": 2}}
        assert Matcher(a) != b

    def test_missing_key_fails(self):
        assert Matcher({"x": 1}) != {"y": 1}

    def test_empty_dict_matches_anything(self):
        assert Matcher({}) == {"a": 1, "b": 2}

    def test_empty_dict_matches_empty(self):
        assert Matcher({}) == {}


class TestMatcherList:
    def test_exact_match(self):
        assert Matcher([1, 2, 3]) == [1, 2, 3]

    def test_order_matters(self):
        assert Matcher([1, 2]) != [2, 1]

    def test_length_mismatch_fails(self):
        assert Matcher([1, 2]) != [1, 2, 3]

    def test_nested_list(self):
        assert Matcher([[1, 2], [3]]) == [[1, 2], [3]]


class TestMatcherMixedTypes:
    def test_str_key_in_dict(self):
        """A plain string matches a dict whose first key equals the string."""
        assert Matcher("someRequest") == {"someRequest": {"field": 1}}

    def test_str_not_in_dict(self):
        assert Matcher("missing") != {"someRequest": {"field": 1}}

    def test_int_in_list(self):
        assert Matcher(2) == [1, 2, 3]

    def test_int_not_in_list(self):
        assert Matcher(99) != [1, 2, 3]


class TestMatcherAsymmetry:
    def test_a_subset_b(self):
        A = {"rc": 0}
        B = {"rc": 0, "extra": "ignored"}
        assert Matcher(A) == B

    def test_b_not_subset_a(self):
        A = {"rc": 0}
        B = {"rc": 0, "extra": "ignored"}
        assert Matcher(B) != A


class TestMatcherNeMethod:
    def test_ne_is_inverse_of_eq(self):
        m = Matcher({"a": 1})
        assert (m == {"a": 1, "b": 2}) is True
        assert (m != {"a": 1, "b": 2}) is False
