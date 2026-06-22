"""This module tests Hierholzer's algorithm"""

import logging
import pytest
from igraph import Graph

from ait.errors import UnknownState
from ait.strategy.edge_cover import EdgeCover
from ait.strategy.node_cover import NodeCover
from ait.fsm_exporter import FsmExporter
from ait.graph_wrapper import Arrow, GraphWrapper
from ait.strategy.edge_cover import eulerize
from ait.fsm_importer import FsmImporter


def _dump_graph(graph: GraphWrapper, filename: str):
    """
    Export data in a directed graph to a csv matrix and a svg file

    :param graph: the state graph
    :type graph: GraphWrapper
    :param filename: the filename to be used in csv and svg files
    :type filename: str
    """
    FsmExporter(graph).to_csv(f"logs/{filename}.csv")

    # add label to vertices and edges
    v_labels = {}
    for vertex in graph.graph.vs:
        name = vertex.attributes()["name"]
        v_labels[name] = {"label": name}
    graph.update_node_attr(v_labels)

    e_labels = {}
    for edge in graph.graph.es:
        name = edge.attributes()["name"]
        e_labels[name] = {"label": name}
    graph.update_edge_attr(e_labels)
    try:
        FsmExporter(graph).to_svg(f"logs/{filename}.svg", False, bbox=(0, 0, 500, 500))
    except AttributeError as exc:
        logging.warning("Export graph to svg is not supported because: %s", exc)


def test_edge_coverage():
    """Test  EdgeCover strategy"""
    # GIVEN
    input_data = {
        "A": {"0": "B", "1": "E"},
        "B": {"2": "C"},
        "C": {"3": "A", "4": "D"},
        "D": {"5": "A", "6": "C"},
        "E": {"7": "B", "8": "C"},
    }

    importer = FsmImporter()
    state_machine = importer.from_dicts(input_data)
    _dump_graph(state_machine, "test_traveler")

    stg = EdgeCover()

    # WHEN
    stg.travel(state_machine, "A")
    logging.info(stg.tracks)

    # THEN
    eulerize(state_machine.graph)  # make the graph Eulerian to compare the result
    logging.info("all paths: \n%s", stg.tracks)


def get_least_in_degree_vertex(graph: Graph) -> int:
    """
    Get the vertex with the least in-degree

    :param g: the graph
    :type g: Graph
    :return: vertex index
    :rtype: int
    """
    degree = graph.vs[0].degree(mode="in")
    lowest = 0
    for idx in range(1, len(graph.vs)):
        tmp = graph.vs[idx].degree(mode="in")
        if tmp == 0:
            return idx
        if tmp < degree:
            degree = tmp
            lowest = idx
    return lowest


def test_node_coverage():
    """Test  NodeCover strategy"""
    # GIVEN
    state_machine = GraphWrapper()
    while True:
        state_machine.graph = Graph.Erdos_Renyi(10, m=16, directed=True)
        if state_machine.graph.is_connected(mode="weak"):
            break
    state_machine.graph.vs["name"] = [
        "S_" + str(i) for i in range(len(state_machine.graph.vs))
    ]
    state_machine.graph.vs["label"] = [
        "S_" + str(i) for i in range(len(state_machine.graph.vs))
    ]
    state_machine.graph.es["name"] = [
        "E_" + str(i) for i in range(len(state_machine.graph.es))
    ]
    _dump_graph(state_machine, "test_traveler")

    stg = NodeCover()

    # WHEN
    stg.travel(state_machine, get_least_in_degree_vertex(state_machine.graph))
    logging.info("all paths: \n%s", stg.tracks)


