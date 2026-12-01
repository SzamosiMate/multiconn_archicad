# Check compatibility

Use Python 3.12–3.14 and install the Tapir Add-On in the target Archicad instance.
The package's current supported Tapir version is **2.0.2**. The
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
