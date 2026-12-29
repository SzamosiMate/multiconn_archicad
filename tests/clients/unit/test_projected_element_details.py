"""GetDetailsOfElements keeps full reads strict while accepting selected fields."""

from unittest.mock import MagicMock
from uuid import UUID
import pytest
from pydantic import ValidationError
from typeguard import check_type
from multiconn_archicad.clients.unified_api.tapir.element import ElementCommands
from multiconn_archicad.dicts.tapir.types import ProjectedDetailsOfElement as ProjectedDetailsDict
from multiconn_archicad.models.tapir.types import (
    DetailsOfElement,
    ElementDetailsAdditionalField,
    ElementDetailsField,
    ElementFilter,
    ElementHeaderFromOtherDatabase,
    ElementIdArrayItem,
    ElementTypeFloorLayerFilter,
    ErrorItem,
    ProjectedDetailsOfElement,
)

GUID = UUID(int=1)
ELEMENT = ElementIdArrayItem.model_validate({"elementId": {"guid": str(GUID)}})
ERROR = {"error": {"code": -1, "message": "not found"}}
FULL = {
    "type": "Unknown",
    "id": "",
    "floorIndex": 0,
    "layerIndex": 50,
    "drawIndex": 1,
    "details": {"error": "unsupported"},
}


def command(rows):
    core = MagicMock()
    core.post_tapir_command.return_value = {"detailsOfElements": rows}
    return (ElementCommands(core), core)


def test_filters_reach_full_and_projected_queries_without_explicit_elements():
    api, core = command([])
    filters = [ElementFilter.IS_EDITABLE]
    api.get_details_of_elements(filters=filters)
    core.post_tapir_command.assert_called_with("GetDetailsOfElements", {"filters": ["IsEditable"]})
    api.get_projected_details_of_elements(fields=[ElementDetailsField.LAYER_INDEX], filters=filters)
    core.post_tapir_command.assert_called_with(
        "GetDetailsOfElements", {"fields": ["layerIndex"], "filters": ["IsEditable"]}
    )


def test_selected_layer_validates_and_preserves_omission():
    api, core = command([{"layerIndex": 50}])
    row = api.get_projected_details_of_elements([ELEMENT], fields=[ElementDetailsField.LAYER_INDEX])[0]
    assert isinstance(row, ProjectedDetailsOfElement)
    assert row.layerIndex == 50 and row.type is None
    assert row.model_fields_set == {"layerIndex"}
    assert row.model_dump(exclude_unset=True) == {"layerIndex": 50}
    check_type(row.model_dump(exclude_unset=True), ProjectedDetailsDict)
    core.post_tapir_command.assert_called_once_with(
        "GetDetailsOfElements", {"elements": [{"elementId": {"guid": str(GUID)}}], "fields": ["layerIndex"]}
    )


def test_full_response_retains_full_model_and_requiredness():
    api, core = command([FULL])
    row = api.get_details_of_elements([ELEMENT])[0]
    assert isinstance(row, DetailsOfElement)
    assert row.layerIndex == 50
    assert "fields" not in core.post_tapir_command.call_args.args[1]
    api, _ = command([{"layerIndex": 50}])
    with pytest.raises(ValidationError):
        api.get_details_of_elements([ELEMENT])


@pytest.mark.parametrize("elements", [None, []])
def test_omitted_and_empty_elements_remain_distinct(elements):
    api, core = command([])
    assert api.get_projected_details_of_elements(elements, fields=[ElementDetailsField.LAYER_INDEX]) == []
    params = core.post_tapir_command.call_args.args[1]
    if elements is None:
        assert "elements" not in params
    else:
        assert params["elements"] == []


@pytest.mark.parametrize("projected,wrapped", [(False, True), (True, True), (True, False)])
def test_flat_and_released_wrapped_identifiers(projected, wrapped):
    identifier = {"guid": str(GUID)}
    if wrapped:
        identifier = {"elementId": identifier}
    response = {**({"layerIndex": 50} if projected else FULL), "elementId": identifier}
    api, _ = command([response])
    if projected:
        row = api.get_projected_details_of_elements(fields=[ElementDetailsField.LAYER_INDEX])[0]
    else:
        row = api.get_details_of_elements()[0]
    assert row.elementId.guid == GUID
    assert response["elementId"] == identifier


@pytest.mark.parametrize("projected", [False, True])
def test_error_and_other_database_header_keep_positions_and_models(projected):
    api, core = command([{"fromOtherDatabase": True}, ERROR, {"layerIndex": 50} if projected else FULL])
    options = {
        "filter": ElementTypeFloorLayerFilter(layerIndices=[50]),
        "read_from_other_databases": True,
    }
    if projected:
        rows = api.get_projected_details_of_elements([ELEMENT] * 3, fields=[ElementDetailsField.LAYER_INDEX], **options)
    else:
        rows = api.get_details_of_elements([ELEMENT] * 3, **options)
    assert isinstance(rows[0], ElementHeaderFromOtherDatabase)
    assert isinstance(rows[1], ErrorItem) and rows[1].error.code == -1
    assert isinstance(rows[2], ProjectedDetailsOfElement if projected else DetailsOfElement)
    assert rows[2].layerIndex == 50
    assert core.post_tapir_command.call_args.args[1]["filter"] == {"layerIndices": [50]}
    assert core.post_tapir_command.call_args.args[1]["readFromOtherDatabases"] is True


def test_additional_fields_are_independent_and_not_guaranteed():
    api, core = command([{"layerIndex": 50, "infoString": ""}])
    row = api.get_projected_details_of_elements(
        [ELEMENT],
        fields=[ElementDetailsField.LAYER_INDEX],
        additional_fields=[ElementDetailsAdditionalField.INFO_STRING, ElementDetailsAdditionalField.LIBRARY_PART_UN_ID],
    )[0]
    assert row.infoString == "" and row.libraryPartUnId is None
    assert core.post_tapir_command.call_args.args[1]["additionalFields"] == ["infoString", "libraryPartUnId"]


@pytest.mark.parametrize(
    "row",
    [
        {"layerIndex": "bad"},
        {"error": {}},
        {"elementId": {"elementId": {"other": str(GUID)}}, "layerIndex": 50},
    ],
)
def test_malformed_rows_fail_with_the_item_position(row):
    api, _ = command([ERROR, row])
    with pytest.raises(ValidationError) as caught:
        api.get_projected_details_of_elements([ELEMENT] * 2, fields=[ElementDetailsField.LAYER_INDEX])
    assert all(error["loc"][:2] == ("detailsOfElements", 1) for error in caught.value.errors())


def test_parser_trusts_tapir_selection_without_requiring_requested_fields():
    api, _ = command([{}])
    result = api.get_projected_details_of_elements(
        fields=[ElementDetailsField.ELEMENT_ID, ElementDetailsField.LAYER_INDEX]
    )[0]
    assert isinstance(result, ProjectedDetailsOfElement)
    assert result.elementId is None and result.layerIndex is None
    assert result.model_fields_set == set()


@pytest.mark.parametrize("fields", [None, []])
def test_invalid_projection_fields_fail_before_network(fields):
    api, core = command([])
    with pytest.raises(ValidationError) as caught:
        api.get_projected_details_of_elements([ELEMENT], fields=fields)
    assert caught.value.errors()[0]["loc"] == ("fields",)
    core.post_tapir_command.assert_not_called()
