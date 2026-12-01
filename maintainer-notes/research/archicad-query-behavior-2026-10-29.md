# Archicad element-query behavior and retrieval findings

> Historical record. Implementation status and planned behavior below refer to
> the original dates. Exact Real comparison and property-state proposals are
> superseded; consult the [current query contract](../../documentation/utilities/element_query_reference.md).

Recorded 2026-10-29 during stage 7 design. This is a durable reference so the
behavior established by the user does not need to be tested again. These decisions
supersede the earlier proposal for three-valued evaluation and general negation.
Pure predicate evaluation and the bound Archicad search/filter API are
implemented. Decisions, source findings, and proposals are
distinguished below.

## Agreed behavior supplied by the user

- This is an unreleased design with no third-party consumers. Refactor it
  directly without backwards-compatibility code for older drafts. Operators use
  family-specific StrEnums with readable serialized values; fixed `kind` tags
  remain Literals.
- Replicate Archicad Find and Select behavior rather than invent comparison rules.
- Boolean groups are AND (`AllOf`) and OR (`AnyOf`). The initial `Negate`
  model and `not` discriminator have been removed in stage 7. Negation belongs
  to individual operators such as `is not` and `does not contain`.
- If a property is unavailable for an element, every operation is false except
  `not available`, which is true. This includes negative value comparisons and
  the other property-state operations. False then propagates through AND/OR
  normally. No unknown logical outcome is required for unavailability.
- Text comparisons are case-insensitive. Whitespace is significant: do not trim,
  collapse, or otherwise ignore it. The stage 8 implementation uses Python
  `str.casefold()` on the returned string and operand.
- Numeric comparisons treat the API's returned value as authoritative. As
  clarified by the user on 2026-10-30, convert numeric property values directly
  with `float(api_value)` and compare without added tolerance or rounding. No
  separate database-precision guarantee or alternate retrieval source is required.
  The query contract remains SI-only; retain undefined/unavailable and other read
  errors before attempting conversion. Conversion failures remain errors.
- Whole-command failures raise. Per-element/property errors must be inspected;
  they must not all be converted to false. Initially a missing property GUID was
  specified as fatal. Revised 2026-10-31: reject absent references using fresh
  metadata before execution; later read errors follow ordinary per-element policy.

## Deferred user-defined-property state operations

The Find and Select menu offers the following additional operations for
user-defined properties, not built-in properties:

- `has default value`
- `has custom value`
- `available`
- `not available`
- `is undefined`
- `is not undefined`

Defer all six operations, potentially indefinitely. Do not advertise them in the
current schema or discovery operator lists. Do not add a competing registry family
or change registry cardinality solely to prepare for these deferred operations.
If implemented later, they take no comparison operand and supplement the field's
normal type-specific tests.

For an available property, the established behavior is:

| Element setting / effective value | has default value | has custom value | is undefined | is not undefined |
| --- | --- | --- | --- | --- |
| Uses default; default is defined | true | false | false | true |
| Uses default; default is undefined | true | false | true | false |
| Explicit custom defined value, including one equal to the default | false | true | false | true |
| Explicitly set to undefined on the element | false | true | true | false |

For every available row above, `available` is true and `not available` is false.
For an unavailable property, all six state tests are false except `not available`.

In particular:

- Default/custom describes whether the element inherits the default or has an
  explicit assignment. Equality with the default does not establish inheritance.
- Explicit undefined is a custom assignment.
- Effective undefined may come from either an explicit assignment or an inherited
  undefined default.
- These tests require assignment/status information, not just the displayed value.

The user reports that official typed property reads cover fewer element types
than Tapir. The earlier local naming investigation also demonstrated property
GUID coverage differences between Tapir and official metadata reads; neither
source should be assumed to cover every discovered field and candidate.

