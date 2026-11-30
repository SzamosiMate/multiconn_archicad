from copy import deepcopy
import ast
import importlib
import json
from pathlib import Path
import subprocess
import sys
import types

from datamodel_code_generator import DataModelType, InputFileType, generate
from datamodel_code_generator.format import Formatter
import pytest
from pydantic import BaseModel, TypeAdapter, ValidationError

from code_generation.shared.conditional_models import (
    CONDITIONAL_OBJECT_MODELS,
    conditional_object_contract,
    conditional_object_families,
    prepare_model_schema,
)

cleaner = importlib.import_module("code_generation.tapir.model_generators.03_model_cleaner")
POLICY = {"RoofLevel": CONDITIONAL_OBJECT_MODELS["RoofLevel"]}


def _schema(form):
    common = {
        "type": "object",
        "properties": {
            "levelHeight": {"type": "number"},
            "levelAngle": {"type": "number", "exclusiveMinimum": 0},
            "height": {"type": "number"},
            "angle": {"type": "number", "exclusiveMinimum": 0},
            "note": {"type": ["string", "null"]},
        },
        "additionalProperties": False,
    }
    if form == "inline":
        definition = {
            **common,
            "anyOf": [{"required": ["levelHeight", "levelAngle"]}, {"required": ["height", "angle"]}],
        }
        definitions = {"RoofLevel": definition}
    else:
        definitions = {
            # Deliberately different upstream names and branch ordering.
            "NewHeightRecord": {**deepcopy(common), "required": ["height", "angle"]},
            "NewLevelRecord": {**deepcopy(common), "required": ["levelHeight", "levelAngle"]},
            "RoofLevel": {"anyOf": [{"$ref": "#/$defs/NewHeightRecord"}, {"$ref": "#/$defs/NewLevelRecord"}]},
        }
    return {"$defs": definitions}


def _generate(schema, tmp_path, monkeypatch, policy=POLICY):
    master = tmp_path / "master.json"
    master.write_text(json.dumps(schema), encoding="utf-8")
    monkeypatch.setattr(cleaner.tapir_paths, "MASTER_SCHEMA_OUTPUT", master)
    output = tmp_path / "generated.py"
    generate(
        json.dumps(prepare_model_schema(schema, pydantic=True, policies=policy)),
        input_file_type=InputFileType.JsonSchema,
        output=output,
        output_model_type=DataModelType.PydanticV2BaseModel,
        base_class="multiconn_archicad.models.base.APIModel",
        use_union_operator=True,
        use_double_quotes=True,
        field_constraints=True,
        use_annotated=False,
        collapse_root_models=True,
        skip_root_model=True,
        disable_timestamp=True,
        formatters=[Formatter.BLACK, Formatter.ISORT],
    )
    source = cleaner.configure_conditional_objects(output.read_text(encoding="utf-8"), policies=policy)
    source = cleaner.remove_redundant_model_configs(source)
    source = cleaner.assemble_final_file(source)
    module = types.ModuleType("test_conditional_generated")
    monkeypatch.setitem(sys.modules, module.__name__, module)
    exec(compile(source, str(output), "exec"), module.__dict__)
    for item in list(module.__dict__.values()):
        if isinstance(item, type) and issubclass(item, BaseModel):
            item.model_rebuild(_types_namespace=module.__dict__)
    return module


