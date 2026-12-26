import importlib

import pytest

master_schema = importlib.import_module("code_generation.official.model_generators.02_generate_master_schema")


@pytest.mark.parametrize("required", [["zones", "elementTypes"], ["zones"]])
def test_related_zone_element_types_stay_optional(required):
    parameters = {
        "properties": {
            "zones": {"$ref": "#/$defs/Elements"},
            "elementTypes": {"$ref": "#/$defs/ElementTypes"},
        },
        "required": list(required),
    }

    fixed = master_schema.apply_schema_fixes({"$defs": {"GetElementsRelatedToZonesParameters": parameters}})

    result = fixed["$defs"]["GetElementsRelatedToZonesParameters"]
    assert result["required"] == ["zones"]
    assert result["properties"].keys() == {"zones", "elementTypes"}
