# Query listing and filter observations

Historical read-only observations, recorded before 2026-11-16 on Archicad 27
with Tapir 2.0.0. Extracted from the retained plan during cleanup on 2026-12-01.
Project names are anonymized. No experiment was rerun during this cleanup.

Use the [query reference](../../documentation/utilities/element_query_reference.md#search-scope-and-candidate-collection)
for current supported behavior. These observations explain listing choices;
they do not establish universal equivalence or a guaranteed speedup.

The default uses both flags because they perform different work:
`IncludeSubElemObjects` disables Tapir's automatic owned-Object postcheck;
`IsIndependent` applies the native Archicad filter during listing. Inclusion
does not override independence. The combined path avoids an expensive postcheck
while retaining native exclusions.

The flag first appears in Tapir **1.5.3**, confirmed by the
[release notes](https://github.com/ENZYME-APD/tapir-archicad-automation/releases/tag/1.5.3)
and [PR #419](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/419),
with source comparison against 1.5.2. The query engine itself requires 2.0.0;
the older-version distinction is for `get_3d_elements()`.

Read-only studies used Archicad 27 / Tapir 2.0.0 and compared complete GUID sets:

- the small test project: general listing returned the same 205 IDs with no flags,
  independence alone, and both flags. Inclusion alone returned 298; all 93 extras
  were Objects. Normal Text `htd`, eight associated Labels, and a Dimension
  survived independence. Another 19 databases yielded the same 883 Text IDs.
- A second study repeated the checks in an anonymized large teamwork project, Archicad 27 build 6000, port 19723. Text (971), Label (4,973),
  Dimension (4,490), ColumnSegment (1,031), BeamSegment (1,087), and
  CurtainWallPanel (1,171) had identical sets with no flags and independence.

| Object-listing flags in the real project | Objects | Observed time |
| --- | ---: | ---: |
| None | 47,441 | 35.11 s |
| IsIndependent | 47,441 | 34.84 s |
| IncludeSubElemObjects | 67,819 | 1.16 s |
| Both | 47,441 | 0.79 s |

All three 47,441-Object sets were equal. Inclusion alone added 20,378 IDs and
removed none. These are single-run measurements, not controlled benchmarks or
guaranteed speedups. The full default general listing timed out after 50 seconds
in the real project, so no complete general-listing equivalence was established.

That study also sampled Text in 19 of 558 other databases across all seven
available categories: section, elevation, interior elevation, worksheet,
3D document, layout, master layout. Its 102 Text occurrences had equal sets and
successful listing statuses. It was not exhaustive.

Limits and interpretation:

- Normal texts `Nyílászáró / Opening` and `20 m`, and associated Object/Railing
  property labels, remained. Association alone does not remove a Label.
- No concrete extra Text exclusion was demonstrated. Label text and dimension
  notes are not evidence of separately enumerable Text elements. Do not present
  the earlier speculative annotation-text example as a finding.
- Native independence is not a general component filter. The tested explicit
  segments/panels survived; Treads and Risers were not verified live.
- Equal sets do not prove universal equivalence between the native filter and
  Tapir's custom Object check across projects/versions.
- `FilterElements` applies native flags without the listing postcheck. In the
  small project, independence rejected all 93 dependent Objects. Inclusion is a
  listing switch, so it cannot undo independence in a per-element filter.
- Main-3D type membership and IFC-export eligibility are separate questions.

Sources: [Tapir 2.0.0 element commands](https://github.com/ENZYME-APD/tapir-archicad-automation/blob/2.0.0/archicad-addon/Sources/ElementCommands.cpp),
[native filter documentation](https://archicadapi.graphisoft.com/documentation/acapi_element_filter),
[Text](https://archicadapi.graphisoft.com/documentation/api_texttype),
[Label](https://graphisoft.github.io/archicad-api-devkit/struct_a_p_i___label_type.html),
and [dimension-note](https://graphisoft.github.io/archicad-api-devkit/struct_a_p_i___note_type.html) structures.
