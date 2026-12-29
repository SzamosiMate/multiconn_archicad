"""Projection derivation and separate full/projected methods survive regeneration."""

import ast
import json
from importlib import import_module
from pathlib import Path
import subprocess
import sys
from typing import NotRequired, TypedDict, get_type_hints

import pytest
from pydantic import Field, ValidationError

from code_generation.tapir.element_details import projected_element_details
from code_generation.unified.api_generator.shipped_signatures import extract_signatures
from multiconn_archicad.models.base import APIModel
from multiconn_archicad.dicts.tapir.types import ProjectedDetailsOfElement as ProjectedDetailsDict
from multiconn_archicad.models.tapir.types import DetailsOfElement, ProjectedDetailsOfElement


generator = import_module("code_generation.unified.api_generator.02_generate_method_code")
COMMAND = {"name": "GetDetailsOfElements", "source": "tapir", "description": "Read selected element details."}


def test_projection_derives_constraints_and_does_not_mutate_full_model():
    source = '''class DetailsOfElement(APIModel):
    """Full details."""
    layerIndex: float = Field(..., gt=0, description="Layer")
    id: str
'''
    projected = projected_element_details(source)
    scope = {"APIModel": APIModel, "Field": Field}
    exec(source + "\n\n" + projected, scope)
    full, partial = scope["DetailsOfElement"], scope["ProjectedDetailsOfElement"]
    assert partial().model_fields_set == set()
    assert partial(layerIndex=50).layerIndex == 50
    assert partial.model_fields["layerIndex"].description == "Layer"
    with pytest.raises(ValidationError):
        partial(layerIndex=0)
    assert partial(layerIndex=None).layerIndex is None
    with pytest.raises(ValidationError):
        full(layerIndex=50)


def test_generated_projection_has_matching_fields_and_optional_typed_dict_keys():
    source = '''class DetailsOfElement(TypedDict):
    """Full details."""
    layerIndex: float
    id: NotRequired[str]
'''
    scope = {"TypedDict": TypedDict, "NotRequired": NotRequired}
    exec(projected_element_details(source, typed_dict=True), scope)
    partial = scope["ProjectedDetailsOfElement"]
    assert not partial.__required_keys__
    assert partial.__optional_keys__ == {"layerIndex", "id"}
    assert get_type_hints(partial, include_extras=True) == {"layerIndex": NotRequired[float], "id": NotRequired[str]}

    assert set(DetailsOfElement.model_fields) == set(ProjectedDetailsOfElement.model_fields)
    assert DetailsOfElement.model_fields["layerIndex"].is_required()
    assert all(not field.is_required() for field in ProjectedDetailsOfElement.model_fields.values())
    assert not ProjectedDetailsDict.__required_keys__
    assert ProjectedDetailsDict.__optional_keys__ == set(DetailsOfElement.model_fields)
    assert ProjectedDetailsOfElement().layerIndex is None
    assert ProjectedDetailsOfElement(layerIndex=None).layerIndex is None


def test_nullable_collection_items_do_not_make_the_attribute_optional():
    projected = projected_element_details('''class DetailsOfElement(APIModel):
    """Full details."""
    values: list[str | None]
''')
    field = next(node for node in ast.parse(projected).body[0].body if isinstance(node, ast.AnnAssign))
    assert ast.unparse(field.annotation) == "list[str | None] | None"


def test_projection_fails_loudly_when_upstream_changes_its_shape():
    with pytest.raises(ValueError, match="Expected one DetailsOfElement"):
        projected_element_details("class Other: pass")
    with pytest.raises(ValueError, match="already exists"):
        projected_element_details("class ProjectedDetailsOfElement: pass")
    with pytest.raises(ValueError, match="simple field record"):
        projected_element_details('class DetailsOfElement:\n    """Changed."""\n    def custom(self): pass')


