"""Describe properties to pickers."""

from uuid import UUID

import pytest

from multiconn_archicad.models.tapir import types as tapir
from multiconn_archicad.models.tapir.commands import GetAllPropertiesResult
from multiconn_archicad.utilities.queries import PropertyCatalogue, PropertyTest
from multiconn_archicad.utilities.queries import TestRegistry as Registry

pytestmark = pytest.mark.unit

FLOOR_THICKNESS = UUID("00000000-0000-0000-0000-000000000001")
UNSUPPORTED = UUID("00000000-0000-0000-0000-000000000002")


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


def property_catalogue(*rows: tapir.PropertyDetails) -> PropertyCatalogue:
    return PropertyCatalogue(rows, Registry.from_union(PropertyTest))


@pytest.mark.parametrize(
    ("changes", "data_type"),
    [
        ({}, "length"),
        ({"propertyMeasureType": "Area"}, "area"),
        ({"propertyMeasureType": "Default"}, "number"),
        ({"propertyMeasureType": "Angle", "propertyCollectionType": "List"}, "angleList"),
        ({"propertyValueType": "Integer", "propertyMeasureType": "Default"}, "integer"),
        ({"propertyValueType": "String", "propertyCollectionType": "List"}, "stringList"),
        ({"propertyValueType": "Boolean", "propertyMeasureType": "Default"}, "boolean"),
        ({"propertyValueType": "String", "propertyCollectionType": "SingleChoiceEnumeration"}, "singleEnum"),
        ({"propertyValueType": "String", "propertyCollectionType": "MultipleChoiceEnumeration"}, "multiEnum"),
    ],
)
def test_data_type_uses_the_names_of_the_official_api(changes, data_type):
    (field,) = property_catalogue(details(**changes))
    assert field.data_type == data_type


def test_property_descriptors_tell_origin_and_editability():
    built_in, custom = property_catalogue(
        details(), details(UNSUPPORTED, "Mine", propertyType="Custom", propertyIsEditable=True)
    )
    assert (built_in.is_custom, built_in.is_editable) == (False, False)
    assert (custom.is_custom, custom.is_editable) == (True, True)


def test_empty_measure_type_of_archicad_30_does_not_reject_the_property_list():
    wall_surface = details(name="Inside Face Surface", propertyValueType="Integer").model_dump(mode="json")
    wall_surface["propertyMeasureType"] = ""
    result = GetAllPropertiesResult.model_validate({"properties": [wall_surface]})
    assert result.properties[0].propertyMeasureType is tapir.PropertyMeasureType.DEFAULT
    with pytest.raises(ValueError):
        details(propertyMeasureType="PenIndex")
