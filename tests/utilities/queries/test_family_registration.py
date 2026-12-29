"""Verify family dispatch and static extension without Archicad access."""

from enum import StrEnum
from typing import Annotated, Literal, Union
from uuid import UUID

import pytest
from pydantic import Field, TypeAdapter

from multiconn_archicad.models.tapir import types as tapir
from multiconn_archicad.utilities.queries import (
    AmbiguousPropertyTypeError,
    BooleanTest,
    EnumTest,
    GuidInput,
    GuidTest,
    MultiEnumTest,
    StringListTest,
    IntegerListTest,
    RealListTest,
    IntegerTest,
    RealTest,
    PropertyTest,
    PropertyTestModel,
    TextTest,
    UnsupportedPropertyTypeError,
)
from multiconn_archicad.utilities.queries import TestRegistry as Registry
from multiconn_archicad.utilities.results.batch_results import BatchSlot

from .support import property_details

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    "test_union",
    [
        PropertyTest,
        TextTest | IntegerTest | RealTest | BooleanTest | EnumTest | GuidTest | MultiEnumTest
        | StringListTest | IntegerListTest | RealListTest,
        Union[TextTest, IntegerTest, RealTest, BooleanTest, EnumTest, GuidTest, MultiEnumTest,
              StringListTest, IntegerListTest, RealListTest],
    ],
)
def test_registry_reads_families_from_annotated_and_plain_unions(test_union):
    registry = Registry.from_union(test_union)

    assert registry.families == (
        TextTest, IntegerTest, RealTest, BooleanTest, EnumTest, GuidTest, MultiEnumTest,
        StringListTest, IntegerListTest, RealListTest,
    )
    assert registry.resolve(property_details(propertyValueType="Integer")) is IntegerTest
    assert registry.resolve(property_details()) is RealTest
    assert registry.resolve(property_details(propertyValueType="String")) is TextTest
    assert registry.resolve(property_details(propertyValueType="Boolean")) is BooleanTest


@pytest.mark.parametrize("test_union", [TextTest | IntegerTest | RealTest, RealTest | IntegerTest | TextTest])
def test_family_selection_is_independent_of_union_order(test_union):
    registry = Registry.from_union(test_union)

    assert registry.resolve(property_details(propertyValueType="Integer")) is IntegerTest
    assert registry.resolve(property_details(propertyMeasureType="Area")) is RealTest
    assert registry.resolve(property_details(propertyValueType="String")) is TextTest


@pytest.mark.parametrize(
    "metadata",
    [
        {"propertyValueType": "Undefined"},
        {"propertyCollectionType": "List", "propertyValueType": "Boolean"},
        {"propertyCollectionType": "SingleChoiceEnumeration", "propertyValueType": "String"},
    ],
)
def test_unsupported_types_produce_a_distinct_contextual_error(metadata):
    registry = Registry.from_union(PropertyTest)

    with pytest.raises(UnsupportedPropertyTypeError, match="Example / Height"):
        registry.resolve(property_details(**metadata))


class OtherRealTest(RealTest):
    kind: Literal["other_number"] = "other_number"


@pytest.mark.parametrize("test_union", [RealTest | OtherRealTest, OtherRealTest | RealTest])
def test_overlapping_families_are_rejected_regardless_of_registration_order(test_union):
    registry = Registry.from_union(test_union)

    with pytest.raises(AmbiguousPropertyTypeError, match="Example / Height: OtherRealTest, RealTest"):
        registry.resolve(property_details())


class DemoGuidOperator(StrEnum):
    IS = "is"


class DemoGuidTest(PropertyTestModel):
    """An additional family used only to demonstrate extension in this test."""

    kind: Literal["demo_guid"] = "demo_guid"
    operator: DemoGuidOperator
    value: UUID

    @classmethod
    def accepts(cls, details: tapir.PropertyDetails) -> bool:
        return (
            details.propertyCollectionType == tapir.PropertyCollectionType.SINGLE
            and details.propertyValueType == tapir.PropertyValueType.GUID
        )

    def validate_for(self, details: tapir.PropertyDetails) -> None:
        self._require_compatible_property(details)

    @classmethod
    def inputs_for(cls, details: tapir.PropertyDetails) -> tuple[GuidInput, ...]:
        return (GuidInput(name="value", label="Value"),)

    def evaluate(self, raw_value: str) -> BatchSlot[bool]:
        try:
            actual = UUID(raw_value)
        except ValueError:
            return BatchSlot.failure(f"Cannot interpret {raw_value!r} as a GUID")
        return BatchSlot.success(actual == self.value)


def test_custom_family_works_with_a_local_union_adapter_and_registry():
    # This exercises the family and registry in isolation. Production query and
    # row parsing continue to use the PropertyTest union declared in models.py.
    extended_tests = Annotated[TextTest | IntegerTest | RealTest | BooleanTest | DemoGuidTest, Field(discriminator="kind")]
    registry = Registry.from_union(extended_tests)
    adapter = TypeAdapter(extended_tests)
    details = property_details(propertyValueType="Guid")

    test = adapter.validate_json(
        '{"kind": "demo_guid", "operator": "is", "value": "22222222-2222-4222-8222-222222222222"}'
    )

    assert registry.resolve(details) is DemoGuidTest
    assert isinstance(test, DemoGuidTest)
    assert test.operator is DemoGuidOperator.IS
    assert DemoGuidTest.operators() == ("is",)
    test.validate_for(details)
    assert test.evaluate("22222222-2222-4222-8222-222222222222").value is True
    assert test.evaluate("00000000-0000-0000-0000-000000000000").value is False
    assert "demo_guid" in adapter.json_schema()["discriminator"]["mapping"]
    assert Registry.from_union(PropertyTest).resolve(details) is GuidTest


@pytest.mark.parametrize(
    "invalid",
    [
        str,
        TextTest,
        TextTest | str,
        Annotated[TextTest | str, Field(discriminator="kind")],
        PropertyTestModel | TextTest,
        tuple[TextTest, RealTest],
    ],
)
def test_registry_requires_a_union_of_test_models(invalid):
    with pytest.raises(TypeError, match="PropertyTestModel"):
        Registry.from_union(invalid)


def test_registry_rejects_empty_and_abstract_family_registrations():
    with pytest.raises(ValueError, match="At least one"):
        Registry()
    with pytest.raises(TypeError, match="concrete"):
        Registry(PropertyTestModel)
