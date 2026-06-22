"""
This module implement an Euler walk of a connected directed graph based on the
Hierholzer's algorithm. If the graph is not an Eulerian graph, repeat some
existing edges to make it Eulerian, i.e. allow walking through some edges more
than once.
"""

from enum import Enum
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


def imbalance(vertex: Graph.Vertex) -> int:
    """
    Get the imbalance of a vertex, defined as out_degree - in_degree

    :param vertex: the vertex to calculate the imbalance
    :type vertex: Graph.Vertex
    :return: the imbalance of the vertex
    :rtype: int
    """
    return vertex.degree(mode="out") - vertex.degree(mode="in")


def get_odd_vertices(graph: Graph) -> list[Graph.Vertex]:
    """
    Get the odd vertices in the graph, which have imbalance != 0

    :param graph: the graph to find the odd vertices
    :type graph: Graph
    :return: the list of odd vertices sorted by imbalance from negative to positive
    :rtype: list[Graph.Vertex]
    :raises ValueError: If the sum of imbalance of all vertices is not 0
    """
    odd_vertices = [vtx for vtx in graph.vs if imbalance(vtx) != 0]
    if sum(imbalance(vtx) for vtx in odd_vertices) != 0:
        raise ValueError("The sum of imbalance of all vertices should be 0")

    odd_vertices.sort(key=lambda vtx: imbalance(vtx))
    return odd_vertices


def is_eulerian(graph: Graph) -> Eulerian:
    """
    Check the graph is a semi-Eulerian, Eulerian graph or not

    :return: type of Eulerian
    :rtype: Eulerian
    """
    if not is_connected(graph):
        return Eulerian.NONE

    odd_vertices = get_odd_vertices(graph)
    if not odd_vertices:
        logging.debug("No odd vertex, the graph is a Eulerian graph.")
        return Eulerian.CIRCUIT
    if (
        len(odd_vertices) == 2
        and imbalance(odd_vertices[0]) == -1
        and imbalance(odd_vertices[1]) == 1
    ):
        logging.debug(
            "Two odd vertices %s and %s, the graph is a semi-Eulerian graph.",
            odd_vertices[0].attributes()["name"],
            odd_vertices[1].attributes()["name"],
        )
        return Eulerian.PATH
    logging.debug(
        "More than two odd vertices or imbalance > 1, the graph is not a Eulerian graph."
    )
    return Eulerian.NONE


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
            abs(imbalance(v_from)),
            abs(imbalance(v_to)),
        )

        for _ in range(repeat):
            # copy the path until one of the vertex is balanced
            for arc in path:
                eid = graph.get_eid(arc.tail, arc.head, directed=True, error=False)
                edge_attr = graph.es[eid].attributes()
                new_eid = graph.add_edge(arc.tail, arc.head, name=arc.name).index
                graph.es[new_eid].update_attributes(edge_attr)
                logging.info("add duplicate edge %s", arc)
    except ValueError as exc:
        logging.warning("Error occurred: %s", exc)


