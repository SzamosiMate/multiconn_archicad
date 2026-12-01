# Predicate exploration checkpoint — 2026-11-01

> Historical observations from 2026-11-01. The suggested implementation
> sequence and descriptions of then-missing families are superseded by the
> [current query API](../../documentation/utilities/element_query_reference.md).

Baseline: `ab7c50e306865ba99a6b35301f53936b79ffdc12`. No query implementation
changes were made during this exploration. The previous query implementation is
the checkpoint for the next steps.

## Environment and evidence

Read-only exploration used the actual Tapir MCP server over MCP stdio:
discovery, command listing, schema retrieval, and `archicad_call_tool`. It did not
change selection, attributes, properties, classifications, the active combination,
or the project. The initial Property Manager dialog blocked reads until the user
closed it.

- Project: TestProject01, Archicad 27, Tapir 1.7.3, port 19723.
- Current listing: 128 elements, including hierarchical subelements.
- Catalogue: 3,204 properties, 41 layers, 10 layer combinations.
- Classification: one system, Archicad Classification v 2.0, 847 tree nodes.
- Seven custom test properties: boolean, string, number, int, single enum,
  multi enum, and a string list.

Large responses, inspected schemas, exact request plans, runnable exploration
client, timings and machine-readable summary are in
`tmp/query_predicate_exploration/`. Pagination was followed in the originating MCP
session; the first property page alone contains only 100 properties. Files with
`_pages.json` contain all pages; `all_properties.json` and `all_elements.json`
are flattened snapshots.

The existing local Tapir MCP installation was also registered as the enabled
global Codex MCP server `tapir_archicad`, launching its virtual-environment Python
with `-m tapir_archicad_mcp.server`.

## Classifications

Discovery is sufficient to construct a classification field without a handwritten
registry. `GetAllClassificationSystems` supplies system identity/name;
`GetAllClassificationsInSystem` supplies item GUIDs, codes, names and children.
Use group `Classifications`, system name as field name, and retain item code and
name separately: many nodes in this project have an empty name and their useful
label is the code, for example `Wall`.

Tapir `GetClassificationsOfElements` takes all candidate elements and all requested
system IDs together. Its response is aligned by element, then system. It works
on the subelements in this project. This fits a new context source keyed by
system GUID: one batch read, reused by every classification predicate for that
system. Tree metadata supplies descendant sets, without a read for every item.

Observed results:

- 108 candidates have an assigned item; 20 return a successful classification
  record with the all-zero item GUID. Treat this as an explicit unclassified
  state, not a missing item in the catalogue or an API error.
- Invalid system and element GUIDs both produced per-cell errors with code
  `-2130313115`, message `Failed to get classification item`. The error alone
  does not distinguish those causes. Validate system/item references before
  execution; preserve real element-read errors in diagnostic outcomes.
- Official `GetElementsByClassification` matches the exact item, not its branch:
  `Elements` and `Construction Element` returned 0, `Wall` 3, `Stair` 1,
  `Column` 6. The descendant Pilaster was not included in the Column result.
  Reading all candidates gives 42 assignments in the Stair branch, including
  risers, treads and structure. Branch matching therefore needs explicit tree
  traversal; it must not assume the listing command includes descendants.

Recommendation: classification equality and branch membership, implemented by
the batched source. Keep search population rules unchanged initially. Before
claiming full Find & Select parity, verify its exact operator wording,
root-inclusive branch semantics and negative comparisons of unclassified
elements in the UI; API retrieval probes do not establish those rules.

## Additional property tests

Catalogue distribution by collection/value type:

| Collection | Value type | Count |
| --- | --- | ---: |
| Single | Real | 1512 |
| Single | Integer | 616 |
| Single | String | 335 |
| Single | Boolean | 179 |
| Single | Guid | 3 |
| SingleChoiceEnumeration | String | 355 |
| MultipleChoiceEnumeration | String | 4 |
| List | Integer | 127 |
| List | String | 39 |
| List | Real | 34 |

Boolean is the straightforward next family. Custom `test / boolean` returned
107 `False`, 1 `True`, and 20 unavailable errors. Built-in layer visibility and
lock properties use the same strings. Tapir source explicitly emits the ASCII
strings `True`/`False` for scalar booleans. A BooleanTest can have a strict Boolean
operand and `is`/`is not`, explicitly decode these two strings, and reject other
successful values as conversion errors. It can reuse PROPERTY_VALUES, with no
new execution source or tree-walker changes. Never use `bool(raw_value)`.

Single-choice enums have metadata-defined choices. Live custom values were
`option 1` and `option 2`; built-in examples included `Uniform`, `Outside Face`
and `Basic`. A label-based EnumTest can validate its operand against
possibleEnumValues and publish choices through schema_for(). However, Tapir
returns only the selected display string, not its option GUID. Custom metadata
has distinct option GUIDs, while 347 enumeration definitions in this catalogue
have only all-zero option GUIDs. A universal GUID-only enum operand is therefore
not supported by the current metadata/read path. Label identity also makes
renaming/localization relevant. Choose that contract explicitly before adding
the family; an upstream typed value response is the stronger long-term option.

