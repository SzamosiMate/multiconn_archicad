"""Define serializable queries, property-test validation, and value comparisons.

Parsing validates structure. Call a test's ``validate_for`` method separately to
check supplied property metadata. Families compare supplied strings; predicates
validate field references, prepare source requests and evaluate the tree against
shared execution data.
Neither performs API reads.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from enum import StrEnum
from functools import reduce
from math import isclose, isfinite
from operator import and_, or_
from typing import TYPE_CHECKING, Annotated, Any, ClassVar, Literal, Self, TypeAlias, assert_never, cast
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, JsonValue, ValidationInfo, field_validator, model_validator

from multiconn_archicad.models.tapir.types import (
    AttributeType,
    ElementType,
    PropertyCollectionType,
    PropertyDetails,
    PropertyMeasureType,
    PropertyValueType,
)
from multiconn_archicad.utilities.results.batch_results import BatchError, BatchRow, BatchSlot
from multiconn_archicad.utilities.results.property_errors import PropertyUnavailableError, PropertyUndefinedError

from .candidates import Candidates
from .context import ContextBuilder, EvaluationContext
from .errors import InvalidPropertyTestError
from .inputs import (
    BooleanInput,
    ChoiceInput,
    GuidInput,
    InputAvailability,
    InputChoice,
    ListInput,
    MultiChoiceInput,
    NumberInput,
    TestInput,
    TextInput,
)
from .operators import (
    BooleanOperator,
    ClassificationOperator,
    CollectionOperator,
    DatabaseOperator,
    EnumOperator,
    GuidOperator,
    NumberOperator,
    TextOperator,
)
from .project_databases import DatabaseItemInfo, ProjectDatabases
from .sources import (
    ATTRIBUTE_CHOICES,
    CLASSIFICATION_FIELDS,
    CLASSIFICATION_VALUES,
    DATABASE_BY_ELEMENT,
    ELEMENT_LAYER_INDICES,
    LAYER_COMBINATIONS,
    PROJECT_DATABASES,
    PROPERTY_VALUES,
    TYPE_MEMBERSHIP,
)
from .layer_data import LayerAttribute
from .validation import FieldCheck, QueryValidationContext, QueryValidationIssue
from .versioning import QUERY_SCHEMA_VERSION

if TYPE_CHECKING:
    from .catalogue import QueryFieldCatalogue
    from .fields import ClassificationInfo, ClassificationItemInfo, _DatabaseFieldInfo, _LayerFieldInfo


class _QueryModel(BaseModel):
    """Reject extra fields and preserve validated values through immutability."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class TestModel(_QueryModel, ABC):
    """Share immutable test structure and readable operator discovery."""

    @classmethod
    def operators(cls) -> tuple[str, ...]:
        """Return the declared operator values, if this test uses operators."""
        operator_field = cls.model_fields.get("operator")
        if operator_field is None:
            return ()
        operator_type = cast(type[StrEnum], operator_field.annotation)
        return tuple(operator.value for operator in operator_type)

    @classmethod
    def input_availability(cls, current_data: Mapping[str, JsonValue]) -> InputAvailability:
        """Describe the ordinary inputs before the test is complete."""
        fields = {name: field for name, field in cls.model_fields.items() if name != "kind"}
        required = frozenset(name for name, field in fields.items() if field.is_required())
        return InputAvailability(tuple(fields), required)


def _missing_assignment(assignment: UUID | None, field: ClassificationInfo) -> BatchSlot[bool]:
    return BatchSlot.failure(f"Classification assignment {assignment} is absent from system {field.system_id}")


class ClassificationTest(TestModel):
    """Compare a classification assignment using supplied system/tree metadata."""

    kind: Literal["classification"] = "classification"
    operator: ClassificationOperator
    model_config = ConfigDict(
        json_schema_extra={
            "oneOf": [
                {
                    "properties": {
                        "operator": {"enum": [op.value for op in ClassificationOperator if not op.requires_value]}
                    },
                    "not": {"required": ["value"]},
                },
                {
                    "properties": {
                        "operator": {"enum": [op.value for op in ClassificationOperator if op.requires_value]},
                        "value": {"type": "string", "format": "uuid"},
                    },
                    "required": ["value"],
                },
            ],
        }
    )
    value: UUID | None = Field(default=None, exclude_if=lambda value: value is None)

    @classmethod
    def input_availability(cls, current_data: Mapping[str, JsonValue]) -> InputAvailability:
        operator = current_data.get("operator")
        if not isinstance(operator, str) or operator not in cls.operators():
            # Keep the operator editable. Strict validation reports unknown values.
            return InputAvailability(("operator",), frozenset({"operator"}))
        if ClassificationOperator(operator).requires_value:
            return InputAvailability(("operator", "value"), frozenset({"operator", "value"}))
        return InputAvailability(("operator",), frozenset({"operator"}), frozenset({"value"}))

    @model_validator(mode="after")
    def validate_operand(self) -> ClassificationTest:
        if self.operator.requires_value:
            if self.value is None:
                raise ValueError(f"{self.operator.value!r} requires a classification item value")
        elif "value" in self.model_fields_set:
            raise ValueError(f"{self.operator.value!r} does not accept a value")
        return self

    def evaluate(self, assignment: UUID | None, field: ClassificationInfo) -> BatchSlot[bool]:
        """Include the branch root; unclassified assignments match negative tests."""
        if self.operator is ClassificationOperator.HAS_VALUE:
            return BatchSlot.success(assignment is not None)
        if self.operator is ClassificationOperator.HAS_NO_VALUE:
            return BatchSlot.success(assignment is None)

        matched = False
        try:
            match self.operator:
                case ClassificationOperator.IS | ClassificationOperator.IS_NOT:
                    matched = assignment == self.value
                case ClassificationOperator.IS_DIRECT_CHILD_OF | ClassificationOperator.IS_NOT_DIRECT_CHILD_OF:
                    matched = assignment is not None and field.item(assignment).parent_id == self.value
                case ClassificationOperator.IS_IN_BRANCH_OF | ClassificationOperator.IS_NOT_IN_BRANCH_OF:
                    current = assignment
                    while current is not None:
                        if current == self.value:
                            matched = True
                            break
                        current = field.item(current).parent_id
                case _:
                    assert_never(self.operator)
        except KeyError:
            return _missing_assignment(assignment, field)

        negative = self.operator in (
            ClassificationOperator.IS_NOT,
            ClassificationOperator.IS_NOT_IN_BRANCH_OF,
            ClassificationOperator.IS_NOT_DIRECT_CHILD_OF,
        )
        return BatchSlot.success(not matched if negative else matched)


