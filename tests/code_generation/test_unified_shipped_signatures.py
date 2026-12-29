import ast
from importlib import import_module
from typing import get_type_hints
from unittest.mock import MagicMock
from uuid import UUID

from multiconn_archicad.clients.unified_api.tapir.navigator import NavigatorCommands
from multiconn_archicad.clients.unified_api.tapir.property import PropertyCommands
from multiconn_archicad.clients.unified_api.tapir.project import ProjectCommands
from multiconn_archicad.models.tapir.types import (
    ElementId,
    ElementIdArrayItem,
    ElementPropertyValue,
    ElementPropertyValueWithValue,
    PropertyId,
    PropertyValue,
    WouldDeleteExecutionResult,
)
from code_generation.unified.api_generator.shipped_signatures import extract_signatures, load_shipped_signatures


def test_constructible_parameter_families_keep_the_parameters_call_shape():
    generator = import_module("code_generation.unified.api_generator.02_generate_method_code")
    test_generator = import_module("code_generation.unified.api_generator.05_generate_command_tests")
    for name in (
        "FindModelViewOption",
        "SetActiveGraphicalOverrideCombination",
        "SetActiveRenovationFilter",
        "Set3DProjectionSettings",
    ):
        model = getattr(generator.tapir_commands, name + "Parameters")
        assert isinstance(model, type)
        assert test_generator.is_union(model)
        generated = generator.generate_method_code(
            {"name": name, "source": "tapir", "description": "Choose a selector."}
        )
        args = ast.parse(generated["method_code"]).body[0].args
        assert [arg.arg for arg in args.args] == ["self", "parameters"]
        assert not args.kwonlyargs
        assert "validate_python(parameters)" in generated["method_code"]


def test_shipped_signature_extractor_records_keyword_only_arguments():
    source = """
class ProjectCommands:
    def save_as_module_file(self, path, elements=None, *, overwrite=None) -> None:
        return self._core.post_tapir_command("SaveAsModuleFile", {})

    def save_as_module_file_dry_run(self, path) -> str:
        return self._core.post_tapir_command("SaveAsModuleFile", {})
"""
    assert extract_signatures(source, "post_tapir_command") == {
        "SaveAsModuleFile": {
            "save_as_module_file": {
                "parameters": ["path", "elements", "*", "overwrite"],
                "returns": "None",
                "return_field": None,
            },
            "save_as_module_file_dry_run": {"parameters": ["path"], "returns": "str", "return_field": None},
        }
    }


def test_generator_preserves_shipped_order_and_keyword_only_arguments():
    generator = import_module("code_generation.unified.api_generator.02_generate_method_code")
    command = {"name": "SaveAsModuleFile", "source": "tapir", "description": "Save a module."}
    baseline = load_shipped_signatures()["tapir"][command["name"]]["save_as_module_file"]
    for params in (baseline["parameters"], [*baseline["parameters"], "*", "overwrite"]):
        shipped = {"save_as_module_file": {**baseline, "parameters": params}}
        generated = generator.generate_method_code(command, shipped)
        signature = ast.parse(generated["method_code"]).body[0].args
        assert [arg.arg for arg in signature.args] == ["self", "module_file_path", "elements"]
        assert [arg.arg for arg in signature.kwonlyargs] == ["overwrite"]


def test_snapshot_tracks_direct_and_adapter_projections():
    shipped = load_shipped_signatures()["tapir"]
    assert shipped["CreatePropertyDefinitions"]["create_property_definitions"]["return_field"] == "propertyIds"
    assert shipped["DeleteElements"]["delete_elements"]["return_field"] == "executionResults"
    assert shipped["DeleteElements"]["delete_elements_dry_run"]["return_field"] is None


