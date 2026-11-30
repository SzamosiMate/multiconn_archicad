# Tapir 2.0.2 adoption

Baseline: Tapir **2.0.1** at `9f553277709b09c500a49e766e8bf9455d37e9fa`;
initial tracked working outputs matched that revision. Inputs are the **2.0.2**
tag's released `common_schema_definitions.js` and `command_definitions.js`, checked
2026-11-30. The update adds **five commands**, removes none and changes **57**
existing wire command contracts, including referenced models. Public Pydantic
types add **50** names, remove none and change **60** definitions structurally;
command models separately add nine and change nine. Counts ignore annotations
and ordering, resolving compatibility aliases before comparing type bodies.

Retire **502 Temporary operations** after confirming released definitions and
their consumers. Add **one Permanent** radial modification-item operation and
**46 Temporary** naming/sharing operations. Retarget four existing Breaking
source-review calls to newly named records that still lack object types; their
behavior and classifications remain intact. Unchanged inventory is 129 Permanent,
202 Temporary and three source-review operations. Final expanded inventory is
**130 Permanent, 248 Temporary, seven Breaking source-review, zero Breaking
permanent**; each required-variant naming call counts once. No existing patch
changes category. The 17 Permanent conditional-naming calls retain all published
variant names, including the restored database selectors. Active decisions and
retirement paths live in [patch tracking](../../schema-patch-tracking.md) and
[the patch source](../../../shared/schema_patching.py).

Keep **14 additional compatibility aliases** through
[model_aliases.py](../../../shared/model_aliases.py).
Roof/shell cut-body enum aliases now share one class; domain dispatch should use
the detail type. New preference page names
preserve complete reads versus partial writes; equivalent rule items and page
enums are shared. Dimension enums preserve existing beam, label, property and
witness enum identities, separating readback `Unknown` values from narrower
writes. The 2.0.1 input already wrote numeric limits in the consolidated schema's
2019-09 format. The 2.0.2 input uses older boolean flags paired with minimum or
maximum numbers. [Schema assembly](../../../tapir/model_generators/01_schema_generator.py)
now translates those pairs into the existing format without changing the allowed
numbers. A new defensive guard stops generation if a true flag has no numeric
limit; the audit checks the completed schema for incorrectly written limits.
Those checks concern schema input, not additional caller-payload restrictions.
No cleaner or handwritten runtime change is needed.

**Compatibility categories:** 23 methods gain earlier client validation of
invalid inputs: 11 nonempty attribute-name checks and 12 foreground-pen range
checks. Valid inputs keep their call shape. Six methods have response changes:
one top-level unwrapping change (`import_favorites`); three returned-class changes
(beam/column successes and tool-default fields); one partial-picture-read change;
and one dimension-detail response/fixture compatibility change. Newly required
dimension fields mainly affect older cached responses and direct construction.
Radial markers adopt the bounded, optional shared marker contract.

Keep the general unwrapping policy. A future general compatibility layer could
preserve explicitly declared, schema-checked model inheritance relationships for
the three class replacements. Shipped-return extraction paths plus a defined
full-response companion policy could prevent future unwrapping migrations.
Missing picture data and required current-response fields should be reported
faithfully rather than silently filled or made optional. These are follow-up
proposals, not implemented generator changes. Existing method names, required
arguments and positional argument order remain available. Five new methods and
appended optional settings are additive.

The seven object-type corrections and the separate
`FavoriteContents.classifications` wrapped/direct-ID question remain upstream
follow-ups. Remaining opening/marker, view/annotation, stair-input/railing,
3D-document and generic GDL consumers still need individual release adoption;
historical PR status alone is insufficient. The 46 new Temporary operations have
not been submitted upstream by this run. No Tapir implementation source was
inspected.