def test_split_methods_have_fixed_returns_and_share_one_wire_endpoint():
    generated = generator.generate_method_code(COMMAND)
    projected = generated["companion_methods"][0]
    methods = [ast.parse(item["method_code"]).body[0] for item in (generated, projected)]
    assert [node.name for node in methods] == ["get_details_of_elements", "get_projected_details_of_elements"]
    assert all([arg.arg for arg in node.args.args] == ["self", "elements"] for node in methods)
    assert "fields" not in [arg.arg for arg in methods[0].args.kwonlyargs]
    assert methods[1].args.kwonlyargs[0].arg == "fields" and methods[1].args.kw_defaults[0] is None
    assert "ProjectedDetailsOfElement" not in ast.unparse(methods[0].returns)
    assert ast.unparse(methods[1].returns).startswith("list[ProjectedDetailsOfElement |")
    code = generated["method_code"] + "\n\n" + projected["method_code"]
    source = "class ElementCommands:\n" + "\n".join("    " + line for line in code.splitlines())
    signatures = extract_signatures(source, "post_tapir_command")
    assert signatures["GetDetailsOfElements"]["get_details_of_elements"]["parameters"] == [
        "elements",
        "*",
        "filter",
        "additional_fields",
        "read_from_other_databases",
        "filters",
    ]
    assert signatures["GetDetailsOfElements"]["get_projected_details_of_elements"]["parameters"] == [
        "elements",
        "*",
        "fields",
        "filter",
        "additional_fields",
        "read_from_other_databases",
        "filters",
    ]
    assert "ProjectedDetailsOfElement" in projected["type_model_dependencies"]


def test_generated_input_strategies_follow_each_public_signature(tmp_path):
    test_generator = import_module("code_generation.unified.api_generator.05_generate_command_tests").TestGenerator(
        {}, tmp_path
    )
    test_generator._load_master_schemas()
    full = generator.generate_method_code(COMMAND)
    projected = full["companion_methods"][0]
    for command, selected in ((full, False), (projected, True)):
        code = test_generator._generate_test_for_command({**COMMAND, "group": "Element Commands", **command})
        decorator = ast.parse(code).body[0].decorator_list[0]
        input_strategy = next(keyword.value for keyword in decorator.keywords if keyword.arg == "input_data")
        schema = json.loads(input_strategy.args[0].value)["$defs"]["GetDetailsOfElementsParameters"]
        assert ("fields" in schema["properties"]) is selected
        assert ("fields" in schema.get("required", [])) is selected


def test_real_api_methods_have_precise_independent_return_types(tmp_path):
    path = tmp_path / "split_details_typing.py"
    path.write_text(
        """from typing import assert_type
from multiconn_archicad.clients.unified_api.tapir.element import ElementCommands
from multiconn_archicad.models.tapir.types import (
    DetailsOfElement, ProjectedDetailsOfElement, ElementDetailsField,
    ElementHeaderFromOtherDatabase, ErrorItem,
)
from multiconn_archicad.dicts.tapir.types import ProjectedDetailsOfElement as ProjectedDict

def check(api: ElementCommands) -> None:
    assert_type(api.get_details_of_elements(), list[DetailsOfElement | ElementHeaderFromOtherDatabase | ErrorItem])
    assert_type(api.get_projected_details_of_elements(fields=[ElementDetailsField.LAYER_INDEX]),
                list[ProjectedDetailsOfElement | ElementHeaderFromOtherDatabase | ErrorItem])
    for full in api.get_details_of_elements():
        if isinstance(full, DetailsOfElement):
            assert_type(full.layerIndex, float)
    for partial in api.get_projected_details_of_elements(fields=[ElementDetailsField.LAYER_INDEX]):
        if isinstance(partial, ProjectedDetailsOfElement):
            assert_type(partial.layerIndex, float | None)
    data: ProjectedDict = {"layerIndex": 50}
    assert_type(data.get("layerIndex"), float | None)
""",
        encoding="utf-8",
    )
    result = subprocess.run(
        [sys.executable, "-m", "mypy", "--follow-imports=silent", str(path)],
        cwd=Path(__file__).resolve().parents[2],
        capture_output=True,
        text=True,
        timeout=90,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_type_checker_rejects_fields_on_full_reads_and_missing_projection_fields(tmp_path):
    path = tmp_path / "invalid_split_calls.py"
    path.write_text(
        """from multiconn_archicad.clients.unified_api.tapir.element import ElementCommands
from multiconn_archicad.models.tapir.types import ElementDetailsField

def invalid(api: ElementCommands) -> None:
    api.get_details_of_elements(fields=[ElementDetailsField.LAYER_INDEX])
    api.get_projected_details_of_elements()
    api.get_projected_details_of_elements(fields=None)
""",
        encoding="utf-8",
    )
    result = subprocess.run(
        [sys.executable, "-m", "mypy", "--follow-imports=silent", str(path)],
        cwd=Path(__file__).resolve().parents[2],
        capture_output=True,
        text=True,
        timeout=90,
    )
    output = result.stdout + result.stderr
    assert result.returncode == 1, output
    assert 'Unexpected keyword argument "fields"' in output, output
    assert 'Missing named argument "fields"' in output, output
    assert 'incompatible type "None"' in output, output
