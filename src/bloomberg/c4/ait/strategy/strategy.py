"""Test Coverage Strategy Interface"""

from abc import ABC, abstractmethod
from typing import Union
from bloomberg.c4.ait.graph_wrapper import GraphWrapper, Arrow


class Strategy(ABC):
    """
    Interface of a graph traversal strategy
    """

    def __init__(self):
        self._paths: list[Arrow] = []

    @abstractmethod
    def travel(self, state_machine: GraphWrapper, start: Union[str, int]):
        """
        graph traversal method

        :param graph_wrapper: the graph to visit
        :type graph_wrapper: GraphWrapper
        :param start: the node to start the traversal from, can be a node id or a node name
        :type start: Union[str, int]
        """

    @property
    def tracks(self) -> list[list[Arrow]]:
        """
        The sequence of the vertex/edge traversal

        :return: graph traversal paths
        :rtype: list of paths
        """
        return self._paths
