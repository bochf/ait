"""
This module implement an Euler walk of a connected directed graph based on the
Hierholzer's algorithm. If the graph is not an Eulerian graph, repeat some
existing edges to make it Eulerian, i.e. allow walking through some edges more
than once.
"""

from enum import Enum
from typing import Union
import logging

from igraph import Graph, Edge

from ait.graph_wrapper import Arrow, GraphWrapper, is_connected
from ait.utils import shortest_path
from ait.errors import UnknownState
from ait.strategy.strategy import Strategy


class Eulerian(Enum):
    """
    The Eulerian property of a graph
    NONE: the graph is not a Eulerian graph
    CIRCUIT: the graph has a Eulerian cycle, can start from any vertex, walk
             through every edge one and only one time and go back the start
             vertex.
    PATH: the graph has a Eulerian path, can start from one vertex, walk
          through every edge one and only one time and finished at a different
          vertex.
    """

    NONE = 0  # non eulerian graph
    CIRCUIT = 1  # eulerian graph
    PATH = 2  # semi-eulerian graph


def is_eulerian(graph: Graph) -> Eulerian:
    """
    Check the graph is a semi-Eulerian, Eulerian graph or not

    :return: type of Eulerian
    :rtype: Eulerian
    """
    if not is_connected(graph):
        return Eulerian.NONE

    uneven_degrees = set()

    for vertex in graph.vs:
        logging.info(
            "vertex %s, degree=%d, in_degree=%d, out_degree=%d",
            vertex.attributes()["name"],
            vertex.degree(),
            vertex.degree(mode="in"),
            vertex.degree(mode="out"),
        )
        diff = vertex.degree(mode="out") - vertex.degree(mode="in")
        if diff == 0:  # even vertex
            continue
        if diff > 1 or diff < -1:  # degree difference > 1
            return Eulerian.NONE
        if diff in uneven_degrees:  # more than 1 hub or sink vertex
            return Eulerian.NONE
        uneven_degrees.add(diff)
    if len(uneven_degrees) == 0:
        # all the vertex in and out degrees are the same, has a circuit
        return Eulerian.CIRCUIT
    if len(uneven_degrees) == 2:
        # a path starts from the hub vertex ends at the sink vertex
        return Eulerian.PATH

    return Eulerian.NONE


def get_uneven_pair(graph) -> tuple[str, str]:
    """
    Get one hub and one sink vertices from the graph

    :return: pair of vertices name
    :rtype: tuple[str, str]
    """
    hub = ""  # in_degree < out_degree
    sink = ""  # in_degree > out_degree

    for vtx in graph.vs:
        diff = vtx.degree(mode="out") - vtx.degree(mode="in")
        if diff > 0:
            hub = vtx.attributes()["name"]
        elif diff < 0:
            sink = vtx.attributes()["name"]

        if hub and sink:  # stop search when both are found
            break

    return hub, sink


def clone_path(graph: Graph, path: list[Arrow]):
    """
    Add duplicated path in the graph

    :param graph: the graph to be manipulated
    :type graph: Graph
    :param path: the list of tuples of source, target and edge
    :type path: list[Arrow]
    """
    if not path:
        return

    try:
        v_from = graph.vs.find(path[0].tail)
        v_to = graph.vs.find(path[-1].head)
        repeat = min(
            v_from.degree(mode="in") - v_from.degree(mode="out"),
            v_to.degree(mode="out") - v_to.degree(mode="in"),
        )
        for _ in range(repeat):
            # copy the path until one of the vertex is balanced
            for arc in path:
                logging.info("add duplicate edge %s", arc)
                graph.add_edge(arc.tail, arc.head, name=arc.name)
    except ValueError as exc:
        logging.warning("Error occurred: %s", exc)