class PropertyTestModel(TestModel):
    """Define discovery, validation, and comparison behavior for a test family.

    Concrete models declare their operator StrEnum and operand fields. Pydantic
    validates those fields at construction. ``inputs_for`` describes those operands
    to query editors. Each family must also explicitly
    implement ``validate_for`` to check supplied property metadata and any
    metadata-dependent operand restrictions. The required ``evaluate`` method
    compares one successfully retrieved string; read conditions are handled
    separately by ``evaluate_property``.
    """

    @classmethod
    @abstractmethod
    def accepts(cls, details: PropertyDetails) -> bool:
        """Report whether this family supports the property's metadata type."""
        ...

    @abstractmethod
    def validate_for(self, details: PropertyDetails) -> None:
        """Check context, raising InvalidPropertyTestError for expected failures."""
        ...

    @abstractmethod
    def evaluate(self, raw_value: str) -> BatchSlot[bool]:
        """Compare a retrieved value, retaining expected conversion failures."""
        ...

    @classmethod
    @abstractmethod
    def inputs_for(cls, details: PropertyDetails) -> tuple[TestInput, ...]:
        """Describe the operand fields to a query editor, using the property's metadata."""
        ...

    @classmethod
    def schema_for(cls, details: PropertyDetails) -> dict:
        """Describe a compatible test; families can add metadata-based choices."""
        cls._require_compatible_property(details)
        return cls.model_json_schema()

    @classmethod
    def _require_compatible_property(cls, details: PropertyDetails) -> None:
        """Reuse the family's discovery rule when validating a selected test."""
        if not cls.accepts(details):
            raise InvalidPropertyTestError(
                f"{cls.__name__} cannot be used with property "
                f"{details.propertyGroupName} / {details.propertyName} "
                f"({details.propertyCollectionType.value}, "
                f"{details.propertyValueType.value}, "
                f"{details.propertyMeasureType.value})"
            )


class TextTest(PropertyTestModel):
    """Describe a case-insensitive text comparison with significant whitespace."""

    kind: Literal["text"] = "text"
    operator: TextOperator
    value: str = Field(strict=True)

    @classmethod
    def accepts(cls, details: PropertyDetails) -> bool:
        """Accept single string properties, excluding lists and enumerations."""
        return (
            details.propertyCollectionType == PropertyCollectionType.SINGLE
            and details.propertyValueType == PropertyValueType.STRING
        )

    def validate_for(self, details: PropertyDetails) -> None:
        """Require a single string property; Pydantic already checked the operand."""
        self._require_compatible_property(details)

    @classmethod
    def inputs_for(cls, details: PropertyDetails) -> tuple[TestInput, ...]:
        return (TextInput(name="value", label="Value"),)

    def evaluate(self, raw_value: str) -> BatchSlot[bool]:
        """Compare without case sensitivity, preserving whitespace."""
        actual = raw_value.casefold()
        expected = self.value.casefold()
        match self.operator:
            case TextOperator.IS:
                return BatchSlot.success(actual == expected)
            case TextOperator.IS_NOT:
                return BatchSlot.success(actual != expected)
            case TextOperator.CONTAINS:
                return BatchSlot.success(expected in actual)
            case TextOperator.DOES_NOT_CONTAIN:
                return BatchSlot.success(expected not in actual)
            case TextOperator.STARTS_WITH:
                return BatchSlot.success(actual.startswith(expected))
            case TextOperator.ENDS_WITH:
                return BatchSlot.success(actual.endswith(expected))
            case _:
                assert_never(self.operator)


class IntegerTest(PropertyTestModel):
    """Compare scalar Integer properties exactly, preserving integer precision."""

    kind: Literal["integer"] = "integer"
    operator: NumberOperator
    value: int = Field(strict=True)

    @classmethod
    def accepts(cls, details: PropertyDetails) -> bool:
        return (
            details.propertyCollectionType == PropertyCollectionType.SINGLE
            and details.propertyValueType == PropertyValueType.INTEGER
        )

    def validate_for(self, details: PropertyDetails) -> None:
        self._require_compatible_property(details)

    @classmethod
    def inputs_for(cls, details: PropertyDetails) -> tuple[TestInput, ...]:
        return (NumberInput(name="value", label="Value", integer=True),)

    def evaluate(self, raw_value: str) -> BatchSlot[bool]:
        """Parse with int() and compare without float conversion or tolerance."""
        try:
            actual = int(raw_value)
        except ValueError:
            return BatchSlot.failure(f"Cannot interpret {raw_value!r} as an integer")

        match self.operator:
            case NumberOperator.IS:
                return BatchSlot.success(actual == self.value)
            case NumberOperator.IS_NOT:
                return BatchSlot.success(actual != self.value)
            case NumberOperator.GREATER_THAN:
                return BatchSlot.success(actual > self.value)
            case NumberOperator.GREATER_THAN_OR_EQUAL_TO:
                return BatchSlot.success(actual >= self.value)
            case NumberOperator.LESS_THAN:
                return BatchSlot.success(actual < self.value)
            case NumberOperator.LESS_THAN_OR_EQUAL_TO:
                return BatchSlot.success(actual <= self.value)
            case _:
                assert_never(self.operator)


def _real_equal(actual: float, expected: float) -> bool:
    return isclose(actual, expected, rel_tol=1e-10, abs_tol=1e-10)