@pytest.mark.parametrize("form", ["inline", "references"])
def test_construction_validation_and_schema_survive_upstream_branch_naming(form, tmp_path, monkeypatch):
    source = _schema(form)
    original = deepcopy(source)
    module = _generate(source, tmp_path, monkeypatch)
    assert source == original
    model = module.RoofLevel
    for payload in (
        {"levelHeight": 0, "levelAngle": 0.5},
        {"height": 3, "angle": 0.5},
        {"levelHeight": 3, "levelAngle": 0.5, "height": 4, "angle": 0.7},
    ):
        result = model(**payload)
        assert isinstance(result, model)
        assert type(result) is not model
        assert result.model_dump(exclude_none=True) == payload
    for payload in (
        {},
        {"height": 3},
        {"levelHeight": 3, "angle": 0.5},
        {"height": 3, "angle": 0},
        {"height": 3, "angle": None},
    ):
        with pytest.raises(ValidationError):
            model(**payload)
    assert model(height=3, angle=0.5, note=None).note is None
    from collections import UserDict

    with pytest.raises(ValidationError):
        model.model_validate(UserDict({"height": 3}))

    # Already published helper instances also work inside consuming request fields.
    branch = module.RoofLevelWithHeight(height=3, angle=0.5)
    assert issubclass(module.RoofLevelWithHeight, model)
    assert isinstance(branch, model)
    assert TypeAdapter(model).validate_python(branch) is branch
    branch_schema = module.RoofLevelWithHeight.model_json_schema()
    assert set(branch_schema["required"]) == {"height", "angle"}
    assert "anyOf" not in branch_schema
    with pytest.raises(ValidationError):
        module.RoofLevelWithHeight(height=3)
    with pytest.raises(ValidationError):
        module.RoofLevelWithHeight(levelHeight=3, levelAngle=0.5)
    assert TypeAdapter(list[model]).validate_python([branch])[0].height == 3

    generated_schema = model.model_json_schema()
    assert {branch["$ref"].split("/")[-1] for branch in generated_schema["anyOf"]} == set(POLICY["RoofLevel"])
    height_schema = generated_schema["$defs"]["RoofLevelWithHeight"]
    assert set(height_schema["required"]) == {"height", "angle"}
    assert height_schema["properties"]["angle"]["exclusiveMinimum"] == 0
    assert model(height=3, angle=0.5, levelHeight=None).model_dump() == {"height": 3, "angle": 0.5}

    class Request(BaseModel):
        level: model

    assert isinstance(Request.model_validate({"level": {"height": 3, "angle": 0.5}}).level, module.RoofLevelWithHeight)


def test_adapter_variants_follow_new_schema_alternatives(tmp_path, monkeypatch):
    schema = _schema("inline")
    schema["$defs"]["RoofLevel"]["anyOf"].append({"required": ["height", "levelAngle"]})
    model = _generate(schema, tmp_path, monkeypatch).RoofLevel
    assert model(height=3, levelAngle=0.5).height == 3
    assert len(model.model_json_schema()["anyOf"]) == 3


@pytest.mark.parametrize("form", ["inline", "references"])
def test_exclusive_generated_constructors_keep_oneof_and_ignore_extra_fields(form, tmp_path, monkeypatch):
    from jsonschema import Draft7Validator

    schema = _schema(form)
    root = schema["$defs"]["RoofLevel"]
    root["oneOf"] = root.pop("anyOf")
    module = _generate(schema, tmp_path, monkeypatch)
    model = module.RoofLevel
    assert model(height=3, angle=0.5).height == 3
    assert model(height=3, angle=0.5, levelHeight=1).levelHeight == 1
    assert model(levelHeight=None, height=3, angle=0.5).model_dump() == {"height": 3, "angle": 0.5}
    for payload in ({"height": 3, "angle": 0.5, "levelHeight": 1, "levelAngle": 0.7},):
        with pytest.raises(ValidationError):
            model(**payload)
        with pytest.raises(ValidationError):
            module.RoofLevelWithHeight(**payload)
        for mode in ("validation", "serialization"):
            output = model.model_json_schema(mode=mode)
            assert "oneOf" in output
            assert not Draft7Validator(output).is_valid(payload)
    for constructor in (model, module.RoofLevelWithHeight):
        assert constructor(height=3, angle=0.5, futureField=1).model_dump() == {"height": 3, "angle": 0.5}


@pytest.mark.parametrize("property_name", ["description", "title", "examples"])
def test_annotation_names_are_real_properties_when_comparing_branches(property_name):
    schema = _schema("references")
    for name in ("NewHeightRecord", "NewLevelRecord"):
        schema["$defs"][name]["properties"][property_name] = {"type": "string"}
    schema["$defs"]["NewHeightRecord"]["properties"][property_name]["type"] = "integer"
    with pytest.raises(ValueError, match="differ beyond required"):
        conditional_object_contract(schema["$defs"], "RoofLevel")