def eulerize(graph: Graph, target: Eulerian = Eulerian.CIRCUIT) -> Eulerian:
    """
    Make a directed graph a Eulerian graph by duplicating existing edges
    between imbalanced vertices

    :param graph: the graph to be converted
    :type graph: Graph
    :param target: the target Eulerian type
    :type target: Eulerian
    :return: the eulerian property of the result
    :rtype: Eulerian
    """
    # if a graph is already a eulerian graph, no-op
    eul = is_eulerian(graph)
    if eul == target:
        return eul

    # check a graph is eulerizable
    if not is_connected(graph):
        return Eulerian.NONE

    # eulerize a graph by repeating edges between uneven vertices
    while True:
        # get all the
        hub, sink = get_uneven_pair(graph)
        if not hub and not sink:
            logging.debug("No uneven vertex, the graph is a eulerian graph.")
            return Eulerian.CIRCUIT
        if not hub or not sink:
            logging.error(
                "Only has hub vertex %s or sink vertex %s, the graph is invalid.",
                hub,
                sink,
            )
            return Eulerian.NONE

        path = shortest_path(graph, sink, hub)
        if not path:
            # if no path from the sink vertex to the hub vertex, the graph is
            # - either a semi-eulerian graph, it has a Euler path, the sink and
            #   hub vertices are the start and end points
            # - or not able to be converted to a Eulerian graph by adding existing
            #   edges.
            if is_eulerian(graph) == Eulerian.PATH:
                if target == Eulerian.CIRCUIT:
                    logging.warning(
                        "The graph is semi-eulerian, there is no incoming edge on the hub"
                        " vertex %s, and no outgoing edge on the sink vertex %s.",
                        hub,
                        sink,
                    )
                return Eulerian.PATH
            logging.warning("The graph is not connected")
            return Eulerian.NONE

        # add arcs from the sink node to the hub node to make at least one node even
        clone_path(graph, path)


# pylint: disable=too-few-public-methods
class EdgeCover(Strategy):
    """
    Hierholzer's algorithm traversing a directed Eulerian graph
    """

    def __init__(self, self_circle=False):
        super().__init__()
        self._self_circle = self_circle
        self._path = []

    def travel(self, state_machine: GraphWrapper, start: Union[str, int]):
        """
        graph traversal method

        :param graph_wrapper: the graph to visit
        :type graph_wrapper: GraphWrapper
        :param start: the node to start the traversal from, can be a node id or a node name
        :type start: Union[str, int]
        """
        graph = state_machine.graph.copy()
        self._paths.clear()
        self._path.clear()
        if isinstance(start, str):
            try:
                vertex = graph.vs.find(start)
            except ValueError:
                raise UnknownState(f"The state {start} is not in the state machine.")
            start_vid = vertex.index
        else:
            start_vid = start
            if start_vid < 0 or start_vid >= len(graph.vs):
                raise UnknownState(f"The state {start} is not in the state machine.")

        if not self._self_circle:
            # delete self circle edge
            def self_circuit(edge: Edge) -> bool:
                return edge.source == edge.target

            graph.delete_edges(self_circuit)

        if is_eulerian(graph) != Eulerian.CIRCUIT:
            eulerize(graph)

        self._euler_path(graph, start_vid)
        self._populate_path()

    def _euler_path(self, graph: Graph, start: int):
        """
        Find the Euler path in the graph, the graph should have Euler circle.
        Implement Hierholzer's algorithm.

        :param graph: the graph to find the Euler path in
        :type graph: Graph
        :param start: the node to start the traversal from
        :type start: int
        """
        # Implement Hierholzer's algorithm to find the Euler path
        stack: list[tuple[str, int]] = []  # the current walking path, store the
        # incoming edge and vertex ID, LIFO
        vertex = graph.vs[start]  # get the starting vertex
        edge_name = ""  # the incoming edge of the start vertex is empty

        while stack or vertex:
            if vertex.degree(mode="out") > 0:
                stack.append((edge_name, vertex.index))
                edge = vertex.out_edges()[0]
                edge_name = edge.attributes()["name"]
                vertex = graph.vs[edge.target]
                graph.delete_edges(edge.index)  # Remove the edge
            else:
                # push the vertex and the incoming edge into the final path
                # when there is no outgoing edge
                self._path.append((edge_name, vertex.attributes()["name"]))
                if stack:
                    previous = stack.pop()
                    edge_name = previous[0]
                    vertex = graph.vs[previous[1]]
                else:
                    break

    def _populate_path(self):
        """
        Convert the chain of tuples of event name and target state to a track of Arrows
        """
        if len(self._path) < 2:
            return

        self._path.reverse()
        _, source = self._path[0]
        path = []
        for edge, target in self._path[1:]:
            arrow = Arrow(source, target, edge)
            path.append(arrow)
            source = target
        self._paths.append(path)
