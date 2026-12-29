"""Discover required-field records and project their Python constructor families."""

from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Literal

# Compatibility names only: validation always comes from the current schema.
CONDITIONAL_OBJECT_MODELS = {
    "DatabaseIdAndWindowType": {"DatabaseByWindowType": ("windowType",), "DatabaseById": ("databaseId",)},
    "SetActiveGraphicalOverrideCombinationParameters": {
        "ActiveGraphicalOverrideCombinationById": ("combinationId",),
        "ActiveGraphicalOverrideCombinationByName": ("name",),
    },
    "Hole2D": {"Hole2DWithOutline": ("polygonOutline",), "Hole2DWithLegacyCoordinates": ("polygonCoordinates",)},
    "TextCreationData": {"TextDataWithText": ("text",), "TextDataWithRuns": ("runs",)},
    "FindModelViewOptionParameters": {
        "ModelViewOptionById": ("modelViewOptionId",),
        "ModelViewOptionByName": ("name",),
    },
    "SetActiveRenovationFilterParameters": {
        "ActiveRenovationFilterById": ("renovationFilterId",),
        "ActiveRenovationFilterByName": ("name",),
    },
    "LibraryPartScriptsUpdate": {
        "LibraryPartScriptDataWithScripts": ("scripts",),
        "LibraryPartScriptDataWithDeletions": ("deleteScripts",),
    },
    "TextMeasurementData": {"TextMeasurementByFontIndex": ("fontIndex",), "TextMeasurementByFontName": ("fontName",)},
    "ElementFromAnalyticalMemberData": {
        "ElementFromCurveMemberData": ("curveMember",),
        "ElementFromSurfaceMemberData": ("surfaceMember",),
        "ElementFromSegmentedSurfaceMembersData": ("segmentedSurfaceMembers",),
    },
    "ElementPropertyValue": {
        "ElementPropertyValueWithValue": ("propertyValue",),
        "ElementPropertyValueWithStatus": ("valueStatus",),
    },
    "ModelViewOptionDetailsSelector": {
        "ModelViewOptionDetailsById": ("modelViewOptionId",),
        "ModelViewOptionDetailsByName": ("name",),
    },
    "LibraryPartIdentifier": {
        "LibraryPartIdentifierByIndex": ("index",),
        "LibraryPartIdentifierByName": ("name",),
        "LibraryPartIdentifierByUniqueId": ("unId",),
    },
    "LibraryPartIndexOrPath": {"LibraryPartLookupByIndex": ("index",), "LibraryPartLookupByPath": ("path",)},
    "LibraryPartNameOrIndex": {"LibraryPartScriptsByName": ("name",), "LibraryPartScriptsByIndex": ("index",)},
    "LibraryToRemove": {"LibraryRemovalByName": ("name",), "LibraryRemovalByPath": ("path",)},
    "Set3DProjectionSettingsParameters": {
        "PerspectiveProjectionSettings": ("perspective",),
        "AxonometricProjectionSettings": ("axonometry",),
    },
    "RoofLevel": {
        "RoofLevelWithLevelHeight": ("levelHeight", "levelAngle"),
        "RoofLevelWithHeight": ("height", "angle"),
    },
}

CONDITIONAL_OBJECT_LOCATIONS = {
    ("CreateTextsParameters", "properties", "textsData", "items"): "TextCreationData",
    ("MeasureTextsParameters", "properties", "texts", "items"): "TextMeasurementData",
    (
        "GetModelViewOptionDetailsParameters",
        "properties",
        "modelViewOptions",
        "items",
    ): "ModelViewOptionDetailsSelector",
}

_ANNOTATIONS = {"title", "description", "$comment", "examples"}
_SCHEMA_MAPS = {"properties", "patternProperties", "$defs", "definitions", "dependentSchemas"}
_SCHEMA_LISTS = {"anyOf", "oneOf", "allOf", "prefixItems"}
_SCHEMA_VALUES = {"items", "additionalProperties", "unevaluatedProperties", "contains", "not", "if", "then", "else"}


def _without_annotations(value):
    """Ignore schema annotations, preserving property names and literal JSON data."""
    if not isinstance(value, dict):
        return deepcopy(value)
    result = {}
    for key, child in value.items():
        if key in _ANNOTATIONS:
            continue
        if key in _SCHEMA_MAPS and isinstance(child, dict):
            result[key] = {name: _without_annotations(schema) for name, schema in child.items()}
        elif key in _SCHEMA_LISTS and isinstance(child, list):
            result[key] = [_without_annotations(schema) for schema in child]
        elif key in _SCHEMA_VALUES:
            result[key] = _without_annotations(child)
        else:
            result[key] = deepcopy(child)
    return result


