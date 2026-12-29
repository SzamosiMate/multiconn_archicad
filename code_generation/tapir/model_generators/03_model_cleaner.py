import ast
import json
from keyword import iskeyword
import re
from code_generation.tapir.paths import tapir_paths
from code_generation.shared.conditional_models import conditional_object_families


def main():
    print(f"--- Starting the cleaning of {tapir_paths.RAW_PYDANTIC_MODELS} ---")
    try:
        content = tapir_paths.RAW_PYDANTIC_MODELS.read_text(encoding="utf-8")
    except FileNotFoundError:
        print(f"Error: {tapir_paths.RAW_PYDANTIC_MODELS} not found. Please generate it first.")
        return

    # Apply the necessary cleaning steps.
    content = fix_root_model_unions_to_type_alias(content)
    content = restore_collapsed_named_unions(content)
    content = restore_public_lists(content)
    content = restore_open_object_configs(content)
    content = restore_nonempty_records(content)
    content = configure_conditional_objects(content)
    content = remove_guid_pattern(content)
    content = remove_redundant_model_configs(content)
    content = accept_empty_measure_type(content)
    content = assemble_final_file(content)

    tapir_paths.CLEANED_PYDANTIC_MODELS.write_text(content, encoding="utf-8")
    print(f"Created final, clean models at: {tapir_paths.CLEANED_PYDANTIC_MODELS}")


def fix_root_model_unions_to_type_alias(content: str) -> str:
    print("Step 2: Converting remaining `RootModel` classes to `TypeAlias`...")

    lines = content.splitlines(keepends=True)
    edits = []
    for model in ast.parse(content).body:
        if not isinstance(model, ast.ClassDef) or len(model.bases) != 1:
            continue
        base = model.bases[0]
        if not (isinstance(base, ast.Subscript) and isinstance(base.value, ast.Name) and base.value.id == "RootModel"):
            continue
        inner_type = ast.unparse(base.slice)
        # RootModel fields can carry item bounds or length constraints. Moving
        # those onto the alias keeps validation when the wrapper is collapsed.
        for field in model.body:
            if not (
                isinstance(field, ast.AnnAssign)
                and isinstance(field.target, ast.Name)
                and field.target.id == "root"
                and isinstance(field.value, ast.Call)
                and isinstance(field.value.func, ast.Name)
                and field.value.func.id == "Field"
            ):
                continue
            constraints = [kw for kw in field.value.keywords if kw.arg not in {"description", "title", "default"}]
            # UUID parses the wire string itself. Avoid an empty Annotated wrapper
            # after pattern removal so public UUID aliases remain usable in isinstance.
            if inner_type == "UUID":
                constraints = [kw for kw in constraints if kw.arg != "pattern"]
            if constraints:
                metadata = ast.unparse(ast.Call(func=ast.Name(id="Field"), args=[], keywords=constraints))
                inner_type = f"Annotated[{inner_type}, {metadata}]"
        ending = "" if model.end_lineno == len(lines) else "\n"
        edits.append((model.lineno - 1, model.end_lineno, f"{model.name}: TypeAlias = {inner_type}{ending}"))

    # Replace only class spans; a final RootModel can be followed by rebuild calls.
    for start, end, replacement in reversed(edits):
        lines[start:end] = [replacement]
    print(f"    - Converted {len(edits)} models to TypeAlias.")
    return "".join(lines)