_REAL_UNITS = {
    PropertyMeasureType.LENGTH: "m",
    PropertyMeasureType.AREA: "m²",
    PropertyMeasureType.VOLUME: "m³",
    PropertyMeasureType.ANGLE: "°",
}
_UNIT_NAMES = {"m": "metres", "m²": "square metres", "m³": "cubic metres", "°": "degrees"}


def _real_unit(details: PropertyDetails) -> str | None:
    return _REAL_UNITS.get(details.propertyMeasureType)


def _unit_guidance(unit: str | None) -> str | None:
    return None if unit is None else f"Enter a value in {_UNIT_NAMES[unit]} ({unit})."


def _annotate_real_unit(schema: dict[str, Any], details: PropertyDetails) -> None:
    unit = _real_unit(details)
    if unit is not None:
        schema.update({"x-unit": unit, "description": _unit_guidance(unit)})


class RealTest(PropertyTestModel):
    """Compare scalar Real properties with 1e-10 relative and absolute tolerance.

    Operands use SI units, except degrees for angles. Values within tolerance
    match equality and inclusive ordering, and fail strict ordering.
    """

    kind: Literal["real"] = "real"
    operator: NumberOperator
    value: float = Field(strict=True, allow_inf_nan=False)

    @classmethod
    def schema_for(cls, details: PropertyDetails) -> dict:
        """Annotate the operand with the query unit from its property metadata."""
        schema = super().schema_for(details)
        _annotate_real_unit(schema["properties"]["value"], details)
        return schema

    @classmethod
    def accepts(cls, details: PropertyDetails) -> bool:
        """Accept scalar Real properties regardless of measure type."""
        return (
            details.propertyCollectionType == PropertyCollectionType.SINGLE
            and details.propertyValueType == PropertyValueType.REAL
        )

    def validate_for(self, details: PropertyDetails) -> None:
        """Require a numeric property; Pydantic already checked the finite operand."""
        self._require_compatible_property(details)

    @classmethod
    def inputs_for(cls, details: PropertyDetails) -> tuple[TestInput, ...]:
        unit = _real_unit(details)
        return (NumberInput(name="value", label="Value", unit=unit, description=_unit_guidance(unit)),)

    def evaluate(self, raw_value: str) -> BatchSlot[bool]:
        """Parse a finite float and apply tolerance without rounding the value."""
        try:
            actual = float(raw_value)
        except ValueError:
            return BatchSlot.failure(f"Cannot interpret {raw_value!r} as a number")

        if not isfinite(actual):
            return BatchSlot.failure(f"Cannot interpret {raw_value!r} as a finite number")
        close = _real_equal(actual, self.value)

        match self.operator:
            case NumberOperator.IS:
                return BatchSlot.success(close)
            case NumberOperator.IS_NOT:
                return BatchSlot.success(not close)
            case NumberOperator.GREATER_THAN:
                return BatchSlot.success(actual > self.value and not close)
            case NumberOperator.GREATER_THAN_OR_EQUAL_TO:
                return BatchSlot.success(actual > self.value or close)
            case NumberOperator.LESS_THAN:
                return BatchSlot.success(actual < self.value and not close)
            case NumberOperator.LESS_THAN_OR_EQUAL_TO:
                return BatchSlot.success(actual < self.value or close)
            case _:
                assert_never(self.operator)


class BooleanTest(PropertyTestModel):
    """Compare scalar booleans returned by Tapir as True/False strings."""

    kind: Literal["boolean"] = "boolean"
    operator: BooleanOperator
    value: bool = Field(strict=True)

    @classmethod
    def accepts(cls, details: PropertyDetails) -> bool:
        """Accept single Boolean properties, both built-in and user-defined."""
        return (
            details.propertyCollectionType == PropertyCollectionType.SINGLE
            and details.propertyValueType == PropertyValueType.BOOLEAN
        )

    def validate_for(self, details: PropertyDetails) -> None:
        """Require Boolean metadata; Pydantic already checked the Boolean operand."""
        self._require_compatible_property(details)

    @classmethod
    def inputs_for(cls, details: PropertyDetails) -> tuple[TestInput, ...]:
        return (BooleanInput(name="value", label="Value"),)

    def evaluate(self, raw_value: str) -> BatchSlot[bool]:
        """Decode Tapir's explicit Boolean strings, retaining conversion failures."""
        match raw_value:
            case "True":
                actual = True
            case "False":
                actual = False
            case _:
                return BatchSlot.failure(f"Cannot interpret {raw_value!r} as a boolean")

        match self.operator:
            case BooleanOperator.IS:
                return BatchSlot.success(actual == self.value)
            case BooleanOperator.IS_NOT:
                return BatchSlot.success(actual != self.value)
            case _:
                assert_never(self.operator)


def _enum_labels(details: PropertyDetails) -> tuple[str, ...]:
    return tuple(choice.enumValue.displayValue for choice in details.possibleEnumValues or ())


def _enum_choices(details: PropertyDetails) -> tuple[InputChoice, ...]:
    return tuple(InputChoice(label, label) for label in _enum_labels(details))


def _accepts_enumeration(details: PropertyDetails, collection: PropertyCollectionType) -> bool:
    labels = _enum_labels(details)
    return (
        details.propertyCollectionType == collection
        and details.propertyValueType == PropertyValueType.STRING
        and bool(labels)
        and len(set(labels)) == len(labels)
        # A flattened empty multi-enum read cannot distinguish an empty choice
        # from an empty selection. Scalar enum reads have no such ambiguity.
        and (collection != PropertyCollectionType.MULTIPLE_CHOICE_ENUMERATION or "" not in labels)
    )


def _validate_enum_values(details: PropertyDetails, values: tuple[str, ...]) -> None:
    labels = _enum_labels(details)
    for value in values:
        if value not in labels:
            raise InvalidPropertyTestError(
                f"{value!r} is not a choice of property {details.propertyGroupName} / {details.propertyName}"
            )