def test_discovery_is_structural_and_names_nested_records_without_mutating_source(tmp_path, monkeypatch):
    schema = _schema("inline")
    record = schema["$defs"].pop("RoofLevel")
    schema["$defs"]["Request"] = {"type": "object", "properties": {"record": record}, "required": ["record"]}
    original = deepcopy(schema)
    families = conditional_object_families(schema)
    assert set(families) == {"RequestRecord"}
    assert families["RequestRecord"].path == ("Request", "properties", "record")
    module = _generate(schema, tmp_path, monkeypatch, policy=None)
    result = module.Request(record={"height": 3, "angle": 0.5})
    assert isinstance(result.record, module.RequestRecord)
    assert result.record.height == 3
    with pytest.raises(ValidationError):
        module.Request(record={})
    assert schema == original


def test_property_values_keep_common_ids_and_support_both_constructors(tmp_path, monkeypatch):
    schema = {
        "$defs": {
            "ElementPropertyValue": {
                "type": "object",
                "properties": {
                    "elementId": {"type": "string"},
                    "propertyId": {"type": "string"},
                    "propertyValue": {"type": "string"},
                    "valueStatus": {"type": "string", "enum": ["Value", "Default", "UserUndefined"]},
                },
                "required": ["elementId", "propertyId"],
                "anyOf": [{"required": ["propertyValue"]}, {"required": ["valueStatus"]}],
            }
        }
    }
    module = _generate(
        schema, tmp_path, monkeypatch, {"ElementPropertyValue": CONDITIONAL_OBJECT_MODELS["ElementPropertyValue"]}
    )
    model = module.ElementPropertyValue
    assert issubclass(module.ElementPropertyValueWithValue, model)
    assert issubclass(module.ElementPropertyValueWithStatus, model)
    ids = {"elementId": "element", "propertyId": "property"}
    assert model(**ids, propertyValue="text").propertyValue == "text"
    assert model(**ids, valueStatus="Default").valueStatus.value == "Default"
    assert model(**ids, propertyValue="text", valueStatus="Value").propertyValue == "text"
    for payload in (ids, {"propertyValue": "text"}, {**ids, "propertyValue": None}, {**ids, "valueStatus": "invalid"}):
        with pytest.raises(ValidationError):
            model(**payload)
    for branch in model.model_json_schema()["$defs"].values():
        if "properties" in branch and "elementId" in branch["properties"]:
            assert {"elementId", "propertyId"} <= set(branch["required"])


def test_typed_dict_projection_preserves_union_and_published_names():
    schema = _schema("references")
    projected = prepare_model_schema(schema, pydantic=False, policies=POLICY)
    assert projected["$defs"]["RoofLevel"] == schema["$defs"]["RoofLevel"]
    for helper in POLICY["RoofLevel"]:
        assert helper in projected["$defs"]


@pytest.mark.parametrize("change", ["constraints", "both_operators", "helper_conflict"])
def test_incompatible_contract_changes_fail_loudly(change):
    schema = _schema("references")
    if change == "constraints":
        schema["$defs"]["NewHeightRecord"]["properties"]["angle"]["minimum"] = 10
    elif change == "both_operators":
        schema["$defs"]["RoofLevel"]["oneOf"] = deepcopy(schema["$defs"]["RoofLevel"]["anyOf"])
    else:
        schema["$defs"]["RoofLevelWithHeight"] = {"type": "object"}
    with pytest.raises(ValueError):
        prepare_model_schema(schema, pydantic=True, policies=POLICY)


@pytest.mark.parametrize("filename", ["tapir_master_schema.json", "tapir_unpatched_schema.json"])
def test_both_real_schema_forms_resolve_without_patch_helper_metadata(filename):
    root = Path(__file__).resolve().parents[2]
    schema = json.loads((root / "code_generation/tapir/schema" / filename).read_text(encoding="utf-8"))
    projected = prepare_model_schema(schema, pydantic=True)
    for name in CONDITIONAL_OBJECT_MODELS:
        assert "anyOf" not in projected["$defs"][name]
    contract = conditional_object_contract(schema["$defs"], "ElementPropertyValue")
    assert set(contract.schema["required"]) == {"elementId", "propertyId"}
    assert {frozenset(group) for group in contract.groups} == {frozenset(["propertyValue"]), frozenset(["valueStatus"])}