def restore_collapsed_named_unions(content: str) -> str:
    """Restore public aliases that datamodel-codegen collapses into their use sites."""
    schema = json.loads(tapir_paths.MASTER_SCHEMA_OUTPUT.read_text(encoding="utf-8"))
    existing_names = set(re.findall(r"^(?:class\s+)?([A-Z]\w+)\s*(?:\(|:\s*TypeAlias\s*=)", content, re.MULTILINE))
    aliases = []
    definitions = schema.get("$defs", {})

    def is_object_variant(ref: str, seen: frozenset[str] = frozenset()) -> bool:
        name = ref.rsplit("/", 1)[-1]
        if name in seen or name not in definitions:
            return False
        variant = definitions[name]
        if variant.get("type") == "object":
            return True
        if "$ref" in variant:
            return is_object_variant(variant["$ref"], seen | {name})
        return False

    def variant_types(variant: dict) -> list[str]:
        if set(variant) == {"$ref"}:
            ref = variant["$ref"]
            return [ref.rsplit("/", 1)[-1]] if isinstance(ref, str) and ref.startswith("#/$defs/") else []
        # Only unconstrained primitive branches can be rendered directly. Leave
        # constrained or inline object branches to datamodel-codegen.
        if set(variant) - {"type", "description", "title"}:
            return []
        types = variant.get("type")
        types = types if isinstance(types, list) else [types]
        primitives = {"number": "float", "integer": "int", "boolean": "bool", "string": "str", "null": "None"}
        return [primitives[t] for t in types] if types and all(t in primitives for t in types) else []

    for name, definition in definitions.items():
        if name in existing_names or not isinstance(definition, dict):
            continue
        union_keys = [key for key in ("oneOf", "anyOf") if key in definition]
        if len(union_keys) != 1 or set(definition) - {union_keys[0], "type", "description", "title"}:
            continue
        variants = definition[union_keys[0]]
        if not isinstance(variants, list) or not variants:
            continue
        refs = [variant.get("$ref") for variant in variants if isinstance(variant, dict) and set(variant) == {"$ref"}]
        rendered = [variant_types(variant) if isinstance(variant, dict) else [] for variant in variants]
        if not all(rendered):
            continue
        if "type" in definition and (
            definition["type"] != "object"
            or len(refs) != len(variants)
            or not all(is_object_variant(ref) for ref in refs)
        ):
            continue
        members = list(dict.fromkeys(member for branch in rendered for member in branch))
        aliases.append(f"{name}: TypeAlias = {' | '.join(members)}")

    if aliases:
        print(f"    - Restored {len(aliases)} collapsed named union aliases.")
        content = content.rstrip() + "\n\n\n" + "\n\n\n".join(aliases) + "\n"
    else:
        print("    - No collapsed named union aliases needed restoring.")
    return content


def restore_public_lists(content: str) -> str:
    """Keep selected public lists when the generator inlines their only use."""
    definitions = json.loads(tapir_paths.MASTER_SCHEMA_OUTPUT.read_text(encoding="utf-8"))["$defs"]
    for name in ("DatabaseIdsOrErrors", "GDLParameterReadBackList"):
        schema = definitions[name]
        if (
            schema.get("type") != "array"
            or schema.keys() - {"type", "items", "description", "title"}
            or schema["items"].keys() != {"$ref"}
            or not schema["items"]["$ref"].startswith("#/$defs/")
        ):
            raise ValueError(f"Review constraints before restoring {name}")
        item = schema["items"]["$ref"].removeprefix("#/$defs/")
        if not re.search(rf"^(?:class )?{name}[( :]", content, re.MULTILINE):
            content = content.rstrip() + f"\n\n\n{name}: TypeAlias = list[{item}]\n"
    return content


def restore_nonempty_records(content: str) -> str:
    """Reject empty closed records when all properties are optional and None is omitted on the wire."""
    definitions = json.loads(tapir_paths.MASTER_SCHEMA_OUTPUT.read_text(encoding="utf-8"))["$defs"]
    targets = {
        name
        for name, schema in definitions.items()
        if schema.get("type") == "object"
        and schema.get("minProperties") == 1
        and schema.get("additionalProperties") is False
        and not schema.get("required")
        and schema.get("properties")
        and not any(key in schema for key in ("oneOf", "anyOf", "allOf", "$ref"))
    }
    lines = content.splitlines(keepends=True)
    for node in reversed(ast.parse(content).body):
        if not isinstance(node, ast.ClassDef) or node.name not in targets:
            continue
        fields = {field.target.id for field in node.body if isinstance(field, ast.AnnAssign)}
        if len(fields) != len(definitions[node.name]["properties"]):
            raise ValueError(f"Review nonempty record fields for {node.name}")
        targets.remove(node.name)
        lines.insert(
            node.end_lineno,
            """
    @model_validator(mode="after")
    def _require_nonempty_record(self):
        if not any(getattr(self, name) is not None for name in type(self).model_fields):
            raise ValueError("At least one field must be supplied")
        return self
""",
        )
    if targets:
        raise ValueError(f"Missing nonempty record models: {sorted(targets)}")
    return "".join(lines)


