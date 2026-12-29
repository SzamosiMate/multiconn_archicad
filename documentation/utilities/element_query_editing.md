# Integrating a query editor

This guide is for consumers building editors or extending field discovery.
Use the [practical guide](element_queries.md) for scripts and the
[reference](element_query_reference.md) for execution semantics.

The engine owns field metadata, test validation, serializable drafts, expression
compilation, and evaluation. The consumer owns controls, bindings, presentation,
and selection behavior. Metadata/input descriptions and row compilation make no
API calls; bound discovery and execution perform the reads.

## Discover and resolve fields

```python
# Live example: api is the UnifiedApi from the practical guide.
fields = api.utilities.element.discover_query_fields()
for entry in fields.browse_fields():
    print(entry.group_path, entry.field.name, entry.field.reference)
```

The combined `QueryFieldCatalogue` contains built-in element types, properties,
three fields for each classification system, the four fields in the Layer group, and the
three in the Database group.
`resolve(reference)` returns a descriptor or `None`.
Use the descriptor's JSON-friendly `reference`, not its label, for identity.
Display grouping is separate from resolution.

Layer and Layer Combination descriptors offer the project's attributes as choices, with the
attribute GUID as value and its name as label. Save the GUID operand; the fixed field
reference contains only `kind`. Their name variants use the ordinary text inputs and
operators. Refreshing rows discovers only the required attribute types, once each, and
retains missing saved operands for validation.

The Classification and Database descriptors offer their items as a tree, with the item GUID
as value. In the Database tree the main database comes first. Two items can have the same
label, so keep the GUID.

To refresh fields already referenced by a saved or incomplete draft, pass its
rows to `api.utilities.element.discover_query_fields(draft.rows)`. This discovers
the referenced property/system IDs instead of depending on the browse list.
On Archicad versions below 28, the browse path uses legacy property/default-tool
availability information to restrict offered properties. Direct lookup is not
restricted by that browse policy. An absent browse choice does not prove a
saved GUID is invalid.

### Offer fields in a picker

`browse_fields()` and `search(text)` return what a user should be able to choose:

```python
for entry in fields.search("slab thickness"):
    print(entry.field.qualified_name)
```

Two groups of properties are left out by default:

- **Retired properties.** Archicad keeps old built-in properties and adds a version to
  their name, such as "Slab Thickness (Archicad 20)". Pass `include_retired=True` to
  `browse_fields()` or `search()` to offer them too.
- **Unsupported properties**, which a query cannot test. A picker that only reads or
  writes values can pass `include_unsupported=True` to `browse_fields()`.

`resolve(reference)` finds both, so saved queries that use a retired property keep working.

Property descriptors also have `property_id`, `is_custom`, `is_editable` and `data_type`
for filtering. `data_type` uses the names of the official API, such as `"length"`,
`"string"`, `"stringList"` or `"singleEnum"`:

```python
from multiconn_archicad.utilities.queries import PropertyInfo

editable_lengths = [
    entry.field
    for entry in fields.browse_fields()
    if isinstance(entry.field, PropertyInfo) and entry.field.is_editable and entry.field.data_type == "length"
]
```

A few current built-in properties share both group and name. Tell them apart by
`property_id`, for example by showing the start of the GUID for those names.

A catalogue is a snapshot, and the library does not keep or refresh it.

Individual `PropertyCatalogue` and `ClassificationCatalogue` snapshots support
iteration, identity lookup, `.get()`, `.supported`, `.unsupported`, `.search()`,
and `.describe()`. They hold no live API/cache connection. Refresh explicitly
when project metadata changes. Unsupported properties remain visible with a
reason; duplicate labels can coexist, but duplicate identities are rejected.

