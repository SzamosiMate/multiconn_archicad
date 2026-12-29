# Maintainer notes and research

This folder keeps evidence and unresolved work outside the maintained
[user documentation](../documentation/README.md). Historical observations are
dated; a proposal or old implementation-status statement is not a supported API.

## Retained material

| Record | Purpose |
| --- | --- |
| [Query and result backlog](query-backlog.md) | Unresolved work and result-container boundaries. |
| [Input kinds plan](query-input-kinds-plan.md) | Design of the explicit input kinds and tree choices for query editors. Done. |
| [Requests to Tapir](tapir-requests-2026-12-27.md) | Tapir changes the query work waits for, and bugs found on the way. |
| [Property-type research](research/property-types-2026-11-16.md) | Enum/GUID/list observations, identity ambiguities, and flattened-read limits. |
| [Archicad query behavior](research/archicad-query-behavior-2026-10-29.md) | Archived user-confirmed behavior and source investigation, with superseded numeric policies flagged. |
| [Predicate exploration](research/predicate-exploration-2026-11-01.md) | Archived live classification/property/layer observations and their environment. |
| [Listing/filter evidence](research/query-listing-scope.md) | GUID-set and timing observations, with the limits of those comparisons. |
| [Databases and typed reads](research/query-databases-and-typed-reads-2026-12-27.md) | Database membership, property states, typed-read limits, and navigator links. |
| [Property precision](research/property-precision-2026-11-13.md) | Property round-trip and bounded-geometry measurements and their limits. |
| [INT dialog workbook](dialog-handlers/win-int-handler-factory.xlsx) | Supporting inventory of dialog situations and response choices for factory maintenance. |

Utility design conventions are in the current documentation:
[Extend utilities consistently](../documentation/contributing/utilities-design.md).

## Evidence and tools

Raw experiment paths mentioned in archives may be local/untracked or absent.
They are descriptions of the original evidence, not promised repository assets.
Code-generation reports remain with their pipeline under
[`code_generation/documentation`](../code_generation/documentation/).