def restore_open_object_configs(content: str) -> str:
    """Preserve unconstrained object data instead of inheriting APIModel's extra-ignore policy."""
    definitions = json.loads(tapir_paths.MASTER_SCHEMA_OUTPUT.read_text(encoding="utf-8"))["$defs"]
    open_names = {
        name
        for name, schema in definitions.items()
        if schema.get("type") == "object"
        and not schema.get("properties")
        and schema.get("additionalProperties", True) is True
        and not any(key in schema for key in ("oneOf", "anyOf", "allOf", "$ref"))
    }
    lines = content.splitlines(keepends=True)
    edits = []
    for node in ast.parse(content).body:
        if not isinstance(node, ast.ClassDef) or node.name not in open_names:
            continue
        if not any(isinstance(base, ast.Name) and base.id == "APIModel" for base in node.bases):
            continue
        configs = [
            field
            for field in node.body
            if isinstance(field, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "model_config" for target in field.targets)
        ]
        if configs:
            if ast.unparse(configs[0].value) != "ConfigDict(extra='allow')":
                raise ValueError(f"Review unexpected model_config on open object {node.name}")
            continue
        edits.append((node.end_lineno, '    model_config = ConfigDict(extra="allow")\n'))
    for line, addition in reversed(edits):
        lines.insert(line, addition)
    return "".join(lines)


def conditional_constructor_overloads(classes, family):
    """Reuse generated helper fields for type-only parent constructor signatures.

    Singleton oneOf selectors can exclude competing fields directly. More complex
    oneOf groups retain required-group typing and runtime exclusivity checks.
    """
    exclusive = family.contract.operator == "oneOf" and all(len(group) == 1 for group in family.contract.groups)
    selectors = {field for group in family.contract.groups for field in group}
    lines = ["if TYPE_CHECKING:"]
    for helper, required in family.variants.items():
        parameters = []
        for field in classes[helper].body:
            if not isinstance(field, ast.AnnAssign) or not isinstance(field.target, ast.Name):
                continue
            name = wire_name = field.target.id
            default = field.value
            if isinstance(default, ast.Call) and isinstance(default.func, ast.Name) and default.func.id == "Field":
                options = {item.arg: item.value for item in default.keywords}
                alias = options.get("alias")
                if isinstance(alias, ast.Constant) and isinstance(alias.value, str):
                    wire_name = alias.value
                    if wire_name.isidentifier() and not iskeyword(wire_name):
                        name = wire_name
                default = options.get("default")
                if "default_factory" in options:
                    default = ast.Constant(value=Ellipsis)
            annotation = ast.unparse(field.annotation)
            if wire_name in required:
                suffix = ""
            elif exclusive and wire_name in selectors:
                annotation, suffix = "None", " = None"
            elif default is None or isinstance(default, ast.Constant) and default.value is Ellipsis:
                # A default factory is optional, despite its placeholder above.
                has_factory = isinstance(field.value, ast.Call) and any(
                    item.arg == "default_factory" for item in field.value.keywords
                )
                suffix = " = ..." if has_factory else ""
            else:
                suffix = " = None" if isinstance(default, ast.Constant) and default.value is None else " = ..."
            parameters.append((name, f"{name}: {annotation}{suffix}"))
        names = {name for name, _ in parameters}
        self_name, extra_name = "self", "extra"
        while self_name in names:
            self_name = "_" + self_name
        while extra_name in names:
            extra_name = "_" + extra_name
        arguments = ", ".join(declaration for _, declaration in parameters)
        lines.extend(
            [
                "    @overload",
                f"    def __init__({self_name}, *, {arguments}, **{extra_name}: Any) -> None: ...",
            ]
        )
    lines.append(f"    def __init__({self_name}, **data: Any) -> None: ...")
    return ast.parse("\n".join(lines)).body[0]


