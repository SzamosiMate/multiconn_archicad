import argparse
import copy
import json
import pathlib
import re
import sys
import textwrap
import inspect
from typing import Any, Dict, Set, get_args, get_origin, Union
from types import UnionType
from multiconn_archicad.models.union import union_variants

from multiconn_archicad.models.tapir import commands as tapir_commands, types as tapir_types
from multiconn_archicad.models.official import commands as official_commands, types as official_types

from code_generation.shared.utils import bound_graphic_override_criteria, camel_to_snake, serialize_test_schema
from code_generation.tapir.paths import tapir_paths
from code_generation.official.paths import official_paths
from code_generation.unified.api_generator.response_contract import ordinary_execution_result, reachable_response_schema

MODEL_MAP = {
    "tapir": {"commands": tapir_commands, "types": tapir_types},
    "official": {"commands": official_commands, "types": official_types},
}


def is_union(obj: Any) -> bool:
    if union_variants(obj):
        return True
    if isinstance(obj, UnionType):
        return True
    origin = get_origin(obj)
    return origin is Union or origin is UnionType


def patch_recursive_schemas(definitions: dict, model_name_to_test: str, source: str) -> dict:
    patched_defs = copy.deepcopy(definitions)
    if source == "tapir":
        bound_graphic_override_criteria(patched_defs)

    # Tapir recursive types
    if "Hotlink" in patched_defs and "properties" in patched_defs["Hotlink"]:
        patched_defs["Hotlink"]["properties"].pop("children", None)
    if "ClassificationItemDetails" in patched_defs and "properties" in patched_defs["ClassificationItemDetails"]:
        patched_defs["ClassificationItemDetails"]["properties"].pop("children", None)
    if "KeynoteFolderDetails" in patched_defs and "properties" in patched_defs["KeynoteFolderDetails"]:
        patched_defs["KeynoteFolderDetails"]["properties"]["subFolders"] = {"type": "array", "maxItems": 0}
    if "FavoriteFolderDetails" in patched_defs and "properties" in patched_defs["FavoriteFolderDetails"]:
        patched_defs["FavoriteFolderDetails"]["properties"]["subFolders"] = {"type": "array", "maxItems": 0}

    # Official recursive types
    if "NavigatorItem" in patched_defs and "properties" in patched_defs["NavigatorItem"]:
        patched_defs["NavigatorItem"]["properties"].pop("children", None)
    if "ClassificationItemInTree" in patched_defs and "properties" in patched_defs["ClassificationItemInTree"]:
        patched_defs["ClassificationItemInTree"]["properties"].pop("children", None)
    if "AttributeFolderStructure" in patched_defs and "properties" in patched_defs["AttributeFolderStructure"]:
        patched_defs["AttributeFolderStructure"]["properties"].pop("subfolders", None)

    return patched_defs


def collect_dependencies_recursively(
    name: str, all_definitions: Dict[str, Any], collected_defs: Dict[str, Any], processed: Set[str]
):
    if name in processed:
        return
    processed.add(name)
    if name not in all_definitions:
        return
    definition = all_definitions[name]
    collected_defs[name] = definition
    content_str = json.dumps(definition)
    dependencies = re.findall(r'"#/\$defs/(\w+)"', content_str)
    for dep_name in sorted(set(dependencies)):
        collect_dependencies_recursively(dep_name, all_definitions, collected_defs, processed)


