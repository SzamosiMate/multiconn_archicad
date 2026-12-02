# Element listing

Find elements in the current plan or read the current selection. These official
commands return identifiers and element types, not geometry or property values.
They do not change the Archicad model.

Access this command group through `api.official.element_listing`:

```python
from multiconn_archicad import UnifiedApi
from multiconn_archicad.models.official.types import ElementType

api = UnifiedApi()
walls = api.official.element_listing.get_elements_by_type(ElementType.WALL)
print(f"Walls found: {len(walls)}")
```

Example output; the count depends on the project:

```text
Walls found: 42
```

An empty list means no matching elements were returned.
For setup and choosing the target instance, see the
[quick start](../../../getting-started/quickstart.md).

## Commands

<section class="reference-controls" data-reference-filter="commands" hidden>
  <label for="command-query">Filter commands by name</label>
  <div class="reference-query-row">
    <input id="command-query" type="search" placeholder="For example: selected or classification" autocomplete="off" />
    <button type="button" data-clear>Clear</button>
  </div>
  <p data-filter-status role="status" aria-live="polite"></p>
</section>
<p data-command-empty hidden>No commands match. Try another name or clear the filter.</p>

The signatures, descriptions, parameters, and return types below come from the
Python source. Type links open the
[models and enums used by this group](../../models/official/element-listing.md).
To find a command in another group, use the [command catalogue](../index.md).
For exceptions shared by Unified API commands, see
[error handling](../../../using-the-api/errors.md).

::: multiconn_archicad.clients.unified_api.official.element_listing.ElementListingCommands
    options:
      show_root_heading: false
      show_root_toc_entry: false
      heading_level: 3
      show_docstring_raises: false
      members:
        - get_all_elements
        - get_elements_by_classification
        - get_elements_by_type
        - get_selected_elements
        - get_types_of_elements
