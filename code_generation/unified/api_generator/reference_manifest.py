"""Index generated public symbols without importing the client or copying its API docs."""

import ast
import json
from pathlib import Path


MODEL_PACKAGE = "multiconn_archicad.models"
API_PACKAGE = "multiconn_archicad.clients.unified_api"


def model_inventory(models_dir: Path) -> tuple[list[dict], list[dict]]:
    """Keep definitions once; record imports from another model module as re-exports."""
    definitions = {}
    imports = {}
    direct_aliases = {}
    for namespace in ("official", "tapir"):
        for module_name in ("commands", "types"):
            module = f"{MODEL_PACKAGE}.{namespace}.{module_name}"
            tree = ast.parse((models_dir / namespace / f"{module_name}.py").read_text(encoding="utf-8"))
            for node in tree.body:
                if isinstance(node, ast.ImportFrom):
                    imported_module = node.module or ""
                    if node.level == 1:
                        imported_module = f"{MODEL_PACKAGE}.{namespace}.{imported_module}"
                    for alias in node.names:
                        imports[f"{module}.{alias.asname or alias.name}"] = f"{imported_module}.{alias.name}"
                    continue
                if isinstance(node, ast.ClassDef):
                    name = node.name
                    kind = (
                        "enum"
                        if any(ast.unparse(b).split(".")[-1] in {"Enum", "IntEnum", "StrEnum"} for b in node.bases)
                        else "model"
                    )
                elif (
                    isinstance(node, ast.AnnAssign)
                    and isinstance(node.target, ast.Name)
                    and ast.unparse(node.annotation).split(".")[-1] == "TypeAlias"
                ):
                    name, kind = node.target.id, "alias"
                    if isinstance(node.value, ast.Name):
                        direct_aliases[f"{module}.{name}"] = f"{module}.{node.value.id}"
                else:
                    continue
                if not name.startswith("_"):
                    identifier = f"{module}.{name}"
                    definitions[identifier] = {
                        "id": identifier,
                        "namespace": namespace,
                        "module": module,
                        "name": name,
                        "kind": kind,
                    }

    def resolve(identifier: str) -> str:
        seen = set()
        while identifier in imports:
            if identifier in seen:
                raise ValueError(f"Cyclic model re-export: {identifier}")
            seen.add(identifier)
            identifier = imports[identifier]
        return identifier

    for identifier, target in direct_aliases.items():
        target = resolve(target)
        if target in definitions and identifier in definitions:
            definitions[identifier]["target"] = target
    reexports = [
        {"id": identifier, "target": resolve(identifier)}
        for identifier in sorted(imports)
        if resolve(identifier) in definitions and not identifier.rsplit(".", 1)[-1].startswith("_")
    ]
    return [definitions[key] for key in sorted(definitions)], reexports


def command_entry(command: dict, namespace: str, group: str, class_name: str) -> dict:
    """Read the emitted method name, including special cases and dry-run variants."""
    nodes = ast.parse(command["method_code"]).body
    if len(nodes) != 1 or not isinstance(nodes[0], (ast.FunctionDef, ast.AsyncFunctionDef)):
        raise ValueError(f"Expected one generated method for {command['name']}")
    name = nodes[0].name
    models = sorted(
        {
            f"{MODEL_PACKAGE}.{namespace}.{module}.{dependency}"
            for module, key in (("commands", "command_model_dependencies"), ("types", "type_model_dependencies"))
            for dependency in command.get(key, [])
        }
    )
    return {
        "id": f"{API_PACKAGE}.{namespace}.{group}.{class_name}.{name}",
        "name": name,
        "call": f"api.{namespace}.{group}.{name}",
        "command": command["name"],
        "description": command.get("description", ""),
        "tapir_version": command.get("version") if namespace == "tapir" else None,
        "models": models,
    }


def write_manifest(path: Path, groups: list[dict], models_dir: Path) -> None:
    """Write stable, versioned build metadata; leave signatures and fields in Python."""
    definitions, reexports = model_inventory(models_dir)
    symbols = {record["id"] for record in definitions + reexports}
    methods = set()
    for group in groups:
        for command in group["commands"]:
            if command["id"] in methods:
                raise ValueError(f"Duplicate generated method: {command['id']}")
            methods.add(command["id"])
            missing = set(command["models"]) - symbols
            if missing:
                raise ValueError(f"Unknown models for {command['id']}: {sorted(missing)}")
    manifest = {
        "format_version": 1,
        "groups": sorted(groups, key=lambda group: (group["namespace"], group["name"])),
        "types": definitions,
        "reexports": reexports,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