On 2026-10-30 the user tested undefined values in OR criteria and clarified that
ordinary comparisons should treat undefined like unavailable: a false leaf,
including for negative operators. Earlier retention as a query evaluation error
was an assistant assumption, not contrary behavior reported by the user. The
property-read layer still uses distinct errors so future state operations can
distinguish undefined from unavailable.

## Tapir source investigation

Read-only inspection of the local checkout:
`C:/Users/szami/source/repos/tapir-archicad-automation`.

Main source: `archicad-addon/Sources/PropertyCommands.cpp`, particularly
`GetPropertyValueString` (lines 181-216) and
`GetPropertyValuesOfElementsCommand::Execute` (lines 395-488), as inspected on
2026-10-29. Line numbers may move as upstream changes.

The command returns a list aligned with requested elements. A successful element
row contains another list aligned with requested properties. A row can instead
be an error, and an individual cell can also be an error.

| Level | Condition | Code | Exact message / response |
| --- | --- | --- | --- |
| Element row | Missing `elementId` wrapper | `APIERR_BADPARS` | `elementId is missing` |
| Element row | `ACAPI_Element_GetPropertyValuesByGuid` fails | SDK error, passed through | `Failed to get property values for element` |
| Property cell | Missing `propertyId` wrapper | `APIERR_BADPARS` | `The 'propertyId' field is missing` |
| Property cell | GUID absent from fetched property map | `APIERR_BADPROPERTY` | `Property not found or invalid` |
| Property cell | Status is `API_Property_NotAvailable` OR `API_Property_NotEvaluated` | `APIERR_BADPROPERTY` | `Not available or not evaluated property` |
| Property cell | String conversion fails | conversion error, passed through | `Failed to get property value as string` |
| Successful property cell | `API_VariantStatusUserUndefined` | no error | `propertyValue.value` is exactly `<Undefined>` |

The wrapper does not enumerate the possible SDK errors from the retrieval and
conversion calls. Their exact underlying causes cannot all be established from
this implementation. In particular, an element-level SDK failure has no per-cell
availability flags and cannot automatically be treated as unavailability.

Important limitations:

1. `APIERR_BADPROPERTY` alone cannot distinguish a missing property from an
   unavailable/not-evaluated value. Do not classify by this code alone.
2. The two statuses unavailable and not-evaluated are combined in one branch and
   one message. A failure to evaluate is not proof of unavailability.
3. `includeAvailability` defaults to false. When true, the command adds
   `isAvailable = ACAPI_Element_IsPropertyDefinitionAvailable(...)` to successes
   and the three cells emitted through `addPropertyValue`: missing-map property,
   unavailable/not-evaluated, and conversion failure. Row failures and missing
   `propertyId` errors do not receive it.
4. The availability boolean is not an identifier-validity check: a missing-map
   error also receives it. Never let `isAvailable: false` alone hide a missing or
   invalid property GUID. Distinguish the error path first.
5. For the combined status error, `isAvailable: false` provides the needed
   evidence for treating the property as unavailable. With `isAvailable: true`,
   retain an evaluation error; without the flag, the response is ambiguous.
   Older responses need an explicit compatibility policy, not silent guessing.
6. A property absent from the fetched map is not independently verified as
   globally deleted. Query validation rejects references absent from a fresh
   Tapir catalogue. A later value-read failure follows the ordinary per-element
   error policy; there is no separate post-read missing-property scan.
7. The command does not serialize the per-element `API_Property.isDefault` flag.
   Definition-level default metadata cannot establish whether an element inherits
   that default.
8. `<Undefined>` is returned as an ordinary successful string. A real text value
   containing exactly `<Undefined>` has the same representation. The agreed
   adapter treats the exact sentinel as `PropertyUndefinedError`; this intentionally
   also classifies a literal text value equal to the sentinel. It does not turn
   undefined into unavailable or implement the deferred state operators.
9. Scalar strings, booleans, and integers have explicit formatting paths. Real
   values fall through to `ACAPI_Property_GetPropertyValueString`. The agreed
   numeric adapter simply applies `float()` to the returned value. Upstream
   formatting does not create an additional implementation prerequisite.

