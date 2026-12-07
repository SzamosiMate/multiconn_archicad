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
    api, _ = command([FULL])
    row = api.get_details_of_elements([ELEMENT])[0]
    assert isinstance(row, DetailsOfElement)
    assert row.layerIndex == 50
    api, _ = command([{"layerIndex": 50}])
    with pytest.raises(ValidationError):
        api.get_details_of_elements([ELEMENT])


def test_empty_elements_is_serialized_and_stays_empty():
    api, core = command([])
    assert api.get_projected_details_of_elements([], fields=[ElementDetailsField.LAYER_INDEX]) == []
    assert core.post_tapir_command.call_args.args[1]["elements"] == []


@pytest.mark.parametrize("wrapped", [False, True])
@pytest.mark.parametrize("enumerated", [False, True])
def test_flat_and_released_wrapped_identifiers(wrapped, enumerated):
    identifier = {"guid": str(GUID)}
    if wrapped:
        identifier = {"elementId": identifier}
    response = {"elementId": identifier, "layerIndex": 50}
    api, core = command([response])
    if enumerated:
        row = api.get_projected_details_of_elements(fields=[ElementDetailsField.LAYER_INDEX])[0]
        assert "elements" not in core.post_tapir_command.call_args.args[1]
    else:
        row = api.get_projected_details_of_elements(
            [ELEMENT], fields=[ElementDetailsField.ELEMENT_ID, ElementDetailsField.LAYER_INDEX]
        )[0]
    assert row.elementId.guid == GUID
    assert response["elementId"] == identifier


def test_unfiltered_enumeration_normalizes_wrapped_identifier_too():
    api, _ = command([{**FULL, "elementId": {"elementId": {"guid": str(GUID)}}}])
    row = api.get_details_of_elements()[0]
    assert isinstance(row, DetailsOfElement) and row.elementId.guid == GUID


def test_error_and_other_database_header_keep_positions_and_models():
    api, core = command([{"layerIndex": 50, "fromOtherDatabase": True}, ERROR, {"layerIndex": 1}])
    rows = api.get_projected_details_of_elements(
        [ELEMENT] * 3,
        fields=[ElementDetailsField.LAYER_INDEX],
        filter=ElementTypeFloorLayerFilter(layerIndices=[50]),
        read_from_other_databases=True,
    )
    assert isinstance(rows[0], ElementHeaderFromOtherDatabase)
    assert isinstance(rows[1], ErrorItem) and rows[1].error.code == -1
    assert isinstance(rows[2], ProjectedDetailsOfElement) and rows[2].layerIndex == 1
    assert core.post_tapir_command.call_args.args[1]["filter"] == {"layerIndices": [50]}
    assert core.post_tapir_command.call_args.args[1]["readFromOtherDatabases"] is True


def test_header_can_omit_selected_details_even_with_database_read_requested():
    api, _ = command([{"fromOtherDatabase": True}])
    row = api.get_projected_details_of_elements(
        [ELEMENT], fields=[ElementDetailsField.DETAILS, ElementDetailsField.ID], read_from_other_databases=True
    )[0]
    assert isinstance(row, ElementHeaderFromOtherDatabase)


def test_full_read_keeps_headers_and_item_errors():
    api, _ = command([{"fromOtherDatabase": True, "layerIndex": 50}, ERROR])
    rows = api.get_details_of_elements([ELEMENT] * 2)
    assert isinstance(rows[0], ElementHeaderFromOtherDatabase)
    assert isinstance(rows[1], ErrorItem)


def test_additional_fields_are_independent_and_not_guaranteed():
    api, core = command([{"layerIndex": 50, "infoString": ""}, {"layerIndex": 50}])
    rows = api.get_projected_details_of_elements(
        [ELEMENT] * 2,
        fields=[ElementDetailsField.LAYER_INDEX],
        additional_fields=[ElementDetailsAdditionalField.INFO_STRING, ElementDetailsAdditionalField.LIBRARY_PART_UN_ID],
    )
    assert rows[0].infoString == "" and rows[0].libraryPartUnId is None
    assert rows[1].infoString is None
    assert core.post_tapir_command.call_args.args[1]["additionalFields"] == ["infoString", "libraryPartUnId"]