def configure_conditional_objects(content: str, *, policies=None) -> str:
    """Emit common types, native required-field subclasses and adapter bindings."""
    schema = json.loads(tapir_paths.MASTER_SCHEMA_OUTPUT.read_text(encoding="utf-8"))
    classes = {node.name: node for node in ast.parse(content).body if isinstance(node, ast.ClassDef)}
    lines = content.splitlines(keepends=True)
    edits = []
    for parent, family in conditional_object_families(schema, policies=policies).items():
        variants = family.variants
        names = [parent, *variants]
        missing = set(names) - classes.keys()
        if missing:
            raise ValueError(f"Missing concrete conditional models: {sorted(missing)}")
        for name in names:
            node = classes[name]
            if len(node.bases) != 1 or ast.unparse(node.bases[0]) != "APIModel":
                raise ValueError(f"Expected generated APIModel class for {name}")
            for item in list(node.body):
                if isinstance(item, ast.Assign) and any(
                    isinstance(target, ast.Name) and target.id == "model_config" for target in item.targets
                ):
                    if ast.unparse(item.value) not in ("ConfigDict(extra='forbid')", "ConfigDict(extra='allow')"):
                        raise ValueError(f"Unexpected model_config on conditional model {name}")
                    node.body.remove(item)
                if isinstance(item, ast.AnnAssign) and isinstance(item.value, ast.Call):
                    call = item.value
                    # Keyword defaults preserve Pydantic constructor inference in type checkers.
                    if isinstance(call.func, ast.Name) and call.func.id == "Field" and call.args:
                        default = call.args.pop(0)
                        if not (isinstance(default, ast.Constant) and default.value is Ellipsis):
                            call.keywords.insert(0, ast.keyword(arg="default", value=default))
        base = classes[parent]
        base.bases = [ast.Name(id="UnionModel")]
        base.body.append(conditional_constructor_overloads(classes, family))
        base_fields = {
            field.target.id: ast.dump(field, include_attributes=False)
            for field in base.body
            if isinstance(field, ast.AnnAssign) and isinstance(field.target, ast.Name)
        }
        blocks = [ast.unparse(base)]
        for name, fields in variants.items():
            node = classes[name]
            node.bases = [ast.Name(id=parent)]
            differences = [
                field
                for field in node.body
                if isinstance(field, ast.AnnAssign)
                and isinstance(field.target, ast.Name)
                and ast.dump(field, include_attributes=False) != base_fields.get(field.target.id)
            ]
            node.body = [ast.Expr(value=ast.Constant("Requires " + ", ".join(fields) + ".")), *differences]
            blocks.append(ast.unparse(node))
        blocks.append(
            f"bind_variants({parent}, {' | '.join(variants)}, operator={family.contract.operator!r}, "
            f"groups={family.contract.groups!r})"
        )
        # Bind before any consumer captures the parent's placeholder core schema.
        first = min(classes[name].lineno for name in names)
        for name in names:
            node = classes[name]
            replacement = "\n\n\n".join(blocks) + "\n" if node.lineno == first else ""
            edits.append((node.lineno - 1, node.end_lineno, replacement))
    for start, end, replacement in sorted(edits, reverse=True):
        lines[start:end] = [replacement]
    return "".join(lines)


def remove_guid_pattern(code: str) -> str:
    """Remove string patterns from UUID fields in either supported Field syntax."""
    print("Step 3: Removing conflicting 'pattern' from all UUID Fields...")

    def is_uuid(annotation: ast.expr) -> bool:
        if isinstance(annotation, ast.Name):
            return annotation.id == "UUID"
        if isinstance(annotation, ast.BinOp) and isinstance(annotation.op, ast.BitOr):
            left, right = annotation.left, annotation.right
            return (isinstance(left, ast.Constant) and left.value is None and is_uuid(right)) or (
                isinstance(right, ast.Constant) and right.value is None and is_uuid(left)
            )
        return False

    # AST columns are UTF-8 byte offsets, including when descriptions contain Unicode.
    source = code.encode("utf-8")
    offsets = [0]
    for line in source.splitlines(keepends=True):
        offsets.append(offsets[-1] + len(line))

    edits = []
    for field in ast.walk(ast.parse(code)):
        if not isinstance(field, ast.AnnAssign):
            continue
        annotation = field.annotation
        candidates = [field.value]
        if isinstance(annotation, ast.Name) and annotation.id == "TypeAlias":
            annotation = field.value
            candidates = []
        if (
            isinstance(annotation, ast.Subscript)
            and isinstance(annotation.value, ast.Name)
            and annotation.value.id == "Annotated"
            and isinstance(annotation.slice, ast.Tuple)
        ):
            annotation, *metadata = annotation.slice.elts
            candidates.extend(metadata)
        if not is_uuid(annotation):
            continue
        for call in candidates:
            if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name) or call.func.id != "Field":
                continue
            for keyword in call.keywords:
                if keyword.arg != "pattern":
                    continue
                start = offsets[keyword.lineno - 1] + keyword.col_offset
                end = offsets[keyword.end_lineno - 1] + keyword.end_col_offset
                following = end
                while source[following : following + 1].isspace():
                    following += 1
                if source[following : following + 1] == b",":
                    end = following + 1
                else:
                    preceding = start - 1
                    while preceding >= 0 and source[preceding : preceding + 1].isspace():
                        preceding -= 1
                    if preceding >= 0 and source[preceding : preceding + 1] == b",":
                        start = preceding
                edits.append((start, end))

    for start, end in sorted(edits, reverse=True):
        source = source[:start] + source[end:]
    code = re.sub(r"(?m)^[ \t]+(?=\r?$)", "", source.decode("utf-8"))
    num_replacements = len(edits)

    if num_replacements > 0:
        print(f"    - Removed {num_replacements} conflicting 'pattern' arguments from UUID fields.")
    else:
        print("    - No conflicting 'pattern' arguments found in UUID fields.")

    return code


