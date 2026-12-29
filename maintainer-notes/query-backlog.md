# Query and result-container backlog

Consolidated on 2026-12-01 from the older query and multiple-population plans, and
updated on 2026-12-29.
This is a maintainer backlog, not a supported-feature list or authorization to
implement it. Current behavior belongs in the
[query reference](../documentation/utilities/element_query_reference.md) and
[batch guide](../documentation/utilities/batch_results.md).

## Order of work

Agreed on 2026-12-27: exact and branch IFC tests, and waiting for Tapir with the property
work. The [explicit input kinds](query-input-kinds-plan.md) are done. The rest is the proposed
design. Evidence:
[databases and typed reads](research/query-databases-and-typed-reads-2026-12-27.md).

| Step | Work | Done when |
| --- | --- | --- |
| 1 | IFC class predicate | Exact and branch tests work for both returned classes |
| Waits for Tapir | Exact String-list and multi-choice reads | `["A; B", "C"]`, `["A", "B", "C"]`, `[]` and `[""]` are told apart |
| Waits for Tapir | Property-state tests | Every row of the state table is covered, and AND/OR with ordinary tests works |

Raise the one minimum version instead of keeping code for older Tapir versions. The property
steps raise it again, to the release with the [requested read](tapir-requests-2026-12-27.md).

## Structured collection reads

Deferred until Tapir has [one exact property read](tapir-requests-2026-12-27.md). Today it would
take two commands: the typed one keeps list items and states apart, but rounds numbers, returns
radians and cannot read GUIDs. Combining them now would mean replacing that code later.

The new read removes the no-semicolon assumption and the ambiguity between an empty list and
a single empty item. Keep existing public string-returning helpers. Users see and save the
localized option label, as today.

See [property-type evidence](research/property-types-2026-11-16.md).

## Property-state tests

Deferred with the reads above; the same Tapir change supplies the states. The tests have no
operand and supplement a property's normal tests.

| Read result | available | is undefined | has default value | has custom value |
| --- | --- | --- | --- | --- |
| `normal`, `isDefault` true | true | false | true | false |
| `normal`, `isDefault` false | true | false | false | true |
| `userUndefined`, `isDefault` true | true | true | true | false |
| `userUndefined`, `isDefault` false | true | true | false | true |
| `notAvailable` | false | false | false | false |

`not available` is the opposite of `available`. `is not undefined` is the opposite of
`is undefined`, except that it is also false for an unavailable property. A property that
could not be evaluated is an error, not unavailable. Ordinary comparisons do not change.

The new tests need a new minor query schema version.
Archicad offers them only for user-defined properties; offering them for built-ins too is open.

## IFC class

Offer exact and branch tests, as for classifications, on the element's class and on its
type object's class. `GetIFCTypeOfElements` returns both. No command returns the class
hierarchy, so the library must include one. Open: which IFC schema version it follows.
An empty class is a value: it matches negative tests and "has no value".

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
- Check that a saved section and interior elevation can be listed after reopening the
  project, without opening them. Elevations, layouts and details can. New, never-opened
  ones cannot, and a database search then raises an error. A Tapir fix is ready for them.
- Time a search of every database, such as "not in the main database" or an OR with a database
  condition in one part, in a project with hundreds of databases. Projects
  with up to 17 took about 0.3 s.
- Find the property that crashed Archicad 27 and 28 on 2026-12-26 during a bulk read of
  built-in values. The typed read uses the same Archicad function. Use a disposable instance.
- Profile real workloads before changing batching or filter pushdown. Preserve
  error aggregation, duplicates, ordering, and default scope.

## Other criteria require separate investigation

| Idea | Decision needed before implementation |
| --- | --- |
| Main database for each OR part | Decided on 2026-12-29: no. Any database condition ends the default for the whole query. A default for each part needed hidden conditions, and searches and supplied elements could disagree. |
| Stories as database choices | Decided on 2026-12-29: they have no databases, so one main database item replaces them. Consider a separate Home Story field with story choices if the number property proves awkward. |
| Drawings by the view they show | Decided on 2026-12-27: useful but narrow, and not part of the queries. |
| Native filter predicates | Separate scope-expanding listing switches from per-element filters; keep OR candidate collection conservative. |
| Inside marquee | Define intersection/containment, view/story context, and no-marquee behavior. |
| IFC assignment | `GetIFCAssignments` reads the whole project and needs Archicad 28. Find a use case first. |
| GDL/arbitrary IFC fields | Establish project-wide discovery rather than assuming per-element reads supply a field catalogue. |

Database, layer and saved layer-combination predicates are already implemented. IFC IDs, Home
Story, Renovation Status, Design Option and Hotlink Source are already offered as
properties. None of these is pending work.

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