def test_current_generated_public_constructors_accept_published_helpers():
    from multiconn_archicad.models.tapir.types import (
        ElementId,
        ElementPropertyValue,
        ElementPropertyValueWithValue,
        Level,
        PropertyId,
        PropertyValue,
        RoofLevel,
        RoofLevelWithHeight,
    )

    assert Level is RoofLevel
    assert issubclass(RoofLevel, BaseModel)
    assert issubclass(RoofLevelWithHeight, RoofLevel)
    assert issubclass(ElementPropertyValueWithValue, ElementPropertyValue)
    assert RoofLevel(levelHeight=3, levelAngle=0.5).levelHeight == 3
    legacy_roof = RoofLevelWithHeight(height=3, angle=0.5, levelHeight=None)
    assert TypeAdapter(list[RoofLevel]).validate_python([legacy_roof])[0].height == 3
    ids = {
        "elementId": ElementId(guid="12345678-1234-1234-1234-123456789abc"),
        "propertyId": PropertyId(guid="22345678-1234-1234-1234-123456789abc"),
    }
    ids["propertyValue"] = PropertyValue(value="example")
    legacy_property = ElementPropertyValueWithValue(**ids, valueStatus=None)
    assert (
        TypeAdapter(list[ElementPropertyValue]).validate_python([legacy_property])[0].propertyValue.value == "example"
    )
    ids.pop("propertyValue")
    result = ElementPropertyValue(**ids, valueStatus="Default")
    payload = result.model_dump(mode="json", exclude_defaults=True)
    assert "propertyValue" not in payload
    with pytest.raises(ValidationError):
        ElementPropertyValue(**ids)
    assert ElementPropertyValue(**ids, valueStatus="Default", propertyValue=None).propertyValue is None

    from jsonschema import Draft7Validator

    roof_schema = Draft7Validator(RoofLevel.model_json_schema())
    assert roof_schema.is_valid({"height": 3, "angle": 0.5})
    assert not roof_schema.is_valid({"height": 3})
    assert not roof_schema.is_valid({"height": 3, "angle": None})
    property_schema = Draft7Validator(ElementPropertyValue.model_json_schema())
    assert property_schema.is_valid(payload)
    assert not property_schema.is_valid({key: value for key, value in payload.items() if key != "valueStatus"})