The MultiConn generated client exposes `include_availability` and optional
`isAvailable` fields on value/error cells. Property utilities now check the add-on
version on each value read and request the flag for Tapir 1.7.3+. Before projecting
flat/grid results, they convert the exact `<Undefined>` sentinel into
`PropertyUndefinedError`, and confirmed unavailability into
`PropertyUnavailableError`. Both are property-specific `BatchError` subtypes;
generic batch states and behavior are unchanged. Missing-GUID and other errors
remain errors, and older ambiguous responses are not guessed to be unavailable.
Dictionary aggregates preserve the specialized errors in their `causes`.
Only an unavailable/not-evaluated error cell with `isAvailable: false` becomes
`PropertyUnavailableError`; no synthetic unavailability error is created from a
successful value cell. Tapir checks unavailable status before emitting values.

Verification: all 211 utilities unit tests pass, including version gating,
sentinel interpretation, row/cell failure retention, specialized aggregate causes,
and raising convenience methods. No live Archicad calls were made for this change.

## Agreed candidate and result contract

- Revised 2026-11-01: primary `find_elements(query)` retrieves its own candidates
  from Archicad and returns matching IDs directly. Return only elements
  with final `SUCCESS(True)` evaluations; non-matches and ordinary per-element
  evaluation failures are omitted.
- `find_elements_result(query)` captures the unique listed candidates in first
  occurrence order, before subsequent type narrowing, and returns an aligned
  `BatchResult` in `FindElementsResult(candidates, outcomes)`. Non-matches are
  FILTERED, surfaced per-element failures remain ERROR, and matches are SUCCESS.
  These candidates reflect listing scope/type choices, not the entire project.
  The result normalizes candidates to a tuple and enforces equal lengths. No MCP
  handle adapter is implemented; the shape can support one later.
- Also offer `filter_elements_by_query_result(elements, query)` for supplied
  populations. Preserve candidate order and duplicates, with one slot per input.
  Use the existing `BatchResult[ElementIdArrayItem]`: match is `SUCCESS`, definite
  non-match is `FILTERED`, and a per-element evaluation failure is `ERROR`.
  `filter_elements_by_query(elements, query)` calls `raise_for_errors()` before
  returning matching IDs.
- Fatal invalid-query (including references absent from fresh metadata), transport/whole-command, and prerequisite
  listing failures raise from all entry points. Unexpected bugs propagate.
  Retaining an ordinary per-element error internally does not make it fatal to
  concise search. Concise search omits that element; diagnostic search/filtering retain its error,
  and the strict filter raises.
- Known unavailability and undefined both become false leaves before Boolean
  composition. Their distinct property-read error types are retained at the
  retrieval boundary, but neither is an evaluation failure for ordinary queries.
- Share the evaluator and batch reads between both entry points. Validate the
  full query even when no candidates exist. Deduplicate reads internally without
  changing filter alignment.
- Before API access, search and filtering enforce the query schema version:
  `major.minor`, same major as the executor, equal or older minor. The existing
  packaging dependency performs parsing and numeric comparisons. The model
  retains its plain version string during parsing; unsupported execution raises
  `UnsupportedQueryVersionError`, while malformed version strings raise ValueError.
- Do not hide encountered evaluation errors merely because a sibling branch
  could settle the Boolean answer. Skipped reads produce no diagnostics.
- Keep retrieval scope (databases, visibility, subelements) as explicit search
  options outside the criteria tree. Default to Tapir's current-database listing
  scope. Selection remains a separate read or write operation.

## Agreed predicate behavior and candidate-type discovery

- Test families own `evaluate(raw_value: str) -> BatchSlot[bool]`. Every predicate
  owns `prepare(builder)` and `evaluate(context, element_id) -> BatchSlot[bool]`.
  Groups recurse in both passes. One shared context contains completed source
  data for the whole candidate population; predicate commands make no API calls.
