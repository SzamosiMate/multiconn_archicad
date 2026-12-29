import importlib
from typing import Annotated, TypeAlias
from uuid import UUID

import pytest
from pydantic import Field, TypeAdapter, ValidationError

cleaner = importlib.import_module("code_generation.tapir.model_generators.03_model_cleaner")
pytestmark = pytest.mark.unit


@pytest.mark.parametrize("base", ["Enum", "IntEnum"])
def test_numeric_and_string_enums_remain_importable_after_cleaning_and_splitting(base):
    splitter = importlib.import_module("code_generation.tapir.model_generators.04_split_models")
    source = f"from enum import {base}\n\nclass Example({base}):\n    VALUE = 45\n"
    cleaned = cleaner.assemble_final_file(source)
    namespace = {}
    exec(cleaned, namespace)
    assert namespace["Example"](45).value == 45

    split = splitter.remove_unused_imports(
        "\n".join(splitter.get_header_lines()) + f"\n\nclass Example({base}):\n    VALUE = 45\n"
    )
    namespace = {}
    exec(split, namespace)
    assert namespace["Example"](45).value == 45


@pytest.mark.parametrize("annotated", [False, True])
@pytest.mark.parametrize("nullable", [False, True])
@pytest.mark.parametrize(
    "arguments",
    [
        'pattern="uuid"',
        'pattern="uuid", description="Azonosító"',
        'description="Azonosító", pattern="uuid"',
        'description="Azonosító", pattern="uuid", title="Identifier"',
        '\n        description="Azonosító",\n        pattern="uuid",\n    ',
    ],
)
def test_uuid_pattern_removal_preserves_descriptions_and_string_constraints(annotated, nullable, arguments):
    annotation = "UUID | None" if nullable else "UUID"
    declaration = (
        f"guid: Annotated[{annotation}, Field({arguments})]"
        if annotated
        else f"guid: {annotation} = Field({arguments})"
    )
    source = f"""from typing import Annotated
from uuid import UUID
from pydantic import BaseModel, Field

class Example(BaseModel):
    {declaration}
    date: str = Field(pattern=r"^[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}$")
"""
    cleaned = cleaner.remove_guid_pattern(source)
    namespace = {}
    exec(cleaned, namespace)
    model = namespace["Example"]
    model.model_rebuild(_types_namespace=namespace)
    identifier = "12345678-1234-1234-1234-123456789abc"
    instance = model(guid=identifier, date="2026-10-15")
    assert instance.guid == UUID(identifier)
    if nullable:
        assert model(guid=None, date="2026-10-15").guid is None
    if "description" in arguments:
        assert model.model_fields["guid"].description == "Azonosító"
    with pytest.raises(ValidationError):
        model(guid=identifier, date="invalid")
    with pytest.raises(ValidationError):
        model(guid="invalid", date="2026-10-15")
    assert cleaner.remove_guid_pattern(cleaned) == cleaned


def test_uuid_without_pattern_does_not_remove_a_later_string_pattern():
    source = """class Example:
    guid: Annotated[UUID, Field(description="Identifier")]
    date: Annotated[str, Field(pattern="date", description="Date")]
"""
    assert cleaner.remove_guid_pattern(source) == source


def test_uuid_root_with_only_a_pattern_remains_a_runtime_class():
    source = 'class Guid(RootModel[UUID]):\n    root: UUID = Field(pattern="uuid")\n'
    assert cleaner.fix_root_model_unions_to_type_alias(source).strip() == "Guid: TypeAlias = UUID"


def test_uuid_alias_pattern_is_removed_without_weakening_string_alias():
    source = """Identifier: TypeAlias = Annotated[UUID, Field(pattern="uuid", description="Identifier")]
Date: TypeAlias = Annotated[str, Field(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")]
"""
    cleaned = cleaner.remove_guid_pattern(source)
    namespace = {"UUID": UUID, "Annotated": Annotated, "Field": Field, "TypeAlias": TypeAlias}
    exec(cleaned, namespace)
    identifier = "12345678-1234-1234-1234-123456789abc"
    assert TypeAdapter(namespace["Identifier"]).validate_python(identifier) == UUID(identifier)
    with pytest.raises(ValidationError):
        TypeAdapter(namespace["Identifier"]).validate_python("invalid")
    with pytest.raises(ValidationError):
        TypeAdapter(namespace["Date"]).validate_python("invalid")


def test_nonempty_record_rejects_omitted_values_but_accepts_false(monkeypatch, tmp_path):
    schema = tmp_path / "schema.json"
    schema.write_text(
        '{"$defs":{"Change":{"type":"object","minProperties":1,"additionalProperties":false,'
        '"properties":{"enabled":{"type":"boolean"}}}}}'
    )
    monkeypatch.setattr(cleaner.tapir_paths, "MASTER_SCHEMA_OUTPUT", schema)
    source = "class Change(APIModel):\n    enabled: bool | None = None\n"
    splitter = importlib.import_module("code_generation.tapir.model_generators.04_split_models")
    cleaned = cleaner.restore_nonempty_records(source)
    split = splitter.remove_unused_imports("\n".join(splitter.get_header_lines()) + "\n\n" + cleaned)
    for code in (cleaner.assemble_final_file(cleaned), split):
        namespace = {}
        exec(code, namespace)
        change = namespace["Change"]
        with pytest.raises(ValidationError, match="At least one field"):
            change()
        with pytest.raises(ValidationError, match="At least one field"):
            change(enabled=None)
        assert change(enabled=False).enabled is False


def test_empty_measure_type_is_read_as_default():
    source = "from enum import Enum\n\nclass PropertyMeasureType(Enum):\n    DEFAULT = 'Default'\n    AREA = 'Area'\n"
    namespace = {}
    exec(cleaner.assemble_final_file(cleaner.accept_empty_measure_type(source)), namespace)
    measure_type = namespace["PropertyMeasureType"]
    assert measure_type("") is measure_type.DEFAULT
    assert measure_type("Area") is measure_type.AREA
    with pytest.raises(ValueError):
        measure_type("PenIndex")


@pytest.mark.parametrize("name", ["PropertyMeasureType", "Renamed"])
def test_measure_type_step_fails_when_the_schema_changes(name):
    with pytest.raises(ValueError, match="Review the empty measure type"):
        cleaner.accept_empty_measure_type(f"class {name}(Enum):\n    AREA = 'Area'\n")
