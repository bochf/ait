"""
This module test FiniteStateMachine
"""

from ait.graph_wrapper import GraphWrapper, Arrow
from ait.fsm_importer import FsmImporter
from ait.fsm_exporter import FsmExporter

from fsm.common import SAMPLES

# pylint: disable=line-too-long


def verify_graph(state_graph: GraphWrapper, nodes: list[str], arrows: list[Arrow]):
    """verify a graph wrapper is as expected"""
    assert len(state_graph.nodes) == len(nodes)
    assert len(state_graph.arcs) == len(arrows)

    for name in nodes:
        assert state_graph.get_node(name)

    for arc in arrows:
        assert state_graph.get_arcs(arc)


def test_add_nodes():
    """test add a new state to a state graph"""
    # GIVEN an empty finite state machine
    state_graph = GraphWrapper()

    # WHEN add a new state
    state_graph.add_node("A")

    # THEN
    verify_graph(state_graph, ["A"], [])

    # WHEN add another state
    state_graph.add_node("B")

    # THEN
    verify_graph(state_graph, ["A", "B"], [])

    # WHEN add the same state again
    state_graph.add_node("A")

    # THEN
    verify_graph(state_graph, ["A", "B"], [])


def test_add_node_updates_empty_detail():
    """Adding known details later should update the existing node."""
    state_graph = GraphWrapper()
    state_graph.add_node("A")

    state_graph.add_node("A", {"value": "State A"})

    assert state_graph.get_node("A").attributes()["detail"] == {"value": "State A"}
    assert state_graph.nodes == ["A"]


def test_add_node_rejects_conflicting_detail():
    """Conflicting details for one state name must not create duplicates."""
    state_graph = GraphWrapper()
    state_graph.add_node("A", {"value": "State A"})

    try:
        state_graph.add_node("A", {"value": "Different"})
    except ValueError:
        pass
    else:
        raise AssertionError("Expected ValueError")

    assert state_graph.nodes == ["A"]


def test_add_arcs():
    """test add edges"""
    # GIVEN an empty finite state machine
    state_graph = GraphWrapper()
    connections = []

    # WHEN add a new arc
    conn = Arrow("A", "B", "1")
    connections.append(conn)
    state_graph.add_arc(conn)

    # THEN
    verify_graph(state_graph, ["A", "B"], connections)

    # WHEN add another arc
    conn = Arrow("A", "C", "2")
    connections.append(conn)
    state_graph.add_arc(conn)

    # THEN
    verify_graph(state_graph, ["A", "B", "C"], connections)


def test_load_from_dict():
    """test load graph from dictionary"""
    # GIVEN
    state_graph = FsmImporter().from_dicts(
        SAMPLES["transitions"], SAMPLES["states"], SAMPLES["events"], SAMPLES["output"]
    )

    # WHEN
    transitions, states, events, output = FsmExporter(state_graph).to_dict()

    # THEN
    assert SAMPLES["transitions"] == transitions
    assert SAMPLES["states"] == states
    assert SAMPLES["events"] == events
    assert SAMPLES["output"] == output


def test_export_to_csv():
    """test export data from graph wrapper to a csv file"""
    # GIVEN
    importer = FsmImporter()
    sg1 = importer.from_dicts(
        SAMPLES["transitions"], SAMPLES["states"], SAMPLES["events"], SAMPLES["output"]
    )
    FsmExporter(sg1).to_csv("logs/test_export_state_graph.csv", detail=True)

    # WHEN
    sg2 = FsmImporter().from_csv(
        "logs/test_export_state_graph.csv",
        "logs/test_export_state_graph_states.csv",
        "logs/test_export_state_graph_events.csv",
        "logs/test_export_state_graph_output.csv",
    )
    transitions, states, events, output = FsmExporter(sg2).to_dict()

    # THEN
    assert SAMPLES["transitions"] == transitions
    assert SAMPLES["states"] == states
    assert SAMPLES["events"] == events
    assert SAMPLES["output"] == output
