# Check compatibility

Use Python 3.12–3.15 and install the Tapir Add-On in the target Archicad instance.
The package's current supported Tapir version is **3.2.0**. The
[package metadata](../../pyproject.toml) and
[version constant](../../src/multiconn_archicad/constants.py) are authoritative.

Compatibility depends on the commands your task uses, not only whether a port
responds. A newer client can contain commands and parameters missing from an
older installed add-on.

| Feature | Requirement or behavior |
| --- | --- |
| Tapir commands | Tapir installed, with the commands required by the task. |
| Header-based project identification | Tapir metadata commands. |
| Element-query discovery and execution | Tapir 2.0.1 or newer. Discovery works on Archicad 25 or newer. |
| Precise SI property strings | Tapir 2.0.0 or newer; angles remain in degrees. |
| Availability-aware property reads | Requested on Tapir 1.7.3 or newer. |
| Project change events, `subscribe_project_changed()` | Tapir 3.2.0 or newer; an older one sends no events. Archicad 25 reports only project events. |
| Element owner, attribute creation information, MEP system and operation profile attributes (official API) | Archicad 30 or newer: `get_element_owner()`, `get_attributes_creation_info()`, `get_mep_system_attributes()` and `get_operation_profile_attributes()`. |
| `AttributeType.MEP_SYSTEM` and `AttributeType.OPERATION_PROFILE` (official API) | Archicad 30 or newer. |
| Windows dialog handler | Windows and the optional `dialog-handlers` dependency. |

Bare official API clients can communicate without Tapir. That technical
exception does not replace the recommended setup: Tapir provides most commands
and the palette used by these guides.

## Check the selected instance

Use [readiness guards](../connection-management/metadata-and-readiness.md)
before a script starts. The default Tapir guard uses the supported version above;
an explicit `min_version` checks a task-specific requirement instead.

Standalone utilities can read versions from their client when there is no owning
header. A client with a listening port is not a validated or locked project.

## Do not assume omitted inputs mean supported inputs

