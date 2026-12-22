# Active Tapir schema refinements

Client target: **Tapir 3.1.0**. Active classification updated **2026-12-21**. The executable calls live in [schema_patching.py](../shared/schema_patching.py); released adoption is recorded in [the 3.1.0 generation report](reports/codegen/tapir-3.1.0.md). This queue contains unresolved work and proposals awaiting release adoption, not retired-patch history.

**Inventory:** 132 Permanent client-policy operations; 52 ordinary Temporary operations; two reference-validation-gated Temporary operations; seven Breaking source-review operations. Required-only union naming remains Permanent and is not an upstream backlog.

## Temporary — gated on native reference validation

[Tapir #2520](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/2520) merged on 2026-12-02. The user deferred publishing the operations in `apply_ref_validation_gated_patches`. Verify native regression cases for the bare-reference alternatives of unions written inline in command input schemas, as reverted by [#3211](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3211). Trace through local enclosing-record extractions and include dependent operations. Ordinary input definition extractions and unions inside existing shared definitions remain eligible.

| Original input path | Local transformation | Status / removal condition |
| --- | --- | --- |
| `SetMarkerParametersOfElementsParameters/elementsWithMarkerParameters/items/markerParameters/items/oneOf/0` | Name `MarkerParameterUpdateByName` after the ordinary `MarkerParameterUpdate` producer | Excluded from this batch. Reconsider after the relevant union regression cases are verified and the user resumes this work; retire only after equivalent released definitions and references ship. |
| Same path, branch `1` | Name `MarkerParameterUpdateByIndex` | Same gate and release condition. |

Local generation still runs the gated stage before Permanent conditional naming, preserving all client models and names. The seven acceptance corrections keep their existing classification. The [single run record](reports/upstream-patches/upstream-refinements-2.0.2-2026-11-30.md) distinguishes the reported AC30 crash/workaround from the unproven causal connection to malformed references.

## Ordinary Temporary proposals

### Additional PR coverage — 2026-12-13

Both PRs were open on 2026-12-13. Continue to check their **entire diffs** and exclude duplicate proposals for all definitions and consumer-reference changes they cover, including overlap with Permanent local naming patches:

- [#4042 — Input schemas: the oneOf choices of five commands refer to their definitions again](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4042): selector references in `GetClassificationItemVisibility`, `GetHotlinkDesignOptionTables`, `GetLibraryPartScripts`, `GetLinkedPropertyObjectsOfElements` and `SetLinkedPropertyObjectsOfElements`.
- [#4044 — Input schemas: shared definitions instead of inline copies for 11 commands](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4044): shared `WindowDoorCreationData`, `WindowDoorModificationData`, `DetailWorksheetMarkerCreationData` and `ViewpointCreationData`, plus reuse of `ElementIdArrayItem` and `CurtainWallFrameContourUpdate` and all affected consumers. Preserve existing client names through aliases when adopting released equivalents.

Verify their current status and final scope before proposing work; merged changes remain covered while awaiting release adoption. Neither PR coverage nor source merge alone authorizes removing local patches.

### Tapir 3.1.0 candidates

Twelve ordinary Temporary operations await equivalent named definitions and references in released documentation. Preserve existing client names and field constraints on adoption.

- Name the camera set filter in `GetCameras.cameraSets[]`, the segment change in `ModifyCurtainWalls.curtainWallsWithDetails[].segment` and the partial leader in `ModifyHatches.hatchesWithDetails[].areaTextLeaderPoints` (3). Keep the filter separate from the camera set response and preserve optional leader endpoints.
- Share the segment type across curtain wall defaults, segment details and segment settings, the member category across information and edits, and the zone boundary method with zone edits (4). Keep the stair alias separate.
- Share `SectionElevationDetails.distantAreaUncutSurfaceFillType` and `ModelViewOptionGDLOption.supersetGuid` with their respective settable and update fields (4). Preserve the required nested guid and the GDL option selector alternatives.
- Share the three writable statuses at `SetRenovationStatusOfElements.elementsWithRenovationStatus[].renovationStatus` with `RenovationStatusName.status` (1). The four-value read enum remains distinct.

### Tapir 3.0.0 candidates

The tagged documentation now supplies the 269 operations tracked under #3217–3221 and #4076–4077. See the [2.2.0 review](reports/upstream-patches/upstream-refinements-2.2.0-2026-12-13.md) and [2.0.2 review](reports/upstream-patches/upstream-refinements-2.0.2-2026-11-30.md) for proposal provenance.

The 16 remaining ordinary operations in [schema_patching.py](../shared/schema_patching.py) remain local pending equivalent released definitions and references. Keep names through aliases if the released names differ.

- Name curtain wall segment defaults, segment type and member category, both section marker enums and the progress ring cancellation source (6). Keep the stair SegmentType alias separate.
- Share the post read model between default and placed railing nodes and reuse the partial node post update on default nodes (3). Keep the required read position and the nonempty update constraint distinct.
- Reference the corresponding read enums from rail connection and end changes (7). Check both baseConnection consumers and all accepted values before retirement.

For every proposal, retire each corresponding ordinary Temporary producer and consumer only after fetched released documentation supplies equivalent definitions and all references, preserving fields, types, bounds, requiredness, additional properties, enums and union branches. A source merge alone is insufficient. Compatibility aliases belong to later release adoption.

## Deferred ordinary Temporary work

The user deferred the following 12 ordinary operations and the two marker selectors above. Keep each until released schemas and aliases are verified.

- `ModifyCurtainWallClasses.curtainWallsWithClasses[].frameClasses[]` and `panelClasses[]` await #4044 to avoid editing the same input block. Its nested contour replacement needs a `CurtainWallClassFrameContourUpdate` compatibility alias to `CurtainWallFrameContourUpdate` on adoption.
- `NavigatorItemIdOrDatabaseIdAndWindowType.anyOf[0]` must preserve the extra ignored fields. `GetElementTable.columns.items.oneOf[0,1]` and the field enum await input-union evidence. Check `PropertyIdArrayItem` reuse and the `ElementTablePropertyColumn` alias.
- `CreateAnalyticalLoads.loads.items.oneOf[0,1,2]` was made inline again by #4056. Keep the three local references pending native validation and retain layerIndex on adoption.
- `CreateGraphicalOverrideRule.surfaceRGB` needs a separate acceptance decision. The bounded ColorRGB rejects values the execution path clamps.
- Keep the four-value `RenovationStatus` rename and three-value `RenovationStatusName.status` extraction until both client identities can be preserved.

## Breaking source review

Seven `require_object_type` corrections remain necessary for `ElementClassificationItemArray`, `LibPartDetails`, `PropertyValuesArrayItem`, `HotlinkDesignOptionsByNode`, `HotlinkDesignOptionsByElement`, `LibraryPartTypeDetails` and `LibraryPartSubtypeCheck`. They add object types to closed records with required fields. Keep them separate from equivalent naming/refinement PRs and retire only when the corresponding typed records ship in released documentation.

- **2026-12-13 — deferred object-type follow-up:** Per the user's decision, exclude the missing `type: object` corrections for `HotlinkDesignOptionsByNode` and `HotlinkDesignOptionsByElement` from the current schema-refinement PRs, including [#4042](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4042) and [#4044](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4044). Do not request these corrections in their reviews or add them to those PRs. Prepare the separate upstream fix only after #4042 merges. Keep both local corrections active pending verified release adoption.

## Other source-review questions

- `FavoriteContents.classifications`: current execution emits wrapped `classificationId` items, matching `ClassificationIdsOrErrors`. Its comparison with direct element-classification reads is a description issue; do not replace the schema with direct IDs on that basis. No correction is included in this batch.
- `DimensionMarker`: the released read model leaves fields optional although its description says reads return all fields. Keep the released contract pending separate execution/SDK review.
