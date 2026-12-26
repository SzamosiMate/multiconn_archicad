"""Offer catalogue fields to pickers without breaking what was saved earlier."""

from uuid import UUID

import pytest

from multiconn_archicad.models.tapir import types as tapir
from multiconn_archicad.models.tapir.commands import GetAllPropertiesResult
from multiconn_archicad.utilities.queries import PropertyCatalogue, PropertyTest, QueryFieldCatalogue
from multiconn_archicad.utilities.queries import TestRegistry as Registry
from multiconn_archicad.utilities.queries.retired_properties import _RETIRED_SINCE, retired_property_ids
from scripts.list_retired_properties import missing_entries, retired_since

pytestmark = pytest.mark.unit

SLAB_THICKNESS = UUID("A824A045-80D7-4E3D-82A8-C82BD15EF0E5")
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


def names(entries) -> list[str]:
    return [entry.field.name for entry in entries]


def test_retired_properties_are_not_offered_but_saved_references_resolve():
    catalogue = QueryFieldCatalogue(
        [property_catalogue(details(), details(SLAB_THICKNESS, "Slab Thickness (Archicad 20)"))],
        retired_ids=[SLAB_THICKNESS],
    )

    assert names(catalogue.browse_fields()) == ["Floor Slab Thickness"]
    assert names(catalogue.search("SLAB THICK")) == ["Floor Slab Thickness"]
    everything = ["Floor Slab Thickness", "Slab Thickness (Archicad 20)"]
    assert names(catalogue.browse_fields(include_retired=True)) == everything
    assert names(catalogue.search("slab thick", include_retired=True)) == everything
    saved = catalogue.resolve({"kind": "property", "field_id": str(SLAB_THICKNESS)})
    assert saved is not None and saved.supported


def test_unsupported_properties_are_offered_only_on_request():
    catalogue = QueryFieldCatalogue(
        [property_catalogue(details(), details(UNSUPPORTED, "Raw", propertyValueType="Undefined"))]
    )

    assert names(catalogue.browse_fields()) == ["Floor Slab Thickness"]
    assert names(catalogue.browse_fields(include_unsupported=True)) == ["Floor Slab Thickness", "Raw"]


def test_retired_list_depends_on_the_running_version():
    arrowhead_pen = UUID("11176D73-C8EF-4F6B-A32A-2DDF4784893D")
    assert arrowhead_pen not in retired_property_ids(28)
    assert arrowhead_pen in retired_property_ids(29)
    assert len(retired_property_ids(28)) == 210
    assert len(retired_property_ids(30)) == 211 == sum(map(len, _RETIRED_SINCE.values()))


@pytest.mark.parametrize(
    ("name", "version"),
    [
        ("Slab Thickness (Archicad 20)", 20),
        ("Slab Thickness (ARCHICAD 20)", 20),
        ("Height (ARHICAD 21)", 21),
        ("Length (ACHICAD 21)", 21),
        ("Tread Step Index Archicad 21", 21),
        ("Bounding Perimeter of Column Profile (Archicad 23 Beta)", 23),
        ("Archicad 21 Compatible Height", None),
        ("Height", None),
    ],
)
def test_version_is_read_from_every_spelling_in_archicad(name, version):
    assert retired_since(name) == version


def test_maintenance_script_reports_only_unlisted_built_ins():
    rows = [
        details(FLOOR_THICKNESS, "Old Thickness (Archicad 31)"),
        details("11176D73-C8EF-4F6B-A32A-2DDF4784893D", "Arrowhead Pen (Archicad 29)"),
        details(UNSUPPORTED, "Mine (Archicad 31)", propertyType="Custom"),
        details(SLAB_THICKNESS, "Thickness"),
    ]
    assert missing_entries(rows) == {31: [f'"{str(FLOOR_THICKNESS).upper()}",  # Slab / Old Thickness (Archicad 31)']}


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