`QueryFieldCatalogue.is_affected_by(kinds)` tells whether a change of the given
`multiconn_archicad.orchestration.project_changes.ChangeKind` values can make a catalogue out
of date. [Project change events](../connection-management/lifecycle-and-events.md#react-to-changes-in-a-project)
deliver those values.

Descriptors expose `name`, `group`, `group_path`, `qualified_name`, `reference`,
`supported`, `unsupported_reason`, `test_model`, and test operations:

- `operators()` lists the compatible operators.
- `create_test(**data)` constructs and validates a compatible test.
- `validate(test)` checks compatibility and metadata-dependent operands.
- `test_schema()` describes a complete executable test.
- `describe_test_inputs(current_data)` describes inputs for the current draft.

Classification item trees and property measure metadata stay on their concrete
descriptors. Refer to [classification utilities](classifications.md) for tree
operations; measure metadata does not perform numeric unit conversion.

## Input descriptions

`describe_test_inputs(current_data)` describes the inputs that are active for the current
draft. This lets an editor change the operand when the operator changes: `has value` takes
none. An incomplete or invalid operator still gives a description; strict construction
reports invalid input. The draft itself is never changed.

`TestInputs` contains:

| Member | Meaning |
| --- | --- |
| `fields` | Tuple of active `TestInput` records |
| `forbidden_fields` | Payload keys that must be removed for the selected operator |

An editor must remove forbidden fields instead of saving stale operands as `null`.

### Input kinds

Each `TestInput` has `kind`, `name`, `label`, `required` and an optional `description`. The
kind tells which data the input takes and which other members it has:

| `kind` | Class | Other members | Saved value |
| --- | --- | --- | --- |
| `text` | `TextInput` | | String |
| `boolean` | `BooleanInput` | | Boolean |
| `number` | `NumberInput` | `integer`, `unit` | Number |
| `choice` | `ChoiceInput` | `choices` | The `value` of one choice |
| `multi_choice` | `MultiChoiceInput` | `choices` | List of `value`s, without repeats |
| `tree_choice` | `TreeChoiceInput` | `roots` | The `value` of one choice, at any level |
| `guid` | `GuidInput` | | GUID string |
| `list` | `ListInput` | `item_kind`, `integer`, `unit` | List; items can repeat |

Every choice has a `value` to save and a `label` to show. A `TreeChoice` also has `children`,
and can be chosen itself.

Map each kind to a control, and leave out the fields with a kind that your editor does not
support:

```python
from multiconn_archicad.utilities.queries import ElementTypeInfo

CONTROLS = {"text": "text box", "number": "number box", "choice": "dropdown"}

description = ElementTypeInfo().describe_test_inputs({})
for item in description.fields:
    print(item.label, "->", CONTROLS.get(item.kind, "not supported"))
```

A kind names the data, not a control, and never changes its meaning. A later version can add
kinds, so an editor needs an answer for one it does not know. The kind belongs to the input
and not to the field, because the operator decides which inputs are active.

The records are immutable dataclasses. `dataclasses.asdict()` makes them JSON-friendly,
including `kind`. The JSON Schema from `test_schema()` describes the complete test. Use it for
validation or for a caller without an editor; it does not name the control.

`unit` is `m` for Length, `m²` for Area, `m³` for Volume and `°` for Angle, and None for other
measures. It is the query's unit, whatever the project displays, and `description` names it in
words. Save only the number, without a unit or a conversion. `test_schema()` has the same unit
as an `x-unit` annotation.

### Element-type choices and executable schema

The element-type descriptor lists five named presets first (All Types, 3D Types, 2D Types,
3D Component Types, and 3D Types with Components), then the individual types. The value of
each choice is a list of concrete types. Choosing a preset saves that list, not its name.

The test accepts any valid combination of types. The choices do not restrict saved queries to
the presets.

## Editable rows

Import `QueryRow`, `QueryRows`, `validate_row`, and `build_query` from
`multiconn_archicad.utilities.queries.editing`.

An executable query must be valid. An editor also needs to save incomplete
predicates and temporarily unmatched parentheses. `QueryRows` supplies that
draft shape without introducing a second handwritten predicate hierarchy:

```python
from multiconn_archicad.utilities.queries.editing import QueryRow, QueryRows, build_query

wall_row = QueryRow(
    open_parentheses=1,
    predicate={"kind": "element_type", "test": {"kind": "element_type", "types": ["Wall"]}},
    join_next="or",
)
door_row = QueryRow(
    close_parentheses=1,
    predicate={"kind": "element_type", "test": {"kind": "element_type", "types": ["Door"]}},
)
draft = QueryRows(rows=[wall_row, door_row])
```

Each row has nonnegative `open_parentheses`/`close_parentheses` counts, a generic
JSON `predicate` dictionary, and `join_next` (`"and"` by default, or `"or"`).
Rows are mutable with assignment validation; drafts can contain incomplete
predicate data. Group predicates belong in the compiled expression, not inside
a row's leaf payload. The final row's connector is retained but ignored.

Each row also has a private UUID exposed by `.row_id`. It identifies a live row
for diagnostics and bindings and is omitted from JSON. A deep model copy retains
it; `.duplicate()` copies the payload with a new ID. Reloading saved JSON creates
new IDs. Do not treat row IDs as persisted query identities.

```python
saved = draft.model_dump_json(indent=2)
loaded = QueryRows.model_validate_json(saved, context={"require_schema_version": True})
assert loaded.rows[0].predicate == wall_row.predicate
assert loaded.rows[0].row_id != wall_row.row_id
```

Drafts and executable queries share `schema_version`, currently `"1.1"`.
Draft JSON is not executable-query JSON. Keep the draft when the user needs to
resume editing, and compile it when execution is requested.

## Compile and validate a draft

```python
from multiconn_archicad.utilities.queries import validate_query

built = build_query(loaded)
assert built.query is not None, built.issues
validate_query(built.query, []).raise_for_errors()  # Type-only example.
print(built.query.model_dump_json(indent=2))
```

Compilation applies AND before OR; parentheses override precedence. Closing
parentheses are applied before the outgoing connector. `build_query()` returns
either a complete query with no build issues, or `query=None` and issues. It does
not return a partially executable expression.

Build issue codes are `empty_expression`, `unmatched_open`, `unmatched_close`,
`group_in_row`, and `invalid_predicate`. Issues include a row ID when applicable,
location, code, and message. `validate_row(row)` checks an individual leaf's
structural validity; it cannot validate parentheses against neighboring rows or
project metadata.

Compilation is offline and structural. Follow it with metadata validation, or
let bound execution discover and validate current references. Display metadata
issues at query level, using their field reference, name when available, and
message. Their `location`/`path` describes the executable query, not an editor
row. The compiled query carries no mapping back to draft rows; row IDs remain
useful for local build diagnostics and editor bindings only.

```python
validation = validate_query(built.query, [])  # Supply captured catalogues in a real editor.
for issue in validation.issues:
    print(issue.qualified_name or dict(issue.reference), issue.message)
```

Keep metadata validation separate from compilation: a structurally valid draft
can still reference a missing field or use a test incompatible with its metadata.
Rebuild and revalidate after edits; refresh captured metadata when it changes.

## Extension boundaries

`TestRegistry.from_union(PropertyTest)` derives property-family matching from
the authoritative union. Matching no family produces an unsupported descriptor;
matching multiple families raises `AmbiguousPropertyTypeError`. Adding a family
requires its typed model/operator/metadata rules and registry/union integration,
not only another dropdown option. `inputs_for(details)` describes its operands to editors.
The executable `PropertyTest` union in `models.py` is fixed by the library.
Passing a custom registry to property discovery changes its descriptors; it does
not register a new kind with `Query` or the row compiler. A new production family
must be included in that shared union so both parsing paths support it.

Predicates declare metadata references through `field_references()`. Groups
collect references from all children; shared discovery deduplicates them before
reading fields. Execution validates that catalogue before calling
`prepare(builder, fields=catalogue)`. A predicate can reuse metadata it also
needs for evaluation: classification predicates supply their validated system
tree to the builder, while property predicates need only their value columns.
Standalone `prepare(builder)` remains supported and loads missing metadata when
the context is built. Predicate overrides must accept and forward the optional
`fields` keyword when delegating preparation.

`ContextBuilder` prepares deduplicated source requests before evaluation.
Its typed source interface is public; the built-in source instances and column
storage in `queries.sources` are internal. The offline classification example
uses those internals to demonstrate evaluation and is not a consumer API recipe.
A prepared context can also be supplied completed synthetic data. Missing
prepared keys are execution-input errors, not unavailable property values.
Keep reads in bound utilities/context sources and evaluation in predicates.

The [query reference](element_query_reference.md) defines current supported behavior.
Offline examples cover [field descriptors](../../examples/element_query_fields.py),
[row compilation](../../examples/element_query_rows.py), and
[batched evaluation](../../examples/element_query_predicates.py).
