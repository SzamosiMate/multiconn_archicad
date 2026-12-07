"""GetDetailsOfElements generation: partial models, API adaptation and test fixtures.

Shared pipeline stages delegate here; runtime validation lives in
multiconn_archicad.clients.element_details and has no code-generation dependency.
"""

import ast
from copy import deepcopy
import textwrap
from typing import Callable

from code_generation.shared.utils import camel_to_snake


def _allows_none(annotation: ast.expr) -> bool:
    if isinstance(annotation, ast.BinOp) and isinstance(annotation.op, ast.BitOr):
        return _allows_none(annotation.left) or _allows_none(annotation.right)
    return isinstance(annotation, ast.Constant) and annotation.value is None


def projected_element_details(source: str, *, typed_dict: bool = False) -> str:
    tree = ast.parse(source)
    if any(isinstance(node, ast.ClassDef) and node.name == "ProjectedDetailsOfElement" for node in tree.body):
        raise ValueError("ProjectedDetailsOfElement already exists; review the projection derivation")
    matches = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "DetailsOfElement"]
    if len(matches) != 1:
        raise ValueError("Expected one DetailsOfElement definition for projection generation")
    model = deepcopy(matches[0])
    model.name = "ProjectedDetailsOfElement"
    if typed_dict:
        # With postponed annotations, runtime TypedDict key sets cannot resolve
        # NotRequired reliably. total=False also makes runtime introspection right.
        model.keywords = [ast.keyword("total", ast.Constant(False))]
    fields = [node for node in model.body if isinstance(node, ast.AnnAssign)]
    if not fields or len(model.body) != len(fields) + 1 or ast.get_docstring(model) is None:
        raise ValueError("DetailsOfElement is no longer a simple field record; review its projection")
    model.body[0] = ast.Expr(
        ast.Constant(
            "Selected element details. Unreturned attributes are None; use model_fields_set or "
            "model_dump(exclude_unset=True) to inspect which fields were returned."
            if not typed_dict
            else "Selected element details; only returned keys are present."
        )
    )
    required = []
    for field in fields:
        if typed_dict:
            if not (
                isinstance(field.annotation, ast.Subscript) and ast.unparse(field.annotation.value) == "NotRequired"
            ):
                field.annotation = ast.Subscript(ast.Name("NotRequired"), field.annotation)
            continue
        has_default = False
        if isinstance(field.value, ast.Call) and ast.unparse(field.value.func) == "Field":
            call = field.value
            if any(keyword.arg == "default_factory" for keyword in call.keywords):
                raise ValueError("Review the new DetailsOfElement default factory before projecting it")
            default = next((kw.value for kw in call.keywords if kw.arg == "default"), None)
            if call.args:
                default = call.args[0]
            has_default = isinstance(default, ast.Constant) and default.value is not Ellipsis
            call.args = []
            call.keywords = [kw for kw in call.keywords if kw.arg != "default"]
            call.keywords.insert(0, ast.keyword("default", ast.Constant(None)))
        elif field.value is None:
            field.value = ast.Constant(None)
        else:
            raise ValueError("Review the new DetailsOfElement field default before projecting it")
        if not has_default:
            required.append(ast.unparse(field.target))
        if not _allows_none(field.annotation):
            field.annotation = ast.BinOp(field.annotation, ast.BitOr(), ast.Constant(None))

    if required:
        # Missing fields are allowed; explicitly returned nulls retain the full
        # model's non-null contract. Nested validation stays with Pydantic.
        validator = ast.parse(f"""
@model_validator(mode="before")
@classmethod
def _reject_null_required_values(cls, value: Any) -> Any:
    if isinstance(value, dict):
        for name in {tuple(required)!r}:
            if name in value and value[name] is None:
                raise ValueError(f"{{name}} cannot be null when returned")
    return value
""").body[0]
        model.body.append(validator)
    return ast.unparse(ast.fix_missing_locations(model))