@pytest.mark.parametrize("name", list(CONDITIONAL_OBJECT_MODELS))
def test_every_published_family_preserves_branches_and_wire_contract(name):
    from jsonschema import Draft7Validator
    from pydantic import create_model
    from multiconn_archicad.models.tapir import types as public, commands

    root = Path(__file__).resolve().parents[2]
    source = json.loads((root / "code_generation/tapir/schema/tapir_master_schema.json").read_text())
    family = conditional_object_families(source)[name]
    model = getattr(public, name)
    assert isinstance(model, type) and issubclass(model, BaseModel)
    assert "__init__" not in vars(model)  # Type-only overloads must not replace runtime construction.
    if name.endswith("Parameters"):
        assert getattr(commands, name) is model
    point = {"x": 0, "y": 0}
    polygon = [point, {"x": 1, "y": 0}, {"x": 0, "y": 1}]
    identifier = {"guid": "12345678-1234-1234-1234-123456789abc"}
    values = {
        "windowType": "FloorPlan",
        "databaseId": identifier,
        "curveMember": {},
        "surfaceMember": {},
        "segmentedSurfaceMembers": [{}],
        "elementId": identifier,
        "propertyId": identifier,
        "propertyValue": {"value": "text"},
        "valueStatus": "Default",
        "modelViewOptionId": identifier,
        "name": "Example",
        "polygonOutline": polygon,
        "polygonCoordinates": polygon,
        "index": 1,
        "unId": "id",
        "path": "file",
        "scripts": {"master": ""},
        "deleteScripts": ["master"],
        "levelHeight": 1,
        "levelAngle": 0.5,
        "height": 1,
        "angle": 0.5,
        "perspective": {
            "cameraPosition": {**point, "z": 0},
            "targetPosition": {**point, "z": 0},
            "distance": 1,
            "azimuth": 0,
            "viewCone": 60,
            "rollAngle": 0,
            "isTwoPointPersp": False,
        },
        "axonometry": {"azimuth": 0},
        "combinationId": identifier,
        "renovationFilterId": identifier,
        "coordinate": {**point, "z": 0},
        "text": "text",
        "runs": [{"text": "text"}],
        "fontIndex": 1,
        "fontName": "Arial",
    }
    # Compare the generated representation to the independent saved wire schema.
    node = source["$defs"]
    for part in family.path:
        node = node[part]
    wire_validator = Draft7Validator({**node, "$defs": source["$defs"]})
    request = create_model("ConditionalRequest", item=(model, ...))
    common = {key: values[key] for key in family.contract.schema["required"]}
    for helper_name, group in family.variants.items():
        helper = getattr(public, helper_name)
        assert issubclass(helper, model)
        payload = {**common, **{key: values[key] for key in group}}
        wire_validator.validate(payload)
        for obj in (model(**payload), helper(**payload), model.model_validate_json(json.dumps(payload))):
            assert isinstance(obj, helper)
            wire_validator.validate(obj.model_dump(mode="json", exclude_defaults=True))
            assert TypeAdapter(model).validate_python(obj) is obj
            assert request(item=obj).item is obj
        for key in common:
            with pytest.raises(ValidationError):
                model(**{k: v for k, v in payload.items() if k != key})
    combined = {**common, **{key: values[key] for group in family.contract.groups for key in group}}
    if family.contract.operator == "oneOf":
        assert not wire_validator.is_valid(combined)
        with pytest.raises(ValidationError):
            model(**combined)
        for helper_name in family.variants:
            with pytest.raises(ValidationError):
                getattr(public, helper_name)(**combined)
    else:
        wire_validator.validate(model(**combined).model_dump(mode="json", exclude_defaults=True))
    with pytest.raises(ValidationError):
        model(**common)
    helper_name, group = next(iter(family.variants.items()))
    payload = {**common, **{key: values[key] for key in group}}
    expected = model(**payload).model_dump(mode="json", exclude_defaults=True)
    assert model(**payload, futureField=1).model_dump(mode="json", exclude_defaults=True) == expected
    assert (
        getattr(public, helper_name)(**payload, futureField=1).model_dump(mode="json", exclude_defaults=True)
        == expected
    )
    assert request(item={**payload, "futureField": 1}).item.model_dump(mode="json", exclude_defaults=True) == expected
    assert model.model_config["extra"] == "ignore"
    for mode in ("validation", "serialization"):
        generated = model.model_json_schema(mode=mode)
        assert family.contract.operator in generated
        assert Draft7Validator(generated).is_valid(combined) == (family.contract.operator == "anyOf")


def test_existing_generated_consumers_validate_nested_conditional_families():
    from multiconn_archicad.models.tapir.commands import CreateTextsParameters, GetModelViewOptionDetailsParameters

    with pytest.raises(ValidationError):
        GetModelViewOptionDetailsParameters(
            modelViewOptions=[
                {
                    "modelViewOptionId": {"guid": "12345678-1234-1234-1234-123456789abc"},
                    "name": "Example",
                }
            ]
        )
    with pytest.raises(ValidationError):
        CreateTextsParameters(textsData=[{"coordinate": {"x": 0, "y": 0, "z": 0}}])


@pytest.mark.parametrize(
    "relative_path",
    [
        "code_generation/tapir/temp_models/base_models.py",
        "src/multiconn_archicad/models/tapir/types.py",
    ],
)
def test_generated_families_stay_together_before_consumers(relative_path):
    root = Path(__file__).resolve().parents[2]
    schema = json.loads((root / "code_generation/tapir/schema/tapir_master_schema.json").read_text())
    nodes = ast.parse((root / relative_path).read_text(encoding="utf-8")).body
    classes = {node.name: index for index, node in enumerate(nodes) if isinstance(node, ast.ClassDef)}
    bindings = {
        node.value.args[0].id: index
        for index, node in enumerate(nodes)
        if isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Call)
        and isinstance(node.value.func, ast.Name)
        and node.value.func.id == "bind_variants"
    }
    for name, family in conditional_object_families(schema).items():
        names = [name, *family.variants]
        positions = [classes[item] for item in names] + [bindings[name]]
        assert positions == list(range(positions[0], positions[0] + len(positions))), name
        # A valid Python forward reference can silently capture an unbound parent,
        # so check consumers as well as the family's internal definition order.
        for index, node in enumerate(nodes):
            if index in positions:
                continue
            if any(isinstance(child, ast.Name) and child.id in names for child in ast.walk(node)):
                assert index > bindings[name], (relative_path, name, node.lineno)