def test_property_definitions_keep_list_and_expose_warnings_on_companion():
    core = MagicMock()
    core.post_tapir_command.return_value = {
        "propertyIds": [{"propertyId": {"guid": str(UUID(int=1))}}],
        "warnings": ["Setting ignored"],
    }
    api = PropertyCommands(core)
    ids = api.create_property_definitions([])
    assert ids[0].propertyId.guid == UUID(int=1)
    core.post_tapir_command.assert_called_once_with("CreatePropertyDefinitions", {"propertyDefinitions": []})
    core.post_tapir_command.reset_mock()
    result = api.create_property_definitions_result([])
    assert result.propertyIds == ids and result.warnings == ["Setting ignored"]
    core.post_tapir_command.assert_called_once_with("CreatePropertyDefinitions", {"propertyDefinitions": []})


def test_navigator_companion_preserves_explicit_dry_run_and_preview_items():
    core = MagicMock()
    core.post_tapir_command.return_value = {
        "dryRun": True,
        "executionResults": [{"success": True, "wouldDelete": True}],
    }
    api = NavigatorCommands(core)
    payload = {"navigatorItemIds": [], "dryRun": True, "deleteSubsetContents": True}
    items = api.delete_navigator_items([], dry_run=True, delete_subset_contents=True)
    assert isinstance(items[0], WouldDeleteExecutionResult)
    core.post_tapir_command.assert_called_once_with("DeleteNavigatorItems", payload)
    core.post_tapir_command.reset_mock()
    result = api.delete_navigator_items_result([], dry_run=True, delete_subset_contents=True)
    assert result.dryRun and result.executionResults == items
    core.post_tapir_command.assert_called_once_with("DeleteNavigatorItems", payload)


def test_library_part_creation_keeps_shipped_positional_order_before_new_origin():
    generator = import_module("code_generation.unified.api_generator.02_generate_method_code")
    command = {"name": "CreateLibraryPartFromElements", "source": "tapir", "description": "Create a library part."}
    shipped = load_shipped_signatures()["tapir"][command["name"]]
    generated = generator.generate_method_code(command, shipped)
    signature = ast.parse(generated["method_code"]).body[0].args
    assert [arg.arg for arg in signature.args] == [
        "self",
        "name",
        "elements",
        "parent_id",
        "parent_name",
        "folder",
        "library_folder",
        "overwrite",
        "placeable",
        "scripts",
        "comment",
        "keywords",
    ]
    assert [arg.arg for arg in signature.kwonlyargs] == ["origin"]


def test_legacy_module_file_positional_call_binds_elements():
    core = MagicMock()
    core.post_tapir_command.return_value = {"success": True}
    guid = UUID(int=1)
    elements = [ElementIdArrayItem(elementId=ElementId(guid=guid))]
    ProjectCommands(core).save_as_module_file("module.mod", elements, overwrite=False)
    core.post_tapir_command.assert_called_once_with(
        "SaveAsModuleFile",
        {"moduleFilePath": "module.mod", "elements": [{"elementId": {"guid": str(guid)}}], "overwrite": False},
    )


def test_property_write_keeps_execution_results_and_separate_dry_run():
    core = MagicMock()
    core.post_tapir_command.return_value = {"executionResults": [{"success": True}]}
    guid = UUID(int=1)
    value = ElementPropertyValueWithValue(
        elementId=ElementId(guid=guid), propertyId=PropertyId(guid=guid), propertyValue=PropertyValue(value="12")
    )
    commands = PropertyCommands(core)
    payload = {"elementPropertyValues": [value.model_dump(mode="json")]}
    result = commands.set_property_values_of_elements([value])
    assert result[0].success
    core.post_tapir_command.assert_called_once_with("SetPropertyValuesOfElements", payload)
    assert (
        get_type_hints(PropertyCommands.set_property_values_of_elements)["element_property_values"]
        == list[ElementPropertyValue]
    )

    core.post_tapir_command.reset_mock()
    core.post_tapir_command.return_value = {
        "dryRun": True,
        "executionResults": [{"success": True, "wouldChange": {"oldValue": "5", "newValue": "12"}}],
    }
    preview = commands.set_property_values_of_elements_dry_run([value])
    assert preview.dryRun
    assert preview.executionResults[0].wouldChange.newValue == "12"
    core.post_tapir_command.assert_called_once_with("SetPropertyValuesOfElements", {**payload, "dryRun": True})
