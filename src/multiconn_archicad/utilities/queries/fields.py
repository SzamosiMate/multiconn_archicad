"""Expose field information from supplied metadata, without Archicad access."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, Generic, TypeVar
from uuid import UUID

from pydantic import JsonValue

from multiconn_archicad.models.official import types as official
from multiconn_archicad.models.tapir.types import (
    ElementType,
    PropertyCollectionType,
    PropertyDetails,
    PropertyMeasureType,
    PropertyType,
    PropertyValueType,
)
from multiconn_archicad.utilities.identifiers import ClassificationItemIdLike, normalize_classification_item_id

from .errors import (
    InvalidClassificationTestError,
    InvalidFieldTestError,
    InvalidPropertyTestError,
    UnsupportedPropertyTypeError,
)
from .element_types import TYPES_2D, TYPES_3D, TYPES_3D_COMPONENTS, TYPES_3D_WITH_COMPONENTS, TYPES_ALL
from .inputs import (
    ChoiceInput,
    InputChoice,
    TestInput,
    TestInputs,
    TextInput,
    TreeChoice,
    TreeChoiceInput,
)
from .models import (
    ClassificationTest,
    DatabaseTest,
    ElementTypeTest,
    LayerTest,
    LayerCombinationTest,
    TextTest,
    PropertyTestModel,
    TestModel,
)
from .layer_data import LayerAttribute
from .project_databases import DatabaseItemInfo, ProjectDatabases
from .registry import TestRegistry

TestT = TypeVar("TestT", bound=TestModel)
LayerChoiceTestT = TypeVar("LayerChoiceTestT", bound=LayerTest | LayerCombinationTest)


class FieldInfo(ABC, Generic[TestT]):
    """Provide uniform display names, identity, and test creation for a field.

    Concrete field sources supply their own references and test behavior. This
    interface does not require property metadata or perform API calls.
    """

    @property
    def supported(self) -> bool:
        """Whether this field has an implemented query-test family."""
        return True

    @property
    def unsupported_reason(self) -> str | None:
        """Explain missing query support, independently of element-value availability."""
        return None

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the field's name without its group."""
        ...

    @property
    @abstractmethod
    def group(self) -> str:
        """Return the field's UI grouping name."""
        ...

    @property
    def group_path(self) -> tuple[str, ...]:
        """Return the group hierarchy used when browsing query criteria."""
        return (self.group or "Ungrouped",)

    @property
    def qualified_name(self) -> str:
        """Combine group and name without storing a second mutable label."""
        return f"{self.group} / {self.name}" if self.group else self.name

    @property
    @abstractmethod
    def reference(self) -> dict[str, str]:
        """Return a JSON-friendly source reference, independent of display names."""
        ...

    @property
    @abstractmethod
    def test_model(self) -> type[TestT]:
        """Return the selected test class, raising if the field is unsupported."""
        ...

    def operators(self) -> tuple[str, ...]:
        """Return readable operator choices directly."""
        return self.test_model.operators() if self.supported else ()

    def create_test(self, **data: Any) -> TestT:
        """Validate test structure and then the selected field's context."""
        test = self.test_model.model_validate(data)
        self.validate(test)
        return test

    @abstractmethod
    def validate(self, test: TestT) -> None:
        """Validate an already constructed test against this field's context."""
        ...

    def test_schema(self) -> dict[str, Any] | None:
        """Describe the test and operand format, or return None when unsupported."""
        return self.test_model.model_json_schema() if self.supported else None

    @abstractmethod
    def operand_inputs(self) -> tuple[TestInput, ...]:
        """Describe every input except the operator, whichever operator is chosen."""
        ...

    def describe_test_inputs(self, current_data: Mapping[str, JsonValue]) -> TestInputs | None:
        """Describe the inputs that are active for this draft, without editing it."""
        if not self.supported:
            return None

        operators = ChoiceInput(
            name="operator",
            label="Operator",
            choices=tuple(InputChoice(operator, operator) for operator in self.operators()),
        )
        inputs = {item.name: item for item in (operators, *self.operand_inputs())}
        availability = self.test_model.input_availability(current_data)
        undescribed = [name for name in availability.visible if name not in inputs]
        if undescribed:
            raise TypeError(f"{self.test_model.__name__} does not describe its inputs: {', '.join(undescribed)}")
        return TestInputs(
            fields=tuple(
                replace(inputs[name], required=name in availability.required) for name in availability.visible
            ),
            forbidden_fields=availability.forbidden,
        )

    def describe(self) -> dict[str, Any]:
        """Serialize discovery information without runtime classes or behavior."""
        return {
            "reference": self.reference,
            "name": self.name,
            "group": self.group,
            "qualified_name": self.qualified_name,
            "supported": self.supported,
            "unsupported_reason": self.unsupported_reason,
            "operators": list(self.operators()),
            "test_schema": self.test_schema(),
        }


