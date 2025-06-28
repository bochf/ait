"""
This module test FiniteStateMachine
"""

from bloomberg.c4.ait.graph_wrapper import GraphWrapper, Arrow
from bloomberg.c4.ait.fsm_importer import FsmImporter
from bloomberg.c4.ait.fsm_exporter import FsmExporter

from fsm.common import SAMPLES

#pylint: disable=line-too-long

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


source_state = {
    "room": {"room_property": 4, "room_type": 0, "status": 0},
    "app_props": {
        "requestId": "",
        "dealcodeList": "",
        "targetedUrn": "",
        "alias": "",
        "inviteNum": 1,
        "takerCompanyName": "",
        "makerCompanyName": "",
        "isRoomEnded": "0",
        "createdFromWidgetServer": "0",
        "takerUuid": "7533787",
        "takerUrn": "urn:identity-ib-bloomberg-net:1:0:urn%3Afx-ib-bloomberg-net%3ABGAS%3Ain%3Df:uuid%3D7533787",
        "takerAccountUrn": "urn:fx-ib-bloomberg-net:BGAS:in=f",
        "takerDealcode": "BGAS",
        "takerUserName": "GENERIC IB .PROG/TEST ACCT 1",
        "takerAliasDuringInvite": "GENERIC IB .PROG/TEST ACCT 1",
        "takerNodeIdDuringInvite": "11665",
        "takerIsLegacyDuringInvite": "0",
        "makerUuid": "7533787",
        "makerUrn": "urn:identity-ib-bloomberg-net:1:0:urn%3Afx-ib-bloomberg-net%3ABGAS%3Ain%3Df:uuid%3D7533787",
        "makerAccountUrn": "urn:fx-ib-bloomberg-net:BGAS:in=t",
        "makerDealcode": "BGAS",
        "makerUserName": "GENERIC IB .PROG/TEST ACCT 1",
        "makerAliasDuringInvite": "GENERIC IB .PROG/TEST ACCT 1",
        "makerIsLegacyDuringInvite": "0",
        "firstLine": "GENERIC IB .PROG/TEST ACCT 1 (BLOOMBERG/ 731 LEX) has invited the following users to this room:   ()",
        "internalChat": "1",
        "acked": "1",
        "transferState": "0",
        "transferTargetedUuid": "0",
        "proceedWithPoster": "1",
        "invited": "1",
        "isTransferAck": "0",
        "takerTransferState": "0",
        "takerTransferTargetedUuid": "0",
        "makerTransferState": "0",
        "makerTransferTargetedUuid": "0",
        "retracted": "0",
        "isTest": "0",
        "redirectFromDealCode": "",
        "fxMachineType": "0",
    },
    "accounts": {
        "urn:fx-ib-bloomberg-net:BGAS:in=f": {
            "role": 6,
            "status": 0,
            "users": {
                "urn:identity-ib-bloomberg-net:1:0:urn%3Afx-ib-bloomberg-net%3ABGAS%3Ain%3Df:uuid%3D7533787": {
                    "role": 6,
                    "status": 0,
                },
                "urn:identity-ib-bloomberg-net:1:0:urn%3Afx-ib-bloomberg-net%3ABGAS%3Ain%3Df:uuid%3D7533767": {
                    "role": 4,
                    "status": 6,
                },
            },
        },
        "urn:fx-ib-bloomberg-net:BGAS:in=t": {
            "role": 6,
            "status": 2,
            "users": {
                "urn:identity-ib-bloomberg-net:1:0:urn%3Afx-ib-bloomberg-net%3ABGAS%3Ain%3Dt:uuid%3D7533767": {
                    "role": 4,
                    "status": 6,
                },
                "urn:identity-ib-bloomberg-net:1:0:urn%3Afx-ib-bloomberg-net%3ABGAS%3Ain%3Dt:uuid%3D7533787": {
                    "role": 4,
                    "status": 6,
                },
            },
        },
    },
}
event = {
    "name": "BGAS:in=f:7533787_removeUser",
    "uuid": 7533787,
    "type": "removeUser",
    "removees": None,
}
expected_state = {
    "room": {"room_property": 4, "room_type": 0, "status": 0},
    "app_props": {
        "requestId": "",
        "dealcodeList": "",
        "targetedUrn": "",
        "alias": "",
        "inviteNum": 1,
        "takerCompanyName": "",
        "makerCompanyName": "",
        "isRoomEnded": "1",
        "createdFromWidgetServer": "0",
        "takerUuid": "7533787",
        "takerUrn": "urn:identity-ib-bloomberg-net:1:0:urn%3Afx-ib-bloomberg-net%3ABGAS%3Ain%3Df:uuid%3D7533787",
        "takerAccountUrn": "urn:fx-ib-bloomberg-net:BGAS:in=f",
        "takerDealcode": "BGAS",
        "takerUserName": "GENERIC IB .PROG/TEST ACCT 1",
        "takerAliasDuringInvite": "GENERIC IB .PROG/TEST ACCT 1",
        "takerNodeIdDuringInvite": "11665",
        "takerIsLegacyDuringInvite": "0",
        "makerUuid": "7533787",
        "makerUrn": "urn:identity-ib-bloomberg-net:1:0:urn%3Afx-ib-bloomberg-net%3ABGAS%3Ain%3Df:uuid%3D7533787",
        "makerAccountUrn": "urn:fx-ib-bloomberg-net:BGAS:in=t",
        "makerDealcode": "BGAS",
        "makerUserName": "GENERIC IB .PROG/TEST ACCT 1",
        "makerAliasDuringInvite": "GENERIC IB .PROG/TEST ACCT 1",
        "makerIsLegacyDuringInvite": "0",
        "firstLine": "GENERIC IB .PROG/TEST ACCT 1 (BLOOMBERG/ 731 LEX) has invited the following users to this room:   ()",
        "internalChat": "1",
        "acked": "1",
        "transferState": "0",
        "transferTargetedUuid": "0",
        "proceedWithPoster": "1",
        "invited": "1",
        "isTransferAck": "0",
        "takerTransferState": "0",
        "takerTransferTargetedUuid": "0",
        "makerTransferState": "0",
        "makerTransferTargetedUuid": "0",
        "retracted": "0",
        "isTest": "0",
        "redirectFromDealCode": "",
        "fxMachineType": "0",
    },
    "accounts": {
        "urn:fx-ib-bloomberg-net:BGAS:in=f": {
            "role": 6,
            "status": 0,
            "users": {
                "urn:identity-ib-bloomberg-net:1:0:urn%3Afx-ib-bloomberg-net%3ABGAS%3Ain%3Df:uuid%3D7533787": {
                    "role": 6,
                    "status": 0,
                },
                "urn:identity-ib-bloomberg-net:1:0:urn%3Afx-ib-bloomberg-net%3ABGAS%3Ain%3Df:uuid%3D7533767": {
                    "role": 4,
                    "status": 6,
                },
            },
        },
        "urn:fx-ib-bloomberg-net:BGAS:in=t": {
            "role": 6,
            "status": 2,
            "users": {
                "urn:identity-ib-bloomberg-net:1:0:urn%3Afx-ib-bloomberg-net%3ABGAS%3Ain%3Dt:uuid%3D7533767": {
                    "role": 4,
                    "status": 6,
                },
                "urn:identity-ib-bloomberg-net:1:0:urn%3Afx-ib-bloomberg-net%3ABGAS%3Ain%3Dt:uuid%3D7533787": {
                    "role": 4,
                    "status": 6,
                },
            },
        },
    },
}
expected_result = {"response": {"error": {"code": 3, "errorType": None}}}
actual_state = {"room": None, "app_props": {}, "accounts": {}}
actual_result = {"response": "success"}
