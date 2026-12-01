# Property and geometry precision observations

Historical experiment summary, 2026-11-13: Archicad 29, Tapir 2.0.0, a disposable
untitled project. Extracted from the retired chat handoff. No experiment was
rerun during this cleanup.

The current query policy is exact Integer comparison and Real comparison with
`rel_tol=1e-10`, `abs_tol=1e-10`, as described in the
[query reference](../../documentation/utilities/element_query_reference.md#comparisons-and-property-conditions).
The handoff's statements that this policy was undecided are superseded. These
measurements explain the policy; they are not a universal numerical error bound
or a construction tolerance.

## Editable property round trips

The experiment created 27 columns near the origin and five custom scalar
properties: Number, Length, Area, Volume, and Angle. Inputs included zero,
negative and tiny values, fractions, pi, ordinary angles, and stress values up
to `1e12`.

Each route ran 50 write/read rounds: original canonical strings, `float()` plus
`str()`, expanded decimal text, and legacy display strings. There were 27,540
recorded observations. Excluding display quantization and failed writes left
20,455 successful canonical-path observations. These were repeated samples,
not independent scenarios; an unchanged read after a failed write was not counted
as a successful round trip.

All successful canonical comparisons passed equal relative/absolute tolerances
from `1e-9` through `1e-12`.

| Property | Largest recorded relative error |
| --- | ---: |
| Number | 0 |
| Length | `2.068e-16` |
| Area | 0 |
| Volume | 0 |
| Angle | `8.493e-15` |

For angles up to 720 degrees in magnitude, the largest absolute discrepancy was
about `1.478e-12` degrees at an input of `359.999999999` degrees.

Display write-back changed pi to `3.142`, a one-third length/area/volume to
`0.33`, and a one-third-degree angle to zero. Do not enlarge a numerical tolerance
to conceal display quantization.

## Scientific notation was a separate observation

The float-to-string route rejected angle writes of `1e-15`, `1e-12`, `1e-09`,
and `1e-06`: 200 failures over 50 cycles, code `-2130313112`. Expanded decimal
strings and original canonical strings succeeded. The same scientific-notation
inputs succeeded for the other four property types in this experiment.

This did not authorize a general setter/parser change. The existing helper's
string conversion is not a broad scientific-notation guarantee. Preserve the
observation separately from numeric comparison policy.

## Geometry inside a plus/minus 10 km coordinate box

The bounded experiment created and removed 51 additional columns and compared
219 reference quantities. Positions included positive/negative X/Y near 9.9 km,
Z=-9 km, Z=5 km, Z=8 km, and near-origin values. Dimensions ranged from
`0.001 × 0.002 × 0.003 m` to `10 × 20 × 1000 m`, with slants from 1 to 89 degrees.

| Equal relative and absolute tolerances | Bounded-geometry mismatches |
| --- | ---: |
| `1e-9` | 0 |
| `1e-10` | 0 |
| `1e-11` | 0 |
| `1e-12` | 6 |
| `1e-13` | 21 |

All six `1e-12` failures involved nominal `0.175275 m³` volumes. The largest
discrepancy was `1.519312453623911e-12 m³`, approximately `8.668e-12` relative.
A 3 mm height at large Z differed by `6.1118e-13 m`.
Binary64 spacing at 10,000 is approximately `1.819e-12 m`; coordinate spacing
alone does not bound derived area/volume errors.

Creation slant zero corresponded to a native 90-degree property, and a requested
0.1-degree slant returned 1 degree on this build. Those semantic differences
were excluded from tolerance calibration.

An earlier stress run had 16 fixtures and 65 comparisons, including three
fixtures around million-metre X/Y coordinates. It produced 0, 1, 2, and 4
mismatches at equal tolerances of `1e-9`, `1e-10`, `1e-11`, and `1e-12`.
Those out-of-domain cases should not dictate the bounded-domain policy.
Examples included `0.056088 m²` returning `0.05608799991894003 m²`, and
`200000 m³` returning `200000.00000126156 m³`.

## Evidence limits and missing artifacts

Tolerance comparisons were performed offline against the same saved returns;
they were not separate live experiments for each epsilon. All experiment-owned
objects/properties were reported cleaned up, leaving the original four elements.

The handoff referenced raw reports, JSON/gzip observations, and experiment scripts
under `documentation/development/experiments/` and `scripts/experiments/`.
Those artifacts are absent from this checkout. This record preserves the stated
measurements, not a reconstructed raw dataset or a new reproducibility claim.

At an absolute tolerance of `1e-10`, the near-zero bands are 0.1 nanometres,
0.0001 square millimetres, 0.1 cubic millimetres, or `1e-10` degrees. Very small
quantities can therefore compare close to zero. Interpret this as a query-policy
choice, and consult the current contract before using it in another application.
