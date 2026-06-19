"""
Test cases for the FSM Importer and Exporter classes.
This module tests the functionality of importing and exporting FSM data
using both dictionaries and CSV files. It includes various scenarios such as
importing/exporting with valid data, handling empty data, and dealing with
invalid data.
"""

import io
from unittest.mock import patch

from ait.fsm_importer import FsmImporter
from ait.fsm_exporter import FsmExporter

# pylint: disable=invalid-name


def test_import_export_cycle():
    """Test the import and export cycle of FSM data using dictionaries."""
    # Sample input data
    state_transitions = {
        "S1": {"1": "S2", "2": "S3"},
        "S2": {"1": "S1", "3": "S3"},
        "S3": {"2": "S1"},
    }
    state_list = {
        "S1": {"value": "State 1"},
        "S2": {"value": "State 2"},
        "S3": {"value": "State 3"},
    }
    event_list = {
        "1": {"value": "Event 1"},
        "2": {"value": "Event 2"},
        "3": {"value": "Event 3"},
    }
    transition_results = {
        "S1": {"1": {"output": "Result 1"}, "2": {"output": "Result 2"}},
        "S2": {"1": {"output": "Result 3"}, "3": {"output": "Result 4"}},
        "S3": {"2": {"output": "Result 5"}},
    }

    # Create an instance of FsmImporter
    importer = FsmImporter()

    # Import the data
    imported_graph = importer.from_dicts(
        state_transitions, state_list, event_list, transition_results
    )

    # Create an instance of FsmExporter with the imported graph
    exporter = FsmExporter(imported_graph)

    # Export the data
    exported_data = exporter.to_dict()

    # Verify the exported data matches the original input
    assert exported_data[0] == state_transitions
    assert exported_data[1] == state_list
    assert exported_data[2] == event_list
    assert exported_data[3] == transition_results


def test_import_export_csv_cycle():
    """Test the import and export cycle of FSM data using CSV files."""
    # Sample CSV content
    state_transitions_csv = "S_source,E_1,E_2\nS1,S2,S3\nS2,S1,S3\nS3,,S1\n"
    states_csv = "Name,Detail\nS1,State 1\nS2,State 2\nS3,State 3\n"
    events_csv = "Name,Detail\n1,Event 1\n2,Event 2\n"
    transition_results_csv = (
        "S_source,E_1,E_2\nS1,Result1,Result2\nS2,Result3,Result4\nS3,,Result5\n"
    )

    # Mock the file reading
    with patch("builtins.open") as mock_open:
        mock_open.side_effect = [
            io.StringIO(state_transitions_csv),
            io.StringIO(states_csv),
            io.StringIO(events_csv),
            io.StringIO(transition_results_csv),
        ]

        # Create an instance of FsmImporter
        importer = FsmImporter()

        # Import the data
        imported_graph = importer.from_csv(
            "state_transitions.csv",
            "states.csv",
            "events.csv",
            "transition_results.csv",
        )

        # Create an instance of FsmExporter with the imported graph
        exporter = FsmExporter(imported_graph)

        # Export the data
        exported_data = exporter.to_dict()

        # Verify the exported data matches the original input
        assert exported_data[0] == {
            "S1": {"1": "S2", "2": "S3"},
            "S2": {"1": "S1", "2": "S3"},
            "S3": {"2": "S1"},
        }
        assert exported_data[1] == {"S1": "State 1", "S2": "State 2", "S3": "State 3"}
        assert exported_data[2] == {"1": "Event 1", "2": "Event 2"}
        assert exported_data[3] == {
            "S1": {"1": "Result1", "2": "Result2"},
            "S2": {"1": "Result3", "2": "Result4"},
            "S3": {"2": "Result5"},
        }


def test_importer_exporter_with_empty_data():
    """
    Test with empty data
    """
    state_transitions = {}
    state_list = {}
    event_list = {}
    transition_results = {}

    # Create an instance of FsmImporter
    importer = FsmImporter()

    # Import the data
    imported_graph = importer.from_dicts(
        state_transitions, state_list, event_list, transition_results
    )

    # Create an instance of FsmExporter with the imported graph
    exporter = FsmExporter(imported_graph)

    # Export the data
    exported_data = exporter.to_dict()

    # Verify the exported data matches the original input
    assert exported_data[0] == state_transitions
    assert exported_data[1] == state_list
    assert exported_data[2] == event_list
    assert exported_data[3] == transition_results


