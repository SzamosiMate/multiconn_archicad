"""Construct validated union variants while retaining a common model type."""

from inspect import getdoc
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Annotated, Any, ClassVar, Literal, get_args

from pydantic import BaseModel, Field, TypeAdapter, model_validator
from pydantic_core import PydanticCustomError

from .base import APIModel


@dataclass(frozen=True)
class _UnionSchema:
    operator: str

    def __get_pydantic_json_schema__(self, schema: Any, handler: Any) -> Any:
        result = handler(schema)
        if self.operator == "oneOf" and "anyOf" in result:
            result["oneOf"] = result.pop("anyOf")
        return result


class _UnionMeta(type(APIModel)):
    def __call__(cls, **values: Any) -> Any:
        # Concrete subclasses inherit the attribute, but must never dispatch again.
        adapter = cls.__dict__.get("_variant_adapter")
        if adapter is not None:
            return adapter.validate_python(values)
        return super().__call__(**values)


class UnionModel(APIModel, metaclass=_UnionMeta):
    """A common model type whose constructor selects a validated variant."""

    _variant_adapter: ClassVar[TypeAdapter[Any] | None] = None
    _variant_types: ClassVar[tuple[type["UnionModel"], ...]] = ()
    _conditional_operator: ClassVar[str] = "anyOf"
    _conditional_groups: ClassVar[tuple[tuple[str, ...], ...]] = ()

    @model_validator(mode="wrap")
    @classmethod
    def _validate_required_alternatives(cls, values: Any, handler: Any) -> Any:
        # A wrap validator also checks already-built helper instances. Pydantic's
        # default instance shortcut would otherwise bypass family invariants.
        values = cls._adapt_model_input(values)
        if cls._conditional_groups:
            if isinstance(values, BaseModel):
                supplied = {
                    field.alias or name
                    for name, field in cls.model_fields.items()
                    if hasattr(values, name) and getattr(values, name) is not None
                }
            elif isinstance(values, Mapping):
                supplied = set()
                for name, field in cls.model_fields.items():
                    wire_name = field.alias or name
                    keys = [wire_name, name]
                    if isinstance(field.validation_alias, str):
                        keys.insert(0, field.validation_alias)
                    for key in dict.fromkeys(keys):
                        if key in values:
                            if values[key] is not None:
                                supplied.add(wire_name)
                            break
            else:
                return handler(values)
            matches = sum(set(group) <= supplied for group in cls._conditional_groups)
            if matches == 0 or (cls._conditional_operator == "oneOf" and matches != 1):
                raise PydanticCustomError(
                    "conditional_required",
                    "{operator} requires {count} complete required-field alternative; matched {matches}",
                    {
                        "operator": cls._conditional_operator,
                        "count": "exactly one" if cls._conditional_operator == "oneOf" else "at least one",
                        "matches": matches,
                    },
                )
        return handler(values)

    @classmethod
    def __get_pydantic_json_schema__(cls, schema: Any, handler: Any) -> Any:
        result = handler(schema)
        if (
            cls.__dict__.get("_variant_adapter") is None
            and cls._conditional_groups
            and cls._conditional_operator == "oneOf"
        ):
            properties = result.get("properties", {})
            names = {
                field.alias or name: next(
                    (key for key in (field.serialization_alias, field.alias, name) if key in properties),
                    field.alias or name,
                )
                for name, field in cls.model_fields.items()
            }
            # Inline required groups avoid recursive references to this family.
            result["oneOf"] = [{"required": [names[key] for key in group]} for group in cls._conditional_groups]
        return result

    @classmethod
    def __get_pydantic_core_schema__(cls, source: Any, handler: Any) -> Any:
        adapter = cls.__dict__.get("_variant_adapter")
        return adapter.core_schema if adapter is not None else handler(source)


def bind_variants(
    model: type[UnionModel],
    variants: Any,
    *,
    operator: Literal["anyOf", "oneOf"] = "anyOf",
    groups: tuple[tuple[str, ...], ...] | None = None,
) -> None:
    """Bind generated subclasses before defining models that consume the parent."""
    members = get_args(variants)
    if len(members) < 2 or not all(isinstance(member, type) and issubclass(member, model) for member in members):
        raise TypeError("Every union variant must inherit from the factory model")
    if model.__dict__.get("_variant_adapter") is not None:
        raise TypeError("Variants must be bound once, before defining consumers")
    if operator not in ("anyOf", "oneOf"):
        raise ValueError("Conditional operator must be anyOf or oneOf")
    if groups is None:
        common = {name for name, field in model.model_fields.items() if field.is_required()}
        groups = tuple(
            tuple(
                field.alias or name
                for name, field in member.model_fields.items()
                if field.is_required() and name not in common
            )
            for member in members
        )
    if len(groups) != len(members) or len({frozenset(group) for group in groups}) != len(groups):
        raise ValueError("Each union variant needs a distinct required-field group")
    wire_names = {field.alias or name for name, field in model.model_fields.items()}
    if any(set(group) - wire_names for group in groups):
        raise ValueError("Conditional fields must belong to the common model")
    model._variant_types = members
    model._conditional_operator = operator
    model._conditional_groups = groups
    model._variant_adapter = TypeAdapter(
        Annotated[
            variants,
            Field(title=model.__name__, description=getdoc(model)),
            _UnionSchema(operator),
        ]
    )
    model.model_rebuild(force=True)


def union_variants(model: Any) -> tuple[type[UnionModel], ...]:
    """Return the bound variants of a factory (not its concrete subclasses)."""
    return model.__dict__.get("_variant_types", ()) if isinstance(model, type) and issubclass(model, UnionModel) else ()