def eliminate_endpoints(graph: Graph, sources: list[int] | list[str] = []):
    """
    Add fake edges to balance endpoint vertices in a directed graph.

    The function modifies the directed connected graph in place. It adds a fake
    incoming edge to each source vertex from a sink vertex if there is any, and
    adds a fake outgoing edge from each sink vertex to a source vertex if there
    is any. If there are only source or sink vertices, it will connect the most
    imbalanced vertex to an endpoint.
    The fake edge is marked with attribute "fake": True.
    If the graph is not connected, a ValueError is raised.

    :param graph: the graph to be manipulated
    :type graph: Graph
    :param sources: the source vertices to be balanced, can be a vertex id, a vertex name, or a list of vertex ids or names. If not provided, all source vertices will be balanced.
    :raises ValueError: If the graph is not connected.
    """

    if not is_connected(graph):
        error_msg = "The graph is not connected, does not make sense to connect source and sink vertices."
        logging.warning(error_msg)
        raise ValueError(error_msg)

    sink_vertices = [vtx for vtx in graph.vs if vtx.degree(mode="out") == 0]
    source_vertices: list[Graph.Vertex] = []
    if sources:
        for source in sources:
            try:
                if isinstance(source, str):
                    vertex = graph.vs.find(name=source)
                elif isinstance(source, int):
                    vertex = graph.vs[source]
                else:
                    raise ValueError(f"Invalid source vertex: {source}")
                source_vertices.append(vertex)
            except (ValueError, KeyError):
                raise ValueError(f"Specified source vertex {source} not in the graph.")
        source_vertices.sort(key=lambda vtx: imbalance(vtx))
    if source_vertices and sink_vertices:
        # to make sure all the sink endpoints are connected to the source
        # endpoints, we will duplicate the source endpoints in the list if
        # there are more sink endpoints than source endpoints.
        num_sink = len(sink_vertices)
        num_source = len(source_vertices)
        if num_sink > num_source:
            source_vertices = source_vertices * (num_sink // num_source + 1)
            source_vertices = source_vertices[:num_sink]
    if not source_vertices:
        # if no source vertex is specified, get all the source vertices
        source_vertices = [vtx for vtx in graph.vs if vtx.degree(mode="in") == 0]
        source_vertices.sort(key=lambda vtx: imbalance(vtx))

    while True:
        # get all the odd vertices
        odd_vertices = get_odd_vertices(graph)
        if not odd_vertices:
            # perfect, there is no imbalanced vertex, the graph is already a Eulerian graph
            logging.debug("No odd vertex, the graph is already a Eulerian graph.")
            break

        # among all the odd vertices, we will first connect the source and sink vertices if there are any, then connect the rest of odd vertices. So we will get all the source and sink vertices first.

        if not source_vertices and not sink_vertices:
            # if a graph has no source and sink vertex, it is able to be converted to a Eulerian graph by repeating the existing edges.
            logging.debug("No source or sink vertex, the graph is eulerizable.")
            break

        from_vertex = sink_vertices.pop() if sink_vertices else odd_vertices[0]
        to_vertex = source_vertices.pop() if source_vertices else odd_vertices[-1]

        logging.info(
            "Add a fake edge from %s to %s to connect source and sink vertices",
            from_vertex.attributes()["name"],
            to_vertex.attributes()["name"],
        )
        graph.add_edge(
            from_vertex,
            to_vertex,
            name="fake_edge",
            detail="a makeup edge to connect source and sink vertices",
            fake=True,
        )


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
        # get all the odd vertices
        odd_vertices = get_odd_vertices(graph)
        if not odd_vertices:
            logging.debug("No odd vertex, the graph is a Eulerian graph.")
            return Eulerian.CIRCUIT

        # the odd vertices are ordered by imbalance from negative to positive,
        # so the first vertex is the most sink vertex and the last vertex is
        # the most hub vertex. We will try to connect the sink vertex to the
        # hub vertex by adding existing edges. If there is no path from the
        # sink vertex to the hub vertex, it means the graph is not able to be
        # converted to a Eulerian graph by adding existing edges.
        tail = odd_vertices[0].attributes()["name"]
        head = odd_vertices[-1].attributes()["name"]
        path = shortest_path(graph, tail, head)
        if not path:
            # if no path from the sink vertex to the hub vertex, the graph is
            # - either a semi-eulerian graph, it has a Euler path, the sink and
            #   hub vertices are the start and end points
            # - or not able to be converted to a Eulerian graph by adding existing
            #   edges.
            eulerian_type = is_eulerian(graph)
            if eulerian_type != target:
                logging.warning(
                    "The graph type is %s, cannot be converted to %s",
                    eulerian_type,
                    target,
                )
            return eulerian_type

        # add arcs from the sink-like node to the source-like node
        clone_path(graph, path)


# pylint: disable=too-few-public-methods
class EdgeCover(Strategy):
    """
    Hierholzer's algorithm traversing a directed Eulerian graph
    """

    def __init__(self, self_circle=False):
        super().__init__()
        self._self_circle = self_circle

    def travel(self, state_machine: GraphWrapper, start: str | int):
        """
        graph traversal method

        :param graph_wrapper: the graph to visit
        :type graph_wrapper: GraphWrapper
        :param start: the node to start the traversal from, can be a node id or a node name
        :type start: str | int
        """

        graph = state_machine.graph.copy()
        self._paths.clear()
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
            eliminate_endpoints(graph, sources=[start_vid])
            eulerize(graph)

        euler_path = self._euler_path(graph, start_vid)
        self._populate_path(euler_path)

    def _euler_path(self, graph: Graph, start: int) -> list[tuple[str, str, bool]]:
        """
        Find the Euler path in the graph, the graph should have Euler circle.
        Implement Hierholzer's algorithm.

        :param graph: the graph to find the Euler path in
        :type graph: Graph
        :param start: the node to start the traversal from
        :type start: int
        """
        # Implement Hierholzer's algorithm to find the Euler path
        stack: list[tuple[str, int, bool]] = []  # the current walking path, store the
        # incoming edge and vertex ID, LIFO
        vertex = graph.vs[start]  # get the starting vertex
        edge_name = ""  # the incoming edge of the start vertex is empty
        is_fake = True  # whether the incoming edge is fake, the start vertex is treated as a fake edge to simplify the algorithm, which will be removed in the final path

        # the list of a tuple of edge name, vertex name and whether the edge is fake
        euler_path: list[tuple[str, str, bool]] = []
        while stack or vertex:
            if vertex.degree(mode="out") > 0:
                stack.append((edge_name, vertex.index, is_fake))
                edge = vertex.out_edges()[0]
                edge_name = edge.attributes()["name"]
                is_fake = edge.attributes().get("fake", False)
                vertex = graph.vs[edge.target]
                graph.delete_edges(edge.index)  # Remove the edge
            else:
                # push the vertex and the incoming edge into the final path
                # when there is no outgoing edge
                euler_path.append((edge_name, vertex.attributes()["name"], is_fake))
                if stack:
                    predecessor = stack.pop()
                    edge_name = predecessor[0]
                    vertex = graph.vs[predecessor[1]]
                    is_fake = predecessor[2]
                else:
                    break

        return euler_path

    def _populate_path(self, euler_path: list[tuple[str, str, bool]]):
        """
        Convert the chain of tuples of event name and target state to a track of Arrows
        """
        if len(euler_path) < 2:
            return

        euler_path.reverse()
        path = []
        for edge, target, is_fake in euler_path:
            if is_fake:
                # if the edge is fake, will terminate the current path and push it to the paths list, and start a new path from the target vertex
                if path:
                    self._paths.append(path)
                path = []
                source = target
            else:
                arrow = Arrow(source, target, edge)
                path.append(arrow)
                source = target

        if path:
            self._paths.append(path)