class EnumTest(PropertyTestModel):
    """Compare a single enum's exact display label, validated against metadata."""

    kind: Literal["enum"] = "enum"
    operator: EnumOperator
    value: str = Field(strict=True)

    @classmethod
    def accepts(cls, details: PropertyDetails) -> bool:
        return _accepts_enumeration(details, PropertyCollectionType.SINGLE_CHOICE_ENUMERATION)

    def validate_for(self, details: PropertyDetails) -> None:
        self._require_compatible_property(details)
        _validate_enum_values(details, (self.value,))

    @classmethod
    def schema_for(cls, details: PropertyDetails) -> dict:
        schema = super().schema_for(details)
        schema["properties"]["value"]["enum"] = list(_enum_labels(details))
        return schema

    @classmethod
    def inputs_for(cls, details: PropertyDetails) -> tuple[TestInput, ...]:
        return (ChoiceInput(name="value", label="Value", choices=_enum_choices(details)),)

    def evaluate(self, raw_value: str) -> BatchSlot[bool]:
        match self.operator:
            case EnumOperator.IS:
                return BatchSlot.success(raw_value == self.value)
            case EnumOperator.IS_NOT:
                return BatchSlot.success(raw_value != self.value)
            case _:
                assert_never(self.operator)


class _CollectionTest[ItemT](PropertyTestModel):
    """Share collection operand shapes, complete parsing, and item comparisons."""

    operator: CollectionOperator
    value: tuple[ItemT, ...]
    _value_type: ClassVar[PropertyValueType]

    @classmethod
    def accepts(cls, details: PropertyDetails) -> bool:
        return (
            details.propertyCollectionType == PropertyCollectionType.LIST
            and details.propertyValueType == cls._value_type
        )

    def validate_for(self, details: PropertyDetails) -> None:
        self._require_compatible_property(details)

    @abstractmethod
    def _parse_item(self, raw_value: str) -> ItemT:
        """Convert one item, raising ValueError for an invalid returned value."""
        ...

    def _items_equal(self, actual: ItemT, expected: ItemT) -> bool:
        return actual == expected

    def _collections_equal(self, actual: tuple[ItemT, ...], expected: tuple[ItemT, ...]) -> bool:
        return len(actual) == len(expected) and all(
            self._items_equal(left, right) for left, right in zip(actual, expected, strict=True)
        )

    def evaluate(self, raw_value: str) -> BatchSlot[bool]:
        try:
            # Parse every item before comparing, including items after a match.
            actual = tuple(self._parse_item(item) for item in raw_value.split("; ")) if raw_value else ()
        except ValueError as error:
            return BatchSlot.failure(
                f"Cannot interpret {raw_value!r} as a {self._value_type.value.lower()} collection: {error}"
            )

        match self.operator:
            case CollectionOperator.IS:
                return BatchSlot.success(self._collections_equal(actual, self.value))
            case CollectionOperator.CONTAINS | CollectionOperator.DOES_NOT_CONTAIN:
                matches = (any(self._items_equal(item, wanted) for item in actual) for wanted in self.value)
                # Positive membership requires every requested item; negative
                # membership excludes every requested item, even on partial overlap.
                matched = not any(matches) if self.operator is CollectionOperator.DOES_NOT_CONTAIN else all(matches)
                return BatchSlot.success(matched)
            case _:
                assert_never(self.operator)


_StringItem = Annotated[str, Field(strict=True)]
_IntegerItem = Annotated[int, Field(strict=True)]
_RealItem = Annotated[float, Field(strict=True, allow_inf_nan=False)]


class StringListTest(_CollectionTest[_StringItem]):
    """Compare ordered string lists, using casefold for whole-item equality.

    Items must not contain semicolons. An empty read means an empty list; a
    single empty-string item cannot be distinguished by this read path.
    """

    kind: Literal["string_list"] = "string_list"
    _value_type = PropertyValueType.STRING

    @classmethod
    def inputs_for(cls, details: PropertyDetails) -> tuple[TestInput, ...]:
        return (ListInput(name="value", label="Value", item_kind="text"),)

    def _parse_item(self, raw_value: str) -> str:
        return raw_value

    def _items_equal(self, actual: str, expected: str) -> bool:
        return actual.casefold() == expected.casefold()


class IntegerListTest(_CollectionTest[_IntegerItem]):
    """Compare ordered Integer lists exactly, without float conversion."""

    kind: Literal["integer_list"] = "integer_list"
    _value_type = PropertyValueType.INTEGER

    @classmethod
    def inputs_for(cls, details: PropertyDetails) -> tuple[TestInput, ...]:
        return (ListInput(name="value", label="Value", item_kind="number", integer=True),)

    def _parse_item(self, raw_value: str) -> int:
        return int(raw_value)


class RealListTest(_CollectionTest[_RealItem]):
    """Compare ordered finite Real lists using the scalar Real tolerance policy.

    Operands use SI units, except degrees for angles, for every measure type.
    """

    kind: Literal["real_list"] = "real_list"
    _value_type = PropertyValueType.REAL

    @classmethod
    def schema_for(cls, details: PropertyDetails) -> dict:
        """Annotate numeric items with the query unit for every operator."""
        schema = super().schema_for(details)
        _annotate_real_unit(schema["properties"]["value"]["items"], details)
        return schema

    @classmethod
    def inputs_for(cls, details: PropertyDetails) -> tuple[TestInput, ...]:
        unit = _real_unit(details)
        return (
            ListInput(name="value", label="Value", item_kind="number", unit=unit, description=_unit_guidance(unit)),
        )

    def _parse_item(self, raw_value: str) -> float:
        value = float(raw_value)
        if not isfinite(value):
            raise ValueError("Expected a finite number")
        return value

    def _items_equal(self, actual: float, expected: float) -> bool:
        return _real_equal(actual, expected)


