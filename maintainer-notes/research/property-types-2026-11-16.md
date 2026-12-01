# Enumeration, GUID, and list query research

> Dated evidence, not a feature backlog. Local raw artifact paths below
> are not guaranteed to exist in another checkout. The retired implementation
> plan has been replaced by the [consolidated backlog](../query-backlog.md).

Recovered from local experiments on 2026-11-16, Europe/Budapest.
This records evidence and implementation decisions. Current supported behavior
is specified in the [public reference](../../documentation/utilities/element_query_reference.md).

## Confirmed operator scope

The user supplied Archicad operator-menu screenshots on 2026-11-16:

| Screenshot / property family | Comparison operators, in menu order |
| --- | --- |
| First: single-choice enumeration | `is`, `is not` |
| Second and third: supplied list examples | `is`, `contains`, `does not contain` |

Do not infer a GUID operator contract or a separate multiple-choice enumeration
contract from the screenshots without establishing which property was selected.
The user subsequently confirmed that list `is` compares the whole collection,
and `contains` means item membership, not substring matching. The first enum/GUID
implementation follows the plan's exact-label comparisons and set equality for
multi-enums. The user explicitly accepted the assumption that choice labels
contain no semicolons, including incorrect results if they do; structured reads
are deferred for this increment. The subsequent list implementation applies the
same assumption to StringListTest and interprets an empty string as an empty
list, documenting the ambiguity with a single empty-string item. Integer and
Real lists parse typed items from the canonical SI string path.

The [consolidated backlog](../query-backlog.md#structured-collection-reads)
retains the unresolved read-path work and separates numeric-list support from the
structured-read work required for complete string-list coverage.

**Property-state operators are out of scope**, explicitly confirmed by the user:
no command reliably returns the required states. This excludes `has default
value`, `has custom value`, `available`, `not available`, `is undefined`, and
`is not undefined`. Existing handling of unavailable/undefined reads remains
governed by the current query reference.

## Recovered GUID properties

The complete 3,204-property catalogue in
`all_properties.json` (local artifact: `tmp/query_predicate_exploration/all_properties.json`)
contains three scalar GUID definitions:

| Group / property | Property GUID | Metadata editable |
| --- | --- | --- |
| GeneralElemProperties / Hotlink Source ID | `27AE1E43-9DB2-4C72-8C26-61C0717F6FDD` | No |
| ID and Categories / Hotlink Source | `848C0C29-BD43-47D1-8B35-403F64280ADA` | No |
| ClassificationSystemPropertyDefinitionGroup / Archicad Classification - v 2.0 | `632C30E5-2B82-4A75-BFAD-D52FEBCE9A4A` | Yes |

The saved value response includes a normal UUID string for Hotlink Source ID.
The later round-trip experiment read the classification GUID as
`1AEB79EB-8D88-4F2E-9EA5-3432D006AB4F`. Writing that exact value failed and the
original value remained unchanged. Metadata editability therefore did not
establish setter support. Query reads and comparison support are separate from
write support.

## Recovered list properties

The numeric investigation (local artifact: `tmp/numeric-property-probe-2026-11-02/findings.md`)
contains the complete numeric-list inventory and examples:

| Group / property | Item type | Recorded legacy getter value |
| --- | --- | --- |
| GeneralElemProperties / LayerCombinationIndex | Integer | `1; 3; 4; 8; 10; 11; 14; 16` |
| General Parameters / Surfaces (All) | Integer | `66; 99` |
| General Parameters / Building Materials (All) | Integer | `51; 59` |
| Floor Plan and Section / Font Size | Real, unitless | `2.000; 2.000` |
| ListTypeProfileParameterPropertyDefinitionGroup / Footing Width | Real, length | `0.190` |
| Geometry / Roof Pitch | Real, angle | `0.524; 0.873` |

These experiments used Archicad 27 / Tapir 1.7.3, TestProject01, port 19723.
They predate the SI getter: the angle examples are rounded radians, not the
current query contract's degrees. Do not reuse legacy measured strings as
canonical SI test expectations.

The follow-up inventory (local artifact: `tmp/numeric-property-probe-2026-11-02/remaining-lists-19723-findings.md`)
records 127 integer, 8 unitless real, 23 length, 3 angle, and 39 string list
definitions. No area, volume, or Boolean list definitions were exposed in that
project. Custom integer and unitless real lists were successfully created in
the earlier experiment; list properties are not exclusively built-ins.

## Identity and parsing limitations established by experiments

- Single-choice enums return selected labels. Custom option GUIDs exist, but
  many built-in enum definitions expose zero option GUIDs. Duplicate labels
  were successfully created, so labels do not universally preserve choice identity.
- Multi-choice enums return flattened strings such as `Red; Blue`.
- String lists preserve order and duplicates in straightforward examples:
  `["alpha", "beta", "alpha"]` reads as `alpha; beta; alpha`.
- A string list `["A; B", "C"]` and `["A", "B", "C"]` both read as
  `A; B; C`. Typed official reads proved that writing the flattened value back
  changed the former into three items.
- A string list `["", "A"]` reads as `; A`; flattened write-back drops the
  empty item.
- Multi-enum selections `["A; B", "C"]` also read as `A; B; C`;
  flattened write-back retained only `C` in the tested example.
- Official typed reads resolve these particular custom-property examples,
  but do not cover every Tapir built-in or element type tested. They are not
  established as a universal replacement read path.

Sources: type-matrix findings (local artifact: `tmp/numeric-property-probe-2026-11-02/type-matrix-findings.md`),
raw matrix evidence (local artifact: `tmp/numeric-property-probe-2026-11-02/type-matrix-evidence.json`),
typed list/enum read-back (local artifact: `tmp/numeric-property-probe-2026-11-02/type-matrix-typed-after.json`),
typed multi-enum before (local artifact: `tmp/numeric-property-probe-2026-11-02/type-matrix-extra-typed-before.json`),
typed multi-enum after (local artifact: `tmp/numeric-property-probe-2026-11-02/type-matrix-extra-typed-after.json`),
and list setter follow-up (local artifact: `tmp/numeric-property-probe-2026-11-02/list-setter-followup.md`).

The linked `tmp` files are local evidence and are not necessarily transferred by
Git. This page preserves the findings needed for design even without those files.
