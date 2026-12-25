# Active Tapir schema refinements

Client target: **Tapir 3.1.0**. Active classification updated **2026-12-22**. The executable calls live in [schema_patching.py](../shared/schema_patching.py); released adoption is recorded in [the 3.1.0 generation report](reports/codegen/tapir-3.1.0.md). This queue contains unresolved work and proposals awaiting release adoption, not retired-patch history.

**Inventory:** 132 Permanent operations, 51 ordinary Temporary operations, two reference-validation-gated Temporary operations and eight Breaking source-review operations. Required-only union naming remains Permanent and is not an upstream backlog.

## Draft proposals on Tapir main e4c2d6722

| Draft | Branch | Coverage |
| --- | --- | --- |
| [#4453](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4453) | `schema/creation-inputs` | 66 creation and placement paths, including two navigator commands with common definitions enabled |
| [#4454](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4454) | `schema/modification-inputs` | Depends on #4453. Covers 40 modification and recreation paths, both curtain wall class items, segment and hatch edits, zone boundary and renovation status sharing |
| [#4455](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4455) | `schema/shared-fields` | Other ordinary fields for curtain walls, sections, cameras, railings, GDL and progress reporting |
| [#4456](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4456) | `schema/input-selectors` | Navigator, table columns and marker parameter alternatives. Preserve `ElementTablePropertyColumn` as an alias of `PropertyIdArrayItem` |
| [#4457](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4457) | `schema/object-and-color-constraints` | All eight intentional acceptance corrections. Requires separate maintainer review |

See the [joint checks and review results](reports/upstream-patches/upstream-refinements-3.1.0-2026-12-22.md#five-draft-proposals). Keep every local patch until release adoption. Check the nested paths under the new modification names before removing the producers.

## Temporary — gated on native reference validation

[Tapir #2520](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/2520) merged on 2026-12-02. Draft #4456 extracts the two marker selectors from the existing shared `MarkerParameterUpdate`. Verify native regression cases for the bare-reference alternatives of unions written inline in command input schemas, as reverted by [#3211](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3211). Trace through local enclosing-record extractions and include dependent operations. Ordinary input definition extractions and unions inside existing shared definitions remain eligible.

| Original input path | Local transformation | Status / removal condition |
| --- | --- | --- |
| `SetMarkerParametersOfElementsParameters/elementsWithMarkerParameters/items/markerParameters/items/oneOf/0` | Name `MarkerParameterUpdateByName` inside `MarkerParameterUpdate` | In #4456. Confirm native selection by name and index, then retire only after equivalent released definitions and references ship. |
| Same path, branch `1` | Name `MarkerParameterUpdateByIndex` | Same gate and release condition. |

Local generation still runs the gated stage before Permanent conditional naming, preserving all client models and names. The [single run record](reports/upstream-patches/upstream-refinements-2.0.2-2026-11-30.md) distinguishes the reported AC30 crash/workaround from the unproven causal connection to malformed references.

## Ordinary Temporary proposals

### Additional PR coverage — 2026-12-22

Both PRs merged by [main e4c2d6722](https://github.com/ENZYME-APD/tapir-archicad-automation/commit/e4c2d6722). They cover 12 ordinary Temporary operations and nine Permanent item paths. See the [joint comparison](reports/upstream-patches/upstream-refinements-3.1.0-2026-12-22.md). Continue to check their **entire diffs** and exclude duplicate proposals for all definitions and consumer-reference changes they cover, including overlap with Permanent local naming patches:

- [#4042 — Input schemas: the oneOf choices of five commands refer to their definitions again](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4042): selector references in `GetClassificationItemVisibility`, `GetHotlinkDesignOptionTables`, `GetLibraryPartScripts`, `GetLinkedPropertyObjectsOfElements` and `SetLinkedPropertyObjectsOfElements`.
- [#4044 — Input schemas: shared definitions instead of inline copies for 11 commands](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4044): shared `WindowDoorCreationData`, `WindowDoorModificationData`, `DetailWorksheetMarkerCreationData`, `DetailWorksheetCreationData` and `Document3DCreationData`, plus reuse of `ElementIdArrayItem` and `CurtainWallFrameContourUpdate` and all affected consumers. Preserve existing client names through aliases when adopting released equivalents, including `Document3DData`, `DetailData` and `WorksheetData`.

Verify the final references and aliases against released documentation before removing any local operation.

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

## Remaining ordinary decisions

- `ModifyCurtainWallClasses.curtainWallsWithClasses[].frameClasses[]` and `panelClasses[]` are in #4454 after #4044. Its nested contour replacement needs a `CurtainWallClassFrameContourUpdate` compatibility alias to `CurtainWallFrameContourUpdate` on adoption.
- Preserve the ignored optional fields in `NavigatorItemIdOrDatabaseIdAndWindowType.anyOf[0]`. For `GetElementTable.columns.items.oneOf[0,1]` and the field enum, check native selection, `PropertyIdArrayItem` reuse and the `ElementTablePropertyColumn` alias.
- **Await native tests on [#4460](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4460).** The draft restores references at `CreateAnalyticalLoads.loads.items.oneOf[0,1,2]` while retaining [#4056](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4056) layer handling and custom geometry. Check both malformed requests in the PR description and confirm Archicad still answers after each. Keep all three local substitutions until released documentation supplies the references.
- Keep Tapir's four-value `RenovationStatus`. Draft #4454 uses `RenovationStatusWrite` for the three values shared by `RenovationStatusName.status` and `SetRenovationStatusOfElements.elementsWithRenovationStatus[].renovationStatus`. Preserve the two existing client identities on release adoption.

## Breaking source review

Draft #4457 groups all eight operations. Its structural differences are intentional.

- Add `type: object` to `ElementClassificationItemArray`, `LibPartDetails`, `PropertyValuesArrayItem`, `HotlinkDesignOptionsByNode`, `HotlinkDesignOptionsByElement`, `LibraryPartTypeDetails` and `LibraryPartSubtypeCheck`. All seven remain untyped on main. Non-object values currently bypass the object constraints. Check the hotlink selector union after #4042.
- Replace `CreateGraphicalOverrideRule.surfaceRGB` with `ColorRGB`, preserving the caller description. This adds six inclusive bounds and rejects out-of-range numbers before execution can clamp them. Verify rejection and both endpoints for all channels.
- Retire only after released documentation supplies the typed records and equivalent RGB bounds. Check each acceptance change independently.

## Other source-review questions

- `FavoriteContents.classifications`: current execution emits wrapped `classificationId` items, matching `ClassificationIdsOrErrors`. Its comparison with direct element-classification reads is a description issue; do not replace the schema with direct IDs on that basis. No correction is included in this batch.
- `DimensionMarker`: the released read model leaves fields optional although its description says reads return all fields. Keep the released contract pending separate execution/SDK review.

## Permanent item mappings selected for upstream review

The two dictionaries in `apply_permanent_patches` contain 115 paths. Only these item mappings are in scope. Keep the local stage intact until release adoption. The other 17 Permanent operations remain client policy. Preserve old client names where they differ from the adopted name. See the [feasibility checks](reports/upstream-patches/upstream-refinements-3.1.0-2026-12-22.md#creation-and-modification-feasibility).

| Batch | Paths | Covered by #4044 | Inline | Proposed new definitions |
| --- | ---: | ---: | ---: | ---: |
| Creation, placement and related inputs | 73 | 7 | 66 | 65 |
| Modification and recreation | 42 | 2 | 40 | 39 |

The tables keep the existing dictionary boundaries. Each path is an input array item. A shared helper listed below has consumers in both batches. Retain the helper until the last consumer moves.

<details>
<summary>Creation and related inputs</summary>

| Input | MultiConn | Tapir | Source | Review |
| --- | --- | --- | --- | --- |
| `CloneProjectMapItemToViewMap.viewsData[]` | `ViewCloneData` | `ViewCloneData` | `NavigatorCommands.cpp` | Enable common schemas |
| `CreateAddOnViewpoints.viewpoints[]` | `AddOnViewpointData` | `AddOnViewpointCreationData` | `NavigatorCommands.cpp` | Direct |
| `CreateAngleDimensions.angleDimensionsData[]` | `AngleDimensionData` | `AngleDimensionCreationData` | `ElementCreationCommands.cpp` | Inspect C++ assembly, `AngleDimensionSettingsSchemaProperties`, `DimensionSettingsSchemaProperties` |
| `CreateArcs.arcsData[]` | `ArcData` | `ArcCreationData` | `ElementCreationCommands.cpp` | Inspect C++ assembly |
| `CreateAssociativeDimensions.dimensionsData[]` | `AssociativeDimensionData` | `AssociativeDimensionCreationData` | `ExtendedElementCommands.cpp` | Inspect C++ assembly, `DimensionSettingsSchemaProperties` |
| `CreateAssociativeDimensionsOnSection.dimensionsData[]` | `AssociativeDimensionOnSectionData` | `AssociativeDimensionOnSectionCreationData` | `ExtendedElementCommands.cpp` | Inspect C++ assembly, `DimensionSettingsSchemaProperties` |
| `CreateBeams.beamsData[]` | `BeamData` | `BeamCreationData` | `ExtendedElementCommands.cpp` | Inspect C++ assembly, `BeamSurfaceAndFillSchemaProperties` |
| `CreateBuildingMaterials.buildingMaterialDataArray[]` | `BuildingMaterialData` | `BuildingMaterialCreationData` | `AttributeCommands.cpp` | Direct |
| `CreateCameraSets.cameraSets[]` | `CameraSetData` | `CameraSetCreationData` | `3DProjectionCommands.cpp` | Direct |
| `CreateCameras.cameras[]` | `CameraData` | `CameraCreationData` | `3DProjectionCommands.cpp` | Direct |
| `CreateChangeMarkers.changeMarkersData[]` | `ChangeMarkerData` | `ChangeMarkerCreationData` | `RevisionCommands.cpp` | Inspect C++ assembly, `ChangeMarkerSettingsSchemaProperties` |
| `CreateCircles.circlesData[]` | `CircleData` | `CircleCreationData` | `ElementCreationCommands.cpp` | Inspect C++ assembly |
| `CreateColumns.columnsData[]` | `ColumnData` | `ColumnCreationData` | `ElementCreationCommands.cpp` | Inspect C++ assembly, `ColumnSurfaceAndFillSchemaProperties` |
| `CreateComposites.compositeDataArray[]` | `CompositeData` | `CompositeCreationData` | `AttributeCommands.cpp` | Inspect C++ assembly |
| `CreateCurtainWalls.curtainWallsData[]` | `CurtainWallData` | `CurtainWallCreationData` | `ElementCreationCommands.cpp` | Direct |
| `CreateDrawings.drawingsData[]` | `DrawingData` | `DrawingCreationData` | `DocumentCreationCommands.cpp` | Direct |
| `CreateElementSets.elementSets[]` | `ElementSetData` | `ElementsWrapper` | `ElementGroupingCommands.cpp` | Reuse existing wrapper and preserve the element-set meaning on the array |
| `CreateElevations.elevationsData[]` | `ElevationData` | `ElevationCreationData` | `ExtendedElementCommands.cpp` | Direct |
| `CreateFills.fillDataArray[]` | `FillData` | `FillCreationData` | `AttributeCommands.cpp` | Direct |
| `CreateGraphicOverrideCombinations.graphicOverrideCombinations[]` | `GraphicOverrideCombinationData` | `GraphicOverrideCombinationCreationData` | `GraphicOverrideCommands.cpp` | Direct |
| `CreateGraphicOverrideRules.graphicOverrideRules[]` | `GraphicOverrideRuleData` | `GraphicOverrideRuleCreationData` | `GraphicOverrideCommands.cpp` | Direct |
| `CreateGridElements.gridElements[]` | `GridElementData` | `GridElementCreationData` | `GridElementCommands.cpp` | Direct |
| `CreateHatches.hatchesData[]` | `HatchData` | `HatchCreationData` | `ElementCreationCommands.cpp` | Inspect C++ assembly, `HatchSettingsSchemaProperties` |
| `CreateHotspots.hotspotsData[]` | `HotspotData` | `HotspotCreationData` | `ElementCreationCommands.cpp` | Direct |
| `CreateKeynoteFolders.foldersData[]` | `KeynoteFolderData` | `KeynoteFolderCreationData` | `KeynoteCommands.cpp` | Direct |
| `CreateKeynoteItems.itemsData[]` | `KeynoteItemData` | `KeynoteItemCreationData` | `KeynoteCommands.cpp` | Direct |
| `CreateKeynoteLabels.labelsData[]` | `KeynoteLabelData` | `KeynoteLabelCreationData` | `KeynoteCommands.cpp` | Direct |
| `CreateLabels.labelsData[]` | `LabelData` | `LabelCreationData` | `ElementCreationCommands.cpp` | Direct |
| `CreateLamps.lampsData[]` | `LampData` | `LampCreationData` | `ElementCreationCommands.cpp` | Inspect C++ assembly |
| `CreateLayers.layerDataArray[]` | `LayerData` | `LayerCreationData` | `AttributeCommands.cpp` | Direct |
| `CreateLayout.layoutsData[]` | `LayoutData` | `LayoutCreationData` | `DocumentCreationCommands.cpp` | Direct |
| `CreateLayoutSubset.subsetsData[]` | `SubsetData` | `LayoutSubsetCreationData` | `DocumentCreationCommands.cpp` | Direct |
| `CreateLevelDimensions.levelDimensionsData[]` | `LevelDimensionData` | `LevelDimensionCreationData` | `ElementCreationCommands.cpp` | Inspect C++ assembly, `DimensionSettingsSchemaProperties` |
| `CreateLineElements.linesData[]` | `LineElementData` | `LineElementCreationData` | `ElementCreationCommands.cpp` | Inspect C++ assembly |
| `CreateLines.lineDataArray[]` | `LineData` | `LineAttributeCreationData` | `AttributeCommands.cpp` | Direct |
| `CreateMEPPreferenceTables.tables[]` | `MEPPreferenceTableData` | `MEPPreferenceTableCreationData` | `MEPPreferenceTableRowCommands.cpp` | Direct |
| `CreateMEPSystems.mepSystemDataArray[]` | `MEPSystemData` | `MEPSystemCreationData` | `AttributeCommands.cpp` | Direct |
| `CreateMeshes.meshesData[]` | `MeshData` | `MeshCreationData` | `ElementCreationCommands.cpp` | Direct |
| `CreateMorphs.morphsData[]` | `MorphData` | `MorphCreationData` | `ExtendedElementCommands.cpp` | Direct |
| `CreateObjects.objectsData[]` | `ObjectData` | `ObjectCreationData` | `ElementCreationCommands.cpp` | Inspect C++ assembly |
| `CreateOpenings.openingsData[]` | `OpeningData` | `OpeningCreationData` | `ExtendedElementCommands.cpp` | Direct |
| `CreatePenTables.penTableDataArray[]` | `PenTableData` | `PenTableCreationData` | `AttributeCommands.cpp` | Direct |
| `CreatePictures.picturesData[]` | `PictureData` | `PictureCreationData` | `ElementCreationCommands.cpp` | Direct |
| `CreatePolylines.polylinesData[]` | `PolylineData` | `PolylineCreationData` | `ElementCreationCommands.cpp` | Inspect C++ assembly, `PolylineSettingsSchemaProperties` |
| `CreateProfiles.profileDataArray[]` | `ProfileData` | `ProfileCreationData` | `AttributeCommands.cpp` | Inspect C++ assembly |
| `CreateProjectInfoGroups.projectInfoGroups[]` | `ProjectInfoGroupData` | `ProjectInfoGroupCreationData` | `ProjectCommands.cpp` | Direct |
| `CreateRadialDimensions.radialDimensionsData[]` | `RadialDimensionData` | `RadialDimensionCreationData` | `ExtendedElementCommands.cpp` | Inspect C++ assembly, `DimensionSettingsSchemaProperties`, `RadialDimensionSettingsSchemaProperties` |
| `CreateRailings.railingsData[]` | `RailingData` | `RailingCreationData` | `ElementCreationCommands.cpp` | Direct |
| `CreateRailingsFromPolyline.railingsData[]` | `RailingFromPolylineData` | `RailingFromPolylineCreationData` | `ElementCreationCommands.cpp` | Direct |
| `CreateRoofs.roofsData[]` | `RoofData` | `RoofCreationData` | `ExtendedElementCommands.cpp` | Direct |
| `CreateSections.sectionsData[]` | `SectionData` | `SectionCreationData` | `ExtendedElementCommands.cpp` | Direct |
| `CreateShells.shellsData[]` | `ShellData` | `ShellCreationData` | `ExtendedElementCommands.cpp` | Direct |
| `CreateSkylights.skylightsData[]` | `SkylightData` | `SkylightCreationData` | `ExtendedElementCommands.cpp` | Inspect C++ assembly |
| `CreateSlabs.slabsData[]` | `SlabData` | `SlabCreationData` | `ElementCreationCommands.cpp` | Inspect C++ assembly, `SlabSurfaceAndFillSchemaProperties` |
| `CreateSolidOperations.operations[]` | `SolidOperationData` | `SolidOperationCreationData` | `SolidElementOperationCommands.cpp` | Direct |
| `CreateSplines.splinesData[]` | `SplineData` | `SplineCreationData` | `ElementCreationCommands.cpp` | Inspect C++ assembly |
| `CreateStairs.stairsData[]` | `StairData` | `StairCreationData` | `ExtendedElementCommands.cpp` | Inspect C++ assembly, `StairOutlineSchemaProperties`, `StairSettingsSchemaProperties` |
| `CreateSurfaces.surfaceDataArray[]` | `SurfaceData` | `SurfaceCreationData` | `AttributeCommands.cpp` | Direct |
| `CreateTexts.textsData[]` | `TextData` | `TextCreationData` | `ElementCreationCommands.cpp` | Keep the text/runs anyOf selector |
| `CreateViewsInViewMap.viewsData[]` | `ViewData` | `ViewCreationData` | `NavigatorCommands.cpp` | Enable common schemas |
| `CreateWallThicknessDimensions.dimensionsData[]` | `WallThicknessDimensionData` | `WallThicknessDimensionCreationData` | `ExtendedElementCommands.cpp` | Inspect C++ assembly, `DimensionSettingsSchemaProperties` |
| `CreateWalls.wallsData[]` | `WallData` | `WallCreationData` | `ExtendedElementCommands.cpp` | Inspect C++ assembly, `WallSharedSettingsSchemaProperties` |
| `CreateZoneCategories.zoneCategoryDataArray[]` | `ZoneCategoryData` | `ZoneCategoryCreationData` | `AttributeCommands.cpp` | Direct |
| `CreateZones.zonesData[]` | `ZoneData` | `ZoneCreationData` | `ElementCreationCommands.cpp` | Direct |
| `PlaceOpenings.openingsData[]` | `OpeningPlacementData` | `OpeningPlacementData` | `ExtendedElementCommands.cpp` | Inspect C++ assembly |
| `SetLayoutSettings.layoutsData[]` | `LayoutSettingsData` | `LayoutSettingsModificationData` | `DocumentCreationCommands.cpp` | Direct |

</details>

<details>
<summary>Modification and recreation</summary>

| Input | MultiConn | Tapir | Source | Review |
| --- | --- | --- | --- | --- |
| `ModifyAngleDimensions.angleDimensionsWithDetails[]` | `AngleDimensionWithDetails` | `AngleDimensionModificationData` | `ElementCreationCommands.cpp` | Inspect C++ assembly, `AngleDimensionSettingsSchemaProperties`, `DimensionSettingsSchemaProperties` |
| `ModifyAssociativeDimensions.dimensionsWithDetails[]` | `AssociativeDimensionWithDetails` | `AssociativeDimensionModificationData` | `ExtendedElementCommands.cpp` | Inspect C++ assembly, `DimensionSettingsSchemaProperties` |
| `ModifyBeams.beamsWithDetails[]` | `BeamWithDetails` | `BeamModificationData` | `ExtendedElementCommands.cpp` | Inspect C++ assembly, `BeamSurfaceAndFillSchemaProperties` |
| `ModifyCameraSets.cameraSets[]` | `CameraSetModificationData` | `CameraSetModificationData` | `3DProjectionCommands.cpp` | Direct |
| `ModifyCameras.cameras[]` | `CameraModificationData` | `CameraModificationData` | `3DProjectionCommands.cpp` | Direct |
| `ModifyChangeMarkers.changeMarkersWithDetails[]` | `ChangeMarkerWithDetails` | `ChangeMarkerModificationData` | `RevisionCommands.cpp` | Inspect C++ assembly, `ChangeMarkerSettingsSchemaProperties` |
| `ModifyColumns.columnsWithDetails[]` | `ColumnWithDetails` | `ColumnModificationData` | `ExtendedElementCommands.cpp` | Inspect C++ assembly, `ColumnSurfaceAndFillSchemaProperties` |
| `ModifyCurtainWallClasses.curtainWallsWithClasses[]` | `CurtainWallClassModificationData` | `CurtainWallClassModificationData` | `ExtendedElementCommands.cpp` | Both class updates extracted in #4454 |
| `ModifyCurtainWallFrames.framesWithDetails[]` | `CurtainWallFrameWithDetails` | `CurtainWallFrameModificationData` | `ExtendedElementCommands.cpp` | Direct |
| `ModifyCurtainWallPanels.panelsWithDetails[]` | `CurtainWallPanelWithDetails` | `CurtainWallPanelModificationData` | `ExtendedElementCommands.cpp` | Direct |
| `ModifyCurtainWalls.curtainWallsWithDetails[]` | `CurtainWallWithDetails` | `CurtainWallModificationData` | `ExtendedElementCommands.cpp` | Inspect C++ assembly, Segment update extracted in #4454 |
| `ModifyGraphicOverrideCombinations.graphicOverrideCombinations[]` | `GraphicOverrideCombinationModificationData` | `GraphicOverrideCombinationModificationData` | `GraphicOverrideCommands.cpp` | Direct |
| `ModifyGraphicOverrideRules.graphicOverrideRules[]` | `GraphicOverrideRuleModificationData` | `GraphicOverrideRuleModificationData` | `GraphicOverrideCommands.cpp` | Direct |
| `ModifyHatches.hatchesWithDetails[]` | `HatchWithDetails` | `HatchModificationData` | `ElementCreationCommands.cpp` | Inspect C++ assembly, `HatchSettingsSchemaProperties`, Partial leader extracted in #4454 |
| `ModifyKeynoteFolders.foldersData[]` | `KeynoteFolderModificationData` | `KeynoteFolderModificationData` | `KeynoteCommands.cpp` | Direct |
| `ModifyKeynoteItems.itemsData[]` | `KeynoteItemModificationData` | `KeynoteItemModificationData` | `KeynoteCommands.cpp` | Direct |
| `ModifyLamps.lampsWithDetails[]` | `LampWithDetails` | `LampModificationData` | `ElementCreationCommands.cpp` | Inspect C++ assembly |
| `ModifyLayers.layers[]` | `LayerModificationData` | `LayerModificationData` | `AttributeCommands.cpp` | Direct |
| `ModifyMeshes.meshesData[]` | `MeshWithDetails` | `MeshModificationItem` | `ExtendedElementCommands.cpp` | Keep meshData pointing to MeshModificationData |
| `ModifyMorphs.morphsWithDetails[]` | `MorphWithDetails` | `MorphModificationData` | `ExtendedElementCommands.cpp` | Direct |
| `ModifyObjects.objectsWithDetails[]` | `ObjectWithDetails` | `ObjectModificationData` | `ElementCreationCommands.cpp` | Inspect C++ assembly |
| `ModifyPictures.picturesWithDetails[]` | `PictureWithDetails` | `PictureModificationData` | `ElementCreationCommands.cpp` | Direct |
| `ModifyPolylines.polylinesWithDetails[]` | `PolylineWithDetails` | `PolylineModificationData` | `ElementCreationCommands.cpp` | Inspect C++ assembly, `PolylineSettingsSchemaProperties` |
| `ModifyRadialDimensions.radialDimensionsWithDetails[]` | `RadialDimensionWithDetails` | `RadialDimensionModificationData` | `ExtendedElementCommands.cpp` | Inspect C++ assembly, `DimensionSettingsSchemaProperties`, `RadialDimensionSettingsSchemaProperties` |
| `ModifyRevisionIssues.revisionIssues[]` | `RevisionIssueModificationData` | `RevisionIssueModificationData` | `RevisionCommands.cpp` | Direct |
| `ModifyRoofs.roofsWithDetails[]` | `RoofWithDetails` | `RoofModificationData` | `ExtendedElementCommands.cpp` | Inspect C++ assembly |
| `ModifyShells.shellsWithDetails[]` | `ShellWithDetails` | `ShellModificationData` | `ExtendedElementCommands.cpp` | Inspect C++ assembly |
| `ModifySlabs.slabsWithDetails[]` | `SlabWithDetails` | `SlabModificationData` | `ExtendedElementCommands.cpp` | Inspect C++ assembly, `SlabSurfaceAndFillSchemaProperties` |
| `ModifyStairs.stairsWithDetails[]` | `StairWithDetails` | `StairModificationData` | `ExtendedElementCommands.cpp` | Inspect C++ assembly, `StairOutlineSchemaProperties`, `StairSettingsSchemaProperties` |
| `ModifyWalls.wallsWithDetails[]` | `WallWithDetails` | `WallModificationData` | `ExtendedElementCommands.cpp` | Inspect C++ assembly, `WallSharedSettingsSchemaProperties` |
| `ModifyZones.zonesWithDetails[]` | `ZoneWithDetails` | `ZoneModificationData` | `ElementCreationCommands.cpp` | Shared boundary method in #4454 |
| `RecreateAngleDimensions.angleDimensions[]` | `AngleDimensionRecreationData` | `AngleDimensionRecreationData` | `ExtendedElementCommands.cpp` | Direct |
| `RecreateCurtainWalls.curtainWalls[]` | `CurtainWallRecreationData` | `CurtainWallRecreationData` | `ExtendedElementCommands.cpp` | Direct |
| `RecreateDoors.doors[]` | `DoorRecreationData` | `WindowDoorRecreationData` | `ExtendedElementCommands.cpp` | Inspect C++ assembly, Share with windows |
| `RecreateRailings.railings[]` | `RailingRecreationData` | `RailingRecreationData` | `ExtendedElementCommands.cpp` | Direct |
| `RecreateSkylights.skylights[]` | `SkylightRecreationData` | `SkylightRecreationData` | `ExtendedElementCommands.cpp` | Direct |
| `RecreateStairs.stairs[]` | `StairRecreationData` | `StairRecreationData` | `ExtendedElementCommands.cpp` | Inspect C++ assembly, `StairOutlineSchemaProperties` |
| `RecreateWindows.windows[]` | `WindowRecreationData` | `WindowDoorRecreationData` | `ExtendedElementCommands.cpp` | Inspect C++ assembly, Share with doors |
| `RecreateZones.zones[]` | `ZoneRecreationData` | `ZoneRecreationData` | `ExtendedElementCommands.cpp` | Direct |
| `SetRenovationStatusOfElements.elementsWithRenovationStatus[]` | `ElementWithRenovationStatus` | `ElementRenovationStatusModificationData` | `ElementCategoryCommands.cpp` | Leave status values unchanged |

</details>

<details>
<summary>Already on main through #4044</summary>

| Input | MultiConn | Tapir | Source | Review |
| --- | --- | --- | --- | --- |
| `Create3DDocuments.documentsData[]` | `Document3DData` | `Document3DCreationData` | `DocumentCreationCommands.cpp` | Await release |
| `CreateDetailMarkers.detailMarkersData[]` | `DetailMarkerData` | `DetailWorksheetMarkerCreationData` | `ExtendedElementCommands.cpp` | Await release |
| `CreateDetails.detailsData[]` | `DetailData` | `DetailWorksheetCreationData` | `DocumentCreationCommands.cpp` | Await release |
| `CreateDoors.doorsData[]` | `DoorData` | `WindowDoorCreationData` | `ExtendedElementCommands.cpp` | Await release |
| `CreateWindows.windowsData[]` | `WindowData` | `WindowDoorCreationData` | `ExtendedElementCommands.cpp` | Await release |
| `CreateWorksheetMarkers.worksheetMarkersData[]` | `WorksheetMarkerData` | `DetailWorksheetMarkerCreationData` | `ExtendedElementCommands.cpp` | Await release |
| `CreateWorksheets.worksheetsData[]` | `WorksheetData` | `DetailWorksheetCreationData` | `DocumentCreationCommands.cpp` | Await release |
| `ModifyDoors.doorsWithDetails[]` | `DoorWithDetails` | `WindowDoorModificationData` | `ExtendedElementCommands.cpp` | Await release |
| `ModifyWindows.windowsWithDetails[]` | `WindowWithDetails` | `WindowDoorModificationData` | `ExtendedElementCommands.cpp` | Await release |

</details>
