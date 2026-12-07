"""Foreign model identity must not replace validation of current field data."""

import subprocess
import sys
from enum import Enum
from typing import Any, Literal
from unittest.mock import MagicMock
from uuid import UUID

import pytest
from pydantic import BaseModel, ConfigDict, Field, RootModel, TypeAdapter, ValidationError, field_serializer

from multiconn_archicad.clients.unified_api.official.property import PropertyCommands
from multiconn_archicad.clients.unified_api.tapir.application import ApplicationCommands
from multiconn_archicad.models.base import APIModel
from multiconn_archicad.models.tapir import types as tapir
from multiconn_archicad.models.tapir import commands as tapir_commands
from multiconn_archicad.models.tapir.commands import ChangeWindowParameters
from multiconn_archicad.models.union import UnionModel, bind_variants


class OldRecord(BaseModel):
    python_value: int = Field(alias="wireValue")
    enabled: bool = False
    optional: int | None = None


class CurrentRecord(APIModel):
    value: int = Field(alias="wireValue", ge=0, le=10)
    enabled: bool = True
    optional: int | None = 42


def test_foreign_record_uses_wire_keys_and_stored_defaults_including_none():
    old = OldRecord(wireValue=3)
    assert old.model_fields_set == {"python_value"}
    new = CurrentRecord.model_validate(old)
    assert (new.value, new.enabled, new.optional) == (3, False, None)
    assert old.model_fields_set == {"python_value"}
    assert CurrentRecord.model_validate({"wireValue": 3}).enabled is True
    assert CurrentRecord.model_validate({"value": 3}).value == 3


def test_nested_models_in_lists_unions_and_mapping_values_keep_native_instances():
    class Other(APIModel):
        text: str

    class Consumer(APIModel):
        records: list[CurrentRecord | Other]
        by_name: dict[str, CurrentRecord]

    old = OldRecord(wireValue=3)
    native = CurrentRecord(wireValue=4)
    for annotation in (CurrentRecord | Other, Other | CurrentRecord):
        assert TypeAdapter(annotation).validate_python(native) is native
    result = Consumer(records=[old, native, {"text": "hi"}], by_name={"old": old, "native": native})
    assert result.records[0].value == 3
    assert result.records[1] is native
    assert result.by_name["native"] is native
    assert result.by_name["old"].value == 3


def test_serialization_is_not_an_input_conversion_hook():
    class Serialized(BaseModel):
        python_value: int = Field(serialization_alias="wireValue", exclude=True)
        enabled: bool = False

        @field_serializer("enabled")
        def serialize_enabled(self, value):
            return "different wire representation"

    old = Serialized(python_value=3)
    assert old.model_dump() == {"enabled": "different wire representation"}
    new = CurrentRecord.model_validate(old)
    assert new.value == 3 and new.enabled is False
    assert new.optional == 42  # Only the target supplies fields absent from the source.


def test_validation_aliases_are_owned_by_the_target():
    class Source(BaseModel):
        value: int = Field(validation_alias="sourceInput", serialization_alias="wireValue")

    class Target(APIModel):
        value: int = Field(validation_alias="wireValue")

    assert Target.model_validate(Source(sourceInput=3)).value == 3


@pytest.mark.parametrize("value", [-1, 11, "bad", None])
def test_invalid_foreign_values_still_fail_current_bounds_and_types(value):
    with pytest.raises(ValidationError):
        CurrentRecord.model_validate(OldRecord.model_construct(python_value=value))


def test_missing_required_and_explicit_none_are_not_filled():
    class Required(APIModel):
        optional: int

    with pytest.raises(ValidationError):
        Required.model_validate(OldRecord(wireValue=3))
    with pytest.raises(ValidationError):
        CurrentRecord.model_validate(OldRecord.model_construct())
    with pytest.raises(ValidationError):
        CurrentRecord.model_validate(RootModel[dict[str, int]]({"wireValue": 3}))
    with pytest.raises(ValidationError):
        CurrentRecord.model_validate(type("Attributes", (), {"wireValue": 3})())


def test_open_records_keep_extra_values_and_newly_supported_fields():
    class OldOpen(BaseModel):
        model_config = ConfigDict(extra="allow")
        value: int

    class NewOpen(APIModel):
        model_config = ConfigDict(extra="allow")
        value: int
        added: int | None = None

    source = OldOpen(value=1, added=2, arbitrary={"deep": [3, None]})
    result = NewOpen.model_validate(source)
    assert result.added == 2
    assert result.model_extra == {"arbitrary": {"deep": [3, None]}}
    assert result.model_dump() == {"value": 1, "added": 2, "arbitrary": {"deep": [3, None]}}