def remove_redundant_model_configs(content: str) -> str:
    """
    Finds and removes the boilerplate `model_config` dicts as it is handled by the APIModel base model
    """
    print("    - Removing redundant `model_config` blocks...")

    tree = ast.parse(content)
    config_only_classes = {
        node.body[0].lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.ClassDef)
        and len(node.body) == 1
        and isinstance(node.body[0], ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "model_config" for target in node.body[0].targets)
    }
    pattern = re.compile(r'^[ \t]+model_config = ConfigDict\(\s*extra="forbid",?\s*\)[ \t]*(?:\r?\n|$)', re.MULTILINE)

    def replace_config(match):
        line = content.count("\n", 0, match.start()) + 1
        return "    pass\n" if line in config_only_classes else ""

    cleaned_content, num_replacements = pattern.subn(replace_config, content)

    if num_replacements > 0:
        print(f"      - Successfully removed {num_replacements} redundant config blocks.")
    else:
        print("      - Warning: No redundant config blocks were found to remove.")

    return cleaned_content


def accept_empty_measure_type(content: str) -> str:
    """Read the empty measure type of released Tapir versions as Default.

    Archicad 30 added measure types that Tapir up to 3.1.0 sends as "", which its schema
    does not allow. One such property would make the whole property list invalid.
    """
    name = "PropertyMeasureType"
    classes = [node for node in ast.parse(content).body if isinstance(node, ast.ClassDef) and node.name == name]
    if len(classes) != 1 or not any(
        isinstance(item, ast.Assign) and ast.unparse(item) == "DEFAULT = 'Default'" for item in classes[0].body
    ):
        raise ValueError(f"Review the empty measure type: {name} has no DEFAULT member")
    lines = content.splitlines(keepends=True)
    lines.insert(
        classes[0].end_lineno,
        """
    @classmethod
    def _missing_(cls, value: object) -> PropertyMeasureType | None:
        # Tapir up to 3.1.0 sends "" for the measure types that Archicad 30 added.
        return cls.DEFAULT if value == "" else None
""",
    )
    return "".join(lines)


def assemble_final_file(content: str) -> str:
    """Adds a standard header, removes the old one, and performs final formatting."""
    print("    - Step 3: Assembling final file with standard header...")

    # Remove the original datamodel-codegen header and all import lines
    body = re.sub(r"^#.*?\n\n", "", content, flags=re.DOTALL)
    body = re.sub(r"^(from|import).*\n", "", body, flags=re.MULTILINE)

    pydantic_import = "from pydantic import Field"
    if "@model_validator(" in body:
        pydantic_import += ", model_validator"
    if re.search(r"\bConfigDict\b", body):
        pydantic_import += ", ConfigDict"
    if re.search(r"\bRootModel\b", body):
        pydantic_import += ", RootModel"

    header = [
        "from __future__ import annotations",
        "from typing import Any, Literal, Annotated, TypeAlias, TYPE_CHECKING, overload",
        "from uuid import UUID",
        "from enum import Enum, IntEnum",
        pydantic_import,
        "",
        "from multiconn_archicad.models.base import APIModel",
        "from multiconn_archicad.models.union import UnionModel, bind_variants",
        "",
        "### This file is automatically generated and surgically cleaned. Do not edit directly. ###",
    ]
    final_header = "\n".join(header)

    # Reassemble the file with the new header and standardize spacing
    full_content = final_header + "\n\n\n" + body.strip()
    full_content = re.sub(r"\n+(?=(class |[A-Z]\w+\s*:\s*TypeAlias))", "\n\n\n", full_content)
    full_content = re.sub(r"\n{4,}", "\n\n\n", full_content)

    return full_content.strip() + "\n"


if __name__ == "__main__":
    main()
