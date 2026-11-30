# Active Tapir schema refinements

Client target: **Tapir 2.0.2**. Released documentation checked: **2026-11-30**. The active operations live in [the patch source](../shared/schema_patching.py). The dated sections below preserve the candidate batches at their stated baselines. See the [2.0.2 adoption record](reports/codegen/tapir-2.0.2.md) for released definitions, compatibility aliases and follow-up.

Required-only union-member naming is **Permanent client policy**, reclassified on 2026-11-28 at the user's request. The 16 reclassified `name_required_variants` operations (34 public names) live in `apply_permanent_variant_patches`, after Temporary producers. They are excluded from this upstream retirement queue. A further direct Permanent naming operation preserves the two database selector types after the #3134 reversion, included in Tapir 2.0.2. The current generation adopts that released shared selector form; no compatibility path for the older named source form is retained. The current expanded inventory is **130 Permanent, 248 Temporary and seven Breaking source-review operations**. Historical release counts/classifications below describe their dated baselines and are superseded by the adoption decisions below. Genuinely distinct union-branch extractions remain Temporary.

## Tapir 2.0.2 adoption — 2026-11-30

The fetched 2.0.2 documentation supplies the named definitions and consumer
references for **502 existing Temporary operations**. Retire those operations
after comparing the released contracts with the patched 2.0.1 baseline. This
adopts the released analytical, preferences, graphic override, stair, library,
property, MEP, structure, attribute, navigation and geometry refinements described
in the dated batches below; it does not retire a whole historical batch by PR
status. The patch source owns the exact remaining producer and consumer paths.
The original database selector `anyOf` is named locally by the unchanged Permanent
policy, and all 17 conditional-naming operations remain active.

Retain **14 additional Python compatibility aliases** in
[model_aliases.py](../shared/model_aliases.py), including the broader analytical
part ID, skylight anchors/modes, classification visibility wrappers, shell/roof
enums, stair enums and shared radial dimension marker. Most contracts are
equivalent. The released radial marker adopts `DimensionMarker`: fields become
optional, pens are bounded to 1–255 and supplied sizes must be positive. Released
preference selectors widen to 11 pages, stair vertex details gain optional winder
settings, and element-field definitions gain `readOnlyReason`.

All **seven Breaking source-review corrections remain necessary**. The release
extracts four previously inline untyped records without supplying their missing
object types. Retarget those same four operations to `HotlinkDesignOptionsByNode`,
`HotlinkDesignOptionsByElement`, `LibraryPartTypeDetails` and
`LibraryPartSubtypeCheck`; keep the existing `ElementClassificationItemArray`,
`LibPartDetails` and `PropertyValuesArrayItem` operations unchanged. Their original
consumers remain the two `GetHotlinkDesignOptionTablesParameters/hotlinks/items`
branches, `GetLibraryPartTypeDetailsResult/libraryParts/items/oneOf/0` and
`IsLibraryPartSubtypeOfResult/results/items/oneOf/0`. Extraction does not resolve
the acceptance question. The separate `FavoriteContents.classifications` wrapped
versus direct-ID question remains open. No implementation source was inspected.

Add **one Permanent modification-item naming operation** for
`ModifyRadialDimensionsParameters/radialDimensionsWithDetails/items`, and **46
Temporary operations** for new duplication/polygon/stamp records, complete versus
partial preference pages, shared rule/page contracts and dimension enums. The new
Temporary retirement scope is the final four reason groups in
`apply_temporary_patches`: retire each producer and consumer only when released
documentation supplies equivalent named definitions and references, preserving
fields, requiredness, bounds, enum values and unions. Keep `BeamShape`, `WitnessForm`,
`LeaderShape` and `PropertyType` identities when adopting future naming changes.
Readback enums with `Unknown` remain distinct from narrower write enums.

Unchanged inventory is 129 Permanent, 202 Temporary and three source-review
operations; four source-review calls are retargeted, with no classification change.
The remaining opening/marker, view/annotation, stair-input/railing, 3D-document and
generic GDL follow-ups below are still consumer-specific retirement work. The 46
new Temporary operations have not been submitted upstream by this run.

## Tapir 2.0.1 draft proposals and database selector restoration — 2026-11-28

Eight open upstream drafts introduce **253 definitions** and deliberately remove two database variant names, validated together against main `d0c60dc856d7a914d62d65db7873d1cb9970ecc3`. All 28 pairs merge in both orders. The complete comparison preserves all command contracts and reports exactly the two intended name removals for #3134. The [single run record](reports/upstream-patches/upstream-refinements-2.0.1-2026-11-28.md) owns exact heads, annotations, source checks and review outcomes. Upstream publication leaves client models, aliases and the release pin unchanged; the local classification and compatibility patches preserve the generated output.

