"""
Unit tests for pytest writer helpers.
"""

from ait.case_writer.pytest_writer import _safe_repr


def test_safe_repr_uses_python_literals():
    """Generated scripts must not contain JSON-only literals."""
    source = _safe_repr({"ok": True, "missing": None})
    namespace = {}

    exec(f"value = {source}", namespace)  # pylint: disable=exec-used

    assert namespace["value"] == {"ok": True, "missing": None}
    assert "true" not in source
    assert "null" not in source