def test_ambiguous_source_aliases_fail_instead_of_overwriting_data():
    class Ambiguous(BaseModel):
        first: int = Field(serialization_alias="wireValue")
        second: int = Field(serialization_alias="wireValue")

    with pytest.raises(ValidationError, match="Ambiguous model input key"):
        CurrentRecord.model_validate(Ambiguous(first=1, second=2))


def test_uuid_and_enum_values_remain_python_values_for_current_validation():
    class Choice(str, Enum):
        A = "a"

    class Source(BaseModel):
        guid: UUID
        choice: Choice

    class Target(APIModel):
        guid: UUID
        choice: Literal["a"]

    source = Source(guid=UUID(int=1), choice=Choice.A)
    result = Target.model_validate(source, strict=True)
    assert result.guid is source.guid and result.choice == "a"

    class ForeignChoice(Enum):
        A = "a"

    class CurrentChoice(Enum):
        A = "a"

    class EnumTarget(APIModel):
        choice: CurrentChoice

    class ForeignRecord(BaseModel):
        choice: ForeignChoice

    with pytest.raises(ValidationError):
        EnumTarget.model_validate(ForeignRecord(choice=ForeignChoice.A))


def test_current_instances_follow_configured_revalidation():
    class Revalidated(APIModel):
        model_config = ConfigDict(revalidate_instances="always")
        value: int = Field(ge=0)

    with pytest.raises(ValidationError):
        Revalidated.model_validate(Revalidated.model_construct(value=-1))


def test_recursive_foreign_models_use_pydantic_cycle_detection():
    class Source(BaseModel):
        value: int
        child: Any = None

    class Target(APIModel):
        value: int
        child: "Target | None" = None

    assert Target.model_validate(Source(value=1, child=Source(value=2))).child.value == 2
    source = Source(value=1)
    source.child = source
    with pytest.raises(ValidationError) as error:
        Target.model_validate(source)
    assert error.value.errors()[0]["type"] == "recursion_loop"


def test_conditional_unions_normalize_aliases_before_required_group_checks():
    class Selector(UnionModel):
        first: int | None = Field(None, alias="wireFirst")
        second: int | None = None

    class ByFirst(Selector):
        first: int = Field(..., alias="wireFirst")

    class BySecond(Selector):
        second: int

    bind_variants(Selector, ByFirst | BySecond, operator="oneOf")

    class Source(BaseModel):
        old_first: int | None = Field(None, alias="wireFirst")
        second: int | None = None

    assert isinstance(TypeAdapter(Selector).validate_python(Source(wireFirst=1)), ByFirst)
    for source in (Source(), Source(wireFirst=1, second=2)):
        with pytest.raises(ValidationError, match="conditional_required|requires"):
            TypeAdapter(Selector).validate_python(source)


def test_change_window_accepts_previous_model_and_preserves_expanded_selector_data():
    core = MagicMock()
    core.post_tapir_command.return_value = {"success": True}
    guid = UUID(int=1)
    old = tapir.NavigatorItemIdArrayItem(navigatorItemId=tapir.NavigatorItemId(guid=guid))
    ApplicationCommands(core).change_window(old)
    core.post_tapir_command.assert_called_once_with("ChangeWindow", {"navigatorItemId": {"guid": str(guid)}})
    assert TypeAdapter(ChangeWindowParameters).validate_python(old).navigatorItemId is old.navigatorItemId
    current = tapir.WindowByNavigatorItem(navigatorItemId=old.navigatorItemId, storyIndex=2)
    assert TypeAdapter(ChangeWindowParameters).validate_python(current) is current
    ApplicationCommands(core).change_window(current)
    assert core.post_tapir_command.call_args.args[1]["storyIndex"] == 2
    database = tapir.DatabaseByWindowType(windowType="FloorPlan")
    assert TypeAdapter(ChangeWindowParameters).validate_python(database) is database