class ElementTypeInfo(FieldInfo[ElementTypeTest]):
    """Describe the built-in element-type criterion without project metadata."""

    @property
    def name(self) -> str:
        return "Element type"

    @property
    def group(self) -> str:
        return "Main"

    @property
    def reference(self) -> dict[str, str]:
        return {"kind": "element_type"}

    @property
    def test_model(self) -> type[ElementTypeTest]:
        return ElementTypeTest

    def validate(self, test: ElementTypeTest) -> None:
        if not isinstance(test, self.test_model):
            raise InvalidFieldTestError(f"{self.qualified_name} requires {self.test_model.__name__}")

    def test_schema(self) -> dict[str, Any]:
        """Describe all valid concrete type combinations, independently of editor presets."""
        return self.test_model.model_json_schema()

    def operand_inputs(self) -> tuple[TestInput, ...]:
        """Offer individual types and named type sets in one single-choice input."""
        presets = (
            ("All Types", TYPES_ALL),
            ("3D Types", TYPES_3D),
            ("2D Types", TYPES_2D),
            ("3D Component Types", TYPES_3D_COMPONENTS),
            ("3D Types with Components", TYPES_3D_WITH_COMPONENTS),
        )
        single_types = (
            (element_type.value, (element_type,))
            for element_type in ElementType
            if element_type is not ElementType.UNKNOWN
        )
        choices = tuple(
            InputChoice([element_type.value for element_type in types], label)
            for label, types in (*presets, *single_types)
        )
        return (ChoiceInput(name="types", label="Types", choices=choices),)


class _LayerFieldInfo(FieldInfo[TestT]):
    """Describe a fixed layer field against captured project attribute choices."""

    _kind: str
    _name: str

    def __init__(self, attributes: Sequence[LayerAttribute]):
        self._attributes = tuple(attributes)

    @property
    def attributes(self) -> tuple[LayerAttribute, ...]:
        return self._attributes

    @property
    def name(self) -> str:
        return self._name

    @property
    def group(self) -> str:
        return "Layer"

    @property
    def reference(self) -> dict[str, str]:
        return {"kind": self._kind}

    def validate(self, test: TestT) -> None:
        if not isinstance(test, self.test_model):
            raise InvalidFieldTestError(f"{self.qualified_name} requires {self.test_model.__name__}")


class _LayerChoiceInfo(_LayerFieldInfo[LayerChoiceTestT]):
    """Validate selected GUIDs and describe named dropdown choices."""

    def validate(self, test: LayerChoiceTestT) -> None:
        super().validate(test)
        if not any(item.guid == test.value for item in self.attributes):
            raise InvalidFieldTestError(f"Selected {self.name.lower()} {test.value} is not present in the project")

    def test_schema(self) -> dict[str, Any]:
        schema = self.test_model.model_json_schema()
        operand = schema["properties"]["value"]
        if self.attributes:
            operand["oneOf"] = [{"const": str(item.guid), "title": item.name} for item in self.attributes]
        else:
            operand["enum"] = []
        return schema

    def operand_inputs(self) -> tuple[TestInput, ...]:
        choices = tuple(InputChoice(str(item.guid), item.name) for item in self.attributes)
        return (ChoiceInput(name="value", label="Value", choices=choices),)


class LayerInfo(_LayerChoiceInfo[LayerTest]):
    """Offer project layers as GUID-valued, name-labelled choices."""

    _kind, _name = "layer", "Layer"

    @property
    def test_model(self) -> type[LayerTest]:
        return LayerTest


class LayerNameInfo(_LayerFieldInfo[TextTest]):
    """Describe text matching against project layer names."""

    _kind, _name = "layer_name", "Layer Name"

    @property
    def test_model(self) -> type[TextTest]:
        return TextTest

    def operand_inputs(self) -> tuple[TestInput, ...]:
        return (TextInput(name="value", label="Value"),)


class LayerCombinationInfo(_LayerChoiceInfo[LayerCombinationTest]):
    """Offer saved combinations as GUID-valued, name-labelled choices."""

    _kind, _name = "layer_combination", "Layer Combination"

    @property
    def test_model(self) -> type[LayerCombinationTest]:
        return LayerCombinationTest