| Decision | Definitions / upstream status | Original paths and retirement scope |
| --- | --- | --- |
| Library parts and GDL | 32; [draft #3118](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3118), `schema/refinements-2.0.1-library` | Library-part readbacks and query branches; `LibraryPartData/parameters/items`, `LibraryPackage/dependencies/items`, `LibraryPartDetails/library` and `gsmObject/scripts`, `LibraryPartParameterValueList/items`, GDL date and parameter readbacks, library section updates, and `CreateLampsParameters/lampsData/items/parameters/items` plus equivalent object-placement parameters. The Object/Lamp builder remains shared. Required-only selector/script/removal naming stays Permanent locally; the generic GDL-user-global/library-parameter-update helper families remain deferred after review. |
| Properties, IFC and element data | 38; [draft #3119](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3119), `schema/refinements-2.0.1-properties` | IFC classification `referencedSource` read/update/removal records and source enum; category/default records, classification visibility targets, linked property-object selectors, component property definitions, editability records, `GetElementFieldDefinitionsResult/fields/items`, element/default field reads and updates, property checks, group/element user data and module entries. Tool-default field wording gets a distinct `ToolDefaultFieldValues` model. Reuse existing `ElementIdArrayItem` / `AttributeIdArrayItem` for classification visibility; at adoption preserve aliases `ClassificationVisibilityElement` / `ClassificationVisibilityAttribute` to those existing names. `ElementPropertyValue` retains its original shared conditional schema. |
| MEP preferences and routing | 24; [draft #3120](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3120), `schema/refinements-2.0.1-mep` | Branch/elbow/transition/value preference-table rows, preference sizes/reference/angle records, element and routing placement defaults, flexible-segment polyline parts and rebuild inputs/results/GUID mappings. Include equivalent electrical setting and routing consumers from the selected Temporary operations. |
| Building structures and profiles | 34; [draft #3122](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3122), `schema/refinements-2.0.1-structures` | Roof pivot edges/levels and updates, contour/pivot-line records, roof/shell/edge/assembly enums, curtain-wall pattern/frame/accessory/junction records, skylight anchors, profile modifiers/stretch zones and zone boundary method. Keep `RoofLevel`'s original shared `anyOf` schema and distinct read/update enums. Shared skylight and shell-base C++ helpers remain in use; both creation/modification consumers use the named leaf schemas. At release adoption retain aliases `MorphingRule` → `ShellMorphingRule` and `EdgeTrimType` → `EdgeTrimTypeUpdate` if these names ship. Both `RoofCutBodyType` and `ShellCutBodyType` need aliases to `ShellBaseCutBodyType`; roof/shell readback now shares that enum while write options stay separate. |
| Attributes and favorites | 26; [draft #3123](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3123), `schema/refinements-2.0.1-attributes` | Attribute import/reference, replacement, reindex, rename, index and missing/unused-attribute records; pen target and picker/usage enums; Favorite property/category values and setting groups. Preserve result/error alternatives and existing attribute-type restrictions. |
| Project navigation and utilities | 53; [draft #3124](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3124), `schema/refinements-2.0.1-project` | Hotlink node/design-option tables and selectors, design-option renames/moves/activation, viewpoint and element-set IDs, element state IDs/modes, revision/project-info fields, layout subset changes/numbering, notifications, lookup records and command/schedule summaries. Include every equivalent ID and numbering consumer. |
| Geometry and analytical operations | 46; [draft #3126](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3126), `schema/refinements-2.0.1-geometry` | Body polygons/holes, component quantities/materials, cut/convex/connection polygons, drawing primitives, surfaces/textures, hotspots, analytical load/input/result/coordinate-system branches left outside #3104, splitting/collision/spline/URL/section/interior-elevation records. `Hole2D` and `ElementFromAnalyticalMemberData` retain their original shared properties and required-only conditional branches. Preserve error and union alternatives. |
| Database selector sharing | Reversion included in Tapir 2.0.2; [#3134](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3134); client release adoption pending | `DatabaseIdAndWindowType` has shared properties and required-only `anyOf` selectors. The next generation targets 2.0.2. A direct Permanent `name_required_variants` call recreates `DatabaseByWindowType` / `DatabaseById` and preserves their public descriptions. The normal stale-target guards apply; no older-source compatibility function is needed. |

For every row, retire corresponding Temporary calls only after fetched released
documentation supplies equivalent named definitions **and all producer/consumer
references**. Preserve requiredness, bounds, additional properties, enum order and
union semantics. A merged source PR alone is insufficient; release adoption owns
any client alias changes and patch retirement.

Claude checkpoint: **8 drafts, 253 new definitions and two deliberate database-name removals**. #3122's latest review fixes are published at `a81ff13cee93054c852e8755e3f92a9733cf2dfb`: restore the safe CreateProfiles literal split, roof-specific trim wording and shared ShellBaseCutBodyType readback. Clean user-authorized additional review; full local contract comparison supplies the requested proof. No readiness change or merge action is authorized. Exact review and CI evidence is in the run record.

Further unresolved areas are deliberately left in the queue:

- **Opening/marker sharing:** `ChangeMarkerDetails` and modification fields, opening default/read/update floor-plan contracts, and generic GDL symbol parameter helpers remain unresolved. The user closed #3121 without merging; any new proposal must preserve shared helpers and complete/partial contracts.
- **View/annotation sharing:** dimension and grid helpers and conditional text/view records remain unresolved. The user closed #3125 without merging; any new proposal must also remove or retain the unused GridElementDetailsSchema helper consistently so Mac warnings-as-errors builds pass.
- **Stair input and railing refinements:** 42 locally prepared definitions on
  `schema/refinements-2.0.1-stairs-railings`, head
  `407d251dce231050a0ad30d35a1ef7471b570891`. Original-base validation passed, but
  #3113 merged a new `ModifyRailings/.../pattern/panel/symbolId` field before
  publication. The user requested skipping problematic batches. This branch is
  not published and must be reviewed against the newer contract before reuse.
- **3D Document settings:** `Get3DDocumentSettingsResult/settings` and the
  corresponding Set3DDocumentSettings input/readback consumers, including nested
  filter and projection settings. AC25 differs from AC26–30. Four definition
  proposals and six Temporary operations remain deferred; preserve version-specific
  contracts rather than substituting the newest-version schema for every version.
- **Generic GDL parameter helpers:** `GetGDLUserGlobalsResult/globals/items` and
  `SetLibraryPartParametersParameters/libraryParts/items` (including parameters)
  share C++ fragments with opening symbols. Their four library naming candidates
  are deferred rather than duplicated; reconcile them with the opening review.

The seven acceptance corrections and the FavoriteContents classification-shape
question remain separate source-review work.

## Tapir 2.0.1 three-topic proposals — 2026-11-27

Initially three independent upstream draft PRs at `5c0555cbee237e85ad385098b14794bc32f9cf52`.
After #3106 merged, #3104 and #3105 were rebased directly onto main
`52fd8877fbabe848b1f527646573a4fae3b21fad` with separate domain insertion locations.
Both remaining branches and their combined result passed structural checks; both
merge orders were conflict-free. Published heads: #3104 `135dd3bddc779f6ee4f69135b178850dc1906b11`,
#3105 `72bc7ab9a03aaf4bba13f192368756612b04c110`. No new commits were added to those proposals.
All three PRs are now merged; #3104 merged as `8d8480c13291c138fd731fb070e62a8f98f2eb5b`
and #3105 as `e2ceba6cc95e4bdb5929997e85615c37ab1d0051` on 2026-11-27.
They await equivalent released documentation before client patch retirement.
See the [single run record](reports/upstream-patches/upstream-refinements-2.0.1-2026-11-27.md)
for final tips, compatibility, validation and Claude findings. No client patch is removed.

| Decision | Source / PR status | Original paths and retirement scope |
| --- | --- | --- |
| Analytical models: 38 definitions, 39 Temporary operations plus one further sharing consumer | [Merged #3104](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3104), `schema/refinements-2.0.1-analytical` | Common roots `AnalyticalCrossSection` (`crossSectionType`, `profileParameters/items`, `alignment`), `AnalyticalCurve/type`, `AnalyticalCurveMember` (`FEMType`, `varyingSegmentList/items`), `AnalyticalSurfaceMember` (`surface`, `holeContours/items`, `FEMType`), `AnalyticalMemberPartRef` (`partRefType`, `customVertexData`, `ratioEdgeData`), `AnalyticalModelVariation/layerConnectionClassIds/items/oneOf/1`, point/edge/surface `loadSettings`, `AnalyticalPointLoadDetails/geometry`, `AnalyticalLink/linkSettings`, `AnalyticalRelease/releaseDescriptions/items`, `AnalyticalSupport/supportSettings`, `AnalyticalVisibilitySettings` scalar modes, and import/export mapping `items/items`. Preserve all nested contracts and share rigid-link end connections. `AnalyticalImportMappingTable/items/items/elemPartId` and `AnalyticalExportMappingTable/items/items/elemPartIds/items` share `AnalyticalElementPartId`. Retire only after equivalent released producers/references exist; retain `AnalyticalExportElementPartId` as a compatibility alias if the broader source name ships and inspect generated import-side names at adoption. |
| Project preferences and dimension formats: 42 definitions, 67 Temporary operations | [Merged #3105](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3105), `schema/refinements-2.0.1-preferences` | `GetProjectPreferencesParameters/preferenceTypes/items`; `GetProjectPreferencesResult` and `SetProjectPreferencesParameters` under `workingUnits`, `calculationUnits`, `dimensions`, `zones/lowCeilingAreaReduction/heightLimits/items`, `floorPlanCutPlane` and `referenceLevels`; `GetDimensionStandardsResult/dimensionStandards/items/settings`. Include nested format/level producers and every equivalent consumer from the Temporary calls. Preserve complete reads versus partial updates, height-limit bounds, standard/preference format differences and source selector values. Retire only on equivalent released definitions/references; current source already has 11 preference pages versus six in released 2.0.1. Names otherwise match current client names. |
| Graphic override criteria: 21 definitions, 35 Temporary operations | [Merged #3106](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3106), merge `52fd8877fbabe848b1f527646573a4fae3b21fad`; awaiting released documentation | All selected paths originate at `GraphicOverrideCriterion`: the 16 scalar producer fields from `structureType` through `renovationStatus`, five structured operands (`profileParameter`, `customPropertyBool`, `customPropertyString`, `customPropertyNumber`, `customPropertyInteger`), ten equivalent negative-operator consumers, and positive/negative wall-reference-line and slab-reference-plane fields. Retire after equivalent named definitions and all consumer references ship, preserving enums/order, custom-property restrictions and recursive criterion composition. Source names match the client names. |

The remaining Temporary candidates and seven Breaking source-review operations stay
in the active queue. These proposals introduce no acceptance correction/tightening.
Release adoption must confirm the fetched documentation and resolve naming aliases;
an upstream merge alone does not retire a patch.

## Tapir 2.0.1 stair pilot — 2026-11-26

Published one independent [stair schema batch](https://github.com/SzamosiMate/tapir-archicad-automation/tree/schema/refinements-2.0.1-stairs)
from upstream `b85ee4740c924f9825431cf3f7c098487c308c96`: **35 named definitions,
39 Temporary operations** (35 producers and four sharing consumers). See the
[single run record](reports/upstream-patches/upstream-refinements-2.0.1-2026-11-26.md)
for definition names, original paths, compatibility and validation. Submitted as
[draft PR #3084](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3084)
after user review; verified head `6669cf01990b24b0cbc9882379a5f2f1c5801b05`.
**Merged 2026-11-26**; confirmed present in source baseline `5c0555cbe` during
the 2026-11-27 run. It now awaits equivalent released documentation for retirement.

The original common-schema paths are the stair operations in `apply_temporary_patches`:
baseline edges/vertices, boundaries and uniform side supports under `StairDetails`
and `StairBoundary`; story visibility records under `StairStructureVisibilitySettings`;
and the scalar fields under `StairBaseLineEdge`, `StairDetails`, `StairHeadroom`,
`StairLayout`, `StairLayoutSettings`, `StairRiserDetails`, `StairStructureDetails`,
`StairStructureDraining`, `StairSideStructure` and `StairStructureSymbolSettings`.
The four sharing consumers are `StairStructureDrainingSettings/side`,
`StairStructureDrainingSettings/surfaceType`,
`StairSideStructureSettings/heightMeasure` and
`StairStructureFillVisibility/structureType` (the last parent is extracted from
`StairStructureVisibilitySettings/stories/items/fills/items`).

Retire these operations only after fetched release documentation supplies equivalent
definitions and references at every affected producer and consumer. Preserve
requiredness, bounds, enum order and readback `Unknown` alternatives. If these
source names ship, retain client aliases `SegmentType` → `StairBaselineSegmentType`,
`BreakLineAngleType` → `StairBreakLineAngleType` and `BreakLinePositionType` →
`StairBreakLinePositionType`. Inline stair creation/modification contracts and the
Permanent item-naming policy remain outside this pilot. No current patch is removed.

## Tapir 2.0.1 adoption — 2026-11-23

The released documentation supplies `DimensionMarker`, `RoofPivotEdgeChange`,
`CurtainWallFrameObjectType`, `StairBaseLineEdge`, `StairBaseLineVertex`,
`LibraryPartParameterValueList`, `ElementTrimPair` and `LabelTextDirection` at
their reviewed consumers. Retire 12 Temporary operations, including the obsolete
SI backport helper; retarget three existing Temporary extractions to the released
marker enum, roof edge level item and library parameter list item. The checked-in
2.0.0 outputs already contain the SI option and default, despite the stale helper.
Preserve seven old Python names through [compatibility aliases](../shared/model_aliases.py).
The marker adopts optional fields, positive size and pen bounds; roof edge updates
gain optional surface/fill overrides. These are released contract changes, not
claims that all retired contracts were identical.

Add 24 Permanent item-naming operations in the existing creation/modification
lists and 168 Temporary naming/sharing operations. Expanded active inventory:
112 Permanent, 721 Temporary and seven Breaking source-review operations; no
existing operation changes category. Conditional-variant and backport helper
calls each count as one operation. Unchanged inventory is 88 Permanent, 550
Temporary and seven Breaking source-review operations.

The new Temporary candidates name inline success/input records, distinguish
read/write enums with different accepted values, preserve existing public enum
identities, and share equivalent field-readback, Model View Options, railing,
dimension and stair contracts. `RoofLevel` keeps both complete coordinate pairs
through named `anyOf` branches. Exact source paths and consumers are in the final
reason groups in [the patch source](../shared/schema_patching.py). Retire these
calls only when released documentation supplies equivalent named definitions
and references, preserving requiredness, constraints, enum values, additional
properties and union alternatives; keep aliases if released names differ.
The 24 Permanent operations extend the established item-naming policy and are
not part of this new upstream recommendation batch.

Retain the seven object-type source-review corrections below: the released
2.0.1 input still omits those types. The `FavoriteContents.classifications`
wrapped/direct-ID question remains unresolved. The shared released linear
`DimensionMarker` also leaves read fields optional although its description
says reads return all fields; follow the released contract pending a separate
source review. No implementation source was inspected and no upstream proposal
was submitted in this update.

## Tapir 2.0.0 adoption — 2026-11-10

The released documentation incorporates many named MEP, electrical, analytical, library, IFC and project contracts. The operations removed from [the patch source](../shared/schema_patching.py) are retired for this release. Keep the [Python aliases](../shared/model_aliases.py) for released names that differ from the 1.8.0 client names.

The remaining naming and sharing calls require equivalent released definitions **and** references from the listed consumers before retirement. Preserve required fields, constraints and union alternatives. This includes the renamed library script update's `anyOf`, the nested library inventory type enum, and the IFC classification reference's nested source. Creation and modification names stay in their existing Permanent lists.

Seven Breaking source-review calls add the object type to closed records with required fields. They cover element classifications, property-value readbacks, library part details and subtype readbacks, and both hotlink design-option selector branches. Retire them when the released documentation types the same records as objects. The path guards and call sites are in [the patch source](../shared/schema_patching.py).

`FavoriteContents.properties.classifications` references the wrapped `ClassificationIdsOrErrors` union, while its description refers to element classification reads, which use direct IDs. The client follows the released reference for this new consumer. Confirm which shape is emitted before proposing a schema change.

## SI property-read backport — 2026-11-13

**Retired in the Tapir 2.0.1 update.** The checked-in 2.0.0 schemas and models
already had the released option; only the obsolete patch helper survived.

The element-query branch backports only `GetPropertyValuesOfElements.useSIUnits`
and the `PropertyValue` description from `origin/update-to-tapir-2.0.0` at
`e7be637`. `backport_property_si_units()` keeps the pinned 1.8 schema reproducible
for that field. The new optional flag has no client/schema default, preserving
omission for existing callers on older Tapir; explicit `False` is still forwarded.
Query reads request `True`, with angle operands in degrees and other quantities in SI.

The helper and its call were removed after checking the released field and its
consumers. The shipped default-valued-field serializer preserves omission for
ordinary calls; this retirement introduces no new default-policy migration.

## Classification assignment response correction — 2026-11-01

**Retired in Tapir 2.0.0.** The released `ElementClassificationItemArray.properties.classificationIds.items.oneOf` now references `ClassificationId` directly, covering element and element-default reads. `GetClassificationOfAttributesInSystemResult.properties.attributeClassifications` still reaches the wrapped `ClassificationIdArrayItem` through `ClassificationIdsOrErrors`. Removing the global rewrite restores that documented wrapper for the attribute consumer.

One Breaking source-review correction changes `ClassificationIdOrError/oneOf/0`
from `ClassificationIdArrayItem` to `ClassificationId`. Element and element-default
assignment reads return direct `classificationSystemId` / `classificationItemId`
fields in `classificationIds`, without a `classificationId` wrapper. Source and
earlier live AC27/Tapir 1.7.3 element reads confirm that direct shape.

Published separately as commit [`72bf361f`](https://github.com/SzamosiMate/tapir-archicad-automation/commit/72bf361f07e4b34200ea2067a89202095ac9ea2c)
on [`schema/refinements-1.8.0`](https://github.com/SzamosiMate/tapir-archicad-automation/tree/schema/refinements-1.8.0), now submitted by the user as [PR #1754](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/1754).
The correction is a breaking schema/generated-client change; execution is unchanged.
Retain it until fetched release documentation corrects the element success branch.
Preserve `ClassificationIdArrayItem` for its remaining wrapped consumers.

**Attribute exception found in the 2026-11-03 source review:**
`GetClassificationOfAttributesInSystem` explicitly returns wrapped `classificationId`
successes. The upstream proposal gives that result a separate wrapped/error union,
preserving its existing wire shape. The current downstream global patch also
flattens this consumer, which is incorrect. Reconcile this separately during client
release adoption; no patch implementation, model or adapter was changed by this
upstream run. Do not treat the attribute consumer as evidence for a direct shape.

The [single 1.8.0 run report](reports/upstream-patches/upstream-refinements-1.8.0-2026-11-03.md)
records SDK/source evidence, validation and compatibility consequences. A source
merge alone does not retire any client operation.

## Classification assignment response correction — 2026-11-01

One Breaking source-review correction now changes the success branch of
`ClassificationIdOrError` from `ClassificationIdArrayItem` to `ClassificationId`.
`GetClassificationsOfElements` and `GetClassificationsOfElementDefaults` return
direct `classificationSystemId` / `classificationItemId` fields inside
`classificationIds`, without a `classificationId` wrapper. The released 1.7.3
documentation reference is incorrect. The source in `ClassificationCommands.cpp`
and live element-assignment reads on Archicad 27/Tapir 1.7.3 confirm the direct
shape. It is assigned to `apply_breaking_source_review_patches` at the user's
request, for upstream submission in the next release cycle. No second accepted
shape or compatibility adapter is added.

Keep this correction until the fetched release schema uses `ClassificationId` at
the success branch. The existing named `ClassificationIdArrayItem` remains for
its other consumers. Prior naming/sharing counts below describe their original
review batches; this correction is additional to those inventories. Regeneration,
strict audit, reproducibility and the live classification-utility read passed.

## Retained naming and sharing candidates from 1.7.2

**Submitted as [PR #1386](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/1386); still open and unmerged, updated and checked 2026-11-04.** The retained older decisions in this section are tracked against [`schema/refinements-1.7.2`](https://github.com/SzamosiMate/tapir-archicad-automation/tree/schema/refinements-1.7.2), commit [`e72078d2`](https://github.com/SzamosiMate/tapir-archicad-automation/commit/e72078d2440e70f57fbedfe6d861bc40b18acbdf), merged with upstream `173e4fa0fdd37653a55832b5a1ad8423196e2082`. Text creation variants, marker readback and MEP preference-table rows were deferred during the rebase; reassess those against the 1.7.4 release documentation before deciding on any new upstream proposal or client patch retirement. See the [single run report](reports/upstream-patches/upstream-refinements-1.7.2-2026-10-20.md) for source rationale, compatibility evidence and copyable PR text. The 1.7.3 proposal below remains independent.

Original retained inventory before the 2026-11-02 rebase: **80 expanded Temporary helper operations**: 58 naming/conditional-variant operations and 22 shared-reference replacements. This includes 70 operations introduced for 1.7.2 and ten older operations (eight hotlink/status/marker names plus two conditional-variant names). Tapir 1.7.3 retires the graphic-rule readback and marker-parameter item extractions, adopting `GraphicOverrideRule` and `StoredGDLParameter` with old Python names retained as compatibility aliases. The latter also relaxes requiredness of `value`; all previous payloads remain accepted. See the [1.7.3 report](reports/codegen/tapir-1.7.3.md#removed-patches).

At the 1.7.3 baseline, new schema-specific names outside the established creation/modification lists were Temporary; required-only union-member naming has since been reclassified as Permanent above. The original source review found equivalent contracts for the older queue at its then-current baseline; the rebased fork retains the applicable client destination names and defers the changed contracts listed above. Released equivalent definitions/references allow retirement; when upstream chooses different names, review equivalence and retain old Python names as compatibility aliases where needed. The actual `Hole2D` and `TextData` conditional calls were already in `apply_temporary_patches` at 1.7.3 preflight; the previous tracking placement note was stale. No category was moved in this update. Keep loud missing-target/existing-reference guards. Valid inline schemas are not inherently defective; these entries record the desired naming convergence. The [condensed generation record](reports/codegen/tapir-1.7.2.md#temporary) preserves the decisions; full historical source paths and consumer differences remain at `776808e:code_generation/documentation/reports/codegen/tapir-1.7.2.md` in Git. The tables below own the active retirement scope.

### Naming and extraction retirement scope (55 operations from the original inventory)

| Decision | Operations | Retirement scope |
| --- | ---: | --- |
| Response and rename item names | 6 | Graphic override combination reads, grid reads, three design-option rename payloads and legacy graphical-rule reads use equivalent named item definitions. Graphic-rule readback retired in 1.7.3. |
| Geometry, quantities, projection and MEP result details | 11 | Body polygon/hole shapes, element geometry/quantity success branches and components, axonometric projection settings, three fitting-table rows and two MEP ID success wrappers use equivalent named definitions. |
| Grid parameter shapes and length-mode enum | 3 | Creation parameter item, readback parameter item and creation length mode have equivalent named definitions; preserve read/write differences. |
| Image saving enums | 2 | Released image format and color-depth fields reference equivalent named enums. |
| Curtain-wall pattern scalars | 2 | Released size/index items use equivalent named constrained definitions. |
| Criterion enums and structured operands | 20 | The 15 positive criterion enum definitions and five structured operands have equivalent named definitions; preserve values and operator field types. |
| Shared electrical setting/text-frame producers | 3 | Read wiring/load-classification items and read text-frame shape have equivalent named definitions. Their reference consumers are counted in the next table. |
| Retained hotlink/status/marker naming | 8 | Equivalent released named payloads, status enum and marker variants replace the retained operations; exact paths remain in the [1.7.1 report](reports/codegen/tapir-1.7.1.md#permanent). The marker parameter item extraction retired in 1.7.3. |

### Shared-reference replacements (21 operations)

Paths below are original upstream paths using the patch helpers' shorthand. Extraction producers and reference consumers now run together in Temporary, with producers first.

| Decision | Operations | Original paths and retirement condition |
| --- | ---: | --- |
| Share electrical project setting items | 2 | `GetElectricalProjectSettingsResult/wiringTypes/items` and `ModifyElectricalProjectSettingsParameters/wiringTypesToAdd/items` share equivalent `ElectricalWiringType`; read `/loadClassifications/items` and modify `/loadClassificationsToAdd/items` share equivalent `ElectricalLoadClassification`. Preserve required name/value fields and bounds. |
| Share grid read/default parameter details | 1 | `GetGridElementsResult/gridElements/items/parameters/items` and `GetGridElementDefaultsResult/parameters/items` share equivalent `GridParameterDetails`. Preserve required name/displayName/type, optional value/dimensions, and additional-property behavior. Keep the creation parameter contract separate. |
| Reuse legacy graphical-override color | 1 | `CreateGraphicalOverrideRuleParameters/surfaceRGB` references equivalent `ColorRGB`, preserving its contextual description and required RGB numbers. Do not invent numeric bounds. |
| Reuse active graphical-override combination identity | 2 | Original `GetActiveGraphicalOverrideCombinationResult/combinationId` and `SetActiveGraphicalOverrideCombinationParameters/combinationId` reference equivalent `GraphicOverrideCombinationId`. Two local operations cover readback and the shared input property before Permanent variant naming; both named variants inherit the same reference. Retain selection requiredness and union behavior. |
| Share criterion comparison enums | 14 | In `GraphicOverrideCriterion`, `wallComplexityNot`, `wallGeometryTypeNot`, `columnCoatingTypeNot`, `slabEdgeAngleNot`, `roofCutBodyTypeNot`, `roofEdgeAngleNot`, `roofGeometryTypeNot`, `penReplacementNot`, `structuralFunctionNot`, `positionNot` share their corresponding positive-operator enums (local names have `GraphicOverride` prefixes). `wallReferenceLinePosition`/`wallReferenceLinePositionNot` reference equivalent `WallReferenceLineLocation`; `slabReferencePlaneLocation`/`slabReferencePlaneLocationNot` reference equivalent `SlabReferencePlaneLocation`. Preserve all accepted values and optionality; do not conflate filtering/editing enums with different spellings. |
| Share text-frame shape enum | 1 | `TextStyleDetails/textFrameShape` and `TextStyleSettableDetails/textFrameShape` reference equivalent `TextFrameShape`, preserving the existing Python enum name and all four values. |

## Source-reviewed 1.7.3 refinements

**Original 1.7.3 review: 161 expanded Temporary operations, including 159 originally submitted in [PR #1557](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/1557), two deferred pending definitions in #1386.** The published branch is [`schema/refinements-1.7.3`](https://github.com/SzamosiMate/tapir-archicad-automation/tree/schema/refinements-1.7.3), commit [`6729a322`](https://github.com/SzamosiMate/tapir-archicad-automation/commit/6729a322353207b3b2c965dd226224b908340592), merged with upstream `173e4fa0fdd37653a55832b5a1ad8423196e2082`. Its original scope yielded 133 named definitions; the rebased proposal retains 92 after deferring changed contracts. Text measurement, group user data, opening schemas, library-part scripts and project preference pages remain in the client queue and should be reassessed against the 1.7.4 release documentation. Three further equivalent format references in `GetCalculationUnits` extend meaningful reuse without adding client patch operations. See the [single run report](reports/upstream-patches/upstream-refinements-1.7.3-2026-10-26.md) for source decisions and validation.

The [condensed 1.7.3 generation record](reports/codegen/tapir-1.7.3.md#temporary) preserves the decisions; exact historical calls and consumer paths remain at `776808e:code_generation/documentation/reports/codegen/tapir-1.7.3.md` in Git and active calls remain in `code_generation/shared/schema_patching.py`. The original proposal passed source interpretation, a complete structural comparison and an AC29 Debug SDK build at its original baseline. The rebased proposal passed a new structural comparison and renderer checks against `d3bc733d`; it has not received a new SDK build. The rebased proposal covers database selection, element-detail success naming, selected calculation-unit formats, 3D styles/cut planes, favorites, attribute/graphic-rule metadata, IFC fields, categories and relations, geometry/measurement results, project data, Teamwork and command-specific options. Read/update contracts remain separate when required fields differ. The original 133 names matched existing patched client names; no new compatibility alias was proposed. Reassess the retained and deferred names during release adoption.

### Deferred cross-batch references (two operations)

| Original path | Source/PR status and retirement condition |
| --- | --- |
| `GetFavoriteSettingsResult/favoriteSettings/items/oneOf/0/marker` (locally `FavoriteSettings/marker`) | Keep inline in #1557. The #1386 marker-readback extraction was deferred during rebase; reconsider reuse only after an equivalent definition with current `StoredGDLParameter` semantics is available. Preserve the caller description: "The marker stored with a Window or Door Favorite. Absent when the Favorite has no marker - that is not an error." The existing client replacement drops this annotation; its acceptance contract is equivalent, and no client implementation is changed by this upstream run. Retire only when released docs reference an equivalent marker contract. |
| `DeleteMEPPhysicalSystemsParameters/physicalSystems/items` | Keep inline in #1557. Its required `physicalSystemId` wrapper is equivalent to `MEPPhysicalSystemIdArrayItem`, proposed by #1386. Add the reference after that definition is available; retire only when released docs use it at this consumer. |

Retire each operation when released documentation supplies equivalent named definitions and references at all affected consumers, preserving requiredness, bounds, accepted enum values and union/error behavior. Producers must precede dependent references. If upstream chooses different names, preserve required existing Python imports through compatibility aliases. Existing source-reviewed candidates remain independently tracked above.

Final inventory: **241 Temporary operations** (80 retained + 161 new) and **82 Permanent operations** (80 retained + two MEP modification-item additions). No existing patch changes category; no new breaking patch or unresolved breaking source-review candidate is introduced. Wire-key support, alias constraint preservation and functional TypedDict cleanup are generator concerns, separate from these categories. Keep every active operation until equivalent definitions/references appear in released documentation.


## Tapir 1.8.0 naming and sharing additions — 2026-11-02

The released 1.8.0 documentation still has all existing patch targets, including
its incorrect `ClassificationIdOrError` success reference. Retain the existing
82 Permanent, 241 Temporary and one Breaking source-review operation; no existing
operation changes category or retires in this update. The classification correction
also reaches the new `GetClassificationOfAttributesInSystem` result through the
shared schema. The later upstream source review found that attribute consumer
requires a wrapped result; see the classification exception above. The generation
update itself did not inspect implementation source.

The update adds **18 Permanent creation/modification item extractions** in the
established lists and **370 Temporary helper operations**: 283 inline object/enum
or union-branch names, four conditional-variant naming calls, and 83 shared
references. The active inventory is **100 Permanent + 611 Temporary + one Breaking
source-review operation**; counts expand loops, and each conditional-variant call
counts once rather than once per emitted definition. There are no Breaking
permanent additions or classification-only changes.

Retirement scope for the new Temporary operations is the exact producer and
consumer paths in [`apply_temporary_patches`](../shared/schema_patching.py), after
the 1.7.3 preference-page operations. Released documentation must provide equivalent
named definitions and reference each affected consumer, preserving fields,
requiredness, constraints, accepted enum values and union/error alternatives.
The creation/modification list additions remain Permanent. Naming-only refinements
are candidates for a separate upstream-patches run; none was submitted by this run.

- Replace generic/path-derived names, keeping domain context: analytical settings,
  geometries and success branches; viewpoint, library, property, element and MEP
  contracts; opening symbol/extrusion/floor-plan enums; and user-data keys. These
  include distinct dimension-standard formats instead of displacing `Level` or
  sharing preference formats with different fields, and `ElementUnmergePair`
  instead of displacing the existing trimming `ElementPair`.
- Share equivalent read/write/reference contracts for viewpoint IDs, MEP row keys
  and values, opening updates, drawing primitives, user-data keys, and existing
  color/bounding-box/partial-display contracts. Keep differing requiredness,
  dimensions, identifier formats, bounds and read/write payloads separate; source
  calls own the complete paths and canonical destination names.

See the [condensed 1.8.0 record](reports/codegen/tapir-1.8.0.md) for compatibility
consequences and generator decisions. The older batch descriptions above retain
their stated historical baselines; their open release-adoption conditions remain
applicable to the fetched 1.8.0 documentation.

### Published independent 1.8.0 proposal — 2026-11-03

Submitted by the user as [PR #1754](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/1754). Published branch
[`schema/refinements-1.8.0`](https://github.com/SzamosiMate/tapir-archicad-automation/tree/schema/refinements-1.8.0)
now has tip [`383346e4`](https://github.com/SzamosiMate/tapir-archicad-automation/commit/383346e4847d78346d7ae58067790f7298a22123).
It contains **341 of the 370 new Temporary operations**, yielding **279 named
definitions**, plus the separate breaking classification commit above. The original
source baseline was `c4db2ade1fcfb40bedf81832ad4b5cd429d8504e`. The latest
update merged upstream `d780607b1597f9921135d5f48c0ee67daf5aca13`, refreshed the shared MEP and IFC definitions,
and updated the new drawing command to use the shared primitive schema.
The full schema comparison and AC29 SDK build passed again. The separate
classification commit remains intact. #1386 and #1557 remain outside this
branch's prerequisites. Their dependent operations stay deferred.

Retire the 341 published operations only after fetched released documentation
provides equivalent definitions/references at their producer and consumer paths
in `apply_temporary_patches`. All 279 names match the patched released client;
no new alias is currently needed, subject to actual release-adoption review.
Preserve loud guards and every current client operation in the meantime.

**29 operations remain deferred** because a parent or reference definition is
absent from main. Some prerequisites are in the pending earlier PRs; opening,
library-script and text-measurement parents were already deferred from those PRs.
Do not silently publish their consumers or copy the earlier batches into this
branch. Reassess after equivalent prerequisites are available. The original paths
below trace through local creation-item and earlier temporary extractions.

| Deferred operation | Original path | Missing prerequisite(s) |
| --- | --- | --- |
| `extract_inline_enum` | `SetLibraryPartScriptsParameters/properties/libraryParts/items/properties/deleteScripts/items` | `LibraryPartScriptData` |
| `extract_inline_enum` | `GetOpeningDefaultResult/properties/floorPlanParameters/properties/floorPlanDisplayMode` | `OpeningDefaultFloorPlanParameters` |
| `extract_inline_enum` | `GetOpeningDefaultResult/properties/floorPlanParameters/properties/dividedOpeningMode` | `OpeningDefaultFloorPlanParameters` |
| `extract_inline_enum` | `GetOpeningDefaultResult/properties/floorPlanParameters/properties/openEdgeStyle` | `OpeningDefaultFloorPlanParameters` |
| `extract_inline_enum` | `GetOpeningDetailsResult/properties/openings/items/oneOf/0/properties/extrusionParameters/properties/constraint` | `OpeningExtrusionParameters` |
| `extract_inline_enum` | `GetOpeningDetailsResult/properties/openings/items/oneOf/0/properties/extrusionParameters/properties/limitType` | `OpeningExtrusionParameters` |
| `extract_inline_enum` | `GetOpeningDetailsResult/properties/openings/items/oneOf/0/properties/extrusionParameters/properties/linkedStatus` | `OpeningExtrusionParameters` |
| `extract_inline_enum` | `GetOpeningDetailsResult/properties/openings/items/oneOf/0/properties/extrusionParameters/properties/shapeType` | `OpeningExtrusionParameters` |
| `replace_inline_schema_with_ref` | `BreakHotlinkNodesParameters/properties/hotlinkNodes/items` | `HotlinkNodeReference` |
| `replace_inline_schema_with_ref` | `DeleteHotlinkNodesParameters/properties/hotlinkNodes/items` | `HotlinkNodeReference` |
| `replace_inline_schema_with_ref` | `GetDimensionStandardsResult/properties/dimensionStandards/items/properties/settings/properties/area` | `AreaDimensionFormat` |
| `replace_inline_schema_with_ref` | `GetHotlinkDesignOptionTableDetailsParameters/properties/hotlinkNodes/items` | `HotlinkNodeReference` |
| `replace_inline_schema_with_ref` | `GetVisibleSkinStatusParameters/properties/structureDisplay` | `PartialStructureDisplay` |
| `replace_inline_schema_with_ref` | `SetOpeningDetailsParameters/properties/openingsWithDetails/items/properties/extrusionParameters/properties/constraint` | `OpeningExtrusionParametersUpdate`, `OpeningConstraint` |
| `replace_inline_schema_with_ref` | `SetOpeningDetailsParameters/properties/openingsWithDetails/items/properties/extrusionParameters/properties/limitType` | `OpeningExtrusionParametersUpdate`, `OpeningLimitType` |
| `replace_inline_schema_with_ref` | `SetOpeningDetailsParameters/properties/openingsWithDetails/items/properties/extrusionParameters/properties/linkedStatus` | `OpeningExtrusionParametersUpdate`, `OpeningLinkedStatus` |
| `replace_inline_schema_with_ref` | `SetOpeningDetailsParameters/properties/openingsWithDetails/items/properties/extrusionParameters/properties/shapeType` | `OpeningExtrusionParametersUpdate`, `OpeningShapeType` |
| `replace_inline_schema_with_ref` | `GetOpeningFloorPlanParametersResult/properties/openings/items/oneOf/0/properties/floorPlanParameters/properties/floorPlanDisplayMode` | `OpeningFloorPlanParameters`, `OpeningFloorPlanDisplayMode` |
| `replace_inline_schema_with_ref` | `GetOpeningFloorPlanParametersResult/properties/openings/items/oneOf/0/properties/floorPlanParameters/properties/dividedOpeningMode` | `OpeningFloorPlanParameters`, `OpeningDividedMode` |
| `replace_inline_schema_with_ref` | `GetOpeningFloorPlanParametersResult/properties/openings/items/oneOf/0/properties/floorPlanParameters/properties/openEdgeStyle` | `OpeningFloorPlanParameters`, `OpeningEdgeStyle` |
| `replace_inline_schema_with_ref` | `SetOpeningFloorPlanParametersParameters/properties/openingsWithFloorPlanParameters/items/properties/floorPlanParameters/properties/floorPlanDisplayMode` | `OpeningFloorPlanParametersUpdate`, `OpeningFloorPlanDisplayMode` |
| `replace_inline_schema_with_ref` | `SetOpeningFloorPlanParametersParameters/properties/openingsWithFloorPlanParameters/items/properties/floorPlanParameters/properties/dividedOpeningMode` | `OpeningFloorPlanParametersUpdate`, `OpeningDividedMode` |
| `replace_inline_schema_with_ref` | `SetOpeningFloorPlanParametersParameters/properties/openingsWithFloorPlanParameters/items/properties/floorPlanParameters/properties/openEdgeStyle` | `OpeningFloorPlanParametersUpdate`, `OpeningEdgeStyle` |
| `replace_inline_schema_with_ref` | `PlaceOpeningsParameters/properties/openingsData/items/properties/extrusionParameters` | `OpeningExtrusionParametersUpdate` |
| `replace_inline_schema_with_ref` | `PlaceOpeningsParameters/properties/openingsData/items/properties/floorPlanParameters` | `OpeningFloorPlanParametersUpdate` |
| `replace_inline_schema_with_ref` | `SetOpeningDefaultParameters/properties/extrusionParameters` | `OpeningExtrusionParametersUpdate` |
| `replace_inline_schema_with_ref` | `SetOpeningDefaultParameters/properties/floorPlanParameters` | `OpeningFloorPlanParametersUpdate` |

The [single run report](reports/upstream-patches/upstream-refinements-1.8.0-2026-11-03.md) records implementation decisions, the classification exception, full validation and copyable PR text.
