import json

import pytest
from pydantic import BaseModel, TypeAdapter, ValidationError, field_validator, model_validator
from multiconn_archicad.models.union import UnionModel, bind_variants


@pytest.mark.parametrize("operator", ["anyOf", "oneOf"])
def test_required_groups_apply_to_every_validation_path_and_schema(operator):
    from jsonschema import Draft7Validator

    class Choice(UnionModel):
        x: int | None = None
        z: int | None = None
        y: int | None = None

    class X(Choice):
        x: int
        z: int

    class Y(Choice):
        y: int

    bind_variants(Choice, X | Y, operator=operator, groups=(("x", "z"), ("y",)))

    class Request(BaseModel):
        choice: Choice

    valid = [{"x": 1, "z": 2}, {"y": 3}, {"x": 1, "y": 3}]
    invalid = [{}, {"x": 1}, {"y": "invalid"}]
    both = {"x": 1, "z": 2, "y": 3}
    (valid if operator == "anyOf" else invalid).append(both)
    for payload in valid:
        obj = Choice(**payload)
        assert obj.model_dump() == payload
        assert Choice.model_validate(obj) is obj
        assert Request(choice=obj).choice is obj
        assert Choice.model_validate_json(json.dumps(payload)).model_dump() == payload
    for payload in invalid:
        for validate in (Choice, Choice.model_validate, TypeAdapter(Choice).validate_python):
            with pytest.raises(ValidationError):
                validate(**payload) if validate is Choice else validate(payload)
        with pytest.raises(ValidationError):
            Request.model_validate({"choice": payload})
    assert Choice(x=None, y=3).model_dump() == {"y": 3}
    assert Choice(x=1, z=2, futureField=3).model_dump() == {"x": 1, "z": 2}
    assert X(x=1, z=2, futureField=3).model_dump() == {"x": 1, "z": 2}
    with pytest.raises(ValidationError):
        X(x=None, z=2, y=3)
    if operator == "oneOf":
        with pytest.raises(ValidationError):
            X(**both)
        mutated = X(x=1, z=2)
        mutated.y = 3
        for model in (Choice, X):
            with pytest.raises(ValidationError):
                TypeAdapter(model).validate_python(mutated)
        with pytest.raises(ValidationError):
            Request(choice=mutated)
    for mode in ("validation", "serialization"):
        schema = Choice.model_json_schema(mode=mode)
        assert operator in schema
        validator = Draft7Validator(schema)
        assert all(validator.is_valid(payload) for payload in valid)
        assert all(not validator.is_valid(payload) for payload in invalid)
        assert Request.model_json_schema(mode=mode)["properties"]["choice"][operator]
        helper_schema = X.model_json_schema(mode=mode)
        assert Draft7Validator(helper_schema).is_valid({"x": 1, "z": 2})
        assert Draft7Validator(helper_schema).is_valid(both) == (operator == "anyOf")


def test_wire_aliases_and_none_omission_follow_the_common_model_policy():
    from pydantic import Field

    class Choice(UnionModel):
        x: int | None = Field(default=None, alias="x-id")
        y: int | None = None

    class X(Choice):
        x: int = Field(alias="x-id")

    class Y(Choice):
        y: int

    bind_variants(Choice, X | Y, operator="oneOf", groups=(("x-id",), ("y",)))

    class Request(BaseModel):
        choice: Choice

    for payload in ({"x-id": 1, "y": None}, {"x": 1, "y": None}):
        result = Choice(**payload)
        assert isinstance(result, X)
        assert result.model_dump() == {"x-id": 1}
        assert result.model_dump(exclude_defaults=True) == {"x-id": 1}
        assert result.model_dump(by_alias=False) == {"x": 1}
        assert result.model_dump(exclude={"x"}) == {}
        assert Request(choice=result).model_dump(exclude_none=True) == {"choice": {"x-id": 1}}
        assert result.model_dump_json() == '{"x-id":1}'
    from jsonschema import Draft7Validator

    for mode in ("validation", "serialization"):
        assert Draft7Validator(Choice.model_json_schema(mode=mode, by_alias=False)).is_valid({"x": 1})
        assert not Draft7Validator(Choice.model_json_schema(mode=mode, by_alias=False)).is_valid({"x": 1, "y": 1})
    assert Choice(x=None, y=1).model_dump() == {"y": 1}
    assert Request(choice=Choice(x=None, y=1)).model_dump(exclude_none=True) == {"choice": {"y": 1}}
    with pytest.raises(ValidationError):
        Choice(**{"x-id": None})
    with pytest.raises(ValidationError):
        Choice(**{"x-id": 1, "y": 1})


def test_validation_context_strict_mode_and_no_double_initialization():
    calls = []

    class Choice(UnionModel):
        x: int | None = None
        y: int | None = None

    class X(Choice):
        x: int

        @field_validator("x")
        @classmethod
        def with_context(cls, value, info):
            return value + (info.context or {}).get("offset", 0)

        @model_validator(mode="after")
        def counted(self):
            calls.append("X")
            return self

    class Y(Choice):
        y: int

    bind_variants(Choice, X | Y)
    assert Choice(x=2).x == 2
    assert calls == ["X"]
    calls.clear()
    assert Choice.model_validate({"x": 2}, context={"offset": 4}).x == 6
    assert calls == ["X"]
    with pytest.raises(ValidationError):
        Choice.model_validate({"x": "2"}, strict=True)
    with pytest.raises(TypeError):
        bind_variants(Choice, X | Y)


def test_bound_parent_schema_preserves_variants_and_metadata_in_both_modes():
    class Choice(UnionModel):
        """Choose either coordinate."""

        x: int | None = None
        y: int | None = None

    class X(Choice):
        x: int

    class Y(Choice):
        y: int

    bind_variants(Choice, X | Y)

    class Request(BaseModel):
        choice: Choice

    for mode in ("validation", "serialization"):
        schema = Choice.model_json_schema(mode=mode)
        assert schema["title"] == "Choice"
        assert schema["description"] == "Choose either coordinate."
        assert schema == TypeAdapter(Choice).json_schema(mode=mode)
        assert len(schema["anyOf"]) == 2
        assert schema["$defs"]["X"]["required"] == ["x"]
        assert schema["$defs"]["Y"]["required"] == ["y"]
        nested = Request.model_json_schema(mode=mode)
        assert nested["properties"]["choice"]["anyOf"]
        assert nested["$defs"]["X"]["properties"]["x"]["type"] == "integer"

    obj = Choice.model_validate_json('{"x":2}')
    assert type(obj) is X
    assert Choice.model_validate(obj) is obj
    assert Request(choice=obj).choice is obj
    assert obj.model_dump_json() == '{"x":2}'
    with pytest.raises(TypeError):
        bind_variants(Choice, int | str)
