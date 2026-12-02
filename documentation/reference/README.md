# Reference

Use the guides for a working example and these pages for exact behavior.

| Topic | Reference |
| --- | --- |
| Find Unified API commands across both APIs | [Command catalogue](commands/index.md) |
| Official element listing commands, signatures, and return types | [Element listing](commands/official/element-listing.md) |
| Models and enum used by element listing | [Element listing types](models/official/element-listing.md) |
| Query structure, operators, scope, validation, and failures | [Element query reference](../utilities/element_query_reference.md) |
| Field descriptors, editable rows, and query editors | [Query editor integration](../utilities/element_query_editing.md) |
| Python, Tapir, and client/server compatibility | [Compatibility](compatibility.md) |
| Exception families and where to handle them | [Errors](../using-the-api/errors.md) |
| Result containers and completion semantics | [Batch results](../utilities/batch_results.md) |
| Model validation and serialization policies | [Model configuration](../using-the-api/model-configuration.md) |
| Generated records, signatures, and dot access | [Pydantic models](../using-the-api/commands-and-models.md) |
| Raw dictionary requests and response annotations | [Core client and TypedDicts](../using-the-api/core-and-typeddicts.md) |

Element listing is the first generated command reference. For other command
groups, use your editor's signatures and the public source modules:
[clients](../../src/multiconn_archicad/clients/),
[models](../../src/multiconn_archicad/models/), and
[utilities](../../src/multiconn_archicad/utilities/).
The [Tapir command reference](https://archicad-api.com/archicad-addon/) describes
the underlying commands; Python method and parameter names can differ.
