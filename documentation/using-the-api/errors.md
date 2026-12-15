# Handle errors at the right level

Decide what the user or runner should do when an operation fails: report it,
stop, or continue with other elements. Catch exceptions where you can make that
decision, usually in the script entry point or application shell.

```python
from multiconn_archicad import UnifiedApi
from multiconn_archicad.errors import ArchicadAPIError, RequestError
from multiconn_archicad.models.official.types import ElementType

try:
    api = UnifiedApi()
    walls = api.official.element_listing.get_elements_by_type(ElementType.WALL)
except RequestError as error:
    print(f"Could not communicate with Archicad: {error}")
except ArchicadAPIError as error:
    print(f"Archicad rejected the command: {error}")
else:
    print(f"Walls found: {len(walls)}")
```

Client construction belongs inside the `try` here because automatic port
discovery can fail before the first command is sent.

## Choose what to catch

| Exception | What failed |
| --- | --- |
| `APIConnectionError` | Connection or endpoint discovery. |
| `CommandTimeoutError` | The request took too long. |
| `InvalidResponseFormatError` | The response was not in the expected transport format. |
| `RequestError` | Parent for connection, timeout, and response-format errors. |
| `StandardAPIError` | An official command returned an error. |
| `TapirCommandError` | A Tapir command returned an error. |
| `TapirCommandCancelled` | Tapir stopped a read before it finished. |
| `ArchicadAPIError` | Parent for official and Tapir command errors. |
| `APIErrorBase` | Parent for request and command errors. |
| `BatchOperationError` | A batch policy raised because individual results failed. |
| `MulticonnArchicadError` | Parent for library errors, including project-management errors. |

Unavailable commands have more specific exceptions:
`StandardCommandUnavailable` and `AddOnCommandUnavailable`.
Project workflows can raise `ProjectAlreadyOpenError`, `ProjectNotFoundError`,
or `NotFullyInitializedError`.

Generated input and response validation can raise Pydantic `ValidationError`.
It is not a subclass of `MulticonnArchicadError`. Invalid arguments can also
raise ordinary Python exceptions such as `ValueError`.

## Handle an interrupted Tapir read

If a user stops an element listing, a partial count can look like a complete
one. Catch `TapirCommandCancelled` separately from `APIErrorBase` and use the
result only when the read finishes.

```python
from multiconn_archicad import TapirCommandCancelled, UnifiedApi

api = UnifiedApi()
try:
    result = api.tapir.element.get_all_elements()
except TapirCommandCancelled as error:
    print(f"{error.command} stopped before the count was complete.")
else:
    print(f"Elements on the plan: {len(result.elements)}")
```

Core and unified clients raise this exception for interrupted element listings,
filtering, 2D and 3D bounding boxes, classifications, full and projected element
details, GDL parameters of elements and property values of elements.
`error.partial_response` holds the raw add-on dictionary, including any partial
rows and database results. These rows have not passed model validation.
Cancelling a picker or dialog still returns its usual result.

## Separate a failed request from failed items

Some requests return a mixture of values and per-element errors.
Use [batch results](../utilities/batch_results.md) to retain and report those
outcomes. A request returning normally does not mean every item succeeded.

Do not silently replace an exception with an empty list: users could mistake
"could not read" for "no matching elements." For model-changing commands, check
the result before retrying; part of the work may already have completed.