class MultiEnumTest(_CollectionTest[_StringItem]):
    """Compare sets, require all requested labels, or exclude all requested labels.

    Reads split Tapir's '; ' separator. Labels containing semicolons are outside
    this initial implementation's supported assumptions.
    """

    kind: Literal["multi_enum"] = "multi_enum"
    _value_type = PropertyValueType.STRING
    value: tuple[_StringItem, ...] = Field(json_schema_extra={"uniqueItems": True})

    @model_validator(mode="after")
    def validate_unique_choices(self) -> Self:
        if len(set(self.value)) != len(self.value):
            raise ValueError("Multiple-choice enumeration operands must not repeat choices")
        return self

    @classmethod
    def accepts(cls, details: PropertyDetails) -> bool:
        return _accepts_enumeration(details, PropertyCollectionType.MULTIPLE_CHOICE_ENUMERATION)

    def validate_for(self, details: PropertyDetails) -> None:
        self._require_compatible_property(details)
        _validate_enum_values(details, self.value)

    @classmethod
    def schema_for(cls, details: PropertyDetails) -> dict:
        schema = super().schema_for(details)
        schema["properties"]["value"]["items"]["enum"] = list(_enum_labels(details))
        return schema

    @classmethod
    def inputs_for(cls, details: PropertyDetails) -> tuple[TestInput, ...]:
        return (MultiChoiceInput(name="value", label="Value", choices=_enum_choices(details)),)

    def _parse_item(self, raw_value: str) -> str:
        return raw_value

    def _collections_equal(self, actual: tuple[str, ...], expected: tuple[str, ...]) -> bool:
        return set(actual) == set(expected)


class GuidTest(PropertyTestModel):
    """Compare UUID identity independently of the returned string's spelling."""

    kind: Literal["guid"] = "guid"
    operator: GuidOperator
    value: UUID

    @classmethod
    def accepts(cls, details: PropertyDetails) -> bool:
        return (
            details.propertyCollectionType == PropertyCollectionType.SINGLE
            and details.propertyValueType == PropertyValueType.GUID
        )

    def validate_for(self, details: PropertyDetails) -> None:
        self._require_compatible_property(details)

    @classmethod
    def inputs_for(cls, details: PropertyDetails) -> tuple[TestInput, ...]:
        return (GuidInput(name="value", label="Value"),)

    def evaluate(self, raw_value: str) -> BatchSlot[bool]:
        try:
            actual = UUID(raw_value)
        except ValueError:
            return BatchSlot.failure(f"Cannot interpret {raw_value!r} as a GUID")
        match self.operator:
            case GuidOperator.IS:
                return BatchSlot.success(actual == self.value)
            case GuidOperator.IS_NOT:
                return BatchSlot.success(actual != self.value)
            case _:
                assert_never(self.operator)


PropertyTest: TypeAlias = Annotated[
    TextTest
    | IntegerTest
    | RealTest
    | BooleanTest
    | EnumTest
    | GuidTest
    | MultiEnumTest
    | StringListTest
    | IntegerListTest
    | RealListTest,
    Field(discriminator="kind"),
]


class _FieldPredicate(_QueryModel):
    """Test one field of an element."""

    def candidates(self, databases: ProjectDatabases | None = None) -> Candidates:
        """Bound the possible matches; most fields set no limit.

        ``databases`` is None when the query has no database condition.
        """
        return Candidates()


class PropertyPredicate(_FieldPredicate):
    """Apply a typed test to a property referenced by its project GUID."""

    kind: Literal["property"] = "property"
    field_id: UUID
    test: PropertyTest

    def validate_fields(
        self, context: QueryValidationContext, location: tuple[str | int, ...] = ("where",)
    ) -> tuple[QueryValidationIssue, ...]:
        """Validate this property's reference and test against captured metadata."""
        return context.check_field(FieldCheck(predicate=self, location=location))

    def field_references(self) -> tuple[Mapping[str, object], ...]:
        """Declare the property metadata needed for validation."""
        return ({"kind": self.kind, "field_id": self.field_id},)

    def prepare(self, builder: ContextBuilder, *, fields: QueryFieldCatalogue | None = None) -> None:
        """Request this property's values for the execution's candidate population."""
        builder.require(PROPERTY_VALUES, self.field_id)

    def evaluate(self, context: EvaluationContext, element_id: UUID, *, path: str = "where") -> BatchSlot[bool]:
        """Evaluate a supplied property read, retaining its GUID/path on failure."""
        value = context.data(PROPERTY_VALUES)[self.field_id].value(element_id)
        result = evaluate_property(self.test, value)
        if result.is_error:
            return BatchSlot.failure(
                BatchError.aggregate((result.error,), context=f"{path}.test (property {self.field_id})")
            )
        return result


class _ClassificationPredicate(_FieldPredicate, ABC):
    """Find an element's assignment in one system; concrete predicates test that assignment."""

    kind: str
    field_id: UUID
    test: TestModel

    @abstractmethod
    def _evaluate_assignment(self, assignment: UUID | None, field: ClassificationInfo) -> BatchSlot[bool]: ...

    def validate_fields(
        self, context: QueryValidationContext, location: tuple[str | int, ...] = ("where",)
    ) -> tuple[QueryValidationIssue, ...]:
        """Validate this system reference and test against its captured tree."""
        return context.check_field(FieldCheck(predicate=self, location=location))

    def field_references(self) -> tuple[Mapping[str, object], ...]:
        """Declare the system/tree metadata needed for validation and evaluation."""
        return ({"kind": self.kind, "field_id": self.field_id},)

    def prepare(self, builder: ContextBuilder, *, fields: QueryFieldCatalogue | None = None) -> None:
        """Request assignments and reuse a validated tree when supplied.

        Offline prepare/build callers may omit fields to let the metadata source
        load the tree. Bound execution passes its validated discovery snapshot.
        """
        builder.require(CLASSIFICATION_FIELDS, self.field_id)
        builder.require(CLASSIFICATION_VALUES, self.field_id)
        if fields is not None:
            field = fields.resolve({"kind": "classification", "field_id": self.field_id})
            if field is None:
                raise ValueError(f"Expected validated classification metadata for system {self.field_id}")
            builder.provide(CLASSIFICATION_FIELDS, self.field_id, cast("ClassificationInfo", field))

    def evaluate(self, context: EvaluationContext, element_id: UUID, *, path: str = "where") -> BatchSlot[bool]:
        field = context.data(CLASSIFICATION_FIELDS)[self.field_id]
        value = context.data(CLASSIFICATION_VALUES)[self.field_id].value(element_id)
        result = BatchSlot.failure(value.error) if value.is_error else self._evaluate_assignment(value.value, field)
        if result.is_error:
            return BatchSlot.failure(
                BatchError.aggregate(
                    (result.error,),
                    context=f"{path}.test (classification system {self.field_id})",
                )
            )
        return result