- Groups recursively evaluate children. `BatchRow(children).aggregate()` packages
  successful Boolean values or retains failures and causes; `.map(all)` /
  `.map(any)` performs the Boolean operation only for successful aggregates.
  False remains `SUCCESS(False)` until final element filtering.
- `candidate_types()` derives a safe listing bound: property leaves return
  unrestricted (`None`), type leaves return their types, AND intersects bounds,
  and OR unions them. An unrestricted OR branch makes the group unrestricted.
  Empty bounds mean no candidates. Validate before acting on any bound.
- Unrestricted search uses `GetAllElements`; finite bounds use `GetElementsByType`
  with consistent scope options. Preserve deterministic listing order and
  deduplicate retrieved GUIDs once in shared execution. This is necessary because
  section elements can map to the same owner, also across database listings.
- Use `FilterElements` for the overall bound before property reads, then for
  distinct type-predicate membership sets. Reuse identical sets within execution.
  It preserves input order and reads headers rather than full element details.
  Unreadable headers are skipped by Tapir and thus absent from the matching set.
  Property-only queries need no type-filter requests.
- Never strip type predicates. `(Wall AND ID starts W) OR (Slab AND ID starts S)`
  can restrict retrieval to walls/slabs, but must still reject a slab named `W-01`.
  Bounds are derived listing data, not a second or rewritten query tree.

This contract replaces the need for a new three-outcome query result type. Stage 7
removes general negation and records the contract. The revised next increments are
stage 8 family comparisons/adaptation, stage 9 predicate evaluation, and stage 10
search/filter integration. Stage 8 is now implemented: test-family `evaluate()`
methods compare supplied strings and `evaluate_property()` consumes unavailability
and undefined as successful false before comparison. Other errors are preserved and
skipped read slots are rejected. Stage 9 is also implemented: predicates own
recursive evaluation over a shared `EvaluationContext` of property-column views
and type-membership GUID sets, and failed property
leaves add query paths and property GUIDs while preserving error causes. Missing
required context raises; no API calls or alternate query tree are introduced.
Stage 10 is implemented too: concise/diagnostic search, aligned filtering, safe type bounds,
batched reads, and type membership through `FilterElements` are available.
Fresh Tapir metadata validates property references; official property-details
lookup does not cover all Tapir built-ins. Later read errors follow ordinary
per-element policy. Core already raises for root `ErrorItem` and failed execution
responses, while nested database failures are fatal at candidate listing. Extra
response-count and grid-dimensions guards have been removed: rely on the upstream
alignment contract. Source-driven preparation uses a generic builder with two
storage-boundary casts, one property batch, and distinct type-membership reads.
The completed candidate bound seeds type data. All 421 utilities and five core unit tests pass. The
offline execution example validates the full generated-client path using a fake
transport; no live Archicad calls were made during this increment.


## Classification comparisons — confirmed 2026-11-01

The user confirmed the Archicad behavior: branch matching includes the selected
item itself. Unclassified elements match `is not`, `is not in branch of`, and
`is not direct child of`. They also match `has no value`; all positive comparison
operators and `has value` return false for unclassified elements. Direct-child
matching checks immediate parenthood and excludes the selected item itself.

Presence tests have no operand; exact, branch and direct-child tests require an
item UUID. Assignment-read errors remain errors, distinct from a successful
unclassified value (`None`). AllOf/AnyOf retain their established eager error
aggregation, including errors alongside decisive successful siblings.

The completed query implementation was tested read-only on port 19723, Archicad
27/Tapir 1.7.3, across all eight operators. Current test-project results on 128
candidates: Stair exact 1, branch 42, direct children 1; assigned 107 and
unclassified 21. No diagnostic errors. Exact results and complement checks are
saved in `tmp/query_predicate_exploration/classification_query_verification.json`.