class LayerCombinationNameInfo(_LayerFieldInfo[TextTest]):
    """Describe text matching against saved layer combination names."""

    _kind, _name = "layer_combination_name", "Layer Combination Name"

    @property
    def test_model(self) -> type[TextTest]:
        return TextTest

    def operand_inputs(self) -> tuple[TestInput, ...]:
        return (TextInput(name="value", label="Value"),)


class _DatabaseFieldInfo(FieldInfo[TestT]):
    """Describe a fixed database field against the captured databases."""

    _kind: str
    _name: str

    def __init__(self, databases: ProjectDatabases):
        self._databases = databases

    @property
    def databases(self) -> ProjectDatabases:
        return self._databases

    @property
    def items(self) -> tuple[DatabaseItemInfo, ...]:
        """Return the main database, then depth-first Navigator items, with parent/child GUIDs."""
        return self._databases.items

    @property
    def name(self) -> str:
        return self._name

    @property
    def group(self) -> str:
        return "Database"

    @property
    def reference(self) -> dict[str, str]:
        return {"kind": self._kind}

    def validate(self, test: TestT) -> None:
        if not isinstance(test, self.test_model):
            raise InvalidFieldTestError(f"{self.qualified_name} requires {self.test_model.__name__}")


class DatabaseInfo(_DatabaseFieldInfo[DatabaseTest]):
    """Offer the main database, viewpoints, layouts and their groups as GUID-valued choices."""

    _kind, _name = "database", "Database"

    @property
    def test_model(self) -> type[DatabaseTest]:
        return DatabaseTest

    def validate(self, test: DatabaseTest) -> None:
        super().validate(test)
        if test.value not in self._databases:
            raise InvalidFieldTestError(f"Selected database {test.value} is not present in the project")

    def test_schema(self) -> dict[str, Any]:
        schema = self.test_model.model_json_schema()
        schema["properties"]["value"]["oneOf"] = [
            {"const": str(item.item_id), "title": self._databases.path(item)} for item in self.items
        ]
        return schema

    def operand_inputs(self) -> tuple[TestInput, ...]:
        roots = _build_tree(self.items, lambda item: item.label)
        return (TreeChoiceInput(name="value", label="Value", roots=roots),)

    def describe(self) -> dict[str, Any]:
        return {
            **super().describe(),
            "items": [
                {
                    "item_id": str(item.item_id),
                    "reference_id": item.reference_id,
                    "name": item.name,
                    "label": item.label,
                    "parent_id": str(item.parent_id) if item.parent_id else None,
                    "children": [str(guid) for guid in item.children],
                    "database_id": str(item.database_id) if item.database_id else None,
                }
                for item in self.items
            ],
        }


class DatabaseNameInfo(_DatabaseFieldInfo[TextTest]):
    """Describe text matching against viewpoint and layout names, and ``Main Database``."""

    _kind, _name = "database_name", "Database Name"

    @property
    def test_model(self) -> type[TextTest]:
        return TextTest

    def operand_inputs(self) -> tuple[TestInput, ...]:
        return (TextInput(name="value", label="Value"),)


class DatabaseReferenceIdInfo(_DatabaseFieldInfo[TextTest]):
    """Describe text matching against the IDs shown before those names."""

    _kind, _name = "database_reference_id", "Database ID"

    @property
    def test_model(self) -> type[TextTest]:
        return TextTest

    def operand_inputs(self) -> tuple[TestInput, ...]:
        return (TextInput(name="value", label="Value"),)


_ENUM_DATA_TYPES = {
    PropertyCollectionType.SINGLE_CHOICE_ENUMERATION: "singleEnum",
    PropertyCollectionType.MULTIPLE_CHOICE_ENUMERATION: "multiEnum",
}
_MEASURES = frozenset(
    {
        PropertyMeasureType.LENGTH,
        PropertyMeasureType.AREA,
        PropertyMeasureType.VOLUME,
        PropertyMeasureType.ANGLE,
    }
)


