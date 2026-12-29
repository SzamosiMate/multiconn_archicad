# Plan: explicit input kinds for query editors

Agreed on 2026-12-29. All steps are done. The contract is in
[query editing](../documentation/utilities/element_query_editing.md#input-kinds).

## Problem

`describe_test_inputs()` returns raw JSON Schema fragments. A consumer has to work out from
their shape which control to show. Our editor application does this from `type`,
`enum`, `oneOf`, `format`, `items` and `$ref`. As a result:

- A classification or database looks the same as a layer, so its tree is lost. Classifications
  show as single items and databases as full paths.
- An unknown shape has no name. Such fields are left out of the picker without a warning.
- A change in how the schema is written can break the editor.

The earlier UI plan recorded schema-derived controls as the agreed approach. It does not
mention an explicit key, or a reason against one.

## Design

Multiconn sends the kind of each input as an explicit key, together with typed data:

| `kind` | Data | Used by |
| --- | --- | --- |
| `text` | | Text tests |
| `boolean` | | Boolean tests |
| `number` | `integer`, `unit` | Integer and real tests |
| `choice` | `choices`: value and label | Operators, enums, layers, element types |
| `multi_choice` | `choices` | Multi-choice enums |
| `tree_choice` | `roots`: value, label and children | Classifications, databases |
| `guid` | | GUID tests |
| `list` | `item_kind`, `integer`, `unit` | String, integer and real lists |

All kinds share `kind`, `name`, `label`, `required` and `description`.

The consumer keeps one mapping from kind to renderer. It leaves out fields with any other kind
and shows one warning that names those kinds and the number of fields.

## Rules

1. A kind names the data, not a widget and not a test. `tree_choice` is right; `dropdown` and
   `classification` are not.
2. The kind belongs to an input, not to a field. The operator decides which inputs are active.
3. A kind never changes its meaning. New data gets a new kind.
4. The JSON Schema stays for validation and for consumers such as the MCP server. It no longer
   decides which control is shown.
5. Saved queries and rows do not change. They hold no input descriptions.

## Steps

1. **Multiconn:** add the kinds and describe every existing test with them. Test over all
   test families that validation accepts each offered choice. Update the guides.
2. **Editor application:** map kinds to renderers, remove the schema factories and add the warning. The UI
   otherwise looks the same.
3. **Editor application:** add the `tree_choice` renderer for classifications and databases.

The tree looks like the Add Criteria popup: a search box above expandable groups, with matches
shown under their expanded parents. The differences:

- Groups can be selected. The arrow expands and the label selects.
- One click selects, as in the other value dropdowns.
- It opens collapsed, except for the path to the current choice. The closed field shows the
  short label, with the full path as a tooltip.
- Draw only the expanded rows. The INT classification has 847 items on up to six levels.

## Decisions during the work

- `TestInput.schema` is gone in one step. `test_schema()` still has the complete schema, and the
  released scripts of our editor application pin 0.10.2, so they are not affected.
- The titles in the flat JSON Schema stay as they were: a code and name for classifications, a
  full path for databases. Editors no longer read them.
- The IFC class test needs a class tree too, so it should use `tree_choice`.