def test_conditional_selected_fields_can_be_absent():
    api, _ = command([{}])
    row = api.get_projected_details_of_elements(
        [ELEMENT], fields=[ElementDetailsField.HOTLINK_ID, ElementDetailsField.FLOOR_PLAN_POLYGONS]
    )[0]
    assert isinstance(row, ProjectedDetailsOfElement)
    assert row.model_fields_set == set()


@pytest.mark.parametrize(
    "row",
    [
        {},
        {"layerIndex": None},
        {"layerIndex": "bad"},
        {"error": {}},
        {"fromOtherDatabase": True},
        {"fromOtherDatabase": True, "layerIndex": None},
    ],
)
def test_malformed_rows_fail_with_the_item_position(row):
    api, _ = command([ERROR, row])
    with pytest.raises(ValidationError) as caught:
        api.get_projected_details_of_elements([ELEMENT] * 2, fields=[ElementDetailsField.LAYER_INDEX])
    assert all((error["loc"][:2] == ("detailsOfElements", 1) for error in caught.value.errors()))


@pytest.mark.parametrize("identifier", [None, {"guid": "bad"}, {"elementId": {"other": str(GUID)}}])
def test_malformed_identifier_is_not_silently_normalized(identifier):
    api, _ = command([{"elementId": identifier, "layerIndex": 50}])
    with pytest.raises(ValidationError):
        api.get_projected_details_of_elements(fields=[ElementDetailsField.LAYER_INDEX])


@pytest.mark.parametrize("row", [{"layerIndex": 50}, {"fromOtherDatabase": True, "layerIndex": 50}])
def test_enumerated_rows_require_automatic_identifier(row):
    api, _ = command([row])
    with pytest.raises(ValidationError, match="elementId"):
        api.get_projected_details_of_elements(fields=[ElementDetailsField.LAYER_INDEX])


@pytest.mark.parametrize("fields", [[], ["unknownField"]])
def test_invalid_fields_fail_before_network(fields):
    api, core = command([])
    with pytest.raises(ValidationError):
        api.get_projected_details_of_elements([ELEMENT], fields=fields)
    core.post_tapir_command.assert_not_called()


def test_nested_details_retain_validation():
    api, _ = command([{"details": {"error": "unsupported"}}])
    assert isinstance(
        api.get_projected_details_of_elements([ELEMENT], fields=[ElementDetailsField.DETAILS])[0],
        ProjectedDetailsOfElement,
    )
    api, _ = command([{"details": 123}])
    with pytest.raises(ValidationError):
        api.get_projected_details_of_elements([ELEMENT], fields=[ElementDetailsField.DETAILS])


@pytest.mark.parametrize("response", [{}, {"detailsOfElements": None}, {"detailsOfElements": [None]}])
def test_malformed_envelope_fails(response):
    api, core = command([])
    core.post_tapir_command.return_value = response
    with pytest.raises(ValidationError):
        api.get_projected_details_of_elements([ELEMENT], fields=[ElementDetailsField.LAYER_INDEX])


def test_projected_model_is_separate_and_rejects_explicit_null_required_values():
    assert set(DetailsOfElement.model_fields) == set(ProjectedDetailsOfElement.model_fields)
    assert DetailsOfElement.model_fields["layerIndex"].is_required()
    assert not ProjectedDetailsOfElement.model_fields["layerIndex"].is_required()
    assert not ProjectedDetailsDict.__required_keys__
    assert ProjectedDetailsOfElement().layerIndex is None
    with pytest.raises(ValidationError):
        ProjectedDetailsOfElement(layerIndex=None)


def test_full_method_excludes_fields_from_its_surface_and_wire_request():
    api, core = command([FULL])
    api.get_details_of_elements([ELEMENT])
    assert "fields" not in core.post_tapir_command.call_args.args[1]
    core.post_tapir_command.reset_mock()
    with pytest.raises(TypeError):
        api.get_details_of_elements([ELEMENT], fields=[ElementDetailsField.LAYER_INDEX])
    with pytest.raises(TypeError):
        api.get_details_of_elements([ELEMENT], [ElementDetailsField.LAYER_INDEX])
    core.post_tapir_command.assert_not_called()


def test_projection_requires_fields_before_any_network_call():
    api, core = command([])
    with pytest.raises(TypeError):
        api.get_projected_details_of_elements([ELEMENT])
    with pytest.raises(ValidationError) as caught:
        api.get_projected_details_of_elements([ELEMENT], fields=None)
    assert caught.value.errors()[0]["loc"] == ("fields",)
    core.post_tapir_command.assert_not_called()