class ClassificationPredicate(_ClassificationPredicate):
    """Compare the assigned item with a selected item or branch."""

    kind: Literal["classification"] = "classification"
    test: ClassificationTest

    def _evaluate_assignment(self, assignment: UUID | None, field: ClassificationInfo) -> BatchSlot[bool]:
        return self.test.evaluate(assignment, field)


class _ClassificationTextPredicate(_ClassificationPredicate):
    """Apply a text test to the assigned item, not to the items above it."""

    test: TextTest

    @abstractmethod
    def _text(self, item: ClassificationItemInfo) -> str: ...

    def _evaluate_assignment(self, assignment: UUID | None, field: ClassificationInfo) -> BatchSlot[bool]:
        """Test an unclassified element as empty text."""
        if assignment is None:
            return self.test.evaluate("")
        try:
            item = field.item(assignment)
        except KeyError:
            return _missing_assignment(assignment, field)
        return self.test.evaluate(self._text(item))


class ClassificationNamePredicate(_ClassificationTextPredicate):
    """Test the name of the assigned item, which many systems leave empty."""

    kind: Literal["classification_name"] = "classification_name"

    def _text(self, item: ClassificationItemInfo) -> str:
        return item.name


class ClassificationCodePredicate(_ClassificationTextPredicate):
    """Test the ID that Archicad shows before that name."""

    kind: Literal["classification_code"] = "classification_code"

    def _text(self, item: ClassificationItemInfo) -> str:
        return item.code


class ElementTypeTest(TestModel):
    """Specify the Archicad element types accepted by a membership test."""

    kind: Literal["element_type"] = "element_type"
    types: tuple[ElementType, ...] = Field(min_length=1, json_schema_extra={"not": {"contains": {"const": "Unknown"}}})

    @field_validator("types")
    @classmethod
    def reject_unknown_type(cls, types: tuple[ElementType, ...]) -> tuple[ElementType, ...]:
        if ElementType.UNKNOWN in types:
            raise ValueError("Unknown is a response sentinel, not a queryable element type")
        return types


class _AttributeIdentityTest(TestModel):
    """Compare a GUID choice using equality or inequality."""

    operator: GuidOperator
    value: UUID

    def evaluate_membership(self, matched: bool) -> BatchSlot[bool]:
        return BatchSlot.success(matched if self.operator is GuidOperator.IS else not matched)


class LayerTest(_AttributeIdentityTest):
    """Compare the actual layer GUID with the selected layer."""

    kind: Literal["layer"] = "layer"

    def evaluate(self, layer_guid: UUID) -> BatchSlot[bool]:
        return self.evaluate_membership(layer_guid == self.value)


class LayerCombinationTest(_AttributeIdentityTest):
    """Compare an element's layer with saved combination visibility."""

    kind: Literal["layer_combination"] = "layer_combination"

    def evaluate(self, layer_guid: UUID, visible_layers: frozenset[UUID]) -> BatchSlot[bool]:
        return self.evaluate_membership(layer_guid in visible_layers)


class _LayerPredicate(_FieldPredicate):
    """Load raw layer data; concrete predicates apply comparisons in evaluate()."""

    kind: str
    test: TestModel
    _attribute_type: ClassVar[AttributeType]

    def validate_fields(
        self, context: QueryValidationContext, location: tuple[str | int, ...] = ("where",)
    ) -> tuple[QueryValidationIssue, ...]:
        return context.check_builtin(self.kind, self.test, location)

    def field_references(self) -> tuple[Mapping[str, object], ...]:
        return ({"kind": self.kind},)

    def prepare(self, builder: ContextBuilder, *, fields: QueryFieldCatalogue | None = None) -> None:
        builder.require(ELEMENT_LAYER_INDICES, None)
        builder.require(ATTRIBUTE_CHOICES, AttributeType.LAYER)
        if self._attribute_type is AttributeType.LAYER_COMBINATION:
            builder.require(LAYER_COMBINATIONS, None)
        elif fields is not None:
            field = fields.resolve({"kind": self.kind})
            if field is not None:
                attributes = cast("_LayerFieldInfo[Any]", field).attributes
                builder.provide(ATTRIBUTE_CHOICES, AttributeType.LAYER, {item.index: item for item in attributes})

    def _layer(self, context: EvaluationContext, element_id: UUID, path: str) -> BatchSlot[LayerAttribute]:
        index = context.data(ELEMENT_LAYER_INDICES)[None][element_id]
        if index.is_error:
            return BatchSlot.failure(BatchError.aggregate((index.error,), context=f"{path}.test (element layer)"))
        layer = context.data(ATTRIBUTE_CHOICES)[AttributeType.LAYER].get(index.value)
        if layer is None:
            return BatchSlot.failure(f"{path}.test: Layer index {index.value} is absent from project metadata")
        return BatchSlot.success(layer)


class LayerPredicate(_LayerPredicate):
    """Compare each element's actual layer with a selected layer GUID."""

    kind: Literal["layer"] = "layer"
    test: LayerTest
    _attribute_type = AttributeType.LAYER

    def evaluate(self, context: EvaluationContext, element_id: UUID, *, path: str = "where") -> BatchSlot[bool]:
        layer = self._layer(context, element_id, path)
        if layer.is_error:
            return BatchSlot.failure(layer.error)
        return self.test.evaluate(layer.value.guid)


class LayerNamePredicate(_LayerPredicate):
    """Apply a text test directly to each element's layer name."""

    kind: Literal["layer_name"] = "layer_name"
    test: TextTest
    _attribute_type = AttributeType.LAYER

    def evaluate(self, context: EvaluationContext, element_id: UUID, *, path: str = "where") -> BatchSlot[bool]:
        layer = self._layer(context, element_id, path)
        if layer.is_error:
            return BatchSlot.failure(layer.error)
        return self.test.evaluate(layer.value.name)


