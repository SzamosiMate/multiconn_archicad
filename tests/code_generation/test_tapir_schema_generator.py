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


@pytest.mark.parametrize("bound, strict", [("minimum", "exclusiveMinimum"), ("maximum", "exclusiveMaximum")])
def test_normalizes_singleton_endpoint_exclusion(bound, strict):
    schema = {"type": "number", bound: 0.0, "not": {"enum": [0.0]}}
    result = normalize_numeric_bounds(schema)
    assert result == {"type": "number", strict: 0.0}
    for value in [-1, 0, 0.5]:
        assert Draft201909Validator(schema).is_valid(value) == Draft201909Validator(result).is_valid(value)


@pytest.mark.parametrize("excluded", [{"enum": [1]}, {"enum": [1, 2]}, {"enum": [False]}, {"const": 0}])
def test_preserves_other_exclusions(excluded):
    schema = {"type": "number", "minimum": 0, "not": excluded}
    assert normalize_numeric_bounds(schema) == schema


def test_normalizes_both_excluded_endpoints():
    schema = {"type": "number", "minimum": 0, "maximum": 180, "not": {"enum": [0, 180]}}
    result = normalize_numeric_bounds(schema)
    assert result == {"type": "number", "exclusiveMinimum": 0, "exclusiveMaximum": 180}
    for value in [-1, 0, 90, 180, 181]:
        assert Draft201909Validator(schema).is_valid(value) == Draft201909Validator(result).is_valid(value)


def test_release_fetch_reuses_only_successful_responses_by_url(monkeypatch):
    from unittest.mock import MagicMock

    generator = importlib.import_module("code_generation.tapir.model_generators.01_schema_generator")
    response = MagicMock()
    response.__enter__.return_value = response
    response.status = 200
    response.read.side_effect = [b"first", b"second"]
    fetch = MagicMock(side_effect=[TimeoutError(), response, response])
    monkeypatch.setattr(generator.urllib.request, "urlopen", fetch)
    with pytest.raises(TimeoutError):
        generator.fetch_file_content("https://example.test/1/schema")
    assert generator.fetch_file_content("https://example.test/1/schema") == "first"
    assert generator.fetch_file_content("https://example.test/1/schema") == "first"
    assert generator.fetch_file_content("https://example.test/2/schema") == "second"
    assert fetch.call_count == 3
    assert all(call.kwargs["timeout"] > 0 for call in fetch.call_args_list)
