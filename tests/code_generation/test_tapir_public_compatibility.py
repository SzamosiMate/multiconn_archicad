"""Public names and wire keys that must survive model regeneration."""

import pytest
from pydantic import ValidationError
from typeguard import TypeCheckError, check_type

from multiconn_archicad.dicts.tapir import types as wire
from multiconn_archicad.models.tapir import types as models

pytestmark = pytest.mark.unit


def test_library_scripts_preserve_numeric_wire_keys():
    payload = {"2d": "LINE2 0, 0, 1, 1", "3d": "BLOCK 1, 1, 1"}
    assert models.LibraryPartScripts.model_validate(payload).model_dump() == payload
    check_type(payload, wire.LibraryPartScripts)
    assert {"2d", "3d"} <= wire.LibraryPartScripts.__optional_keys__
    with pytest.raises(TypeCheckError):
        check_type({"2d": 42}, wire.LibraryPartScripts)


def test_released_names_retain_existing_imports():
    assert models.GraphicOverrideRuleDetails is models.GraphicOverrideRule
    assert models.MarkerGDLParameterDetails is models.StoredGDLParameter
    assert wire.GraphicOverrideRuleDetails is wire.GraphicOverrideRule
    assert wire.MarkerGDLParameterDetails is wire.StoredGDLParameter
    assert models.Level is models.RoofLevel


def test_tapir_32_retains_creation_modification_and_response_names():
    for module in (models, wire):
        assert module.WindowData is module.DoorData is module.WindowDoorCreationData
        assert module.WindowWithDetails is module.DoorWithDetails is module.WindowDoorModificationData
        assert module.TextData is module.TextCreationData
        assert module.Element is module.ElementIdArrayItem
        assert module.LayoutSetting is module.LayoutSettings
        assert module.ConnectedElement is module.ConnectedElements
        assert module.Subelement is module.Subelements
        assert module.RenovationStatusWrite is module.RenovationStatus


def test_renovation_status_contracts_and_line_enum_alias_remain_distinct():
    assert models.DrawingPrimitiveRenovationStatus is models.RenovationStatusOrUndefined
    assert wire.DrawingPrimitiveRenovationStatus == wire.RenovationStatusOrUndefined
    assert models.LineType is models.LineTypeKind
    assert wire.LineType == wire.LineTypeKind
    assert {item.value for item in models.RenovationStatus} == {"Existing", "New", "Demolished"}
    assert models.RenovationStatusOrUndefined.UNDEFINED.value == "Undefined"
    with pytest.raises(ValidationError):
        models.RenovationStatusName(status="Undefined", name="Undefined")


@pytest.mark.parametrize("component", [-0.01, 1.01])
def test_released_rgb_bounds_reject_out_of_range_components(component):
    with pytest.raises(ValidationError):
        models.ColorRGB(red=component, green=0.5, blue=0.5)


def test_inline_selector_reuse_accepts_existing_public_model_instances():
    target = models.ClassificationVisibilityToolDefault(elementType="Wall")
    from multiconn_archicad.models.tapir.commands import (
        GetClassificationItemVisibilityParameters,
        GetLibraryPartScriptsParameters,
    )

    parameters = GetClassificationItemVisibilityParameters(targets=[target], classificationItemIds=[])
    assert parameters.targets[0] is target
    query = models.LibraryPartScriptQueryByName(libraryPartName="Example.gsm")
    assert GetLibraryPartScriptsParameters(libraryParts=[query]).libraryParts[0] is query


def test_curtain_wall_class_reuses_existing_complete_frame_contour():
    contour = models.FrameContour(a1=0.03, a2=0.03, b1=0.02, b2=0.02)
    frame = models.CurtainWallFrameClass(classIndex=4, className="Custom", frameContour=contour)
    assert frame.frameContour is contour


def test_tapir_3_preserves_implicit_names_and_distinguishes_curtain_wall_segments():
    for module in (models, wire):
        assert module.DrawRect is module.Document3DDrawRectangle
        assert module.StairTreadUpdate is module.StairTreadData is module.StairTreadSettings
        assert module.SegmentType is module.StairBaselineSegmentType
        assert module.SegmentType is not module.CurtainWallSegmentType


def test_railing_post_change_accepts_a_symbol_alone_but_rejects_an_empty_change():
    assert models.RailingNodePostUpdate(symbolId="post").model_dump() == {"symbolId": "post"}
    with pytest.raises(ValidationError, match="At least one field"):
        models.RailingNodePostUpdate()