def _resolve(node, definitions, seen=frozenset()):
    if not isinstance(node, dict):
        raise ValueError("Expected an object schema")
    if "$ref" not in node:
        return deepcopy(node)
    if set(node) - {"$ref", *_ANNOTATIONS}:
        raise ValueError("Conditional model references with constraint siblings need review")
    ref = node["$ref"]
    if not isinstance(ref, str) or not ref.startswith("#/$defs/"):
        raise ValueError(f"Unsupported conditional model reference: {ref!r}")
    name = ref[8:].replace("~1", "/").replace("~0", "~")
    if name in seen:
        raise ValueError(f"Recursive conditional model reference: {name}")
    result = _resolve(definitions[name], definitions, seen | {name})
    result.update({key: value for key, value in node.items() if key in _ANNOTATIONS})
    return result


@dataclass
class ConditionalObjectContract:
    schema: dict[str, Any]
    groups: tuple[tuple[str, ...], ...]
    operator: Literal["anyOf", "oneOf"]


@dataclass
class ConditionalObjectFamily:
    name: str
    path: tuple[str, ...]
    contract: ConditionalObjectContract
    variants: dict[str, tuple[str, ...]]


def conditional_object_contract(definitions, name):
    """Accept shared-property anyOf/oneOf records and equivalent referenced forms."""
    root = _resolve(definitions[name], definitions)
    operators = [key for key in ("anyOf", "oneOf") if key in root]
    if len(operators) != 1 or "allOf" in root:
        raise ValueError(f"{name}: expected one required-field union; review compatibility policy")
    operator = operators[0]
    variants = root[operator]
    if not isinstance(variants, list) or len(variants) < 2:
        raise ValueError(f"{name}: expected at least two required-field alternatives")
    shared = {key: value for key, value in root.items() if key != operator}
    if all(isinstance(branch, dict) and set(branch) - _ANNOTATIONS == {"required"} for branch in variants):
        branches = []
        for branch in variants:
            lists = (shared.get("required", []), branch["required"])
            for fields in lists:
                if (
                    not isinstance(fields, list)
                    or any(not isinstance(key, str) for key in fields)
                    or len(fields) != len(set(fields))
                ):
                    raise ValueError(f"{name}: invalid required-field alternative")
            branches.append(
                {**deepcopy(shared), "required": list(dict.fromkeys(key for fields in lists for key in fields))}
            )
    elif set(shared) <= _ANNOTATIONS | {"type"}:
        if "type" in shared and shared["type"] != "object":
            raise ValueError(f"{name}: conditional record must be an object")
        branches = [_resolve(branch, definitions) for branch in variants]
    else:
        raise ValueError(f"{name}: unsupported {operator} siblings; review compatibility policy")
    common = {key: value for key, value in branches[0].items() if key != "required"}
    if common.get("type") != "object" or not isinstance(common.get("properties"), dict):
        raise ValueError(f"{name}: expected an object with declared properties")
    if set(common) - (_ANNOTATIONS | {"type", "properties", "additionalProperties"}):
        raise ValueError(f"{name}: unsupported shared object constraints need review")
    if not isinstance(common.get("additionalProperties", True), bool):
        raise ValueError(f"{name}: typed additional properties need review")
    for branch in branches:
        other = {key: value for key, value in branch.items() if key != "required"}
        if _without_annotations(other) != _without_annotations(common):
            raise ValueError(f"{name}: alternatives differ beyond required fields; cannot merge safely")
        required = branch.get("required", [])
        if (
            not isinstance(required, list)
            or any(not isinstance(key, str) for key in required)
            or not set(required) <= common["properties"].keys()
            or len(required) != len(set(required))
        ):
            raise ValueError(f"{name}: invalid required-field alternative")
    required = set.intersection(*(set(branch.get("required", [])) for branch in branches))
    common["required"] = [key for key in common["properties"] if key in required]
    common.update({key: value for key, value in shared.items() if key in _ANNOTATIONS})
    groups = tuple(tuple(key for key in branch.get("required", []) if key not in required) for branch in branches)
    if len({frozenset(group) for group in groups}) != len(groups):
        raise ValueError(f"{name}: duplicate required-field alternative")
    return ConditionalObjectContract(common, groups, operator)