class _PropertyMetadata(FieldInfo[PropertyTestModel]):
    """Share immutable-by-interface metadata snapshots across property outcomes."""

    def __init__(self, details: PropertyDetails):
        self._details = details.model_copy(deep=True)

    @property
    def name(self) -> str:
        """Return the upstream name unchanged, including technical identifiers."""
        return self._details.propertyName

    @property
    def group(self) -> str:
        """Return the upstream group unchanged."""
        return self._details.propertyGroupName

    @property
    def group_path(self) -> tuple[str, ...]:
        origin = "User-defined Properties" if self._details.propertyType is PropertyType.CUSTOM else "Built-in Properties"
        return (origin, *super().group_path)

    @property
    def property_id(self) -> UUID:
        """Return the property's identity independently of its display labels."""
        return self._details.propertyId.guid

    @property
    def is_custom(self) -> bool:
        return self._details.propertyType is PropertyType.CUSTOM

    @property
    def is_editable(self) -> bool:
        return self._details.propertyIsEditable

    @property
    def data_type(self) -> str:
        """Name the type as Archicad's own API does, such as "length" or "stringList"."""
        collection = self._details.propertyCollectionType
        if collection in _ENUM_DATA_TYPES:
            return _ENUM_DATA_TYPES[collection]
        value_type = self._details.propertyValueType
        measure = self._details.propertyMeasureType
        if value_type is PropertyValueType.REAL and measure in _MEASURES:
            name = measure.value.lower()
        else:
            name = "number" if value_type is PropertyValueType.REAL else value_type.value.lower()
        return f"{name}List" if collection is PropertyCollectionType.LIST else name

    @property
    def reference(self) -> dict[str, str]:
        """Return the identity fields used by a property predicate."""
        return {"kind": "property", "field_id": str(self.property_id)}

    @property
    def details(self) -> PropertyDetails:
        """Return a copy of the snapshot, including its original measure metadata."""
        return self._details.model_copy(deep=True)

    def describe(self) -> dict[str, Any]:
        """Include the upstream measure type for supported and unsupported properties."""
        return {**super().describe(), "measure_type": self._details.propertyMeasureType.value}


class PropertyInfo(_PropertyMetadata):
    """Expose a property metadata snapshot and its registered test family.

    Metadata is copied at construction so caller edits cannot invalidate the
    selected family's compatibility. Construct a new instance to refresh it.
    There is no live API reference or project-wide cache.
    """

    def __init__(self, details: PropertyDetails, registry: TestRegistry):
        super().__init__(details)
        self._test_model = registry.resolve(self._details)

    @property
    def test_model(self) -> type[PropertyTestModel]:
        """Return the family selected for this property."""
        return self._test_model

    def validate(self, test: PropertyTestModel) -> None:
        """Require the selected family and run its property-context rules."""
        if not isinstance(test, self._test_model):
            raise InvalidPropertyTestError(
                f"{self.qualified_name} requires {self._test_model.__name__}, got {type(test).__name__}"
            )
        test.validate_for(self._details)

    def operand_inputs(self) -> tuple[TestInput, ...]:
        return self._test_model.inputs_for(self._details)

    def test_schema(self) -> dict[str, Any]:
        """Return the selected family's metadata-aware test schema."""
        return self._test_model.schema_for(self._details)


class UnsupportedPropertyInfo(_PropertyMetadata):
    """Retain property identity and metadata when no test family supports it."""

    def __init__(self, details: PropertyDetails, reason: str):
        super().__init__(details)
        self._reason = reason

    @property
    def supported(self) -> bool:
        return False

    @property
    def unsupported_reason(self) -> str:
        return self._reason

    @property
    def test_model(self) -> type[PropertyTestModel]:
        raise UnsupportedPropertyTypeError(self._reason)

    def operand_inputs(self) -> tuple[TestInput, ...]:
        raise UnsupportedPropertyTypeError(self._reason)

    def validate(self, test: PropertyTestModel) -> None:
        raise UnsupportedPropertyTypeError(self._reason)


@dataclass(frozen=True, slots=True)
class ClassificationItemInfo:
    """Retain an item's code, name and tree links independently of mutable API models."""

    item_id: UUID
    code: str
    name: str
    description: str
    parent_id: UUID | None
    children: tuple[UUID, ...]


def _classification_label(item: ClassificationItemInfo) -> str:
    return " / ".join(part for part in (item.code, item.name) if part)


def _build_tree[ItemT: (ClassificationItemInfo, DatabaseItemInfo)](
    items: Sequence[ItemT], label: Callable[[ItemT], str]
) -> tuple[TreeChoice, ...]:
    """Nest items by their child links, keeping their order."""
    by_id = {item.item_id: item for item in items}

    def build(item: ItemT) -> TreeChoice:
        return TreeChoice(str(item.item_id), label(item), tuple(build(by_id[child]) for child in item.children))

    return tuple(build(item) for item in items if item.parent_id is None)


