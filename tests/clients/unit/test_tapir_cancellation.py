"""Core distinguishes stopped reads from interactive outcomes and item errors."""

import asyncio
from unittest.mock import MagicMock

import pytest

from multiconn_archicad import TapirCommandCancelled
from multiconn_archicad.clients.core._cancellable_commands import CANCELLABLE_TAPIR_COMMANDS
from multiconn_archicad.clients.core.core_commands import CoreCommands
from multiconn_archicad.clients.unified_api.tapir.element import ElementCommands
from multiconn_archicad.errors import TapirCommandError
from multiconn_archicad.models.tapir.types import ElementDetailsField

pytestmark = pytest.mark.unit


def core_with_response(response):
    core = CoreCommands.__new__(CoreCommands)
    core._post_command = MagicMock(return_value={"succeeded": True, "result": {"addOnCommandResponse": response}})
    return core


@pytest.mark.parametrize("command", sorted(CANCELLABLE_TAPIR_COMMANDS))
def test_interrupted_reads_preserve_raw_response(command):
    response = {"cancelled": True, "rows": [{"error": {"code": 7}}], "metadata": {"source": "partial"}}
    with pytest.raises(TapirCommandCancelled) as caught:
        core_with_response(response).post_tapir_command(command)
    assert caught.value.command == command
    assert caught.value.partial_response is response


def test_async_listing_keeps_database_results():
    response = {"cancelled": True, "elements": [], "executionResultForDatabases": [{"success": True}]}
    with pytest.raises(TapirCommandCancelled) as caught:
        asyncio.run(core_with_response(response).post_tapir_command_async("GetAllElements"))
    assert caught.value.partial_response is response


@pytest.mark.parametrize("command", ["GetPolygonFromUser", "PickAttribute", "OpenSettingsDialog", "TestProgressRing"])
def test_interactive_and_developer_cancellation_remains_data(command):
    response = {"cancelled": True}
    assert core_with_response(response).post_tapir_command(command) is response


def test_command_error_precedes_cancellation():
    response = {"error": {"code": 7, "message": "failed"}, "cancelled": True}
    with pytest.raises(TapirCommandError) as caught:
        core_with_response(response).post_tapir_command("GetAllElements")
    assert caught.value.code == 7


def test_nested_cancellation_is_data():
    response = {"elements": [{"cancelled": True}]}
    assert core_with_response(response).post_tapir_command("FilterElements") is response


def test_unified_detail_reads_propagate_cancellation_before_model_validation():
    response = {"detailsOfElements": [{"layerIndex": 50}], "cancelled": True}
    commands = ElementCommands(core_with_response(response))
    with pytest.raises(TapirCommandCancelled) as caught:
        commands.get_details_of_elements()
    assert caught.value.partial_response is response
    with pytest.raises(TapirCommandCancelled):
        commands.get_projected_details_of_elements(fields=[ElementDetailsField.LAYER_INDEX])


def test_completed_filter_keeps_list_return():
    commands = ElementCommands(core_with_response({"elements": []}))
    assert commands.filter_elements([]) == []


def test_listing_raises_instead_of_returning_partial_matches():
    response = {"elements": [], "cancelled": True}
    with pytest.raises(TapirCommandCancelled) as caught:
        ElementCommands(core_with_response(response)).get_all_elements()
    assert caught.value.command == "GetAllElements"
    assert caught.value.partial_response is response


def test_filter_keeps_unvalidated_rows_on_cancellation():
    response = {"elements": [{"elementId": {"guid": "00000000-0000-0000-0000-000000000001"}}], "cancelled": True}
    with pytest.raises(TapirCommandCancelled) as caught:
        ElementCommands(core_with_response(response)).filter_elements(response["elements"])
    assert caught.value.partial_response is response