def test_public_variants_satisfy_base_annotations_with_mypy(tmp_path):
    valid = tmp_path / "valid_variants.py"
    valid.write_text(
        """from multiconn_archicad.models.tapir.types import (
    RoofLevel, RoofLevelWithHeight, RoofLevelWithLevelHeight,
    ElementPropertyValue, ElementPropertyValueWithValue, ElementPropertyValueWithStatus,
)

from typing import assert_type

assert_type(RoofLevel(height=3, angle=0.5), RoofLevel)
assert_type(RoofLevelWithHeight(height=3, angle=0.5), RoofLevelWithHeight)

def accept_roof(value: RoofLevel) -> None: pass
def accept_property(value: ElementPropertyValue) -> None: pass

def height_variant(value: RoofLevelWithHeight) -> float:
    accept_roof(value)
    return value.height

def level_variant(value: RoofLevelWithLevelHeight) -> float:
    accept_roof(value)
    return value.levelHeight

def property_variant(value: ElementPropertyValueWithValue) -> str:
    accept_property(value)
    return value.propertyValue.value

def status_variant(value: ElementPropertyValueWithStatus) -> None:
    accept_property(value)
""",
        encoding="utf-8",
    )
    invalid = tmp_path / "invalid_variant.py"
    invalid.write_text(
        """from multiconn_archicad.models.tapir.types import RoofLevel, ElementPropertyValue
def accept_roof(value: RoofLevel) -> None: pass
def wrong(value: ElementPropertyValue) -> None:
    accept_roof(value)
""",
        encoding="utf-8",
    )
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "mypy",
            "--follow-imports=silent",
            "--ignore-missing-imports",
            "--no-incremental",
            "--cache-dir",
            str(tmp_path / "mypy-cache"),
            str(valid),
            str(invalid),
        ],
        cwd=Path(__file__).resolve().parents[2],
        capture_output=True,
        text=True,
        timeout=90,
    )
    output = result.stdout + result.stderr
    assert result.returncode == 1, output
    assert "valid_variants.py:" not in output, output
    assert "invalid_variant.py:" in output and "[arg-type]" in output, output
    assert "Found 1 error" in output, output


