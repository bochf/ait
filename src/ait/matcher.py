"""
object partial comparison, used in comparing BAS requests

Supported data type: the data types used in BAS request, int, float, bool, str
 and dictionary, list, set
Definition of match:
    for simple types int, float, bool and str, A matches B is A == B
    for dictionary, A matches B is for each (key, value) in A, key in B and value matches B[key]
    for list and set, A matches B is for each element in A, a matched element is in B and they
    all in the same order
    A matches B does not mean B matches A, for example:
    .. code-block:: python

        A = {"someRequest": {"field1": 1}}
        B = {"someRequest": {"field1": 1, "field2": 2}}
        Matcher(A) == B, but Matcher(B) != A

    if compare a str with a dictionary, the first key of the dictionary is be used for comparison
    .. code-block:: python

        A = "someRequest"
        B = {"someRequest": {"field": 1}}
        Matcher(A) == B

"""

from typing import Union, Any, TypeAlias

SupportTypes: TypeAlias = Union[int, float, bool, str, dict, list, set]


# pylint: disable=too-few-public-methods
class Matcher:
    """partially compare the objects"""

    def __init__(self, var: SupportTypes):
        self._var = var

    def _compare_dict(self, other: dict):
        for key, value in self._var.items():
            if key not in other:
                return False
            mine = Matcher(value)
            if not mine == other[key]:
                return False

        return True

    def _compare_list(self, other: Union[list, set]) -> bool:
        if len(self._var) != len(other):
            return False

        for first, second in zip(self._var, other):
            if Matcher(first) != second:
                return False
        return True

    def _compare_includes(self, other: Union[dict, list, set]) -> bool:
        """
        compare objects in different types where self var is a simple type
        e.g. int, str, etc.

        :pararm other: iterable container, like dict, list, set
        :return: True if self in other
        """
        try:
            return self._var in other
        except TypeError:
            # self is unhashable type or other is not iterable type
            return False

    def _compare_same_type(self, other: Any):
        if isinstance(self._var, dict):
            return self._compare_dict(other)

        if isinstance(self._var, (list, set)):
            return self._compare_list(other)

        # compare value of simple types
        return self._var == other

    def _match(self, other: Any) -> bool:
        if isinstance(self._var, type(other)):
            return self._compare_same_type(other)

        return self._compare_includes(other)

    def __eq__(self, other: Any) -> bool:
        return self._match(other)

    def __ne__(self, other: Any) -> bool:
        return not self._match(other)