def _variant_names(name, contract, helpers):
    for helper, fields in helpers.items():
        if not any(set(fields) == set(group) for group in contract.groups):
            raise ValueError(f"{name}: published helper {helper} no longer matches a current alternative")
    variants = {}
    for group in contract.groups:
        matches = [helper for helper, fields in helpers.items() if set(fields) == set(group)]
        suffix = "And".join(field[0].upper() + field[1:] for field in group) or "CommonFields"
        helper = matches[0] if matches else name + "With" + suffix
        if not helper.isidentifier() or helper in variants or helper == name:
            raise ValueError(f"{name}: conflicting or invalid helper name {helper}")
        variants[helper] = group
    return variants


def conditional_object_variants(definitions, name, helpers):
    """Name every current branch, retaining the published constructor names."""
    return _variant_names(name, conditional_object_contract(definitions, name), helpers)


def _schema_nodes(node, path):
    if not isinstance(node, dict):
        return
    yield path, node
    for key, child in node.items():
        if key in _SCHEMA_MAPS and isinstance(child, dict):
            for name, schema in child.items():
                yield from _schema_nodes(schema, (*path, key, name))
        elif key in _SCHEMA_LISTS and isinstance(child, list):
            for index, schema in enumerate(child):
                yield from _schema_nodes(schema, (*path, key, str(index)))
        elif key in _SCHEMA_VALUES:
            yield from _schema_nodes(child, (*path, key))


def conditional_object_families(schema, *, policies=None):
    """Discover eligible objects; compatibility metadata supplies names, not eligibility."""
    definitions = schema["$defs"]
    registry = CONDITIONAL_OBJECT_MODELS if policies is None else policies
    families = {}
    for owner, definition in definitions.items():
        for path, node in _schema_nodes(definition, (owner,)):
            if not any(key in node for key in ("anyOf", "oneOf")):
                continue
            name = owner if len(path) == 1 else CONDITIONAL_OBJECT_LOCATIONS.get(path)
            if name is None:
                if any(key in path for key in ("anyOf", "oneOf", "allOf")):
                    continue
                suffix = "".join(part[0].upper() + part[1:] for part in path[1:] if part != "properties")
                name = owner + suffix
            if policies is not None and name not in registry:
                continue
            try:
                contract = conditional_object_contract({**definitions, name: node}, name)
            except ValueError:
                alternatives = node.get("anyOf", node.get("oneOf", []))
                required_only = (
                    isinstance(alternatives, list)
                    and alternatives
                    and all(
                        isinstance(branch, dict) and set(branch) - _ANNOTATIONS == {"required"}
                        for branch in alternatives
                    )
                )
                if name in registry or required_only:
                    raise
                continue
            if name in families or (len(path) > 1 and name in definitions):
                raise ValueError(f"{name}: conditional object name conflicts at {path}")
            variants = _variant_names(name, contract, registry.get(name, {}))
            families[name] = ConditionalObjectFamily(name, path, contract, variants)
    if policies is not None and registry.keys() - families.keys():
        raise ValueError(f"Missing conditional objects: {sorted(registry.keys() - families.keys())}")
    for family in families.values():
        if any(
            other.path != family.path and other.path[: len(family.path)] == family.path for other in families.values()
        ):
            raise ValueError(f"{family.name}: nested conditional families need explicit shared definitions")
    return families


def prepare_model_schema(schema, *, pydantic, policies=None):
    """Project constructors without changing the released/patched wire snapshots."""
    families = conditional_object_families(schema, policies=policies)
    result = deepcopy(schema)
    definitions = result["$defs"]
    for name, family in families.items():
        contract = family.contract
        if len(family.path) > 1:
            node = definitions
            for key in family.path[:-1]:
                node = node[int(key)] if isinstance(node, list) else node[key]
            original = node[family.path[-1]]
            node[family.path[-1]] = {"$ref": f"#/$defs/{name}"}
            definitions[name] = original
        for helper, fields in family.variants.items():
            expected = deepcopy(contract.schema)
            expected["required"] = [*expected["required"], *fields]
            if helper in definitions:
                actual = _resolve(definitions[helper], definitions)
                if set(actual.get("required", [])) != set(expected["required"]) or _without_annotations(
                    {k: v for k, v in actual.items() if k != "required"}
                ) != _without_annotations({k: v for k, v in expected.items() if k != "required"}):
                    raise ValueError(f"{name}: published helper {helper} conflicts with current schema")
            else:
                definitions[helper] = expected
        if pydantic:
            definitions[name] = contract.schema
        elif all("required" in branch for branch in definitions[name][contract.operator]):
            definitions[name] = {
                contract.operator: [{"$ref": f"#/$defs/{helper}"} for helper in family.variants],
                **{key: value for key, value in definitions[name].items() if key in _ANNOTATIONS},
            }
    return result