def test_all_public_constructor_overloads_with_mypy(tmp_path):
    from itertools import combinations
    import re

    root = Path(__file__).resolve().parents[2]
    schema = json.loads((root / "code_generation/tapir/schema/tapir_master_schema.json").read_text())
    valid = [
        "from typing import assert_type",
        "from multiconn_archicad.models.tapir import types as t",
        "from multiconn_archicad.models.tapir import commands as c",
    ]
    invalid = [valid[1]]
    for name, family in conditional_object_families(schema).items():
        common = family.contract.schema["required"]
        helpers = list(family.variants.items())
        for helper, group in helpers:
            args = ", ".join(f"{key}=sample.{key}" for key in [*common, *group])
            valid.extend(
                [
                    f"def valid_{helper}(sample: t.{helper}) -> None:",
                    f"    assert_type(t.{name}({args}), t.{name})",
                    f"    t.{name}({args}, futureField=True)",
                    f"    assert_type(t.{helper}({args}), t.{helper})",
                ]
            )
            if name.endswith("Parameters"):
                valid.append(f"    assert_type(c.{name}({args}), t.{name})")
            common_args = ", ".join(f"{key}=sample.{key}" for key in common)
            invalid.extend(
                [
                    f"def invalid_{helper}(sample: t.{helper}) -> None:",
                    f"    t.{helper}({common_args})  # expected error",
                ]
            )
        first = helpers[0][0]
        common_args = ", ".join(f"{key}=sample.{key}" for key in common)
        invalid.extend(
            [
                f"def missing_group_{name}(sample: t.{first}) -> None:",
                f"    t.{name}({common_args})  # expected error",
            ]
        )
        for index, ((first, first_group), (second, second_group)) in enumerate(combinations(helpers, 2)):
            args = [*(f"{key}=a.{key}" for key in [*common, *first_group]), *(f"{key}=b.{key}" for key in second_group)]
            destination = invalid if family.contract.operator == "oneOf" else valid
            destination.extend(
                [
                    f"def combined_{name}_{index}(a: t.{first}, b: t.{second}) -> None:",
                    f"    t.{name}({', '.join(args)})" + ("  # expected error" if destination is invalid else ""),
                ]
            )
    valid.extend(
        [
            "t.LibraryPartIdentifier(index=1, name=None, futureField=True)",
            "t.RoofLevel(height=3, angle=.5, levelHeight=1)",
            "t.RoofLevel(height=3, angle=.5, levelHeight=None)",
            "assert_type(t.Level(height=3, angle=.5), t.RoofLevel)",
        ]
    )
    invalid.extend(
        [
            "t.RoofLevel(height=3)  # expected error",
            "t.RoofLevel(height=3, levelAngle=.5)  # expected error",
            "t.LibraryPartIdentifier(index='wrong')  # expected error",
        ]
    )
    valid_path, invalid_path = tmp_path / "overloads_valid.py", tmp_path / "overloads_invalid.py"
    valid_path.write_text("\n".join(valid), encoding="utf-8")
    invalid_path.write_text("\n".join(invalid), encoding="utf-8")
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "mypy",
            "--follow-imports=silent",
            "--ignore-missing-imports",
            "--no-incremental",
            "--cache-dir",
            str(tmp_path / "cache"),
            str(valid_path),
            str(invalid_path),
        ],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=90,
    )
    output = result.stdout + result.stderr
    assert result.returncode == 1, output
    assert "overloads_valid.py:" not in output, output
    errors = [int(line) for line in re.findall(r"overloads_invalid\.py:(\d+): error:", output)]
    expected = {index + 1 for index, line in enumerate(invalid) if "# expected error" in line}
    assert set(errors) == expected, output


def test_constructor_overloads_preserve_python_aliases_and_optional_defaults(tmp_path, monkeypatch):
    policy = {"Selector": {"ById": ("external-id",), "ByName": ("name",)}}
    schema = {
        "$defs": {
            "Selector": {
                "type": "object",
                "properties": {
                    "external-id": {"type": "integer"},
                    "name": {"type": "string"},
                    "tags": {"type": "array", "items": {"type": "string"}, "default": []},
                },
                "oneOf": [{"required": ["external-id"]}, {"required": ["name"]}],
            }
        }
    }
    module = _generate(schema, tmp_path, monkeypatch, policy)
    result = module.Selector(external_id=1, futureField=True)
    assert result.model_dump() == {"external-id": 1, "tags": []}
    output = tmp_path / "generated.py"
    source = cleaner.configure_conditional_objects(output.read_text(encoding="utf-8"), policies=policy)
    output.write_text(cleaner.assemble_final_file(source), encoding="utf-8")
    usage = tmp_path / "usage.py"
    usage.write_text(
        "from generated import Selector\n"
        "Selector(external_id=1)\n"
        "Selector(name='Door', external_id=None, tags=['a'], futureField=True)\n"
        "Selector()  # invalid\n"
        "Selector(external_id=1, name='Door')  # invalid\n",
        encoding="utf-8",
    )
    check = subprocess.run(
        [
            sys.executable,
            "-m",
            "mypy",
            "--follow-imports=silent",
            "--ignore-missing-imports",
            "--no-incremental",
            "--cache-dir",
            str(tmp_path / "cache"),
            str(usage),
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=90,
    )
    text = check.stdout + check.stderr
    assert check.returncode == 1, text
    assert "usage.py:4: error:" in text and "usage.py:5: error:" in text, text
    assert "Found 2 errors" in text, text