Generated requests omit optional Python defaults. This can avoid forwarding
unnecessary options, but it does not negotiate server capabilities. A nondefault
new parameter may still be rejected by an older server. See
[request serialization](../using-the-api/commands-and-models.md#convert-a-model-to-a-dictionary)
and the underlying command's version requirements.

## Migrate from v0.11.4 to v0.12.0

The generated Tapir API in v0.12.0 targets Tapir 3.2.0. No generated method was removed,
and existing arguments keep their names and positions. Check these cases when upgrading.

### Handle errors in lists

These methods returned only successful records before. An item can now be an `ErrorItem`,
at the position of the input it belongs to:

| Method | An `ErrorItem` can replace |
| --- | --- |
| `create_property_groups()` | A property group ID |
| `get_building_material_physical_properties()` | The properties of one material |
| `get_connected_elements()` | An entry of `result.connectedElements` |
| `get_database_id_from_navigator_item_id()` | A database ID |
| `get_gdl_parameters_of_elements()` | The parameter list of one element |
| `get_layout_settings()` | The settings of one layout |
| `get_subelements_of_hierarchical_elements()` | The subelements of one element |

Check each item before using it, for example with `isinstance(item, ErrorItem)`. See
[batch results](../utilities/batch_results.md) for ways to separate results from errors.

### Update checks for result classes

Checks of `item.success` keep working. Code that compares classes needs these changes:

- `update_drawings()` returns `UpdateDrawingsResult` instead of `SuccessfulExecutionResult`.
  Its `executionResults` can be `None`.
- `modify_curtain_wall_classes()` returns `SuccessfulCurtainWallClassModification` for a
  success.
- `set_gdl_parameters_of_elements()` returns `SuccessfulGDLParameterUpdate` and
  `FailedGDLParameterUpdate`.
- `delete_navigator_items(..., dry_run=True)` can return `WouldDeleteExecutionResult`. Its
  `success` is also `True`, although nothing was deleted.

### Update query editors and custom query tests

- Element queries need Tapir 2.0.1 or newer. Queries saved with schema version 1.0 still run.
- `TestInput.schema` and `TestInputs.definitions` are gone. Use the
  [kind of each input](../utilities/element_query_editing.md#input-kinds), or `test_schema()`
  for the complete JSON Schema.
- A custom property test model must implement `inputs_for()`, and a custom field
  `operand_inputs()`. On predicates, `candidates()` replaces `candidate_types()`.
- `browse_fields()` leaves out retired built-in properties. Pass `include_retired=True` to
  [offer them too](../utilities/element_query_editing.md#offer-fields-in-a-picker).

### Handle new enum members

If your script handles every member of the official `AttributeType` or `ElementType`, add
`AttributeType.MEP_SYSTEM`, `AttributeType.OPERATION_PROFILE` and `ElementType.ALL`.

See the [Tapir 3.2.0 generation record](../../code_generation/documentation/reports/codegen/tapir-3.2.0.md).

## Migrate from v0.11.2 to v0.11.3

Tapir 3.1.0 adds renovation status reads and edits. Use
`get_renovation_status_of_elements()` to read the language-independent names
`Existing`, `New` and `Demolished`. Before changing the project, preview
`set_renovation_status_of_elements()` with `dry_run=True` and check each result.
Doors and windows in a new or demolished wall inherit the wall's status.

### Application code

- Both grid calls keep their existing arguments. `get_grid_element_defaults()`
  now returns `GridElementDetails`. The old name `GetGridElementDefaultsResult`
  remains an alias. The `parameters` field can now be `None`. Use
  `defaults.parameters or []` if missing parameters mean an empty list in your script.
- If your script handles each `ElementType` separately, also handle
  `MEPElementType` when reading element details.

### Fixtures and saved responses

Each record from `get_grid_elements()` and `get_grid_element_defaults()` now
requires `begCoordinate` and `endCoordinate`. Refresh older responses or add both
endpoints before validation. Grid defaults also require `elementId` with the
zero GUID.

See the [Tapir 3.1.0 generation record](../../code_generation/documentation/reports/codegen/tapir-3.1.0.md).

## Migrate from v0.11.1 to v0.11.2

Tapir 3.0.0 adds menu command discovery and execution, plus
[script progress in the palette](../getting-started/tapir-palette.md#report-progress-and-handle-stop).
When upgrading an existing script, check these cases.

- [Handle interrupted reads](../using-the-api/errors.md#handle-an-interrupted-tapir-read)
  before using their results. Completed reads keep their usual return shapes.
- Replace empty update records for libraries, library part metadata or scripts,
  3D window settings and zone labeling with at least one field to change.
  Supply `hasValue` or `value` in optional pen and attribute records.
- Older responses can fail validation. Update camera fixtures with `showFrom`
  and `showTo` on each set and `waitFrames`, `bezierLengthPrevious`,
  `bezierLengthNext` and `bezierDirectionAngle` on each camera. Include
  `layerIndex` on analytical loads. Refresh curtain wall, stair and railing
  details in both full and projected reads that request those details.
- Existing imports such as `PhotoRenderFormat` remain available as aliases.
  Use the field name to distinguish roles when two fields share an enum class.

See the [Tapir 3.0.0 generation record](../../code_generation/documentation/reports/codegen/tapir-3.0.0.md)
for the scope of the model changes.

## Migrate from v0.11.0 to v0.11.1

The generated Tapir API in v0.11.1 targets Tapir 2.2.0. Existing positional argument
bindings are retained; new options that would shift them are keyword-only.
Check these contracts when upgrading:

- `get_last_valid_embedded_library_part_name()` previously took no arguments.
  Pass the required, nonempty keyword `name`, for example `name="Chair 01"`.
- Successful items from `change_hotlink_nodes()` and `update_hotlinks()` are now
  `HotlinkNodeChanged` records with `hotlinkNodeId`, replacing
  `SuccessfulExecutionResult`. Update exact-class checks and read the returned ID
  when tracking a changed node.
- `find_model_view_option()` and `get_model_view_option_details()` can return
  a record without `modelViewOptionId`. Check for `None` before using the ID.
- `create_lines()`, `create_building_materials()` and `create_fills()` use
  `LineTypeKind`, `CutFillOrientation` and `FillSubType` respectively. Use those
  enums, or their documented values, instead of arbitrary strings.
- `ColorRGB` channels now validate in the range 0–1. Convert any 0–255 channel
  inputs to that range before constructing the model.
- `Coordinate3D.z` can be absent. Handle `None` in readbacks, treating it as zero
  where appropriate for the operation.

Compatible Pydantic record inputs remain accepted when generated model classes
change; see [record input compatibility](../using-the-api/commands-and-models.md#reuse-a-record-when-its-model-class-changes).
The [generation record](../../code_generation/documentation/reports/codegen/tapir-2.2.0.md)
describes the schema changes and retained compatibility policies.
