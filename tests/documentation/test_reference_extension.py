"""Check static extraction of generated command and model documentation."""

from pathlib import Path
import sys

import griffe


def test_reference_preserves_parameters_and_pydantic_field_descriptions():
    package_was_imported = "multiconn_archicad" in sys.modules
    package = griffe.load(
        "multiconn_archicad",
        search_paths=[Path(__file__).resolve().parents[2] / "src"],
        allow_inspection=False,
        extensions=griffe.load_extensions("scripts/reference_extension.py:ReferenceExtension", "griffe_pydantic"),
    )
    method = package["clients.unified_api.official.element_listing.ElementListingCommands.get_elements_by_type"]
    sections = method.docstring.parse(griffe.Parser.google, returns_multiple_items=False, returns_named_value=False)
    parameters = next(section for section in sections if section.kind == griffe.DocstringSectionKind.parameters)
    assert [parameter.name for parameter in parameters.value] == ["element_type"]
    returns = next(section for section in sections if section.kind == griffe.DocstringSectionKind.returns)
    assert returns.value[0].description == "A list of elements."

    for path, expected in (
        ("tapir.analytical.AnalyticalCommands.create_analytical_loads", "loads"),
        (
            "tapir.ifc.IfcCommands.remove_ifc_classification_references_of_elements",
            "element_ifc_classification_references",
        ),
    ):
        wrapped = package["clients.unified_api." + path]
        sections = wrapped.docstring.parse(griffe.Parser.google)
        parameters = next(section for section in sections if section.kind == griffe.DocstringSectionKind.parameters)
        assert parameters.value[0].name == expected
        assert parameters.value[0].description

    wrapped_return = package["clients.unified_api.tapir.analytical.AnalyticalCommands.get_analytical_loads"]
    sections = wrapped_return.docstring.parse(
        griffe.Parser.google, returns_multiple_items=False, returns_named_value=False
    )
    returns = next(section for section in sections if section.kind == griffe.DocstringSectionKind.returns)
    assert returns.value[0].description.startswith("The load of each element")

    type_only = package["clients.unified_api.tapir.analytical.AnalyticalCommands.get_analytical_members"]
    sections = type_only.docstring.parse(griffe.Parser.google, returns_multiple_items=False, returns_named_value=False)
    returns = next(section for section in sections if section.kind == griffe.DocstringSectionKind.returns)
    assert returns.value[0].description == ""

    model = package["models.official.types.ElementId"]
    assert "pydantic-model" in model.labels
    assert "pydantic-field" in model["guid"].labels
    assert "RFC 4122" in model["guid"].docstring.value
    assert ("multiconn_archicad" in sys.modules) == package_was_imported