Multiple-choice enums and lists need more care. Observed successful strings:

```json
"option 1; option 3"
"elem1; elem2; elem3"
"GENERIC - STRUCTURAL; GENERIC - STRUCTURAL"
```

These are display strings, not JSON arrays. Current responses provide no array
boundaries or escaping metadata. This read-only session did not create labels
containing delimiters. Splitting arbitrary string lists on `; ` cannot be claimed
correct, and list order/duplicates should not silently be collapsed into a set.
Prefer structured values before general list/multiple-choice membership tests.
Restricted numeric-list parsing could be considered separately; it is not a
generic string-list solution.

Official `GetDetailsOfProperties` accepted all seven custom test definitions,
including structured default values, but returned property-not-found errors for
all nine probed static built-in enum definitions. It is not a universal metadata
fallback for Tapir's catalogue. Its custom enum identifiers were display-value
identifiers rather than the custom option GUIDs exposed by Tapir.

Some available built-in analytical-model properties returned a per-cell status
error with `isAvailable=true`. Preserve these as diagnostic errors under the
existing policy; availability alone does not guarantee a readable value.

## Layers, names and combinations

`FilterElements` accepts layer indices, element types and Archicad flag filters.
Multiple values within layerIndices are OR; separate criteria are AND. Verified:

- Layer 33: 23 candidates.
- Layers 33 or 34: 65 candidates.
- Those layers AND Wall: 3 candidates.
- Current `IsVisibleByLayer`: 127 candidates.

Layer predicates can use a membership source like TYPE_MEMBERSHIP: resolve layer
GUIDs to indices, filter candidates once per distinct requested layer set, and
evaluate locally against the returned GUID set. Persist GUIDs for identity;
indices are execution details. For layer-name tests, apply TextTest to catalogue
names once, then filter by the matching layer indices. A name test can select
multiple layers. If none match, supply an empty membership locally: the API
schema rejects an empty layerIndices list. This does not require changing the
existing executor's handling of an empty narrowed population.

One name quirk matters: Tapir GetAttributesByType returned the special Archicad
layer name as the control character U+0014. Official GetLayerAttributes returned
`Archicad Layer` for the same GUID. It also preserved the trailing space in
`Interior - Furniture `. Combine official display names and Tapir indices by GUID
unless the special name is normalized upstream; do not strip ordinary names.

Every combination here has settings for all 41 layers. Literal presence in that
array is not useful membership. Selecting entries where `isHidden` is false,
mapping their GUIDs to indices and calling FilterElements gives “on a layer
visible in this combination,” without activating the combination. This tests
layer visibility only, not renovation/structure/view/frustum visibility.

For all ten combinations, this computation matched the existing built-in
LayerCombinationIndex property for every candidate. Three combinations were
also verified by actual FilterElements calls:

| Combination | Visible layers | Matching candidates |
| --- | ---: | ---: |
| 02 Drafting | 40 | 128 |
| 06 Plans - Mechanical | 30 | 101 |
| 07 Plans - Structural | 24 | 101 |

The current layer state matches no named combination: GetCurrentLayerCombination
returned `{}`. This is a normal state and is distinct from testing a specified
combination. Current layer visibility selected 127 candidates, whereas Drafting
selected 128. Never approximate a named combination with IsVisibleByLayer.

Small performance probe on 128 candidates, five measured repetitions after one
warmup each, rotating call order; medians through MCP including paging,
serialization, local persistence and the underlying API:

| Strategy | Median ms |
| --- | ---: |
| FilterElements, layer 33 | 31.72 |
| Read LayerIndex property, all candidates | 58.65 |
| GetDetailsOfElements, layerIndex projection | 34.68 |

These are small-project end-to-end measurements, not an API-only scalability
claim. The property/details reads required two MCP pages; filtering required
one. Source confirms layer filtering reads element headers and avoids property
evaluation. The filter approach is justified, although its benefit depends on
how many distinct layer sets a query requests and what data is already needed.

## Suggested implementation sequence

1. BooleanTest: proves an additional family using the existing registry,
   metadata descriptor, schema and property source.
2. ClassificationPredicate and shared source, including tree choices and
   reference validation. Verify the remaining UI semantics before finalizing
   operators.
3. Layer identity/name predicates and layer-combination visibility, sharing layer
   metadata and membership data. Validate missing GUIDs as query errors.
4. Single-choice EnumTest after deciding label versus structured identity.
5. General lists/multiple-choice enums after a reliable structured read path.

Existing prepare/evaluate commands and ContextBuilder can accommodate these
sources. The current validation visitor and PropertyCatalogue are explicitly
property-oriented: new non-property reference validation/discovery will need a
deliberate extension. There is no need to replace the query tree or introduce a
second compiled query representation to do that.