def generate_element_details_method(command_details: dict, build_docstring: Callable[..., str]) -> dict:
    """Render two ordinary companion methods; no overloads or method AST rewriting."""
    # Model generation also imports this module, before the final models exist.
    from multiconn_archicad.models.tapir.commands import GetDetailsOfElementsParameters, GetDetailsOfElementsResult

    parameters = [
        ("elements", "None | list[ElementIdArrayItem]"),
        ("fields", "list[ElementDetailsField]"),
        ("filter", "ElementTypeFloorLayerFilter | None"),
        ("additionalFields", "None | list[ElementDetailsAdditionalField]"),
        ("readFromOtherDatabases", "None | bool"),
    ]
    if set(GetDetailsOfElementsParameters.model_fields) != {name for name, _ in parameters}:
        raise ValueError("Review the changed GetDetailsOfElements parameters before generating its two methods")
    if set(GetDetailsOfElementsResult.model_fields) != {"detailsOfElements"}:
        raise ValueError("Review the changed GetDetailsOfElements result before generating its two methods")
    variants = []
    for projected in (False, True):
        name = "get_projected_details_of_elements" if projected else "get_details_of_elements"
        detail_type = "ProjectedDetailsOfElement" if projected else "DetailsOfElement"
        returns = f"list[{detail_type} | ElementHeaderFromOtherDatabase | ErrorItem]"
        params = [(wire, hint) for wire, hint in parameters if projected or wire != "fields"]
        declarations, param_docs = ["self"], []
        for wire, hint in params:
            python_name = camel_to_snake(wire)
            if wire != "elements" and "*" not in declarations:
                declarations.append("*")
            default = "" if wire == "fields" else " = None"
            declarations.append(f"{python_name}: {hint}{default}")
            description = GetDetailsOfElementsParameters.model_fields[wire].description
            if not projected and wire == "additionalFields":
                description = "Optional extra fields in addition to the complete ordinary details. Unavailable values may be omitted."
            param_docs.append(f"{python_name} ({hint}): {description}")
        signature = f"def {name}(\n    {',\n    '.join(declarations)}\n) -> {returns}:"
        description = (
            "Gets only the selected fields of element details, skipping computation of unselected data. "
            "fields is required and must be nonempty. With elements omitted, matching elements always include elementId. "
            "Unreturned attributes are None; use model_fields_set or model_dump(exclude_unset=True) to inspect returned fields."
            if projected
            else "Gets complete element details. When elements is omitted, all elements matching the optional filter are queried; "
            "an empty elements list returns no details. Use get_projected_details_of_elements to select response fields."
        )
        description += " Per-element errors and other-database headers remain separate result models in input order."
        doc = build_docstring(
            description, param_docs, (returns, GetDetailsOfElementsResult.model_fields["detailsOfElements"].description)
        )
        body = [
            "params_dict = {",
            *[f"    {wire!r}: {camel_to_snake(wire)}," for wire, _ in params],
            "}",
            "validated_params = GetDetailsOfElementsParameters(**params_dict)",
        ]
        validator = "validate_projected_element_details_response" if projected else "validate_element_details_response"
        imports = [f"from multiconn_archicad.clients.element_details import {validator}"]
        if projected:
            body.append("require_projected_fields(validated_params)")
            imports.append("from multiconn_archicad.clients.element_details import require_projected_fields")
        body += [
            "response_dict = self._core.post_tapir_command(",
            '    "GetDetailsOfElements",',
            '    validated_params.model_dump(mode="json", by_alias=True, exclude_none=True, exclude_defaults=True),',
            ")",
            f"return {validator}(response_dict, validated_params)",
        ]
        types = {
            "ElementIdArrayItem",
            "ElementTypeFloorLayerFilter",
            "ElementDetailsAdditionalField",
            "ElementHeaderFromOtherDatabase",
            "ErrorItem",
            detail_type,
        }
        if projected:
            types.add("ElementDetailsField")
        variant = {
            "python_name": name,
            "method_code": signature
            + "\n"
            + textwrap.indent(doc, "    ")
            + "\n"
            + textwrap.indent("\n".join(body), "    "),
            "command_model_dependencies": ["GetDetailsOfElementsParameters"],
            "type_model_dependencies": sorted(types),
            "result_model_name": "GetDetailsOfElementsResult",
            "alias_property_name": "detailsOfElements",
            "extra_imports": imports,
        }
        variant["required_parameters" if projected else "omitted_parameters"] = ["fields"]
        variants.append(variant)
    full, projected = variants
    full["companion_methods"] = [projected]
    return full


def prepare_element_details_test_schema(definitions: dict, model_name: str) -> None:
    """Supply complete headers when generated requests and responses are independent."""
    if model_name != "GetDetailsOfElementsResult":
        return
    # These are full-response fixtures valid for any selected fields, including
    # automatic identifiers. Real projections have command-specific unit tests.
    for name, required in (
        ("DetailsOfElement", ["elementId"]),
        ("ElementHeaderFromOtherDatabase", ["elementId", "type", "floorIndex", "layerIndex", "drawIndex"]),
    ):
        record = definitions[name]
        record["required"] = list(dict.fromkeys([*record.get("required", []), *required]))