def test_import_export_cycle_with_invalid_data():
    """
    Test with invalid data (e.g., missing states)
    """
    state_transitions = {
        "S1": {"1": "S2"},
        "S2": {"1": "S1"},
        # "S3" is missing
    }
    state_list = {"S1": "State 1", "S2": "State 2"}
    event_list = {"1": "Event 1"}
    transition_results = {
        "S1": {"1": "Result 1"},
        "S2": {"1": "Result 2"},
    }

    # Create an instance of FsmImporter
    importer = FsmImporter()

    # Import the data
    imported_graph = importer.from_dicts(
        state_transitions, state_list, event_list, transition_results
    )

    # Create an instance of FsmExporter with the imported graph
    exporter = FsmExporter(imported_graph)

    # Export the data
    exported_data = exporter.to_dict()

    # Verify the exported data matches the original input
    assert exported_data[0] == {
        "S1": {"1": "S2"},
        "S2": {"1": "S1"},
    }
    assert exported_data[1] == state_list
    assert exported_data[2] == event_list
    assert exported_data[3] == transition_results


def test_import_export_cycle_with_invalid_event():
    """Test the import and export cycle of FSM data with an invalid event."""
    state_transitions = {
        "S1": {"1": "S2"},
        "S2": {"2": "S3"},  # Event '2' does not exist in event_list
    }
    state_list = {"S1": "State 1", "S2": "State 2", "S3": "State 3"}
    event_list = {"1": "Event 1"}  # Missing event '2'
    transition_results = {
        "S1": {"1": "Result 1"},
        "S2": {"2": "Result 2"},
    }

    imported_graph = FsmImporter().from_dicts(
        state_transitions, state_list, event_list, transition_results
    )

    exported_data = FsmExporter(imported_graph).to_dict()

    assert exported_data[0] == state_transitions
    assert exported_data[1] == state_list
    assert exported_data[2] == event_list | {"2": ""}
    assert exported_data[3] == transition_results


def test_import_export_cycle_with_circular_transitions():
    """Test the import and export cycle of FSM data with circular transitions."""
    # Test with circular transitions
    state_transitions = {
        "S1": {"1": "S2"},
        "S2": {"1": "S1"},  # Circular transition
    }
    state_list = {"S1": "State 1", "S2": "State 2"}
    event_list = {"1": "Event 1"}
    transition_results = {
        "S1": {"1": "Result 1"},
        "S2": {"1": "Result 2"},
    }

    imported_graph = FsmImporter().from_dicts(
        state_transitions, state_list, event_list, transition_results
    )

    exported_data = FsmExporter(imported_graph).to_dict()

    assert exported_data[0] == state_transitions
    assert exported_data[1] == state_list
    assert exported_data[2] == event_list
    assert exported_data[3] == transition_results


def test_export_without_detail():
    """Test exporting FSM data without detail."""
    # Test exporting without detail
    state_transitions = {
        "S1": {"1": "S2"},
        "S2": {"1": "S3"},
        "S3": {"1": "S1"},
    }
    state_list = {"S1": "State 1", "S2": "State 2", "S3": "State 3"}
    event_list = {"1": "Event 1"}
    transition_results = {
        "S1": {"1": "Result 1"},
        "S2": {"1": "Result 2"},
        "S3": {"1": "Result 3"},
    }

    imported_graph = FsmImporter().from_dicts(
        state_transitions, state_list, event_list, transition_results
    )

    # Create an exporter with the imported graph
    exporter = FsmExporter(imported_graph)

    # Export without detail
    exported_data = exporter.to_dict()

    assert exported_data[0] == state_transitions
    assert exported_data[1] == state_list
    assert exported_data[2] == event_list
    assert exported_data[3] == transition_results


def test_export_to_file():
    """Test exporting FSM data to CSV files."""
    # Sample input data
    state_transitions = {
        "S1": {"1": "S2", "2": "S3"},
        "S2": {"1": "S1", "3": "S3"},
        "S3": {"2": "S1"},
    }
    state_list = {
        "S1": {"value": "State 1"},
        "S2": {"value": "State 2"},
        "S3": {"value": "State 3"},
    }
    event_list = {
        "1": {"value": "Event 1"},
        "2": {"value": "Event 2"},
        "3": {"value": "Event 3"},
    }
    transition_results = {
        "S1": {"1": "success", "2": {"output": "Result 2"}},
        "S2": {"1": "error", "3": {"output": "Result 4"}},
        "S3": {"2": {"output": "Result 5"}},
    }

    # Create an instance of FsmImporter
    importer = FsmImporter()

    # Import the data
    imported_graph = importer.from_dicts(
        state_transitions, state_list, event_list, transition_results
    )

    # Create an instance of FsmExporter with the imported graph
    exporter = FsmExporter(imported_graph)

    # Export to files
    exporter.to_csv("logs/dict_to_csv", detail=True)


def test_export_to_csv_orders_event_columns(tmp_path):
    """CSV headers should be stable across runs."""
    state_machine = FsmImporter().from_dicts(
        {
            "S1": {"2": "S2", "1": "S3"},
            "S2": {"3": "S1"},
        }
    )
    filename = tmp_path / "ordered.csv"

    FsmExporter(state_machine).to_csv(str(filename))

    assert filename.read_text(encoding="utf-8").splitlines()[0] == (
        "S_source,E_1,E_2,E_3"
    )
