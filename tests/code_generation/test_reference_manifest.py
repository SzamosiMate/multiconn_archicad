"""The reference index follows codegen's public paths without importing generated code."""

import ast
from importlib import import_module
import json
from pathlib import Path

import pytest

from code_generation.unified.api_generator.reference_manifest import command_entry, write_manifest


ROOT = Path(__file__).resolve().parents[2]
assembler_module = import_module("code_generation.unified.api_generator.03_assemble_api_files")


@pytest.fixture
def models_dir(tmp_path):
    root = tmp_path / "models"
    for namespace in ("official", "tapir"):
        (root / namespace).mkdir(parents=True)
        (root / namespace / "types.py").write_text(
            "from enum import Enum\nfrom typing import TypeAlias\n"
            'raise RuntimeError("Must not import models")\n'
            'class Item: pass\nclass Kind(Enum): WALL = "Wall"\n'
            "Items: TypeAlias = list[Item]\nLegacyItem: TypeAlias = Item\n",
            encoding="utf-8",
        )
        (root / namespace / "commands.py").write_text(
            "from .types import Item as Input\nclass Result: pass\n", encoding="utf-8"
        )
    return root


def command(name="custom_name"):
    return {
        "name": "WriteItems",
        "description": "Write items.",
        "version": "1.8.0",
        "method_code": f"def {name}(self, item: Input) -> Result:\n    pass",
        "command_model_dependencies": ["Result", "Input"],
        "type_model_dependencies": ["Item"],
    }


def test_assembly_emits_final_paths_variants_and_model_inventory(tmp_path, models_dir):
    manifest_path = tmp_path / "reference.json"
    assembler_module.FileAssembler(
        {"tapir": {"Element Listing Commands": [command(), command("custom_name_dry_run")]}, "official": {}},
        tmp_path / "api",
        manifest_path=manifest_path,
        models_dir=models_dir,
    ).assemble()
    first = manifest_path.read_bytes()
    manifest = json.loads(first)
    group = manifest["groups"][0]
    assert group["title"] == "Element Listing Commands"
    assert group["name"] == "element_listing"
    assert group["class"] == "ElementListingCommands"
    assert group["module"] == "multiconn_archicad.clients.unified_api.tapir.element_listing"
    methods = group["commands"]
    assert [entry["name"] for entry in methods] == ["custom_name", "custom_name_dry_run"]
    assert methods[0]["id"] == group["module"] + ".ElementListingCommands.custom_name"
    assert methods[0]["call"] == "api.tapir.element_listing.custom_name"
    assert methods[0]["tapir_version"] == "1.8.0"
    assert {entry["command"] for entry in methods} == {"WriteItems"}
    definitions = {entry["id"]: entry for entry in manifest["types"]}
    prefix = "multiconn_archicad.models.tapir.types."
    assert definitions[prefix + "Kind"]["kind"] == "enum"
    assert definitions[prefix + "Items"]["kind"] == "alias"
    assert definitions[prefix + "LegacyItem"]["target"] == prefix + "Item"
    assert {"id": "multiconn_archicad.models.tapir.commands.Input", "target": prefix + "Item"} in manifest["reexports"]
    assert "multiconn_archicad.models.tapir.commands.Input" not in definitions
    write_manifest(manifest_path, manifest["groups"], models_dir)
    assert manifest_path.read_bytes() == first


def test_manifest_rejects_missing_dependencies_and_duplicate_methods(tmp_path, models_dir):
    entry = command_entry(command(), "official", "elements", "ElementsCommands")
    assert entry["tapir_version"] is None
    entry["models"].append("multiconn_archicad.models.official.types.Missing")
    with pytest.raises(ValueError, match="Unknown models"):
        write_manifest(tmp_path / "reference.json", [{"commands": [entry]}], models_dir)
    entry["models"].pop()
    with pytest.raises(ValueError, match="Duplicate generated method"):
        write_manifest(tmp_path / "reference.json", [{"commands": [entry, entry]}], models_dir)


def test_checked_in_manifest_matches_emitted_methods_and_current_models(tmp_path):
    manifest_path = ROOT / "code_generation/unified/reference_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["format_version"] == 1
    api_dir = ROOT / "src/multiconn_archicad/clients/unified_api"
    # The package may contain old or internal files; api.py defines its public groups.
    api_tree = ast.parse((api_dir / "api.py").read_text(encoding="utf-8"))
    emitted_modules = {
        f"multiconn_archicad.clients.unified_api.{node.module}"
        for node in api_tree.body
        if isinstance(node, ast.ImportFrom) and node.level == 1
    }
    assert {group["module"] for group in manifest["groups"]} == emitted_modules
    expected = set()
    actual = set()
    for group in manifest["groups"]:
        path = ROOT / "src" / Path(*group["module"].split(".")).with_suffix(".py")
        tree = ast.parse(path.read_text(encoding="utf-8"))
        cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == group["class"])
        expected.update(
            f"{group['module']}.{cls.name}.{node.name}"
            for node in cls.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_")
        )
        actual.update(entry["id"] for entry in group["commands"])
    assert actual == expected
    # Rebuild from the tracked codegen input, using the same group/class naming path.
    commands = json.loads(
        (ROOT / "code_generation/unified/temp_files/02_commands_with_code.json").read_text(encoding="utf-8")
    )
    assembler_module.FileAssembler(
        commands,
        tmp_path / "api",
        manifest_path=tmp_path / "reference.json",
        models_dir=ROOT / "src/multiconn_archicad/models",
    ).assemble()
    # Git may check out the tracked manifest with CRLF on Windows.
    assert (tmp_path / "reference.json").read_text(encoding="utf-8") == manifest_path.read_text(encoding="utf-8")