class ClassificationInfo(FieldInfo[ClassificationTest]):
    """Represent one system as a field, retaining its complete ordered item tree."""

    def __init__(self, system: official.ClassificationSystem, items: Sequence[official.ClassificationItemArrayItem]):
        self._system = system.model_copy(deep=True)
        self._items: dict[UUID, ClassificationItemInfo] = {}
        self._register_items(items, parent_id=None)

    def _register_items(self, items: Sequence[official.ClassificationItemArrayItem], parent_id: UUID | None) -> None:
        for wrapper in items:
            item = wrapper.classificationItem
            guid = item.classificationItemId.guid
            children = item.children or ()
            self._items[guid] = ClassificationItemInfo(
                item_id=guid,
                code=item.id,
                name=item.name,
                description=item.description,
                parent_id=parent_id,
                children=tuple(child.classificationItem.classificationItemId.guid for child in children),
            )
            self._register_items(children, guid)

    @property
    def system_id(self) -> UUID:
        return self._system.classificationSystemId.guid

    @property
    def details(self) -> official.ClassificationSystem:
        return self._system.model_copy(deep=True)

    @property
    def group(self) -> str:
        return "Classifications"

    @property
    def name(self) -> str:
        return self._system.name

    @property
    def reference(self) -> dict[str, str]:
        return {"kind": "classification", "field_id": str(self.system_id)}

    @property
    def items(self) -> tuple[ClassificationItemInfo, ...]:
        """Return items in depth-first API tree order, with parent/child GUIDs."""
        return tuple(self._items.values())

    def item(self, item_id: ClassificationItemIdLike) -> ClassificationItemInfo:
        """Look up an item in this system; raise KeyError when it is absent."""
        return self._items[normalize_classification_item_id(item_id).classificationItemId.guid]

    def descendant_ids(self, item_id: ClassificationItemIdLike, *, include_self: bool = False) -> frozenset[UUID]:
        """Traverse the captured tree locally, optionally including the root item."""
        item = self.item(item_id)
        found = {item.item_id} if include_self else set()
        pending = list(item.children)
        while pending:
            guid = pending.pop()
            found.add(guid)
            pending.extend(self._items[guid].children)
        return frozenset(found)

    @property
    def test_model(self) -> type[ClassificationTest]:
        return ClassificationTest

    def validate(self, test: ClassificationTest) -> None:
        if not isinstance(test, ClassificationTest):
            raise InvalidClassificationTestError(f"{self.qualified_name} requires ClassificationTest")
        if test.value is not None and test.value not in self._items:
            raise InvalidClassificationTestError(f"Item {test.value} is not present in {self.qualified_name}")

    def test_schema(self) -> dict[str, Any]:
        schema = self.test_model.model_json_schema()
        choices = [{"const": str(item.item_id), "title": _classification_label(item)} for item in self._items.values()]
        if choices:
            schema["properties"]["value"]["oneOf"] = choices
        else:
            schema["properties"]["value"]["not"] = {}
        return schema

    def operand_inputs(self) -> tuple[TestInput, ...]:
        roots = _build_tree(self.items, _classification_label)
        return (TreeChoiceInput(name="value", label="Value", roots=roots),)

    def describe(self) -> dict[str, Any]:
        return {
            **super().describe(),
            "items": [
                {
                    "item_id": str(item.item_id),
                    "code": item.code,
                    "name": item.name,
                    "description": item.description,
                    "parent_id": str(item.parent_id) if item.parent_id else None,
                    "children": [str(guid) for guid in item.children],
                }
                for item in self._items.values()
            ],
        }


class _ClassificationTextInfo(FieldInfo[TextTest]):
    """Describe text matching against the items of one captured system."""

    _kind: str
    _label: str

    def __init__(self, classification: ClassificationInfo):
        self._classification = classification

    @property
    def classification(self) -> ClassificationInfo:
        """Return the system whose items this field reads."""
        return self._classification

    @property
    def name(self) -> str:
        return f"{self._classification.name} {self._label}"

    @property
    def group(self) -> str:
        return self._classification.group

    @property
    def reference(self) -> dict[str, str]:
        return {"kind": self._kind, "field_id": str(self._classification.system_id)}

    @property
    def test_model(self) -> type[TextTest]:
        return TextTest

    def validate(self, test: TextTest) -> None:
        if not isinstance(test, TextTest):
            raise InvalidClassificationTestError(f"{self.qualified_name} requires TextTest")

    def operand_inputs(self) -> tuple[TestInput, ...]:
        return (TextInput(name="value", label="Value"),)


class ClassificationNameInfo(_ClassificationTextInfo):
    """Describe text matching against the names of classification items."""

    _kind, _label = "classification_name", "Name"


class ClassificationCodeInfo(_ClassificationTextInfo):
    """Describe text matching against the IDs shown before those names."""

    _kind, _label = "classification_code", "ID"
