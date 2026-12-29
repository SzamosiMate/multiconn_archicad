"""Check that every test describes its inputs, and that each offered value is a valid operand."""

import json
from collections.abc import Iterable
from dataclasses import asdict
from typing import get_args
from uuid import UUID

import pytest

from multiconn_archicad.models.official import types as official
from multiconn_archicad.utilities.queries import (
    ChoiceInput,
    ClassificationCodeInfo,
    ClassificationInfo,
    ClassificationNameInfo,
    DatabaseInfo,
    DatabaseItemInfo,
    DatabaseNameInfo,
    DatabaseReferenceIdInfo,
    ElementTypeInfo,
    InputKind,
    LayerAttribute,
    LayerCombinationInfo,
    LayerCombinationNameInfo,
    LayerInfo,
    LayerNameInfo,
    MultiChoiceInput,
    ProjectDatabases,
    PropertyInfo,
    PropertyTest,
    TreeChoice,
    TreeChoiceInput,
)
from multiconn_archicad.utilities.queries import TestRegistry as Registry

from .classification_support import system
from .classification_support import tree as tree
from .support import property_details

pytestmark = pytest.mark.unit

REGISTRY = Registry.from_union(PropertyTest)
ENUM_VALUES = [
    {"enumValue": {"enumValueId": {"type": "displayValue", "displayValue": label}, "displayValue": label}}
    for label in ("Red", "Blue")
]
GROUP, SHEET = UUID(int=21), UUID(int=22)
DATABASES = ProjectDatabases(
    [
        DatabaseItemInfo(GROUP, "", "Worksheets", None, (SHEET,), None),
        DatabaseItemInfo(SHEET, "W-1", "Sheet", GROUP, (), UUID(int=23)),
    ]
)
LAYERS = [LayerAttribute(UUID(int=11), 1, "Walls"), LayerAttribute(UUID(int=12), 2, "Slabs")]


def property_field(value_type, collection="Single", **changes):
    return PropertyInfo(
        property_details(propertyValueType=value_type, propertyCollectionType=collection, **changes), REGISTRY
    )


# Test kind: field, kind of its operand, and a value for the kinds that offer no choices
PROPERTY_FIELDS = {
    "text": (property_field("String"), "text", "A"),
    "integer": (property_field("Integer"), "number", 2),
    "real": (property_field("Real"), "number", 2.5),
    "boolean": (property_field("Boolean"), "boolean", True),
    "guid": (property_field("Guid"), "guid", str(GROUP)),
    "enum": (property_field("String", "SingleChoiceEnumeration", possibleEnumValues=ENUM_VALUES), "choice", None),
    "multi_enum": (
        property_field("String", "MultipleChoiceEnumeration", possibleEnumValues=ENUM_VALUES),
        "multi_choice",
        None,
    ),
    "string_list": (property_field("String", "List"), "list", ["A", "A"]),
    "integer_list": (property_field("Integer", "List"), "list", [1, 1]),
    "real_list": (property_field("Real", "List"), "list", [1.5]),
}
BUILTIN_FIELDS = [
    (ElementTypeInfo(), "choice", None),
    (ClassificationNameInfo(ClassificationInfo(system(), [])), "text", "A"),
    (ClassificationCodeInfo(ClassificationInfo(system(), [])), "text", "A"),
    (LayerInfo(LAYERS), "choice", None),
    (LayerNameInfo(LAYERS), "text", "A"),
    (LayerCombinationInfo(LAYERS), "choice", None),
    (LayerCombinationNameInfo(LAYERS), "text", "A"),
    (DatabaseInfo(DATABASES), "tree_choice", None),
    (DatabaseNameInfo(DATABASES), "text", "A"),
    (DatabaseReferenceIdInfo(DATABASES), "text", "A"),
]


def flatten(choices: Iterable[TreeChoice]):
    for choice in choices:
        yield choice.value
        yield from flatten(choice.children)


def offered_values(operand, example):
    match operand:
        case ChoiceInput():
            return [choice.value for choice in operand.choices]
        case MultiChoiceInput():
            return [[], [choice.value for choice in operand.choices]]
        case TreeChoiceInput():
            return list(flatten(operand.roots))
        case _:
            return [example]


def check_inputs(field, kind, example):
    assert field.operators() == () or field.describe_test_inputs({}).fields[0].kind == "choice"
    for operator in field.operators() or (None,):
        data = {} if operator is None else {"operator": operator}
        description = field.describe_test_inputs(data)
        json.dumps([asdict(item) for item in description.fields])
        assert all(item.kind in get_args(InputKind) and item.required for item in description.fields)
        operands = [item for item in description.fields if item.name != "operator"]
        if not operands:
            field.create_test(**data)
            continue
        (operand,) = operands
        assert operand.kind == kind
        values = offered_values(operand, example)
        assert values
        for value in values:
            field.create_test(**data, **{operand.name: value})


def test_every_property_family_is_covered():
    assert set(PROPERTY_FIELDS) == {family.model_fields["kind"].default for family in REGISTRY.families}


@pytest.mark.parametrize("test_kind", PROPERTY_FIELDS)
def test_property_inputs_offer_valid_operands(test_kind):
    field, kind, example = PROPERTY_FIELDS[test_kind]
    assert field.test_model.model_fields["kind"].default == test_kind
    check_inputs(field, kind, example)


@pytest.mark.parametrize(("field", "kind", "example"), BUILTIN_FIELDS, ids=lambda value: type(value).__name__)
def test_builtin_inputs_offer_valid_operands(field, kind, example):
    check_inputs(field, kind, example)


def test_classification_inputs_offer_every_item(tree: list[official.ClassificationItemArrayItem]):
    field = ClassificationInfo(system(), tree)
    check_inputs(field, "tree_choice", None)
    operand = field.describe_test_inputs({"operator": "is"}).fields[1]
    assert list(flatten(operand.roots)) == [str(item.item_id) for item in field.items]
