from functools import cache
import json
import re
import pathlib
import urllib.request
from typing import Any, Dict, List

from code_generation.tapir.cancellation import write_cancellable_commands
from code_generation.tapir.paths import tapir_paths
from code_generation.official.official_commands import OFFICIAL_ADDON_COMMANDS
from code_generation.shared.schema_comparison import schema_role
from code_generation.shared.schema_patching import (
    apply_permanent_patches,
    apply_permanent_variant_patches,
    apply_breaking_permanent_patches,
    apply_breaking_source_review_patches,
    apply_temporary_patches,
    apply_ref_validation_gated_patches,
)


def apply_fixes(content: str) -> str:
    content = content.replace('"type": "double"', '"type": "number"')
    return content


@cache
def fetch_file_content(url: str) -> str:
    """Fetches the content of a file from a URL."""
    print(f"Fetching data from {url}...")
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            if response.status == 200:
                return apply_fixes(response.read().decode("utf-8"))
            else:
                raise ConnectionError(f"Failed to fetch file: HTTP {response.status}")
    except Exception as e:
        print(f"Error fetching {url}: {e}")
        raise


def parse_js_variable(js_content: str, var_name: str) -> Any:
    """Strips the JavaScript variable assignment to extract the raw JSON-like object."""
    pattern = re.compile(rf"^\s*var\s+{var_name}\s*=\s*", re.MULTILINE)
    json_str = pattern.sub("", js_content, count=1).strip().rstrip(";")
    if not json_str:
        raise ValueError(f"Could not find or parse variable '{var_name}' in the provided content.")
    return json.loads(json_str)


def fix_refs_recursive(data: Any) -> Any:
    """Recursively corrects '$ref' paths in the schema to point to '#/$defs/'."""
    if isinstance(data, dict):
        if "$ref" in data and isinstance(data["$ref"], str):
            ref_path = data["$ref"]
            if ref_path.startswith("#/") and not ref_path.startswith("#/$defs/"):
                def_name = ref_path.split("/")[-1]
                data["$ref"] = f"#/$defs/{def_name}"
        return {key: fix_refs_recursive(value) for key, value in data.items()}
    elif isinstance(data, list):
        return [fix_refs_recursive(item) for item in data]
    else:
        return data


def normalize_numeric_bounds(data: Any, role: str = "schema") -> Any:
    """Normalize released strict-bound spellings for the master schema and model generator."""
    if role == "data":
        return data
    if isinstance(data, list):
        return [normalize_numeric_bounds(item, role) for item in data]
    if not isinstance(data, dict):
        return data
    result = {
        key: normalize_numeric_bounds(value, "schema" if role == "map" else schema_role(key))
        for key, value in data.items()
    }
    if role == "schema":
        for exclusive, inclusive in (("exclusiveMinimum", "minimum"), ("exclusiveMaximum", "maximum")):
            value = result.get(exclusive)
            if not isinstance(value, bool):
                continue
            del result[exclusive]
            if value:
                bound = result.pop(inclusive, None)
                if isinstance(bound, bool) or not isinstance(bound, (int, float)):
                    raise ValueError(f"Boolean {exclusive} requires a numeric {inclusive}: {data!r}")
                result[exclusive] = bound
        # Released 2.2.0 expresses strict limits as inclusive bounds with
        # excluded endpoints. Code generators do not preserve `not`.
        excluded = result.get("not")
        if isinstance(excluded, dict) and set(excluded) == {"enum"}:
            values = excluded["enum"]
            endpoints = [("minimum", "exclusiveMinimum"), ("maximum", "exclusiveMaximum")]
            if (
                isinstance(values, list)
                and values
                and all(
                    isinstance(value, (int, float))
                    and not isinstance(value, bool)
                    and any(
                        inclusive in result and result[inclusive] == value and exclusive not in result
                        for inclusive, exclusive in endpoints
                    )
                    for value in values
                )
            ):
                for inclusive, exclusive in endpoints:
                    if inclusive in result and result[inclusive] in values:
                        result[exclusive] = result.pop(inclusive)
                del result["not"]
    return result


