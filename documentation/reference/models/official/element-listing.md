# Element listing types

These are the generated models and enum used by
[Official → Element listing](../../commands/official/element-listing.md).
Import them from `multiconn_archicad.models.official.types`.

Returned element identifiers are wrapped: for an item in `walls`, read
`item.elementId.guid`. For element types, use enum members such as
`ElementType.WALL`.

<section class="reference-controls" data-reference-filter="types" hidden>
  <label for="type-query">Filter types by name</label>
  <div class="reference-query-row">
    <input id="type-query" type="search" placeholder="For example: ElementId or Error" autocomplete="off" />
    <button type="button" data-clear>Clear</button>
  </div>
  <p data-filter-status role="status" aria-live="polite"></p>
</section>
<p data-filter-empty hidden>No types match. Try another name or clear the filter.</p>

## Elements

::: multiconn_archicad.models.official.types.ElementIdArrayItem
    options:
      heading_level: 3
      members: [elementId]

::: multiconn_archicad.models.official.types.ElementId
    options:
      heading_level: 3
      members: [guid]

::: multiconn_archicad.models.official.types.ElementType
    options:
      heading_level: 3
      show_if_no_docstring: true
      show_attribute_values: true

## Classifications

::: multiconn_archicad.models.official.types.ClassificationItemId
    options:
      heading_level: 3
      members: [guid]

## Element types and per-item errors

`get_types_of_elements()` can return a type record or an error record for each
input element. Inspect the returned record before reading `typeOfElement`.

::: multiconn_archicad.models.official.types.TypeOfElementWrapperItem
    options:
      heading_level: 3
      members: [typeOfElement]

::: multiconn_archicad.models.official.types.TypeOfElement
    options:
      heading_level: 3
      members: [elementId, elementType]

::: multiconn_archicad.models.official.types.ErrorItem
    options:
      heading_level: 3
      members: [error]

::: multiconn_archicad.models.official.types.Error
    options:
      heading_level: 3
      members: [code, message]