def test_valid_pre_union_payloads_in_current_nested_consumers():
    # Minimal contracts from v0.9.6 / Tapir 1.7.3, before the 1.8.0 unions.
    class OldText(BaseModel):
        text: str
        height: float
        fontName: str | None = None
        fontIndex: int | None = None

    text = tapir_commands.MeasureTextsParameters(texts=[OldText(text="hi", height=2, fontName="Arial")])
    assert isinstance(text.texts[0], tapir.TextMeasurementByFontName)
    with pytest.raises(ValidationError):
        tapir_commands.MeasureTextsParameters(texts=[OldText(text="hi", height=2)])

    class OldScripts(BaseModel):
        field_2d: str | None = Field(None, alias="2d")

    class OldScriptData(BaseModel):
        name: str
        scripts: OldScripts

    scripts = tapir_commands.SetLibraryPartScriptsParameters(
        libraryParts=[OldScriptData(name="example.gsm", scripts=OldScripts(**{"2d": "PRINT 1"}))]
    )
    assert isinstance(scripts.libraryParts[0], tapir.LibraryPartScriptDataWithScripts)
    assert scripts.libraryParts[0].scripts.field_2d == "PRINT 1"

    # v0.9.7 / Tapir 1.8.0 property write, before the Tapir 2.0.0 union.
    class OldWrite(BaseModel):
        elementId: tapir.ElementId
        propertyId: tapir.PropertyId
        propertyValue: tapir.PropertyValue

    guid = UUID(int=1)
    write = OldWrite(
        elementId=tapir.ElementId(guid=guid),
        propertyId=tapir.PropertyId(guid=guid),
        propertyValue=tapir.PropertyValue(value="12"),
    )
    result = tapir_commands.SetPropertyValuesOfElementsParameters(elementPropertyValues=[write])
    assert isinstance(result.elementPropertyValues[0], tapir.ElementPropertyValueWithValue)


def test_new_rgb_bounds_are_not_relaxed_for_foreign_models():
    class OldColor(BaseModel):
        red: float
        green: float
        blue: float

    assert tapir.ColorRGB.model_validate(OldColor(red=1, green=0, blue=0)).red == 1
    with pytest.raises(ValidationError):
        tapir.ColorRGB.model_validate(OldColor(red=255, green=0, blue=0))


def test_official_nested_consumer_accepts_foreign_records_and_rejects_bad_literals():
    # These Tapir records have compatible data but distinct Official class identities.
    core = MagicMock()
    core.post_command.return_value = {"executionResults": [{"success": True}]}
    guid = UUID(int=1)
    value = tapir.ElementPropertyValue(
        elementId=tapir.ElementId(guid=guid),
        propertyId=tapir.PropertyId(guid=guid),
        propertyValue=tapir.PropertyValue(value="12"),
    )

    # Official's property value contract differs; use a foreign record with its exact tags.
    class PropertyValue(BaseModel):
        type: str = "number"
        status: str = "normal"
        value: float = 12

    class Write(BaseModel):
        elementId: tapir.ElementId
        propertyId: tapir.PropertyId
        propertyValue: PropertyValue

    source = Write(elementId=value.elementId, propertyId=value.propertyId, propertyValue=PropertyValue())
    PropertyCommands(core).set_property_values_of_elements([source])
    assert core.post_command.call_args.args[1]["elementPropertyValues"][0]["propertyValue"] == {
        "type": "number",
        "status": "normal",
        "value": 12.0,
    }
    source.propertyValue.type = "invalid"
    with pytest.raises(ValidationError):
        PropertyCommands(core).set_property_values_of_elements([source])
    assert core.post_command.call_count == 1


@pytest.mark.parametrize("mixin", ["ForbidExtrasMixin", "ContextualForbidExtrasMixin", "StrictMixin"])
def test_configured_validation_mixins_still_apply_in_fresh_process(mixin):
    code = f"""
from pydantic import BaseModel, ValidationError
from multiconn_archicad.models.config import configure
from multiconn_archicad.models.mixins import {mixin}, OmitDefaultsMixin, StripWhitespaceMixin
configure({mixin}, OmitDefaultsMixin, StripWhitespaceMixin)
from multiconn_archicad.models.base import APIModel
class Source(BaseModel):
    value: str = '  hi  '
    extra: int = 1
class Target(APIModel):
    value: str
try:
    Target.model_validate(Source())
except ValidationError:
    assert '{mixin}' != 'StrictMixin'
else:
    assert '{mixin}' == 'StrictMixin'
class Clean(BaseModel):
    value: str = '  hi  '
assert Target.model_validate(Clean()).value == 'hi'
class Numbers(APIModel):
    value: int
try:
    Numbers.model_validate(Clean(value='3'))
except ValidationError:
    assert '{mixin}' == 'StrictMixin'
else:
    assert '{mixin}' != 'StrictMixin'
"""
    subprocess.run([sys.executable, "-c", code], check=True, capture_output=True, text=True)