class LayerCombinationPredicate(_LayerPredicate):
    """Compare each element's layer with one saved combination's visibility."""

    kind: Literal["layer_combination"] = "layer_combination"
    test: LayerCombinationTest
    _attribute_type = AttributeType.LAYER_COMBINATION

    def evaluate(self, context: EvaluationContext, element_id: UUID, *, path: str = "where") -> BatchSlot[bool]:
        layer = self._layer(context, element_id, path)
        if layer.is_error:
            return BatchSlot.failure(layer.error)
        combination = context.data(LAYER_COMBINATIONS)[None][self.test.value]
        return self.test.evaluate(layer.value.guid, combination.visible_layers)


class LayerCombinationNamePredicate(_LayerPredicate):
    """Test names of combinations in which the element's layer is visible."""

    kind: Literal["layer_combination_name"] = "layer_combination_name"
    test: TextTest
    _attribute_type = AttributeType.LAYER_COMBINATION

    def evaluate(self, context: EvaluationContext, element_id: UUID, *, path: str = "where") -> BatchSlot[bool]:
        layer = self._layer(context, element_id, path)
        if layer.is_error:
            return BatchSlot.failure(layer.error)
        combinations = context.data(LAYER_COMBINATIONS)[None]
        return BatchSlot.success(
            any(
                self.test.evaluate(combination.name).value
                for combination in combinations.values()
                if layer.value.guid in combination.visible_layers
            )
        )


class DatabaseTest(TestModel):
    """Compare the database an element is in with a selected item.

    ``is`` includes everything under a group. ``is directly in`` leaves out nested groups.
    """

    kind: Literal["database"] = "database"
    operator: DatabaseOperator
    value: UUID

    def evaluate(self, item: DatabaseItemInfo | None, databases: ProjectDatabases) -> BatchSlot[bool]:
        """Test an item, or None for a database that the Navigator does not show."""
        match self.operator:
            case DatabaseOperator.IS | DatabaseOperator.IS_NOT:
                matched = item is not None and databases.is_in(item, self.value)
            case DatabaseOperator.IS_DIRECTLY_IN | DatabaseOperator.IS_NOT_DIRECTLY_IN:
                matched = item is not None and item.parent_id == self.value
            case _:
                assert_never(self.operator)
        negative = self.operator in (DatabaseOperator.IS_NOT, DatabaseOperator.IS_NOT_DIRECTLY_IN)
        return BatchSlot.success(not matched if negative else matched)


class _DatabasePredicate(_FieldPredicate, ABC):
    """Find the item an element is on; concrete predicates test that item."""

    kind: str
    test: TestModel

    @abstractmethod
    def _evaluate_item(self, item: DatabaseItemInfo | None, databases: ProjectDatabases) -> BatchSlot[bool]: ...

    def validate_fields(
        self, context: QueryValidationContext, location: tuple[str | int, ...] = ("where",)
    ) -> tuple[QueryValidationIssue, ...]:
        return context.check_builtin(self.kind, self.test, location)

    def candidates(self, databases: ProjectDatabases | None = None) -> Candidates:
        """Limit the search to databases with a matching item."""
        if databases is None:
            return Candidates()
        return Candidates(
            databases=frozenset(
                item.database_id
                for item in databases.locations
                if item.database_id is not None and self._evaluate_item(item, databases).value
            )
        )

    def field_references(self) -> tuple[Mapping[str, object], ...]:
        return ({"kind": self.kind},)

    def prepare(self, builder: ContextBuilder, *, fields: QueryFieldCatalogue | None = None) -> None:
        builder.require(PROJECT_DATABASES, None)
        builder.require(DATABASE_BY_ELEMENT, None)
        if fields is not None:
            field = fields.resolve({"kind": self.kind})
            if field is not None:
                builder.provide(PROJECT_DATABASES, None, cast("_DatabaseFieldInfo[Any]", field).databases)

    def evaluate(self, context: EvaluationContext, element_id: UUID, *, path: str = "where") -> BatchSlot[bool]:
        databases = context.data(PROJECT_DATABASES)[None]
        database = context.data(DATABASE_BY_ELEMENT)[None][element_id]
        if database.is_error:
            return BatchSlot.failure(BatchError.aggregate((database.error,), context=f"{path}.test (element database)"))
        return self._evaluate_item(databases.item_of_database(database.value), databases)


class DatabasePredicate(_DatabasePredicate):
    """Compare the element's database with a selected item or group."""

    kind: Literal["database"] = "database"
    test: DatabaseTest

    def _evaluate_item(self, item: DatabaseItemInfo | None, databases: ProjectDatabases) -> BatchSlot[bool]:
        return self.test.evaluate(item, databases)


class _DatabaseTextPredicate(_DatabasePredicate):
    """Apply a text test to the item an element is on, not to the groups above it."""

    test: TextTest

    @abstractmethod
    def _text(self, item: DatabaseItemInfo) -> str: ...

    def _evaluate_item(self, item: DatabaseItemInfo | None, databases: ProjectDatabases) -> BatchSlot[bool]:
        return self.test.evaluate("" if item is None else self._text(item))


class DatabaseNamePredicate(_DatabaseTextPredicate):
    """Test the name of the viewpoint or layout, or ``Main Database``."""

    kind: Literal["database_name"] = "database_name"

    def _text(self, item: DatabaseItemInfo) -> str:
        return item.name


class DatabaseReferenceIdPredicate(_DatabaseTextPredicate):
    """Test the ID that the Navigator shows before that name. The main database has none."""

    kind: Literal["database_reference_id"] = "database_reference_id"

    def _text(self, item: DatabaseItemInfo) -> str:
        return item.reference_id