class TestGenerator:
    def __init__(self, commands_with_code: dict, output_dir: pathlib.Path):
        self._commands_data = commands_with_code
        self._output_dir = output_dir
        self._master_schemas = {}
        self._generated_tests = {"tapir": [], "official": []}
        self._class_imports = {"tapir": set(), "official": set()}

    def generate(self):
        print("--- Starting Unified API Method Test Generation (Stage 5) ---")
        self._load_master_schemas()
        for source, groups in self._commands_data.items():
            for group_name, commands in groups.items():
                for command in commands:
                    try:
                        test_code = self._generate_test_for_command(command)
                        self._generated_tests[source].append(test_code)
                    except Exception as e:
                        print(
                            f"❌ FATAL: Could not generate test for command '{command['name']}'. Error: {e}",
                            file=sys.stderr,
                        )
                        raise
        self._write_test_files()
        print("✅✅✅ Method test generation finished successfully! ✅✅✅")

    def _load_master_schemas(self):
        try:
            with open(tapir_paths.MASTER_SCHEMA_OUTPUT, "r", encoding="utf-8") as f:
                self._master_schemas["tapir"] = json.load(f)
            with open(official_paths.MASTER_SCHEMA_OUTPUT, "r", encoding="utf-8") as f:
                self._master_schemas["official"] = json.load(f)
        except FileNotFoundError as e:
            print(f"❌ Error: Master schema not found at {e.filename}. Run model generation first.", file=sys.stderr)
            sys.exit(1)

    def _get_model_object(self, name: str, source: str) -> Any:
        """Helper to find the actual Python object for a model name."""
        try:
            return getattr(MODEL_MAP[source]["commands"], name)
        except AttributeError:
            return getattr(MODEL_MAP[source]["types"], name)

    def _get_minimal_schema_for_model(
        self, model_name: str, source: str, response_override: dict | None = None, *, core_response: bool = False
    ) -> str:
        master_schema = self._master_schemas[source]
        all_definitions = master_schema.get("$defs", {})

        all_definitions = patch_recursive_schemas(all_definitions, model_name, source)
        if response_override is not None:
            all_definitions[model_name] = response_override
        if core_response:
            all_definitions[model_name] = reachable_response_schema(
                all_definitions[model_name], all_definitions, source
            )

        minimal_definitions = {}
        collect_dependencies_recursively(model_name, all_definitions, minimal_definitions, set())
        if not minimal_definitions:
            return "None"
        temp_schema = {
            "$schema": "http://json-schema.org/draft-07/schema#",
            "$defs": minimal_definitions,
            "$ref": f"#/$defs/{model_name}",
        }
        return repr(serialize_test_schema(temp_schema))

    def _generate_test_for_command(self, command_details: dict) -> str:
        source = command_details["source"]
        cmd_name = command_details["name"]
        deps = command_details.get("command_model_dependencies", [])
        params_model_name = next((d for d in deps if d.endswith("Parameters")), None)
        result_model_name = command_details.get("result_model_name")
        snake_name = command_details.get("python_name") or camel_to_snake(
            cmd_name.removeprefix("API.") if source == "official" else cmd_name
        )
        dry_run = command_details.get("dry_run")
        alias_prop = command_details.get("alias_property_name")

        given_params, given_args = [], []
        if params_model_name:
            params_override = None
            if command_details.get("omitted_parameters") or command_details.get("required_parameters"):
                params_override = copy.deepcopy(self._master_schemas[source]["$defs"][params_model_name])
                omitted = command_details.get("omitted_parameters", [])
                for name in omitted:
                    del params_override["properties"][name]
                required = [name for name in params_override.get("required", []) if name not in omitted]
                params_override["required"] = list(
                    dict.fromkeys([*required, *command_details.get("required_parameters", [])])
                )
            params_schema_str = self._get_minimal_schema_for_model(params_model_name, source, params_override)
            if params_schema_str != "None":
                given_params.append(f"input_data=schema_strategy({params_schema_str})")
                given_args.append("input_data: dict")
        if result_model_name:
            response_override = None
            if dry_run is False:
                execution_result = {"$ref": "#/$defs/ExecutionResult"}
                response_override = execution_result
                if alias_prop:
                    item = ordinary_execution_result(self._get_model_object(result_model_name, source))
                    if item != tapir_types.ExecutionResult:
                        execution_result = {
                            "oneOf": [{"$ref": f"#/$defs/{branch.__name__}"} for branch in get_args(item)]
                        }
                    response_override = {
                        "type": "object",
                        "properties": {alias_prop: {"type": "array", "items": execution_result}},
                        "required": [alias_prop],
                        "additionalProperties": False,
                    }
            result_schema_str = self._get_minimal_schema_for_model(
                result_model_name, source, response_override, core_response=True
            )
            if result_schema_str != "None":
                given_params.append(f"mock_response=schema_strategy({result_schema_str})")
                given_args.append("mock_response: dict")

        decorators = f"@given({', '.join(given_params)})" if given_params else ""
        full_signature = f"def test_{snake_name}_logic({', '.join(given_args)}):"
        class_name, aliased_class_name = self._get_class_names(command_details["group"], source)
        self._class_imports[source].add(
            (self._get_module_name(command_details["group"]), class_name, aliased_class_name)
        )

        has_params = "input_data: dict" in given_args
        has_result = "mock_response: dict" in given_args
        core_method = "post_tapir_command" if source == "tapir" else "post_command"

        params_obj = self._get_model_object(params_model_name, source) if params_model_name else None
        is_params_union = is_union(params_obj) if params_obj else False

        body_lines = ["# 1. ARRANGE"]
        body_lines.append(f"command_group = {aliased_class_name}(core=MagicMock())")
        if has_result:
            if dry_run is True:
                body_lines.append("mock_response = {**mock_response, 'dryRun': True}")
            body_lines.append(f"command_group._core.{core_method}.return_value = mock_response")
        else:
            body_lines.append(f"command_group._core.{core_method}.return_value = {{'success': True}}")

        body_lines.append("\n# 2. ACT")
        if has_params:
            if is_params_union:
                body_lines.append(f"result = command_group.{snake_name}(parameters=input_data)")
            else:
                if dry_run is not None:
                    body_lines.append(
                        "input_data = {key: value for key, value in input_data.items() if key != 'dryRun'}"
                    )
                body_lines.append("kwargs = {camel_to_snake(k): v for k, v in input_data.items()}")
                if snake_name == "rename_navigator_item":
                    body_lines.append(
                        "if not kwargs.get('new_name') and not kwargs.get('new_id'): kwargs['new_name'] = 'default_name'"
                    )
                body_lines.append(f"result = command_group.{snake_name}(**kwargs)")
                if dry_run is True:
                    body_lines.append("input_data['dryRun'] = True")
        else:
            body_lines.append(f"result = command_group.{snake_name}()")

        body_lines.append("\n# 3. ASSERT")
        if not has_params:
            body_lines.append(f"command_group._core.{core_method}.assert_called_once_with('{cmd_name}')")
        else:
            body_lines.append(f"command_group._core.{core_method}.assert_called_once()")
            body_lines.append(f"args, _ = command_group._core.{core_method}.call_args")
            body_lines.append(f"assert args[0] == '{cmd_name}'")
            if snake_name != "rename_navigator_item":
                if is_params_union:
                    body_lines.append(
                        f"expected_payload = TypeAdapter(commands.{params_model_name}).validate_python(input_data).model_dump(mode='json', by_alias=True, exclude_none=True, exclude_defaults=True)"
                    )
                else:
                    body_lines.append(f"bound_call = signature(command_group.{snake_name}).bind(**kwargs)")
                    body_lines.append("bound_call.apply_defaults()")
                    body_lines.append(
                        f"expected_input = {{name: bound_call.arguments[camel_to_snake(name)] for name in commands.{params_model_name}.model_fields if camel_to_snake(name) in bound_call.arguments}}"
                    )
                    body_lines.append("expected_input.update(input_data)")
                    body_lines.append(
                        f"expected_payload = commands.{params_model_name}.model_validate(expected_input).model_dump(mode='json', by_alias=True, exclude_none=True, exclude_defaults=True)"
                    )
                body_lines.append("assert args[1] == expected_payload")

        if has_result:
            if alias_prop:
                body_lines.append(
                    f"assert normalize_for_comparison(result) == normalize_for_comparison(mock_response.get('{alias_prop}'))"
                )
            elif dry_run is False:
                body_lines.append("assert result == TypeAdapter(types.ExecutionResult).validate_python(mock_response)")
            else:
                result_obj = self._get_model_object(result_model_name, source)
                if hasattr(result_obj, "model_fields") and not result_obj.model_fields:
                    body_lines.append("assert result is None")
                elif is_union(result_obj):
                    body_lines.append(
                        f"expected = TypeAdapter(commands.{result_model_name}).validate_python(mock_response)"
                    )
                    body_lines.append("assert result == expected")
                else:
                    body_lines.append(f"expected = commands.{result_model_name}.model_validate(mock_response)")
                    body_lines.append("assert result == expected")
        else:
            body_lines.append("assert result is None")

        unindented_body = "\n".join(body_lines)
        indented_body = textwrap.indent(unindented_body, "    ")
        return f"{decorators}\n{full_signature}\n{indented_body}"

    def _get_module_name(self, group_name: str) -> str:
        name = group_name.lower().replace(" commands", "").strip()
        name = "".join(c if c.isalnum() else "_" for c in name)
        return "_".join(filter(None, name.split("_")))

    def _get_class_names(self, group_name: str, source: str) -> tuple[str, str]:
        clean_name = self._get_module_name(group_name)
        class_name = f"{clean_name.replace('_', ' ').title().replace(' ', '')}Commands"
        aliased_class_name = f"{source.capitalize()}{class_name}"
        return class_name, aliased_class_name

    def _write_test_files(self):
        self._output_dir.mkdir(exist_ok=True, parents=True)
        print(f"\nWriting generated test files to: {self._output_dir}")
        utility_functions_source = inspect.getsource(camel_to_snake)
        for source in ["tapir", "official"]:
            if not self._generated_tests[source]:
                continue
            import_block = "\n".join(
                f"from multiconn_archicad.clients.unified_api.{source}.{module} import {class_name} as {alias}"
                for module, class_name, alias in sorted(self._class_imports[source])
            )
            header = textwrap.dedent(f"""
# This file is automatically generated by the pipeline. Do not edit directly.
# Unit tests for all Unified API methods of the '{source}' source.
import re
from inspect import signature
from unittest.mock import MagicMock
import pytest
from pydantic import TypeAdapter
from hypothesis import given
from tests.helpers import normalize_for_comparison
from tests.schema_strategies import schema_strategy
{import_block}
from multiconn_archicad.models.{source} import commands, types
pytestmark = pytest.mark.generated_methods
""")
            all_tests = "\n\n\n".join(sorted(self._generated_tests[source]))
            file_content = header + "\n\n" + utility_functions_source + "\n\n" + all_tests
            output_path = self._output_dir / f"test_generated_{source}_methods.py"
            output_path.write_text(file_content, encoding="utf-8")
            print(f"  - Wrote {len(self._generated_tests[source])} tests to {output_path.name}")


def main():
    parser = argparse.ArgumentParser(description="Stage 5: Generate unit tests for Unified API methods.")
    parser.add_argument(
        "--input-file",
        required=True,
        type=pathlib.Path,
        help="Path to commands JSON with generated code (from Stage 2).",
    )
    parser.add_argument(
        "--output-dir", required=True, type=pathlib.Path, help="Output directory for the generated test files."
    )
    args = parser.parse_args()
    if not args.input_file.is_file():
        print(f"❌ FATAL: Input file not found at: {args.input_file}", file=sys.stderr)
        sys.exit(1)
    with open(args.input_file, "r", encoding="utf-8") as f:
        commands_with_code = json.load(f)
    generator = TestGenerator(commands_with_code, args.output_dir)
    generator.generate()


if __name__ == "__main__":
    main()