def test_node_coverage_multi_root():
    """
    Test node coverage with multiple root vertices
    """
    # GIVEN
    creator = FsmImporter()
    state_machine = creator.from_csv("tests/fsm/data/multi_root.csv")
    _dump_graph(state_machine, "multi_root")

    # get all the root vertices
    roots = set(
        vertex.index
        for vertex in state_machine.graph.vs
        if vertex.degree(mode="in") == 0
    )
    traveler = NodeCover()

    # WHEN
    traveler.travel(state_machine, roots.pop())
    logging.info("all paths: \n%s", traveler.tracks)

    # THEN
    # The remaining roots should be unvisited
    assert not roots - traveler.unvisited_nodes
    assert not traveler.unvisited_nodes - roots


def test_node_coverage_real_data():
    """
    Test the node coverage with the matrix generated from arbiter
    """
    # GIVEN
    state_machine = FsmImporter().from_csv("tests/fsm/data/arbiter.csv")
    _dump_graph(state_machine, "arbiter")
    traveler = NodeCover()

    # WHEN
    traveler.travel(state_machine, 0)
    logging.info("all paths: \n%s", traveler.tracks)


def test_edge_coverage_real_data():
    """
    Test the edge coverage with the matrix generated from arbiter
    """
    # GIVEN
    state_machine = FsmImporter().from_csv("tests/fsm/data/arbiter.csv")
    _dump_graph(state_machine, "arbiter")
    traveler = EdgeCover()

    # WHEN
    traveler.travel(state_machine, 0)
    logging.info("all paths: \n%s", traveler.tracks)


def test_node_cover_resets_state_between_travels():
    """A reusable traveler should report only the latest traversal."""
    traveler = NodeCover()
    first = FsmImporter().from_dicts({"A": {"x": "B"}, "B": {"y": "A"}})
    second = FsmImporter().from_dicts({"C": {"z": "D"}, "D": {"w": "C"}})

    traveler.travel(first, "A")
    assert traveler.tracks == [[Arrow("A", "B", "x")]]
    traveler.travel(second, "C")
    assert traveler.tracks == [[Arrow("C", "D", "z")]]


def test_edge_cover_resets_state_between_travels():
    """A reusable traveler should report only the latest traversal."""
    traveler = EdgeCover()
    first = FsmImporter().from_dicts({"A": {"x": "B"}, "B": {"y": "A"}})
    second = FsmImporter().from_dicts({"C": {"z": "D"}, "D": {"w": "C"}})

    traveler.travel(first, "A")
    traveler.travel(second, "C")

    assert traveler.tracks == [[state_machine_arc for state_machine_arc in second.arcs]]


@pytest.mark.parametrize("traveler", [NodeCover(), EdgeCover()])
def test_travel_raises_unknown_state_for_missing_start(traveler):
    state_machine = FsmImporter().from_dicts({"A": {"x": "B"}})

    with pytest.raises(UnknownState):
        traveler.travel(state_machine, "missing")


def test_edge_cover_non_euler():
    """Test edge coverage on a non-Eulerian graph."""
    state_machine = FsmImporter().from_dicts(
        {"A": {"x": "B"}, "B": {"y": "C", "z": "D"}}
    )
    traveler = EdgeCover()
    traveler.travel(state_machine, "A")
    # The graph is not Eulerian, so the traveler should not be able to traverse all edges
    tracks = traveler.tracks
    assert len(tracks) == 2
    assert [Arrow("A", "B", "x"), Arrow("B", "C", "y")] in tracks
    assert [Arrow("A", "B", "x"), Arrow("B", "D", "z")] in tracks


def test_edge_cover_multiple_paths():
    # GIVEN
    creator = FsmImporter()
    state_machine = creator.from_csv("tests/fsm/data/oms.csv")
    _dump_graph(state_machine, "oms")

    # debug the graph
    for vtx in state_machine.graph.vs:
        logging.debug(
            "vertex: %s, in-degree: %s", vtx.attributes()["name"], vtx.degree(mode="in")
        )

    traveler = EdgeCover()

    # WHEN
    traveler.travel(state_machine, "init")
    logging.info("all paths: [")
    for path in traveler.tracks:
        logging.info("  %s", path)
    logging.info("]")
