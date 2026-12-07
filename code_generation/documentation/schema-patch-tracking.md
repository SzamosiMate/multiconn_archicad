# Active Tapir schema refinements

Client target: **Tapir 2.2.0**. Active classification updated **2026-12-07**. The executable calls live in [schema_patching.py](../shared/schema_patching.py); released adoption is recorded in [the 2.2.0 generation report](reports/codegen/tapir-2.2.0.md). This queue contains unresolved work and proposals awaiting release adoption, not retired-patch history.

**Inventory:** 131 Permanent client-policy operations; 293 ordinary Temporary operations; two reference-validation-gated Temporary operations; seven Breaking source-review operations. Required-only union naming remains Permanent and is not an upstream backlog.

## Temporary — gated on native reference validation

[Tapir #2520](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/2520) must merge before publishing the operations in `apply_ref_validation_gated_patches`. Gate the bare-reference alternatives of unions written inline in command input schemas, as reverted by [#3211](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3211). Trace through local enclosing-record extractions and include dependent operations. Ordinary input definition extractions and unions inside existing shared definitions remain eligible.

| Original input path | Local transformation | Status / removal condition |
| --- | --- | --- |
| `SetMarkerParametersOfElementsParameters/elementsWithMarkerParameters/items/markerParameters/items/oneOf/0` | Name `MarkerParameterUpdateByName` after the ordinary `MarkerParameterUpdate` producer | Excluded from this batch. Reconsider upstream only after #2520 merges and relevant union regression cases are verified; retire only after equivalent released definitions and references ship. |
| Same path, branch `1` | Name `MarkerParameterUpdateByIndex` | Same gate and release condition. |

Local generation still runs the gated stage before Permanent conditional naming, preserving all client models and names. The seven acceptance corrections keep their existing classification. The [single run record](reports/upstream-patches/upstream-refinements-2.0.2-2026-11-30.md) distinguishes the reported AC30 crash/workaround from the unproven causal connection to malformed references.

## Ordinary Temporary proposals

The user combined inventory tasks 5, 6 and 7 into the last batch. Exact names, consumers, branch heads, joint validation, prospective aliases and Claude evidence live in the [single run record](reports/upstream-patches/upstream-refinements-2.0.2-2026-11-30.md).

| Batch | Definitions / status | Original consumers and retirement scope |
| --- | --- | --- |
| Openings, markers and GDL | 31; [draft #3217](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3217) | Marker result items and Favorite marker settings; opening detail/default/floor-plan/symbol/transform readbacks and partial updates; shared GDL user-global and library-parameter records. Keep complete/default/partial floor-plan contracts distinct and GDL helpers shared. The two input union alternatives above stay inline. |
| Dimensions and annotation | 21; [draft #3218](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3218) | DimensionData/DimensionDetails witness forms, CoordinateWitnessPoint content/form, DimensionMarker and DimensionNote enums, level/angle/radial detail and write enums, and shared creation/modification helpers. Preserve narrower write enums and Unknown readback values; retain WitnessForm and other existing client identities through aliases when names differ. |
| Views, grids and images | 30; [draft #3219](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3219) | Grid read/default parameters and creation settings; ViewOptions/ModelViewOptions and GDL options; projection, sun/place, text, graphical-override and image records. Grid settings and 3D-filter settings share equivalent read/update contracts. Preserve source defaults and helper reuse. |
| Stair settings and railings | 39; [draft #3220](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3220) | StairData/StairWithDetails tread/riser/structure settings and shared scalar fields; railing pattern readbacks, segment/node updates, pattern models and connection/end enums. Preserve current panel symbolId and original constraints; retain client names through aliases to neutral shared settings and domain-specific enums. |
| Preferences, records and 3D settings | 31; [draft #3221](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3221) | GetProjectPreferencesResult and SetProjectPreferencesParameters calculationRules/imagingAndCalculation/layouts/legacy pages and read-only dataSafety; DuplicateAttributes input/success records; GetZoneStampOfDefaults category; BeamDetails/BeamWithDetails beamShape; Get/Set3DDocumentSettings settings. Preserve complete/partial pages and separate AC25 window3DFilter from AC26–30 filterAndCutSettings. |

For every proposal, retire each corresponding ordinary Temporary producer and consumer only after fetched released documentation supplies equivalent definitions and all references, preserving fields, types, bounds, requiredness, additional properties, enums and union branches. A source merge alone is insufficient. Compatibility aliases belong to later release adoption.

## Deferred ordinary Temporary work

- `GetPolygonVertexIdsOfElementsResult/polygonVertexIdsOfElements/items/oneOf/0`, nested `contours/items` and `points/items`: three extractions (`ElementPolygonVertexIds`, `PolygonVertexIdContour`, `PolygonVertexId`) remain unsubmitted while [#3172](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3172) edits vertex/edge descriptions in the same source literal. Reassess after that proposal settles. This is a separate merge-overlap deferral, not the #2520 gate.

## Breaking source review

Seven `require_object_type` corrections remain necessary for `ElementClassificationItemArray`, `LibPartDetails`, `PropertyValuesArrayItem`, `HotlinkDesignOptionsByNode`, `HotlinkDesignOptionsByElement`, `LibraryPartTypeDetails` and `LibraryPartSubtypeCheck`. They add object types to closed records with required fields. Keep them separate from equivalent naming/refinement PRs and retire only when the corresponding typed records ship in released documentation.

## Other source-review questions

- `FavoriteContents.classifications`: current execution emits wrapped `classificationId` items, matching `ClassificationIdsOrErrors`. Its comparison with direct element-classification reads is a description issue; do not replace the schema with direct IDs on that basis. No correction is included in this batch.
- `DimensionMarker`: the released read model leaves fields optional although its description says reads return all fields. Keep the released contract pending separate execution/SDK review.
