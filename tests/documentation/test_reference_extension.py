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

    model = package["models.official.types.ElementId"]
    assert "pydantic-model" in model.labels
    assert "pydantic-field" in model["guid"].labels
    assert "RFC 4122" in model["guid"].docstring.value
    assert ("multiconn_archicad" in sys.modules) == package_was_imported
