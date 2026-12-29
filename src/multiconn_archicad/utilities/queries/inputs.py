"""Framework-neutral input descriptions for a query test draft.

``kind`` tells a consumer which data an input takes, so that it can map each kind to a
control. A kind never changes its meaning; new data gets a new kind.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, TypeAlias

from pydantic import JsonValue

InputKind: TypeAlias = Literal["text", "boolean", "number", "choice", "multi_choice", "tree_choice", "guid", "list"]


@dataclass(frozen=True, slots=True)
class InputAvailability:
    """Name the inputs that are visible, required, or forbidden for a draft."""

    visible: tuple[str, ...]
    required: frozenset[str]
    forbidden: frozenset[str] = frozenset()


@dataclass(frozen=True, slots=True, kw_only=True)
class TestInput:
    """Describe one active input. The subclass of each kind adds the data it needs."""

    kind: InputKind
    name: str
    label: str
    required: bool = True
    description: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class TextInput(TestInput):
    kind: Literal["text"] = "text"


@dataclass(frozen=True, slots=True, kw_only=True)
class BooleanInput(TestInput):
    kind: Literal["boolean"] = "boolean"


@dataclass(frozen=True, slots=True, kw_only=True)
class NumberInput(TestInput):
    """Take a number in the given unit, which is not part of the saved value."""

    kind: Literal["number"] = "number"
    integer: bool = False
    unit: str | None = None


@dataclass(frozen=True, slots=True)
class InputChoice:
    """Save ``value`` and show ``label``. A value can be a list, such as a set of element types."""

    value: JsonValue
    label: str


@dataclass(frozen=True, slots=True, kw_only=True)
class ChoiceInput(TestInput):
    """Take one of the choices."""

    kind: Literal["choice"] = "choice"
    choices: tuple[InputChoice, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class MultiChoiceInput(TestInput):
    """Take a list of the choices' values, without repeats."""

    kind: Literal["multi_choice"] = "multi_choice"
    choices: tuple[InputChoice, ...]


@dataclass(frozen=True, slots=True)
class TreeChoice:
    """Save ``value`` and show ``label`` under its parent. A choice with children can be chosen too."""

    value: JsonValue
    label: str
    children: tuple[TreeChoice, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class TreeChoiceInput(TestInput):
    """Take one choice, at any level of the tree."""

    kind: Literal["tree_choice"] = "tree_choice"
    roots: tuple[TreeChoice, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class GuidInput(TestInput):
    kind: Literal["guid"] = "guid"


@dataclass(frozen=True, slots=True, kw_only=True)
class ListInput(TestInput):
    """Take a list of free values. Items can repeat, and their order can matter."""

    kind: Literal["list"] = "list"
    item_kind: Literal["text", "number"]
    integer: bool = False
    unit: str | None = None


@dataclass(frozen=True, slots=True)
class TestInputs:
    """Supply the active inputs, and the names that a draft must not contain."""

    fields: tuple[TestInput, ...]
    forbidden_fields: frozenset[str] = frozenset()
