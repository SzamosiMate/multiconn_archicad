"""Read the property metadata that pickers are built from."""

from uuid import UUID

import pytest

from multiconn_archicad.models.tapir import types as tapir
from multiconn_archicad.models.tapir.commands import GetAllPropertiesResult

pytestmark = pytest.mark.unit

FLOOR_THICKNESS = UUID("00000000-0000-0000-0000-000000000001")


def details(guid=FLOOR_THICKNESS, name="Floor Slab Thickness", **changes) -> tapir.PropertyDetails:
    data = {
        "propertyId": {"guid": str(guid)},
        "propertyType": "StaticBuiltIn",
        "propertyGroupName": "Slab",
        "propertyName": name,
        "propertyCollectionType": "Single",
        "propertyValueType": "Real",
        "propertyMeasureType": "Length",
        "propertyIsEditable": False,
        "isExpressionBased": False,
    }
    return tapir.PropertyDetails.model_validate(data | changes)


def test_empty_measure_type_of_archicad_30_does_not_reject_the_property_list():
    wall_surface = details(name="Inside Face Surface", propertyValueType="Integer").model_dump(mode="json")
    wall_surface["propertyMeasureType"] = ""
    result = GetAllPropertiesResult.model_validate({"properties": [wall_surface]})
    assert result.properties[0].propertyMeasureType is tapir.PropertyMeasureType.DEFAULT
    with pytest.raises(ValueError):
        details(propertyMeasureType="PenIndex")
