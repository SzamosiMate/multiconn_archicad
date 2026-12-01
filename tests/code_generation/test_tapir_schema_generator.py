import importlib

import pytest
from jsonschema import Draft201909Validator
from code_generation.tapir.generation_audit import audit_numeric_bounds


normalize_numeric_bounds = importlib.import_module(
    "code_generation.tapir.model_generators.01_schema_generator"
).normalize_numeric_bounds


def test_normalizes_released_boolean_bounds_without_changing_literal_data():
    schema = {
        "type": "object",
        "properties": {
            "exclusiveMinimum": {"type": "number", "minimum": 0, "exclusiveMinimum": True},
            "interval": {
                "type": "number",
                "minimum": -1,
                "exclusiveMinimum": False,
                "maximum": 2,
                "exclusiveMaximum": True,
            },
            "modern": {"type": "number", "exclusiveMinimum": 0},
            "literal": {"const": {"minimum": 0, "exclusiveMinimum": True}},
        },
    }
    result = normalize_numeric_bounds(schema)
    assert [finding.rule for finding in audit_numeric_bounds(schema)] == ["invalid-numeric-bound"] * 3
    assert audit_numeric_bounds(result) == []
    Draft201909Validator.check_schema(result)
    validator = Draft201909Validator(result)
    assert validator.is_valid({"exclusiveMinimum": 0.5, "interval": -1})
    assert not validator.is_valid({"exclusiveMinimum": 0})
    assert not validator.is_valid({"interval": 2})
    assert result["properties"]["modern"] == schema["properties"]["modern"]
    assert result["properties"]["literal"] == schema["properties"]["literal"]
    assert schema["properties"]["exclusiveMinimum"]["exclusiveMinimum"] is True


@pytest.mark.parametrize("bound", [None, True, "0"])
def test_rejects_exclusive_boolean_without_numeric_bound(bound):
    with pytest.raises(ValueError, match="requires a numeric minimum"):
        normalize_numeric_bounds({"minimum": bound, "exclusiveMinimum": True})
