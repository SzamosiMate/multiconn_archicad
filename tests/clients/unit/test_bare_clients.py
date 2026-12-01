"""Bare clients discover TCP endpoints without constructing managed connections."""

from argparse import Namespace
from importlib import import_module
from unittest.mock import Mock

import pytest

from multiconn_archicad import CoreCommands, UnifiedApi
from multiconn_archicad.constants import DEFAULT_PORT_RANGE
from multiconn_archicad.errors import APIConnectionError
from multiconn_archicad.orchestration.system import network_utils

core_module = import_module("multiconn_archicad.clients.core.core_commands")
pytestmark = pytest.mark.unit


@pytest.fixture(autouse=True)
def empty_cli(monkeypatch):
    monkeypatch.setattr(core_module, "get_cli_args_once", lambda: Namespace(host=None, port=None))


def test_discovery_chooses_lowest_listener_without_http(monkeypatch):
    probes = Mock(side_effect=lambda host, port: port in {19726, 19730})
    monkeypatch.setattr(network_utils, "is_port_listening", probes)
    post = Mock(side_effect=AssertionError("Discovery must not send HTTP commands"))
    monkeypatch.setattr(CoreCommands, "_post_command", post)

    api = UnifiedApi()
    core = api.official.basic._core

    assert core.port == 19726
    assert core.url == "http://127.0.0.1:19726"
    assert api.tapir.application._core is core
    assert api.read_header_metadata() is None
    assert {call.args for call in probes.call_args_list} == {("http://127.0.0.1", port) for port in DEFAULT_PORT_RANGE}
    post.assert_not_called()


def test_no_listener_raises_connection_error(monkeypatch):
    monkeypatch.setattr(network_utils, "is_port_listening", lambda host, port: False)
    with pytest.raises(APIConnectionError, match="No listening Archicad API port"):
        CoreCommands()


def test_explicit_target_overrides_cli_and_skips_discovery(monkeypatch):
    monkeypatch.setattr(core_module, "get_cli_args_once", lambda: Namespace(host="http://cli-host", port=19730))
    discover = Mock(side_effect=AssertionError("Explicit ports must skip discovery"))
    monkeypatch.setattr(core_module, "find_first_listening_port", discover)

    core = CoreCommands(port=19725, host="http://explicit-host")
    assert core.url == "http://explicit-host:19725"
    assert CoreCommands().url == "http://cli-host:19730"
    assert UnifiedApi(port=19724).official.basic._core.url == "http://cli-host:19724"


def test_discovery_uses_selected_host(monkeypatch):
    monkeypatch.setattr(core_module, "get_cli_args_once", lambda: Namespace(host="http://cli-host", port=None))
    discover = Mock(return_value=19728)
    monkeypatch.setattr(core_module, "find_first_listening_port", discover)
    assert CoreCommands().url == "http://cli-host:19728"
    assert CoreCommands(host="http://explicit-host").url == "http://explicit-host:19728"
    assert [call.args for call in discover.call_args_list] == [("http://cli-host",), ("http://explicit-host",)]


def test_existing_core_is_reused_without_discovery(monkeypatch):
    core = CoreCommands(port=19725)
    monkeypatch.setattr(
        core_module, "find_first_listening_port", Mock(side_effect=AssertionError("Unexpected discovery"))
    )
    api = UnifiedApi(core)
    assert api.official.basic._core is core
    assert api.tapir.application._core is core


@pytest.mark.parametrize("target", [{"port": 19725}, {"host": "http://localhost"}])
def test_existing_core_rejects_conflicting_target(target):
    with pytest.raises(ValueError, match="either core or port/host"):
        UnifiedApi(CoreCommands(port=19723), **target)