def get_command_defs(commands_list: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Extracts schema definitions for command parameters and results."""
    command_defs: Dict[str, Any] = {}
    for command_group in commands_list:
        for command in command_group.get("commands", []):
            command_name = command.get("name")
            if not command_name:
                continue
            input_scheme = command.get("inputScheme")
            if input_scheme is not None:
                if not isinstance(input_scheme, dict):
                    raise TypeError(f"Command '{command_name}' has an invalid inputScheme type: {type(input_scheme)}")
                command_defs[f"{command_name}Parameters"] = input_scheme
            output_scheme = command.get("outputScheme")
            if output_scheme is not None:
                if not isinstance(output_scheme, dict):
                    raise TypeError(f"Command '{command_name}' has an invalid outputScheme type: {type(output_scheme)}")
                command_defs[f"{command_name}Result"] = output_scheme
    return command_defs


def get_structured_command_details(commands_list: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    """
    Extracts detailed info (name, group, description, version) for each command,
    preserving the group structure.
    """
    print("Extracting structured command details (group, version, description)...")
    details = []
    for command_group in commands_list:
        group_name = command_group.get("name", "Uncategorized")
        for command in command_group.get("commands", []):
            if name := command.get("name"):
                details.append(
                    {
                        "name": name,
                        "group": group_name,
                        "description": command.get("description", ""),
                        "version": command.get("version", "N/A"),
                    }
                )
    return sorted(details, key=lambda x: x["name"])


def generate_literal_commands_file(tapir_commands: List[str], output_path: pathlib.Path):
    """Generates the literal_commands.py file from lists."""
    print(f"Generating literal commands file at {output_path}...")

    formatted_addon_commands = ",\n".join(f'    "{name}"' for name in OFFICIAL_ADDON_COMMANDS)
    formatted_tapir_commands = ",\n".join(f'    "{name}"' for name in tapir_commands)

    file_content = f"""from typing import Literal

AddonCommandType = Literal[
{formatted_addon_commands},
]

TapirCommandType = Literal[
{formatted_tapir_commands},
]
"""
    output_path.write_text(file_content, encoding="utf-8")


def write_master_schema(definitions: Dict[str, Any], output_path: pathlib.Path) -> None:
    schema = {
        "$schema": "https://json-schema.org/draft/2019-09/schema",
        "title": "TapirMasterModels",
        "description": "A consolidated, single-file schema for the Archicad Tapir JSON API.",
        "$defs": definitions,
    }
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(schema, f, indent=2)


def main():
    """
    Fetches, parses, and merges schema definitions, and generates all
    necessary schema and helper files for the project.
    """
    print("--- Starting Master Schema and Literals Generation ---")
    common_schema_js = fetch_file_content(tapir_paths.COMMON_SCHEMA_URL)
    command_defs_js = fetch_file_content(tapir_paths.COMMAND_DEFS_URL)

    print("Parsing JavaScript variable assignments...")
    common_defs: Dict[str, Any] = parse_js_variable(common_schema_js, "gSchemaDefinitions")
    commands_list: List[Dict[str, Any]] = parse_js_variable(command_defs_js, "gCommands")

    # --- Generate Schemas and Name Lists ---
    command_defs = get_command_defs(commands_list)
    master_defs = {**common_defs, **command_defs}
    print(f"Total unique definitions for master schema: {len(master_defs)}")

    master_defs = dict(sorted(normalize_numeric_bounds(fix_refs_recursive(master_defs), "map").items()))
    write_master_schema(master_defs, tapir_paths.UNPATCHED_SCHEMA_OUTPUT)
    print(f"Generated unpatched schema at: {tapir_paths.UNPATCHED_SCHEMA_OUTPUT}")

    apply_permanent_patches(master_defs)
    apply_breaking_permanent_patches(master_defs)
    apply_breaking_source_review_patches(master_defs)
    apply_temporary_patches(master_defs)
    apply_ref_validation_gated_patches(master_defs)
    apply_permanent_variant_patches(master_defs)
    master_defs = dict(sorted(master_defs.items()))

    write_master_schema(master_defs, tapir_paths.MASTER_SCHEMA_OUTPUT)
    print(f"Generated patched schema at: {tapir_paths.MASTER_SCHEMA_OUTPUT}")

    valid_command_model_names = set()
    for command_group in commands_list:
        for command in command_group.get("commands", []):
            command_name = command.get("name")
            if not command_name:
                continue
            if command.get("inputScheme") is not None:
                valid_command_model_names.add(f"{command_name}Parameters")
            if command.get("outputScheme") is not None:
                valid_command_model_names.add(f"{command_name}Result")

    # Dispatch the active, patched keys from master_defs into base and command lists
    final_base_names = []
    final_command_names = []
    for key in master_defs.keys():
        if key in valid_command_model_names:
            final_command_names.append(key)
        else:
            final_base_names.append(key)

    with open(tapir_paths.BASE_MODEL_NAMES_OUTPUT, "w") as f:
        json.dump(final_base_names, f)
    with open(tapir_paths.COMMAND_MODELS_NAMES_OUTPUT, "w") as f:
        json.dump(final_command_names, f)
    print("Generated base and command model name lists.")

    structured_command_details = get_structured_command_details(commands_list)
    with open(tapir_paths.COMMAND_DETAILS_OUTPUT, "w", encoding="utf-8") as f:
        json.dump(structured_command_details, f, indent=4)
    print(f"Generated structured command details at: {tapir_paths.COMMAND_DETAILS_OUTPUT}")

    tapir_command_names = sorted([cmd["name"] for cmd in structured_command_details])
    generate_literal_commands_file(tapir_command_names, tapir_paths.FINAL_LITERAL_COMMANDS)
    write_cancellable_commands(tapir_command_names, master_defs, tapir_paths.FINAL_CANCELLABLE_COMMANDS)
    print(f"Generated literal commands at: {tapir_paths.FINAL_LITERAL_COMMANDS}")


if __name__ == "__main__":
    main()
