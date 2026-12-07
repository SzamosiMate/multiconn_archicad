# Check compatibility

Use Python 3.12–3.14 and install the Tapir Add-On in the target Archicad instance.
The package's current supported Tapir version is **2.2.0**. The
[package metadata](../../pyproject.toml) and
[version constant](../../src/multiconn_archicad/constants.py) are authoritative.

Compatibility depends on the commands your task uses, not only whether a port
responds. A newer client can contain commands and parameters missing from an
older installed add-on.

| Feature | Requirement or behavior |
| --- | --- |
| Tapir commands | Tapir installed, with the commands required by the task. |
| Header-based project identification | Tapir metadata commands. |
| Element-query discovery and execution | Tapir 2.0.0 or newer. |
| Precise SI property strings | Tapir 2.0.0 or newer; angles remain in degrees. |
| Availability-aware property reads | Requested on Tapir 1.7.3 or newer. |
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

## Migrate from v0.11.0 to v0.11.1

The generated Tapir API now targets Tapir 2.2.0. Existing positional argument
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
