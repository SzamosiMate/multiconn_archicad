# Query and result-container backlog

Consolidated on 2026-12-01 from the older query and multiple-population plans.
This is a maintainer backlog, not a supported-feature list or authorization to
implement it. Current behavior belongs in the
[query reference](../documentation/utilities/element_query_reference.md) and
[batch guide](../documentation/utilities/batch_results.md).

## Structured collection reads

The current flattened string read cannot distinguish a literal `; ` inside an
item from the separator between items. It also cannot distinguish an empty list
from a single empty-string item. String lists and multi-enums use the documented
no-semicolon assumption; numeric lists have unambiguous canonical numeric tokens.

General string/enum collection support needs a separately specified upstream
response that preserves item boundaries and empty values. Keep existing public
string-returning helpers; add an appropriate query source/adapter and version
gate if that capability becomes available. Do not guess missing boundaries or
introduce per-element calls as a substitute.

See [property-type evidence](research/property-types-2026-11-16.md).

## Property-state criteria

Do not advertise `has default value`, `has custom value`, `available`,
`not available`, `is undefined`, or `is not undefined` as executable query tests.
The reviewed API does not reliably supply the distinct states required.
Existing handling of unavailable/undefined reads is not that capability.
Reconsider only with evidence of a suitable read contract.

## Database membership and candidate scope

The supported default remains the main/floor-plan database. A future database
predicate needs conservative type/database bounds and retained provenance:

- AND intersects bounds; OR unions them. An unrestricted branch must not lose
  valid candidates, and the complete original predicate tree is still evaluated.
- Omitted database conditions retain floor-plan meaning. In
  `(Worksheet A AND Fill) OR Wall`, collect fills from Worksheet A and walls
  from the floor plan. One final global fallback is insufficient.
- Resolve symbolic database/view choices once per execution. A saved view is
  not a unique element database; placement, source view, and folder membership
  are separate relationships.
- Before exposing named section/elevation behavior, compare typed and untyped
  listing. Owner-GUID substitution after typed filtering can affect safe bounds.

The recorded use cases are fills from selected worksheets and drawings linked
to source views under a View Map folder. They do not make a database picker or
predicate a requirement for the current release.
See [listing and filter observations](research/query-listing-scope.md).

## Verification still worth doing

- Add focused read-only checks for numeric-list SI formatting on the targeted
  Tapir release. Older display-string observations are not SI fixtures.
- Retain complete collection cases, malformed trailing items, enum identity
  ambiguity, empty strings, and literal delimiters when extending the read path.
- Investigate Boolean/GUID lists or non-string enumeration metadata only when
  such fields are actually observed or a caller needs them.
- For editor or MCP changes, check schemas, operator-dependent operand shapes,
  restored drafts, metadata refresh, and public examples together. The old plan's
  proposal to implement descriptors/editor integration is superseded by the
  existing [editor API](../documentation/utilities/element_query_editing.md).
- Profile real workloads before changing batching or filter pushdown. Preserve
  error aggregation, duplicates, ordering, and default scope.

## Other criteria require separate investigation

| Idea | Decision needed before implementation |
| --- | --- |
| Native filter predicates | Separate scope-expanding listing switches from per-element filters; keep OR candidate collection conservative. |
| Inside marquee | Define intersection/containment, view/story context, and no-marquee behavior. |
| IFC IDs and type | Check existing built-in properties first; descendant matching needs hierarchy evidence. |
| IFC Type Product/assignment | Distinguish returned IFC class from assignment semantics and check a suitable Tapir interface. |
| GDL/arbitrary IFC fields | Establish project-wide discovery rather than assuming per-element reads supply a field catalogue. |
| Home Story, Renovation Status, Design Option, Hotlink Source | Compare existing property/attribute discovery before adding a new predicate family. |

Layer and saved layer-combination predicates are already implemented; they are
not pending work from the older plan.

## Result-container boundaries

The multiple-population container and relation projections are implemented. The
older staged implementation plan is retired. Keep future application integration
tests focused on public APIs and original failure coordinates.

Standalone `BatchRow` recording is not advertised by the public recorded-result
union in [population.py](../src/multiconn_archicad/utilities/results/population.py).
Address that separately if a real caller needs it; current pipelines can record
`BatchResult` or `BatchGrid`.

Relationship persistence, cross-run identifiers, hyperedges, retry execution,
progress events, and generic orchestration remain outside this container's job.
A relationship lookup does not prove that retrying reduced inputs is safe.
