"""
This module defines the interfaces of the finite state machine

.. code-block:: python

    class State
    class Event
    class SUT
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


# pylint: disable=too-few-public-methods
@dataclass
class State(ABC):
    """
    Interface of State
    ==================

    A state is a deterministic situation of running system which is represented in a
    unique collection of properties.

    This interface defines properties and methods a State class should provide.
    """

    name: str
    value: dict

    @abstractmethod
    def __eq__(self, __value: object) -> bool:
        """
        Compare two states

        :param __value: the other state to be compared
        :type __value: object
        :return: True if the values are the same
        :rtype: bool
        """

    @abstractmethod
    def __ne__(self, __value: object) -> bool:
        """
        Compare two states are different

        :param __value: the other state to be compared
        :type __value: object
        :return: Tue if the values are different
        :rtype: bool
        """

    @property
    @abstractmethod
    def is_valid(self) -> bool:
        """
        The state is valid or not.
        If the target state in a transient is invalid means the API returns error on source state.

        :return: the state is valid or not
        :rtype: bool
        """


@dataclass
class InvalidState(State):
    """
    Represents an invalid state in the state machine.
    name and value are optional and intended for debug purposes only.
    """

    name: str = "__invalid__"
    value: dict = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return False

    def __eq__(self, __value: object) -> bool:
        return isinstance(__value, InvalidState)

    def __ne__(self, __value: object) -> bool:
        return not isinstance(__value, InvalidState)


@dataclass
class Event(ABC):
    """
    Interface of Event
    ==================

    The events are the outside data sent to the SUT. Each event has a unique
    name. The events can be fired to the SUT and get a result back.
    """

    name: str
    value: dict

    @abstractmethod
    def fire(self, sut: object) -> dict:
        """Fire the event on source state with arguments

        :param sut: the target system that will receive and process the event
        :type source: SUT
        :param args: arguments to build a request to the sut, the args might be
                     updated according to the response of the event processing
        :type args: dict
        :return: the result of the event processing.
        :rtype: dict
        """

    @abstractmethod
    def _build_request(self, args: dict) -> dict:
        """
        build a request

        :param args: the arguments for building a request
        :type args: dict
        :return: the request
        :rtype: dict
        """


class SUT(ABC):
    """
    System/Service Under Test
    =========================

    The SUT is the system/service/application to be tested. It should provide
    a set of APIs to be executed by the testing program as well as a set of
    visible states.
    """

    def __init__(self, options: dict):
        """
        constructor

        :param options: name/value pairs to setup the system
        :type options: dict
        """
        self._options = options

    @property
    def env(self) -> dict:
        """The environment and configuration variables of the system"""
        return self._options

    @abstractmethod
    def start(self) -> State:
        """
        Initialize the system.

        :return: the initial state
        :rtype: State
        """

    @abstractmethod
    def reset(self):
        """reset the system to the initial state"""

    @property
    @abstractmethod
    def state(self) -> State:
        """The current state of the system"""

    @abstractmethod
    def process_request(self, request: dict, **kwargs) -> dict:
        """
        Process an request

        :param request: the request received
        :type dict: dict
        :param kwargs: extra information needed to process the request,
                       check the concrete implementation for detail
        :return: result of the request processing
        :rtype: dict
        """

    @abstractmethod
    def update_state(self, **kwargs):
        """
        Update the state of the SUT
        """

    @abstractmethod
    def generate_events(self) -> dict:
        """
        Return the full set of events this SUT supports, keyed by event name.

        :return: mapping of event name to Event instance
        :rtype: dict[str, Event]
        """


@dataclass
class Transition:
    """
    A transition is a tuple of the source state, target state, and the event
     that triggers the transition. It represents a directed edge in a graph.
    """

    source: State  # the current state
    target: State  # the next state
    event: Event  # the event applies on the current state
    output: dict  # the output of the transition, includes return code, etc

    def __str__(self) -> str:
        return f"{self.source.name}--{self.event.name}->{self.target}"


class Validator(ABC):
    """
    Interface of Validator
    ======================

    The validator is a collection of rules validating transactions.
    The validators will be performed after each transaction in the explorer.
    """

    @abstractmethod
    def validate(self, transition: Transition) -> None:
        """
        Validate a transaction

        :param transaction: the transition
        :type transaction: Transition
        :raises: InvalidTransition
        """


class CaseWriter(ABC):
    """
    Interface of Case Writer
    ========================

    The case writer generates executable scripts or human readable documents
    based on the FSM metrics.
    """

    @abstractmethod
    def write_test_suite(self, suite_name: str, location: str, tracks: list[list]):
        """
        generate executable scripts or human readable documents

        :param suite_name: name of the test suite
        :type suite_name: str
        """