class ElementTypePredicate(_FieldPredicate):
    """Match one or more Archicad element types."""

    kind: Literal["element_type"] = "element_type"
    test: ElementTypeTest

    def validate_fields(
        self, context: QueryValidationContext, location: tuple[str | int, ...] = ("where",)
    ) -> tuple[QueryValidationIssue, ...]:
        """Require no metadata: Pydantic already checked element-type choices."""
        return ()

    def candidates(self, databases: ProjectDatabases | None = None) -> Candidates:
        """Only the declared types can satisfy this predicate."""
        return Candidates(types=frozenset(self.test.types))

    def field_references(self) -> tuple[Mapping[str, object], ...]:
        """Element types need no project metadata discovery."""
        return ()

    def prepare(self, builder: ContextBuilder, *, fields: QueryFieldCatalogue | None = None) -> None:
        """Request membership for this distinct set of element types."""
        builder.require(TYPE_MEMBERSHIP, frozenset(self.test.types))

    def evaluate(self, context: EvaluationContext, element_id: UUID, *, path: str = "where") -> BatchSlot[bool]:
        """Use this predicate's supplied FilterElements membership result."""
        return BatchSlot.success(element_id in context.data(TYPE_MEMBERSHIP)[frozenset(self.test.types)])


class AllOf(_QueryModel):
    """Require all contained predicates to match."""

    kind: Literal["all"] = "all"
    items: tuple[Predicate, ...] = Field(min_length=1)

    def validate_fields(
        self, context: QueryValidationContext, location: tuple[str | int, ...] = ("where",)
    ) -> tuple[QueryValidationIssue, ...]:
        """Collect every child's field issues in query order."""
        return tuple(
            issue
            for index, child in enumerate(self.items)
            for issue in child.validate_fields(context, (*location, "items", index))
        )

    def candidates(self, databases: ProjectDatabases | None = None) -> Candidates:
        """Intersect the limits of the children."""
        return reduce(and_, (child.candidates(databases) for child in self.items))

    def field_references(self) -> tuple[Mapping[str, object], ...]:
        """Collect every child's metadata references, even for impossible branches."""
        return tuple(reference for child in self.items for reference in child.field_references())

    def prepare(self, builder: ContextBuilder, *, fields: QueryFieldCatalogue | None = None) -> None:
        """Collect requirements from every child, sharing the same builder."""
        for child in self.items:
            child.prepare(builder, fields=fields)

    def evaluate(self, context: EvaluationContext, element_id: UUID, *, path: str = "where") -> BatchSlot[bool]:
        """Evaluate every child and AND successful values, retaining all errors."""
        children = tuple(
            child.evaluate(context, element_id, path=f"{path}.items[{index}]") for index, child in enumerate(self.items)
        )
        return BatchRow(children).aggregate(context=f"{path} (all)").map(all)


class AnyOf(_QueryModel):
    """Require at least one contained predicate to match."""

    kind: Literal["any"] = "any"
    items: tuple[Predicate, ...] = Field(min_length=1)

    def validate_fields(
        self, context: QueryValidationContext, location: tuple[str | int, ...] = ("where",)
    ) -> tuple[QueryValidationIssue, ...]:
        """Collect every child's field issues, regardless of boolean semantics."""
        return tuple(
            issue
            for index, child in enumerate(self.items)
            for issue in child.validate_fields(context, (*location, "items", index))
        )

    def candidates(self, databases: ProjectDatabases | None = None) -> Candidates:
        """Unite the limits; a child without a limit removes it."""
        return reduce(or_, (child.candidates(databases) for child in self.items))

    def field_references(self) -> tuple[Mapping[str, object], ...]:
        """Collect every child's metadata references, regardless of Boolean semantics."""
        return tuple(reference for child in self.items for reference in child.field_references())

    def prepare(self, builder: ContextBuilder, *, fields: QueryFieldCatalogue | None = None) -> None:
        """Collect requirements from every child, sharing the same builder."""
        for child in self.items:
            child.prepare(builder, fields=fields)

    def evaluate(self, context: EvaluationContext, element_id: UUID, *, path: str = "where") -> BatchSlot[bool]:
        """Evaluate every child and OR successful values, retaining all errors."""
        children = tuple(
            child.evaluate(context, element_id, path=f"{path}.items[{index}]") for index, child in enumerate(self.items)
        )
        return BatchRow(children).aggregate(context=f"{path} (any)").map(any)


Predicate: TypeAlias = Annotated[
    PropertyPredicate
    | ClassificationPredicate
    | ClassificationNamePredicate
    | ClassificationCodePredicate
    | ElementTypePredicate
    | LayerPredicate
    | LayerNamePredicate
    | LayerCombinationPredicate
    | LayerCombinationNamePredicate
    | DatabasePredicate
    | DatabaseNamePredicate
    | DatabaseReferenceIdPredicate
    | AllOf
    | AnyOf,
    Field(discriminator="kind"),
]


class Query(_QueryModel):
    """Store a versioned query tree, independently of any Archicad connection."""

    schema_version: str = QUERY_SCHEMA_VERSION
    where: Predicate

    @model_validator(mode="before")
    @classmethod
    def require_explicit_version(cls, data: Any, info: ValidationInfo) -> Any:
        """Require a version in input data when requested by the caller."""
        if (
            isinstance(info.context, Mapping)
            and info.context.get("require_schema_version")
            and isinstance(data, Mapping)
            and "schema_version" not in data
        ):
            raise ValueError("schema_version must be explicitly supplied")
        return data


# Resolve the recursive predicate alias after all node classes are declared.
for _model in (AllOf, AnyOf, Query):
    _model.model_rebuild()


def evaluate_property(test: PropertyTestModel, value: BatchSlot[str]) -> BatchSlot[bool]:
    """Interpret a success/error read slot, then delegate successful values.

    Known unavailability and undefined values are false, even for negative
    operators. Other read failures retain their original errors. Skipped slots are not
    completed reads and cannot be evaluated. The query must already have passed
    structure and metadata-context validation; no API calls are made here.
    """
    if value.is_error:
        if isinstance(value.error, (PropertyUnavailableError, PropertyUndefinedError)):
            return BatchSlot.success(False)
        return BatchSlot.failure(value.error)
    return test.evaluate(value.value)
