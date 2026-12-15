import pytest

from code_generation.tapir.cancellation import cancellable_commands


def test_only_command_level_cancelled_flag_marks_partial_reads():
    definitions = {
        "CancelledFlag": {"type": "boolean", "enum": [True]},
        "DirectResult": {"properties": {"cancelled": {"$ref": "#/$defs/CancelledFlag"}}},
        "ListingResult": {"$ref": "#/$defs/SharedResult"},
        "SharedResult": {"oneOf": [{"$ref": "#/$defs/DirectResult"}, {"type": "string"}]},
        "PickerResult": {"properties": {"cancelled": {"type": "boolean"}}},
        "BatchResult": {"properties": {"items": {"type": "array", "items": {"$ref": "#/$defs/DirectResult"}}}},
        "CycleResult": {"$ref": "#/$defs/CycleResult"},
    }
    names = ["Direct", "Listing", "Batch", "Picker", "Cycle", "NoResult"]
    assert cancellable_commands(names, definitions) == {"Direct", "Listing"}
    definitions["CancelledFlag"]["enum"] = [True, False]
    with pytest.raises(ValueError, match="CancelledFlag"):
        cancellable_commands(names, definitions)


def test_completed_response_projection_preserves_interactive_flags_and_nested_records():
    from jsonschema import Draft7Validator

    from code_generation.unified.api_generator.response_contract import reachable_response_schema

    definitions = {
        "CancelledFlag": {"type": "boolean", "enum": [True]},
        "Read": {"properties": {"cancelled": {"$ref": "#/$defs/CancelledFlag"}}},
    }
    wire = {"anyOf": [{"$ref": "#/$defs/Read"}]}
    projected = reachable_response_schema(wire, definitions, "tapir")
    validator = Draft7Validator({"$defs": definitions, **projected})
    assert validator.is_valid({})
    assert not validator.is_valid({"cancelled": True})
    assert definitions["Read"]["properties"]["cancelled"] == {"$ref": "#/$defs/CancelledFlag"}
    assert reachable_response_schema(wire, definitions, "official") == wire
    picker = {"properties": {"cancelled": {"type": "boolean"}, "nested": {"$ref": "#/$defs/Read"}}}
    assert reachable_response_schema(picker, definitions, "tapir") == picker
