"""
generate pytest scripts
"""

import ast
import logging
import os
import datetime
import textwrap
import black

from ait.interface import CaseWriter, SUT
from ait.utils import Arrow

# pylint: disable=too-many-arguments,too-many-positional-arguments,too-many-locals,too-few-public-methods


def _literal_source(value, what: str) -> str:
    """
    Return Python source for *value*, raising ValueError unless it is a plain
    literal that evaluates back to an equal value in the generated script.
    """
    source = repr(value)
    try:
        round_trip = ast.literal_eval(source)
    except (ValueError, SyntaxError) as err:
        raise ValueError(
            f"{what} is not a Python literal and cannot be embedded in a test script: {source}"
        ) from err
    if round_trip != value:
        raise ValueError(f"{what} does not round-trip as a Python literal: {source}")
    return source


def _docstring_text(text: str) -> str:
    """Escape *text* so it can sit on one line inside a triple-quoted docstring."""
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


class PytestWriter(CaseWriter):
    """
    class to generate runnable pytest scripts
    """

    def __init__(
        self, sut: SUT, events: dict, states: dict, transitions: dict, results: dict
    ):
        self._sut = sut
        self._events = events
        self._states = states
        self._transitions = transitions
        self._results = results

    def write_test_suite(
        self, suite_name: str, location: str, tracks: list[list[Arrow]]
    ):
        """
        Create a pytest test script

        :param suite_name: the name of the test suite
        :type suite_name: str
        :param location: where to store the file
        :type location: str
        :param tracks: the list of test paths
        :type tracks: list[list[Arrow]]
        """
        logging.info(
            "Generate pytest scripts for %s in %s, %s",
            suite_name,
            location,
            tracks,
        )
        tracks = [track for track in tracks if track]
        if not tracks:
            logging.warning("No execution path to test.")
            return

        sut_class = self._sut.__class__
        sut_name = sut_class.__qualname__
        if sut_name != sut_class.__name__:
            raise ValueError(
                f"SUT class {sut_name} must be defined at module level to be imported "
                "by the generated test script"
            )
        test_environment = self._sut.env

        # doc string
        doc_string = f'''
        """
        AIT generated python test script
        date: {datetime.datetime.now().strftime("%Y-%m-%d")}

        This script is to test {sut_name} with the events:
        '''
        doc_string = textwrap.dedent(doc_string)
        for event_name in self._events.keys():
            doc_string += f"\t{_docstring_text(str(event_name))}\n"
        doc_string += "\nThe test environment is:\n"
        for key, value in test_environment.items():
            doc_string += f"\t{_docstring_text(f'{key}={value}')}\n"
        doc_string += '\n"""\n'

        # import package
        package_str = """
        import logging

        from ait.matcher import Matcher
        """
        package_str = textwrap.dedent(package_str)
        package_str += f"from {sut_class.__module__} import {sut_name}\n"

        # test class
        class_str = self._generate_test_class("Test" + sut_name, test_environment)

        # test methods
        test_body_str = ""
        index = 0
        for execution_path in tracks:
            test_body_str += self._generate_test_function(
                f"test_{index}", execution_path
            )
            index += 1
        script_str = doc_string + package_str + class_str + test_body_str
        formatted_code = black.format_str(script_str, mode=black.Mode())

        os.makedirs(location, exist_ok=True)
        with open(f"{location}/{suite_name}.py", "w", encoding="utf-8") as file:
            file.write(formatted_code)

    def _generate_test_class(self, class_name: str, test_environment: dict):
        sut_class = self._sut.__class__
        env_src = _literal_source(test_environment, "test environment")
        states_src = _literal_source(self._states, "states")
        results_src = _literal_source(self._results, "results")
        class_str = f'''
        class {class_name}:
            """
            Test class
            """
            @classmethod
            def setup_class(cls):
                """
                setup the test class
                initialize the test environment
                create the SUT object
                store the states, events and the expected test result
                """
                cls._test_environment = {env_src}
                cls._sut = {sut_class.__qualname__}(cls._test_environment)
                cls._states = {states_src}
                cls._events = cls._sut.generate_events()
                cls._results = {results_src}

            def setup_method(self):
                """
                reset the SUT to initial state
                """
                self._sut.reset()

            def step_detail(self, source: str, event: str, target: str)->str:
                """
                get the detail of the test step including:
                  source state
                  trigger event
                  expected target event
                  expected result
                """
                desc = f"test {{event}} on {{source}}, expect state: {{target}}\\n"
                desc += f"source_state={{self._states[source]}}\\n"
                desc += f"event={{self._events[event]}}\\n"
                desc += f"expected_state={{self._states[target]}}\\n"
                desc += f"expected_result={{self._results[source][event]}}"
                return desc

        '''
        class_str = textwrap.dedent(class_str)
        return class_str

    def _generate_test_function(
        self, function_name, execution_path: list[Arrow]
    ) -> str:
        test_steps = [execution_path[0].tail]  # the state that the test start from
        for arrow in execution_path:
            test_steps.append(arrow.name)  # event name
            test_steps.append(arrow.head)  # target state

        test_body_str = f'''
        def {function_name}(self):
            """
            Test following steps:
            {_docstring_text(str(execution_path))}
            """
            # prepare
            test_steps = {_literal_source(test_steps, "state and event names")}

            # GIVEN
            # make sure the current state of the service is the same as the
            # test starting point
            current_state = self._sut.state
            assert Matcher(self._states[test_steps[0]]) == current_state.value
            logging.info("Test Step: GIVEN initial state: %s", current_state.value)
        '''

        for idx in range(1, len(test_steps), 2):
            source_state = test_steps[idx - 1]
            event_name = test_steps[idx]
            target_state = test_steps[idx + 1]
            test_body_str += f"""
            # WHEN
            event_name = {event_name!r}
            logging.info("Test Step: WHEN send event: %s", event_name)
            event = self._events[event_name]
            actual_result = event.fire(self._sut)

            # THEN
            expected_result = self._results[{source_state!r}][event_name]
            expected_state = self._states[{target_state!r}]
            logging.info("Test Step: THEN target state: %s, expected_result: %s", expected_state, expected_result)

            current_state = self._sut.state
            assert Matcher(expected_state) == current_state.value and Matcher(expected_result) == actual_result,\
                "Test Step: FAILED "\
                + self.step_detail({source_state!r}, event_name, {target_state!r})\
                + "\\nactual_state = " + str(current_state.value)\
                + "\\nactual_result = " + str(actual_result)

            """

        test_body_str = textwrap.dedent(test_body_str)
        test_body_str = textwrap.indent(test_body_str, " " * 4)
        return test_body_str
