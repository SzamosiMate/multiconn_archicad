# Ten schema refinement topics following Tapir 2.0.1

Started 2026-11-28. The user approved the ten proposed topics, authorized draft publication and manual Claude reviews, and asked to skip problematic batches, including overlaps caused by a moved main. The checkpoint is open drafts with passing Claude findings; merging is not authorized.

## Inputs and source baselines

- Client target: **Tapir 2.0.1**; [adoption record](../codegen/tapir-2.0.1.md). Patch revision: `e988b3b68591530b6b537f5bdda8239f754e8c38`; client HEAD at start: `c07e8b3f8c9c292cbf00693d4bfbb4ecd827bccf`.
- Upstream: `ENZYME-APD/tapir-archicad-automation`, default `main`. Maintain/push access was verified. New topic branches live upstream; the available SzamosiMate fork is not used or synced.
- Initial fetched baseline: `780b9fa12ab3dc77f42605b31d8d62d641ef50e7`. The ten initial independent committed topics supplied 413 definitions, after the version-specific exclusion below. All ten individual comparisons, all 90 pairwise merge orders and the complete ten-topic synthetic merge passed against that baseline.
- Before publication main moved to `a156f21f6c0093d6d7437e08f87f32b309df4ca8`, incorporating #3116 (queue tooling) and #3113 (a new railing pattern panel symbol field and execution). The overlapping stair/railing topic is skipped, rather than refreshed. At that refresh the remaining nine topic commits were unchanged and received fresh synthetic-merge comparisons and joint checks against the new main. Later review fixes were committed and checked again at the final heads below. Their source branches retain their original common ancestor; no rebase or force push is performed.
- On the explicit #3122 follow-up request, fetched main is `d0c60dc856d7a914d62d65db7873d1cb9970ecc3` (including the shell-edge-surfaces fix #3112). A fresh individual comparison and joint seven-topic comparison preserve its changed contracts. The user closed #3121 and #3125 without merging; both are excluded from the refreshed integration set. The user explicitly authorized addressing the latest #3122 review, permitting an additional review beyond the skill's normal one-follow-up cap.
- Existing PRs and source were checked for duplicates. Merged #3084, #3104, #3105 and #3106 are excluded. Open reference-validation and command-behavior proposals remain separate work.

Work is isolated under Tapir's untracked sandbox. The original Tapir checkout, client models, release pin and aliases are preserved. The later user-authorized local patch reclassification is recorded below. The [active queue](../../schema-patch-tracking.md) owns retirement scope. Source merges alone do not retire client operations.

## Decisions and publication

| Topic | Definitions | Source head | Draft PR | Validation / Claude |
| --- | ---: | --- | --- | --- |
| Library parts and GDL | 32 | `1c7219935abf7414f7b7915172152c20ac275f62` | [#3118](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3118) | Source comparison passed; Clean follow-up review; nonblocking nits only |
| Properties, IFC and element data | 38 | `e2a0a3a47c1c505db4081b39930ba89cd17ecec5` | [#3119](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3119) | Source comparison passed; Clean follow-up review; nonblocking nits only |
| MEP preferences and routing | 24 | `52335bb43c4cdf906893c91ebae948ff64cb0985` | [#3120](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3120) | Source comparison passed; Clean follow-up review; nonblocking nits only |
| Openings and markers | 32 | `5359e6cd48f42fc07260e22b9f11ea850a761d41` | [closed #3121](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3121) | Source comparison passed; Closed by user; sharing redesign remains unresolved |
| Building structures and profiles | 34 | `a81ff13cee93054c852e8755e3f92a9733cf2dfb` | [#3122](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3122) | Source comparison passed; Clean user-authorized additional review; full local contract comparison supplies the requested proof |
| Attributes and favorites | 26 | `6e74296de9948a09b1103a98648f8a68efb3287c` | [#3123](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3123) | Source comparison passed; Clean; annotation-only nit |
| Project navigation and utilities | 53 | `e2b181c6656fadeb3de2580d6488ed9707b3360a` | [#3124](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3124) | Source comparison passed; Clean follow-up review; local contract comparison supplies the requested proof |
| Views, annotation and rendering | 60 | `fd3ce1a36da5896cc92e3fdb4cbc04387fbcfe35` | [closed #3125](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3125) | Source comparison passed; Closed by user; sharing/conditional redesign and unused-helper build failure remain unresolved |
| Geometry and analytical operations | 46 | `d41287e78a26ceee7c4f4845c8aa484266632ac6` | [#3126](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3126) | Source comparison passed; Clean follow-up review; local contract comparison supplies the requested proof |
| Database selector sharing | 2 names removed | `487b87cdde37014d836a040c0a14b408f2c59ec8` | [#3134](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3134) | Exactly two intentional name-removal findings; all command contracts preserved; clean Claude review |

Current validation base: `d0c60dc856d7a914d62d65db7873d1cb9970ecc3`.

The eight open drafts contain **253 new definitions** and intentionally remove two existing database variant names in #3134. Counts and source heads above reflect the latest review revisions. The two closed proposals are retained above as historical outcomes; their larger redesigns remain unresolved.

### Library parts and GDL

Original roots: `AvailableLibraryPart`, `ChangeLibraryPartOfElementsParameters`, `CreateLampsParameters`, `CreateLibraryPartResult`, `ElementLibraryPartTransformation`, `GetGDLDateResult`, `GetGDLParametersOfLibraryPartsParameters`, `GetGDLParametersOfLibraryPartsResult`, `GetLibraryPart2DPrimitivesResult`, `GetLibraryPartParameterValuesParameters`, `GetLibraryPartScriptsParameters`, `GetLibraryPartTypeDetailsResult`, `IsLibraryPartSubtypeOfResult`, `LibraryOfLibraryPart`, `LibraryPackage`, `LibraryPartData`, `LibraryPartDetails`, `LibraryPartParameterValueList`, `LibraryPartSections`, `PickLibraryPartParameters`, `PickLibraryPartSaveLocationParameters`, `UpdateLibraryPartSectionsParameters`.

Extract named object/enum/conditional contracts from those original paths and replace equivalent consumers with references. Source strings remain in the owning command C++ files and the shared definitions resource. General meanings are attached to definitions; caller-specific defaults/restrictions remain on the actual reference fields. Retire corresponding Temporary operations only when fetched released documentation supplies equivalent definitions and every producer/consumer reference. Preserve fields, requiredness, bounds, enum order, additional properties and union alternatives.

Affected commands: `GetLibPartTransformations`, `ChangeLibraryPartOfElements`, `CreateObjects`, `CreateLamps`, `GetLibraries`, `CreateLibraryParts`, `GetAvailableLibraryParts`, `GetLibraryPartSections`, `GetLibrariesOfLibParts`, `GetLibraryPartTypeDetails`, `IsLibraryPartSubtypeOf`, `GetGDLParametersOfLibraryParts`, `GetLibraryPartDetails`, `GetGDLDate`, `SetGDLDate`, `CreateLibraryPart`, `GetLibraryPartParameterValues`, `UpdateLibraryPartSections`, `GetLibraryPart2DPrimitives`, `GetLibraryPartScripts`, `GetLibraryPartFileInfo`, `PickLibraryPart`, `PickLibraryPartSaveLocation`.

Review revisions: Restore shared Object/Lamp schema builders and name only their shared GDL parameter item. Defer four library/GDL parameter candidates whose existing C++ fragments are shared with opening symbols. Retain the exact general descriptions for picker/save dialogs and created library parts; preserve caller restrictions separately. The actual HTML renderer merges both descriptions. Retain the original shared properties and required-only conditional branches in LibraryPartScriptsUpdate, LibraryPartIdentifier, LibraryPartIndexOrPath, LibraryPartNameOrIndex, LibraryToRemove, avoiding duplicated complete variant schemas.

Deferred after review: `GDLUserGlobal`, `GDLUserGlobalType`, `LibraryPartParametersUpdate`, `LibraryPartParameterUpdate`, `LibraryPartScriptDataWithScripts`, `LibraryPartScriptDataWithDeletions`, `LibraryPartIdentifierByIndex`, `LibraryPartIdentifierByName`, `LibraryPartIdentifierByUniqueId`, `LibraryPartLookupByIndex`, `LibraryPartLookupByPath`, `LibraryPartScriptsByName`, `LibraryPartScriptsByIndex`, `LibraryRemovalByName`, `LibraryRemovalByPath`. Their existing shared-helper/conditional schemas remain intact.

### Properties, IFC and element data

Original roots: `CheckPropertyValuesParameters`, `CheckPropertyValuesResult`, `ElementIFCClassificationReference`, `ElementIFCClassificationReferenceRemoval`, `ElementIFCClassificationReferenceUpdate`, `GetCategoryValuesOfDefaultsResult`, `GetClassificationItemVisibilityParameters`, `GetElementFieldDefinitionsResult`, `GetElementFieldsResult`, `GetElementUserDataResult`, `GetFieldsOfElementDefaultsResult`, `GetLinkedPropertyObjectsOfElementsParameters`, `GetPropertyDefinitionsOfElementComponentsResult`, `GetPropertyEditabilityResult`, `GetTypedPropertyValuesOfElementsResult`, `GetUserDataOfGroupsResult`, `PropertyDetails`, `SetCategoryValuesOfDefaultsParameters`, `SetElementFieldsParameters`, `SetElementUserDataParameters`, `SetFieldsOfElementDefaultsParameters`, `SetLinkedPropertyObjectsOfElementsParameters`, `StoreModulDataParameters`, `UserDataPair`.

Extract named object/enum/conditional contracts from those original paths and replace equivalent consumers with references. Source strings remain in the owning command C++ files and the shared definitions resource. General meanings are attached to definitions; caller-specific defaults/restrictions remain on the actual reference fields. Retire corresponding Temporary operations only when fetched released documentation supplies equivalent definitions and every producer/consumer reference. Preserve fields, requiredness, bounds, enum order, additional properties and union alternatives.

Affected commands: `ResolveNames`, `SetElementUserData`, `GetElementUserData`, `GetCategoryValuesOfDefaults`, `SetCategoryValuesOfDefaults`, `GetElementFieldDefinitions`, `GetElementFields`, `SetElementFields`, `GetFieldsOfElementDefaults`, `SetFieldsOfElementDefaults`, `GetLinkedPropertyObjectsOfElements`, `SetLinkedPropertyObjectsOfElements`, `GetUserDataOfGroups`, `SetUserDataOfGroups`, `GetAllProperties`, `SearchProperties`, `GetTypedPropertyValuesOfElements`, `GetPropertyDefinitionsOfElementComponents`, `CheckPropertyValues`, `GetPropertyEditability`, `GetClassificationItemVisibility`, `GetUserDataOfAttributes`, `SetUserDataOfAttributes`, `GetIFCClassificationReferencesOfElements`, `SetIFCClassificationReferencesOfElements`, `RemoveIFCClassificationReferencesOfElements`, `StoreModulData`.

Release-adoption aliases: `ClassificationVisibilityElement` → `ElementIdArrayItem`, `ClassificationVisibilityAttribute` → `AttributeIdArrayItem`.

Review revisions: Reuse ElementIdArrayItem and AttributeIdArrayItem instead of adding identical classification-visibility wrappers. Preserve tool-default field descriptions in ToolDefaultFieldValues, distinct from placed-element field values. Retain the original shared properties and required-only conditional branches in ElementPropertyValue, avoiding duplicated complete variant schemas.

Deferred after review: `ElementPropertyValueWithValue`, `ElementPropertyValueWithStatus`. Their existing shared-helper/conditional schemas remain intact.

### MEP preferences and routing

Original roots: `MEPAngleSet`, `MEPBranchPreferenceTable`, `MEPElbowPreferenceTable`, `MEPElementData`, `MEPFlexibleSegmentPolyline`, `MEPPreferenceRowKey`, `MEPPreferenceTableChange`, `MEPPreferenceTableContainer`, `MEPReferenceSet`, `MEPRoutingElementData`, `MEPRoutingParameters`, `MEPSystemGroupIdOrError`, `MEPTransitionPreferenceTable`, `MEPValuePreferenceTable`, `ModifyMEPPreferenceTablesParameters`, `ModifyMEPPreferenceTablesResult`, `RebuildMEPRoutingElementsParameters`, `RebuildMEPRoutingElementsResult`.

Extract named object/enum/conditional contracts from those original paths and replace equivalent consumers with references. Source strings remain in the owning command C++ files and the shared definitions resource. General meanings are attached to definitions; caller-specific defaults/restrictions remain on the actual reference fields. Retire corresponding Temporary operations only when fetched released documentation supplies equivalent definitions and every producer/consumer reference. Preserve fields, requiredness, bounds, enum order, additional properties and union alternatives.

Affected commands: `CreateMEPRoutingElements`, `CreateMEPElements`, `RebuildMEPRoutingElements`, `GetMEPPreferenceTables`, `ModifyMEPPreferenceTables`, `CreateMEPSystemGroups`, `CreateMEPFlexibleSegments`, `ModifyMEPElements`, `GetMEPRoutingParameters`, `GetMEPElementDetails`, `GetMEPPreferenceTableRows`, `SetMEPPreferenceTableRows`, `AddMEPPreferenceTableRows`, `DeleteMEPPreferenceTableRows`, `GetMEPPreferenceTableContainers`.

Review revisions: Preserve the routing-domain and includeFittingTables lookup hint on MEPTransitionDefaults.preferenceTableId.

### Openings and markers

Original roots: `ChangeMarkerDetails`, `FavoriteDefaults`, `GetMarkerParametersOfElementsResult`, `GetOpeningDefaultResult`, `GetOpeningDetailsResult`, `GetOpeningFloorPlanParametersResult`, `GetOpeningSymbolParametersResult`, `GetOpeningTransformationsResult`, `ModifyChangeMarkersParameters`, `SetMarkerParametersOfElementsParameters`, `SetOpeningDetailsParameters`, `SetOpeningFloorPlanParametersParameters`, `SetOpeningSymbolParametersParameters`.

Extract named object/enum/conditional contracts from those original paths and replace equivalent consumers with references. Source strings remain in the owning command C++ files and the shared definitions resource. General meanings are attached to definitions; caller-specific defaults/restrictions remain on the actual reference fields. Retire corresponding Temporary operations only when fetched released documentation supplies equivalent definitions and every producer/consumer reference. Preserve fields, requiredness, bounds, enum order, additional properties and union alternatives.

Affected commands: `GetDetailsOfElements`, `GetMarkerParametersOfElements`, `SetMarkerParametersOfElements`, `GetOpeningDefault`, `SetOpeningDefault`, `PlaceOpenings`, `GetOpeningFloorPlanParameters`, `SetOpeningFloorPlanParameters`, `GetOpeningSymbolParameters`, `SetOpeningSymbolParameters`, `GetOpeningDetails`, `SetOpeningDetails`, `GetOpeningTransformations`, `GetFavoriteSettings`, `GetFavoriteDefaults`, `ModifyChangeMarkers`.

### Building structures and profiles

Original roots: `AssemblySegmentLength`, `AssemblySegmentLengthModification`, `ColumnVeneer`, `CreateProfilesParameters`, `CreateShellsParameters`, `CreateSkylightsParameters`, `CurtainWallAccessoryDetails`, `CurtainWallJunctionDetails`, `CurtainWallPattern`, `ModifyCurtainWallFramesParameters`, `ModifyRoofsParameters`, `ModifyShellsParameters`, `ProfileAreaMethod`, `ProfileModifierAnchor`, `ProfileModifierEdge`, `RoofDetails`, `RoofEdgeTrim`, `RoofPivotEdgeChange`, `ShellDetails`, `SlabEdgeTrim`, `ZoneDetails`.

Extract named object/enum/conditional contracts from those original paths and replace equivalent consumers with references. Source strings remain in the owning command C++ files and the shared definitions resource. General meanings are attached to definitions; caller-specific defaults/restrictions remain on the actual reference fields. Retire corresponding Temporary operations only when fetched released documentation supplies equivalent definitions and every producer/consumer reference. Preserve fields, requiredness, bounds, enum order, additional properties and union alternatives.

Affected commands: `GetDetailsOfElements`, `GetRoofPlanes`, `CreateColumns`, `CreateBeams`, `CreateRoofs`, `CreateShells`, `CreateSkylights`, `ModifySkylights`, `CreateCurtainWalls`, `ModifyBeams`, `ModifySlabs`, `ModifyColumns`, `ModifyRoofs`, `ModifyShells`, `ModifyCurtainWalls`, `ModifyCurtainWallFrames`, `GetProfileValuesOfElements`, `CreateProfiles`, `GetProfiles`.

Release-adoption aliases: both `RoofCutBodyType` and `ShellCutBodyType` to `ShellBaseCutBodyType`; `MorphingRule` → `ShellMorphingRule`, `EdgeTrimType` → `EdgeTrimTypeUpdate`.

Review revisions: Restore the shared skylight field helper; both CreateSkylights and ModifySkylights use the named anchor/fix-mode enums through it. Restore the shared shell-base floor-plan/section fragment in ModifyRoofs and ModifyShells; retain the selected JSON leaf extractions. Use the neutral EdgeTrimTypeUpdate name for the contract shared by roof and shell updates. Retain the original shared properties and required-only conditional branches in RoofLevel, avoiding duplicated complete variant schemas.

Latest review fixes: restore the CreateProfiles adjacent raw-string split, with literal sizes **11,624 and 4,151 UTF-8 bytes** and byte-identical concatenated schema text. Restore the full roof-specific Perpendicular/custom-angle trim description. Both RoofDetails.cutBodyType and ShellDetails.cutBodyType now reference **ShellBaseCutBodyType**, reflecting the same `API_ShellBaseType::cutBodyType` field and `ShellBaseCutBodyTypeToString` implementation. Keep their distinct restrictions on references and their narrower write enums separate. The three unannotated veneer/profile enums preserve their original exact enum contracts.

Deferred after review: `RoofLevelWithLevelHeight`, `RoofLevelWithHeight`. Their existing shared-helper/conditional schemas remain intact.

### Attributes and favorites

Original roots: `ApplyFavoritesToElementsParameters`, `DeleteAndReplaceAttributesParameters`, `DeleteAndReplaceAttributesResult`, `FavoriteContents`, `FavoriteDetails`, `GetAttributeIndexesResult`, `GetMissingAttributesParameters`, `GetMissingAttributesResult`, `GetUnusedAttributesResult`, `ImportAttributesFromProjectResult`, `ModifyPensParameters`, `PickAttributeFolderParameters`, `ReindexAttributesParameters`, `ReindexAttributesResult`, `RenameAttributesParameters`.

Extract named object/enum/conditional contracts from those original paths and replace equivalent consumers with references. Source strings remain in the owning command C++ files and the shared definitions resource. General meanings are attached to definitions; caller-specific defaults/restrictions remain on the actual reference fields. Retire corresponding Temporary operations only when fetched released documentation supplies equivalent definitions and every producer/consumer reference. Preserve fields, requiredness, bounds, enum order, additional properties and union alternatives.

Affected commands: `GetFavoriteDetails`, `ApplyFavoritesToElements`, `GetFavoriteContents`, `GetAttributeIndexes`, `ImportAttributesFromProject`, `ReindexAttributes`, `DeleteAndReplaceAttributes`, `GetUnusedAttributes`, `GetMissingAttributes`, `ModifyPens`, `RenameAttributes`, `PickAttribute`, `PickAttributeFolder`.

### Project navigation and utilities

Original roots: `ActivateDesignOptionsInCombinationsParameters`, `AddOnViewpointDetails`, `AddOnViewpointModificationData`, `CanMoveElementsToDesignOptionsResult`, `CaptureElementStateParameters`, `CaptureElementStateResult`, `ChangeHotlinkNodesParameters`, `ChangeLayoutSubsetSettingsParameters`, `ChangeLayoutSubsetSettingsResult`, `CreateAddOnViewpointsResult`, `CreateElementSetsResult`, `CreateLayoutResult`, `CreateLayoutSubsetParameters`, `GetCommandsResult`, `GetDesignOptionCombinationOfViewsResult`, `GetElementSetDataResult`, `GetHotlinkDesignOptionTableDetailsResult`, `GetHotlinkDesignOptionTablesParameters`, `GetHotlinkDesignOptionTablesResult`, `GetLockableObjectSetStatusResult`, `GetRevisionIssuesResult`, `GetSchedulesResult`, `HotlinkSourceStatusResult`, `InputConstraint`, `InsertStoryParameters`, `ModifyRevisionIssuesParameters`, `MoveProjectInfoFieldsParameters`, `RenameDesignOptionCombinationsParameters`, `RenameDesignOptionSetsParameters`, `RenameDesignOptionsParameters`, `RenameProjectInfoFieldsParameters`, `ReorderDesignOptionSetsParameters`, `ReorderDesignOptionsInSetParameters`, `ResolveNamesParameters`, `ResolveNamesResult`, `SetHotlinkDesignOptionTablesParameters`, `ShowNotificationBubbleParameters`, `ShowNotificationBubbleResult`, `ShowScriptUIResult`, `UpdateHotlinksParameters`.

Extract named object/enum/conditional contracts from those original paths and replace equivalent consumers with references. Source strings remain in the owning command C++ files and the shared definitions resource. General meanings are attached to definitions; caller-specific defaults/restrictions remain on the actual reference fields. Retire corresponding Temporary operations only when fetched released documentation supplies equivalent definitions and every producer/consumer reference. Preserve fields, requiredness, bounds, enum order, additional properties and union alternatives.

Affected commands: `GetCommands`, `GetPointFromUser`, `GetElementFromUser`, `GetLineFromUser`, `GetArcFromUser`, `GetPolygonFromUser`, `ShowNotificationBubble`, `RenameProjectInfoFields`, `MoveProjectInfoFields`, `InsertStory`, `UpdateHotlinks`, `ChangeHotlinkNodes`, `BreakHotlinkNodes`, `DeleteHotlinkNodes`, `GetHotlinkSourceStatus`, `ResolveNames`, `CaptureElementState`, `GetElementChangesSince`, `ReleaseElementState`, `GetElementSetData`, `CreateElementSets`, `DeleteElementSets`, `GetLockableObjectSetStatus`, `CreateLayout`, `CreateLayoutSubset`, `GetLayoutSubsetSettings`, `ChangeLayoutSubsetSettings`, `GetSchedules`, `GetAddOnViewpointRoots`, `GetAddOnViewpointChildren`, `GetAddOnViewpoints`, `CreateAddOnViewpoints`, `ChangeAddOnViewpoints`, `GetRevisionIssues`, `ModifyRevisionIssues`, `ActivateDesignOptionsInCombinations`, `RenameDesignOptions`, `RenameDesignOptionSets`, `RenameDesignOptionCombinations`, `GetHotlinkDesignOptionTables`, `SetHotlinkDesignOptionTables`, `ReorderDesignOptionSets`, `ReorderDesignOptionsInSet`, `CanMoveElementsToDesignOptions`, `GetDesignOptionCombinationOfViews`, `GetHotlinkDesignOptionTableDetails`, `ShowScriptUI`.

Review revisions: Delete GetHotlinkNodesInputSchema after its final callers use the named hotlink-node contract. Use neutral viewpoint identifier wording in the wrapper shared by creation, lookup and readbacks.

### Views, annotation and rendering

Original roots: `ConvertImagesParameters`, `ConvertImagesResult`, `CoordinateWitnessPoint`, `CreateAssociativeDimensionsParameters`, `CreateGridElementsParameters`, `CreateLevelDimensionsParameters`, `CreateRadialDimensionsParameters`, `CreateTextsParameters`, `DimensionData`, `DimensionElevationMarker`, `DimensionMarker`, `DimensionTextPlacement`, `DimensionWitnessPointText`, `FindModelViewOptionParameters`, `Get3DProjectionSettingsResult`, `GetGraphicOverrideCombinationsResult`, `GetGraphicalOverrideRulesResult`, `GetGraphicalOverrideStyleOfElementsResult`, `GetGridElementsResult`, `GetModelViewOptionDetailsParameters`, `GetModelViewOptionDetailsResult`, `GetSunSettingsResult`, `InterpretAutoTextsParameters`, `InterpretAutoTextsResult`, `LineArrowhead`, `MeasureTextsParameters`, `PhotoRenderParameters`, `RadialDimensionDetails`, `RenovationStatusName`, `SaveCurrentWindowAsImageParameters`, `Set3DFilterAndCutSettingsParameters`, `Set3DProjectionSettingsParameters`, `SetActiveGraphicalOverrideCombinationParameters`, `SetActiveRenovationFilterParameters`, `SetGraphicOverrideRuleOrderParameters`, `SetGridSettingsParameters`, `SetPlaceSettingsResult`, `TextStyleDetails`, `ViewOptions`.

Extract named object/enum/conditional contracts from those original paths and replace equivalent consumers with references. Source strings remain in the owning command C++ files and the shared definitions resource. General meanings are attached to definitions; caller-specific defaults/restrictions remain on the actual reference fields. Retire corresponding Temporary operations only when fetched released documentation supplies equivalent definitions and every producer/consumer reference. Preserve fields, requiredness, bounds, enum order, additional properties and union alternatives.

Affected commands: `ConvertImages`, `InterpretAutoTexts`, `GetNoteAutotexts`, `PhotoRender`, `SaveCurrentWindowAsImage`, `GetRenovationStatusNames`, `SetPlaceSettings`, `GetSunSettings`, `GetDetailsOfElements`, `SetDetailsOfElements`, `CreateAssociativeDimensions`, `CreateAssociativeDimensionsOnSection`, `CreateWallThicknessDimensions`, `ModifyAssociativeDimensions`, `GetDimensionData`, `CreatePolylines`, `ModifyPolylines`, `CreateLineElements`, `CreateArcs`, `CreateSplines`, `GetGridElementDefaults`, `GetGridElements`, `CreateGridElements`, `CreateLabels`, `CreateTexts`, `CreateLevelDimensions`, `CreateRadialDimensions`, `ModifyLevelDimensions`, `ModifyTexts`, `ModifyLabels`, `MeasureTexts`, `GetGraphicOverrideCombinations`, `SetGraphicOverrideRuleOrder`, `FindModelViewOption`, `GetModelViewOptionDetails`, `GetViewOptions`, `SetViewOptions`, `SetActiveGraphicalOverrideCombination`, `SetActiveRenovationFilter`, `Get3DProjectionSettings`, `Set3DProjectionSettings`, `Set3DFilterAndCutSettings`, `SetGridSettings`, `GetGraphicalOverrideRules`, `GetGraphicalOverrideStyleOfElements`.

### Geometry and analytical operations

Original roots: `Body3D`, `ConvertAnalyticalLinksToNonShortestResult`, `CreateAnalyticalLoadsParameters`, `CreateSolidOperationsResult`, `DrawingPrimitive`, `ElementConvexPolygons`, `ElementQuantityDetails`, `ElementTextureCoordinates`, `GetAnalyticalMemberPartGeometriesResult`, `GetAnalyticalMemberTypesOfElementsResult`, `GetAnalyticalReleasesResult`, `GetBodyMaterialsOfElementsResult`, `GetCollisionsParameters`, `GetCutPolygonsOfElementsParameters`, `GetCutPolygonsOfElementsResult`, `GetElementConnectionsResult`, `GetHotspotsOfElementsResult`, `GetLCSOfAnalyticalMembersResult`, `GetMarqueeResult`, `GetSplineMaxDistancesParameters`, `GetSplineMaxDistancesResult`, `GetSurfaceTypesOfElementsResult`, `GetURLReferencesOfElementsResult`, `InteriorElevationDetails`, `Model3DCount`, `RecreateNotCarriedOver`, `SetInteriorElevationsDetailsParameters`, `SetSectionsAndElevationsDetailsParameters`, `SetURLReferencesOfElementsParameters`, `SplitElementsResult`, `UnitValueConversionData`, `UnmergeElementsParameters`.

Extract named object/enum/conditional contracts from those original paths and replace equivalent consumers with references. Source strings remain in the owning command C++ files and the shared definitions resource. General meanings are attached to definitions; caller-specific defaults/restrictions remain on the actual reference fields. Retire corresponding Temporary operations only when fetched released documentation supplies equivalent definitions and every producer/consumer reference. Preserve fields, requiredness, bounds, enum order, additional properties and union alternatives.

Affected commands: `ConvertUnitValues`, `GetMarquee`, `GetDetailsOfElements`, `Get3DGeometryOfElements`, `GetElementConnections`, `GetBodyMaterialsOfElements`, `GetCutPolygonsOfElements`, `GetQuantitiesOfElements`, `TriangulatePolygonsOfElements`, `GetTextureCoordinates`, `GetSurfaceTypesOfElements`, `Get3DModelCounts`, `GetDrawingPrimitivesOfElements`, `GetStoryControlPrimitives`, `GetShapePrimitivesOfElements`, `GetCollisions`, `SplitElements`, `GetURLReferencesOfElements`, `SetURLReferencesOfElements`, `GetHotspotsOfElements`, `RecreateCurtainWalls`, `RecreateRailings`, `RecreateStairs`, `RecreateWindows`, `RecreateDoors`, `RecreateSkylights`, `RecreateZones`, `RecreateAngleDimensions`, `GetSplineMaxDistances`, `SetSectionsAndElevationsDetails`, `SetInteriorElevationsDetails`, `GetAnalyticalMemberTypesOfElements`, `GetAnalyticalReleases`, `GetLCSOfAnalyticalMembers`, `GetAnalyticalMemberPartGeometries`, `ConvertAnalyticalLinksToNonShortest`, `CreateAnalyticalLoads`, `CreateSolidOperations`, `UnmergeElements`.

Review revisions: Retain the original shared properties and required-only conditional branches in Hole2D, ElementFromAnalyticalMemberData, avoiding duplicated complete variant schemas.

Deferred after review: `Hole2DWithOutline`, `Hole2DWithLegacyCoordinates`, `ElementFromCurveMemberData`, `ElementFromSurfaceMemberData`, `ElementFromSegmentedSurfaceMembersData`. Their existing shared-helper/conditional schemas remain intact.

## Skipped and separate work

- **Stair inputs and railings:** 42 definitions at local head `407d251dce231050a0ad30d35a1ef7471b570891`, branch `schema/refinements-2.0.1-stairs-railings`. Its original-base comparison passed, but #3113 changed `ModifyRailings/railingsWithDetails/items/segments/items/pattern/panel` before publication. The user requested skipping problematic batches. This branch is not published and does not claim to include the new panel `symbolId` contract.
- **3D Document settings:** four candidates (`Document3DSettings`, `Document3DFilterAndCutSettings`, `Document3DFilterMode`, `Document3DProjectionSetting`) and their six operations are deferred within the views topic. Evaluating the original dynamic getters on Archicad 25–30 found different AC25 settings. The three affected getters are left unchanged; no newest-version schema is substituted for AC25.
- The seven object-type acceptance corrections and the FavoriteContents classification-shape question remain separate, unresolved source review work. No acceptance correction/tightening is intentionally included.
- **Opening proposal #3121:** closed by the user without merging. Shared change-marker fields, the three floor-plan contracts and generic GDL parameter records still require redesign.
- **Views proposal #3125:** closed by the user without merging. Shared dimension/grid helpers and conditional record extraction still need redesign. Mac CI diagnosed the unused `GridElementDetailsSchema` variable under warnings-as-errors; no fix is applied to that closed branch.
- **Structures draft #3122:** resumed on explicit user instruction. The earlier literal-overflow suspicion was disproved (15,775 bytes and passing Windows builds); the original split is restored anyway. The actionable sharing/annotation findings are addressed in the additive commit above, with fresh validation and another explicitly authorized review.

## Permanent client union naming decision

On 2026-11-28 the user explicitly reclassified all 16 required-only union naming operations (34 public variant names) as **Permanent** MultiConn policy. Tapir retains shared properties with required-only selectors; the client gives those alternatives stable Python names. These operations are no longer upstream extraction or routine retirement candidates. Genuinely distinct inline branch extractions remain Temporary. The executable inventory lives in `apply_permanent_variant_patches` in the [patch source](../../../shared/schema_patching.py); both skills and the [active queue](../../schema-patch-tracking.md) reflect this decision.

The Permanent variant stage follows Temporary producers, including TextMeasurementData and LibraryPartScriptsUpdate. Graphical-override identity sharing now updates the common input field once before the variants inherit it. The expanded active inventory is 128 Permanent, 704 Temporary and seven Breaking source-review operations. Comparing the complete released-input transformation before and after this reclassification gives identical 3,323-definition patched schemas, including nested field order; 36 focused patch-helper tests pass. No generated model, release pin, alias or upstream PR is changed by this policy decision. Earlier deferred required-only member lists in this report record the source review history and are superseded for future planning by this classification.

## Database selector restoration and Permanent compatibility patch

At the user's explicit request, [draft #3134](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3134) reverses the database-selector part of merged #1557. Base `d0c60dc856d7a914d62d65db7873d1cb9970ecc3`; source head `487b87cdde37014d836a040c0a14b408f2c59ec8`, branch `schema/refinements-2.0.1-database-selector`. Only CommonSchemaDefinitions.json changes. `DatabaseIdAndWindowType` again owns one property set for windowType, databaseId and storyIndex, closed to additional properties, with the original required-only `anyOf`. Either selector or both remain allowed. `ChangeWindow` reaches it through NavigatorItemIdOrDatabaseIdAndWindowType and already uses CommonSchema::Used.

The two published names DatabaseByWindowType and DatabaseById are intentionally removed. This is a generated schema/type API change for other consumers, with no command acceptance or execution change. The unmodified full skill comparison exits 1 with exactly `/definitions/DatabaseById: missing from merge` and `/definitions/DatabaseByWindowType: missing from merge`; it reports no other difference across 832 commands and all retained definitions. The strict upstream schema-refinement merge workflow also rejects those removals; no bypass or merge action is attempted. The PR documents this deliberate maintainer decision. Ten independent Draft-4 selector cases agree before/after, including both/neither selectors, invalid fields and closed-object behavior. The actual renderer handles all 1,550 non-null command schemas with no definition mutation.

The companion Permanent patch directly calls `name_required_variants` on DatabaseIdAndWindowType, then retains the two existing public descriptions. On 2026-11-30 the user clarified that the next generator run targets Tapir 2.0.2, which already includes #3134. The obsolete older-source compatibility function and its dedicated tests were removed. The patch was checked against the actual 2.0.2 tagged database selector; isolating that input change preserves all existing client model definitions and descriptions. The 36 generic patch-helper tests and lint/format checks pass. No generation, release-pin update or client commit is performed by this simplification. Inventory remains 129 Permanent (112 item operations and 17 required-only naming operations), 704 Temporary and seven Breaking source-review operations at the pre-adoption baseline.

Claude review [run](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/46183747252) completed successfully with a [clean verdict](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3134#issuecomment-7244928267) at the exact published head. No inline threads remain. The review confirms payload equivalence and leaves the deliberate public-name removal to the maintainer. The PR remains draft. Native CI has 14 pending checks and no failures at the final snapshot.

## Compatibility and validation limits

The released unpatched and patched 2.0.1 schemas are comparison inputs, not snapshots of main. Current source already differs from the client in a few places: `ElementFieldDefinition.readOnlyReason`; opening background pen minimum -1; source Draft-4 `minimum` plus boolean `exclusiveMinimum` versus the converted released representation; and the seven intentionally excluded object-type corrections. These pre-existing differences are preserved, rather than presented as changes introduced here.

All committed proposals use the skill's full structural comparison on a synthetic merge with the fetched baseline. The baseline is cached from current source generation at the exact pinned revision. The revision's own generator grammar/interpreter is used; a scratch wrapper indexes candidate function matches using the same regex and caches deterministic lookups. Its output was checked equal to the original generator's complete baseline output. Definitions resolve without duplicate JSON keys or new collisions, and affected command constructors (including inherited constructors) have `CommonSchema::Used`.

The actual documentation renderer checks all 1550 non-null command schemas and caller descriptions without mutating shared definitions. The initial 38 replaced dynamic getters were evaluated on every supported Archicad version (25–30), after excluding the three version-dependent 3D Document getters. `git diff --check` passes. No local SDK builds or live Archicad tests were run; native build CI and Claude results are reported separately.

## Joint integration

Current pinned base `d0c60dc856d7a914d62d65db7873d1cb9970ecc3`; all **28 pairs** of the eight open proposals pass in both orders (56 orderings), with no merge failures. Merge order: library → properties → mep → structures → attributes → project → geometry → database-selector. Exact tested heads are recorded in the publication table above; closed #3121/#3125 are excluded.

Synthetic combined head `16cac2199e12bd38ba656a99e0e275f46b18c937`, tree `b2b8ab737ef9800109a44f8a037c9e377707e188`. Duplicate-key parsing and exact comparison with the expected union preserve all **1,498 definitions** (1,247 original plus 253 added minus two intentionally removed) and all 832 commands. The unmodified full skill comparison reports exactly the same two intended name removals, with no command or retained-definition differences. The actual renderer handles all 1,550 non-null command schemas and preserves 1,697 caller descriptions without mutating definitions. #3122's separate zero-difference comparison, common-schema access and renderer proof remain valid at its unchanged head; its 19 retained description pairs are listed below.

Historical validation: the preceding seven-topic set passed with zero differences before the requested database restoration. Before the two closures and latest #3122 fix, all 36 nine-topic pairs passed both orders against `a156f21f6c0093d6d7437e08f87f32b309df4ca8`, with combined head `c7da0b64fcb8a3a038cffd337044224eda90084c`.

## Claude review evidence

Checkpoint reached for **8 drafts**, covering **253 new definitions and two deliberate database-name removals**. The eight open PRs stay draft; #3134 has a clean first review and deliberately has two schema-name removal findings; no readiness change or merge action is authorized or performed. The additional #3122 review was explicitly authorized by the user after its earlier follow-up. Result at the latest head: Clean user-authorized additional review; full local contract comparison supplies the requested proof.

- Library parts and GDL: current head `1c7219935abf7414f7b7915172152c20ac275f62`; [review run](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/46162457050); [initial run](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/46159815389); result applies to `1c7219935abf7414f7b7915172152c20ac275f62`; Clean follow-up review; nonblocking nits only.
  [Summary and findings](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3118#issuecomment-7241883662).
- Properties, IFC and element data: current head `e2a0a3a47c1c505db4081b39930ba89cd17ecec5`; [review run](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/46162461539); [initial run](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/46159818305); result applies to `e2a0a3a47c1c505db4081b39930ba89cd17ecec5`; Clean follow-up review; nonblocking nits only.
  [Summary and findings](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3119#issuecomment-7242039807).
- MEP preferences and routing: current head `52335bb43c4cdf906893c91ebae948ff64cb0985`; [review run](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/46162465478); [initial run](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/46159821050); result applies to `52335bb43c4cdf906893c91ebae948ff64cb0985`; Clean follow-up review; nonblocking nits only.
  [Summary and findings](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3120#issuecomment-7242052483).
- Openings and markers: current head `5359e6cd48f42fc07260e22b9f11ea850a761d41`; [review run](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/46159824000); result applies to `5359e6cd48f42fc07260e22b9f11ea850a761d41`; Skipped: three sharing issues need a separate source-design decision.
  [Summary and findings](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3121#issuecomment-7241569764).
- Building structures and profiles: current head `a81ff13cee93054c852e8755e3f92a9733cf2dfb`; [latest user-authorized review run](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/46180959215); Clean user-authorized additional review; full local contract comparison supplies the requested proof. Earlier blocking review [summary](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3122#issuecomment-7242077641) applies to `754d06a495df204f18a1c40a60a5808dc688d254` and is superseded by the completed clean review at the new head.
  [Latest summary and findings](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3122#issuecomment-7244529746).
- Attributes and favorites: current head `6e74296de9948a09b1103a98648f8a68efb3287c`; [review run](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/46159886784); result applies to `6e74296de9948a09b1103a98648f8a68efb3287c`; Clean; annotation-only nit.
  [Summary and findings](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3123#issuecomment-7241598917).
- Project navigation and utilities: current head `e2b181c6656fadeb3de2580d6488ed9707b3360a`; [review run](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/46162473253); [initial run](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/46159889647); result applies to `e2b181c6656fadeb3de2580d6488ed9707b3360a`; Clean follow-up review; local contract comparison supplies the requested proof.
  [Summary and findings](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3124#issuecomment-7242089755).
- Views, annotation and rendering: current head `fd3ce1a36da5896cc92e3fdb4cbc04387fbcfe35`; [review run](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/46159892787); result applies to `fd3ce1a36da5896cc92e3fdb4cbc04387fbcfe35`; Skipped: shared-helper and conditional-schema design needs broader revision.
  [Summary and findings](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3125#issuecomment-7241640474).
- Geometry and analytical operations: current head `d41287e78a26ceee7c4f4845c8aa484266632ac6`; [review run](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/46162477704); [initial run](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/46159896076); result applies to `d41287e78a26ceee7c4f4845c8aa484266632ac6`; Clean follow-up review; local contract comparison supplies the requested proof.
  [Summary and findings](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3126#issuecomment-7242116568).

Native CI snapshot (separate from local contract checks and Claude; older topic entries retain their initial snapshot, while #3122 is refreshed for this follow-up):

- Library parts and GDL: 0 failed checks; 4 pending, at `1c7219935abf7414f7b7915172152c20ac275f62`.
- Properties, IFC and element data: 0 failed checks; 10 pending, at `e2a0a3a47c1c505db4081b39930ba89cd17ecec5`.
- MEP preferences and routing: 0 failed checks; 8 pending, at `52335bb43c4cdf906893c91ebae948ff64cb0985`.
- Openings and markers: 0 failed checks; 3 pending, at `5359e6cd48f42fc07260e22b9f11ea850a761d41`.
- Building structures and profiles: 0 failed checks; 9 pending, at `a81ff13cee93054c852e8755e3f92a9733cf2dfb`.
- Attributes and favorites: 0 failed checks; 1 pending, at `6e74296de9948a09b1103a98648f8a68efb3287c`.
- Project navigation and utilities: 0 failed checks; 9 pending, at `e2b181c6656fadeb3de2580d6488ed9707b3360a`.
- Views, annotation and rendering: 3 failed checks; 3 pending, at `fd3ce1a36da5896cc92e3fdb4cbc04387fbcfe35`. Failures: build_mac (25, https://github.com/GRAPHISOFT/archicad-api-devkit/releases/download/25.3002/API.De..., build_mac (29, https://github.com/GRAPHISOFT/archicad-api-devkit/releases/download/29.3000/API.De..., build_mac (30, https://github.com/GRAPHISOFT/archicad-api-devkit/releases/download/30.3000/API.De....
- Geometry and analytical operations: 0 failed checks; 5 pending, at `d41287e78a26ceee7c4f4845c8aa484266632ac6`.

## Retained reference and definition descriptions

### Library parts and GDL

- `/definitions/LibraryPartTransformation/properties/location` → `Coordinate2D`
  - Reference: "The location of the referenced library part on the floor plan."
  - Definition: "2D coordinate."
- `/definitions/LibraryPart2DPrimitive/properties/begCoordinate` → `Coordinate2D`
  - Reference: "The start point of a Line."
  - Definition: "2D coordinate."
- `/definitions/LibraryPart2DPrimitive/properties/endCoordinate` → `Coordinate2D`
  - Reference: "The end point of a Line."
  - Definition: "2D coordinate."
- `/definitions/LibraryPart2DPrimitive/properties/origin` → `Coordinate2D`
  - Reference: "The center of an Arc."
  - Definition: "2D coordinate."
- `/definitions/LibraryPartScriptQueryByElement/properties/elementId` → `ElementId`
  - Reference: "An object, lamp, window, door, skylight, zone or curtain wall frame, panel, junction or accessory; the library part it is placed from is read."
  - Definition: "The identifier of an element."
- `/definitions/LibraryPartTypeDetails/properties/creatorElementType` → `ElementType`
  - Reference: "The type of the element the library part is placed as (its creator tool). Missing when Archicad does not report one."
  - Definition: "The type of an element."
- `/definitions/LibraryPartDetails/properties/gsmObject/properties/scripts` → `LibraryPartObjectScriptAvailability`
  - Reference: "Only when includeScripts is true. A script is omitted when the library part has none or it cannot be read, e.g. without the right password."
  - Definition: "The availability of the scripts of a library part."
- `/commands/SetGDLDate/input/properties/date` → `GDLDate`
  - Reference: "The date GDL scripts should see, in the format GetGDLDate returns."
  - Definition: "The date GDL scripts see."
- `/commands/CreateLibraryPart/response/properties/libraryPart` → `CreatedLibraryPart`
  - Reference: "Left out when it is not loaded."
  - Definition: "The new library part, in the same form as in GetAvailableLibraryParts."
- `/commands/PickLibraryPart/input/properties/elementType` → `LibraryPartPickerElementType`
  - Reference: "Without a subtypeUnID the dialog lists the library parts of that tool. Object by default."
  - Definition: "Whose settings dialog to open: the Object, Lamp, Window or Door tool's."
- `/commands/PickLibraryPartSaveLocation/input/properties/libraryPartType` → `LibraryPartSaveLocationType`
  - Reference: "Default: Object."
  - Definition: "Which Save Library Part dialog to open."

### Properties, IFC and element data

- `/definitions/GroupUserData/properties/pairs` → `UserDataPairs`
  - Reference: "The key-value pairs of the user data, decoded from data. Only present when dataVersion is 1, the layout SetUserDataOfGroups writes."
  - Definition: "Key-value pairs stored in user data."
- `/definitions/DefaultCategoryValue/properties/categoryValueId` → `ElementCategoryValueId`
  - Reference: "Left out when the default has no value in this category."
  - Definition: "The identifier of a value of an element category."
- `/definitions/ClassificationVisibilityToolDefault/properties/elementType` → `ElementType`
  - Reference: "The tool default of this element type is checked."
  - Definition: "The type of an element."
- `/definitions/PropertyObjectToolDefault/properties/elementType` → `ElementType`
  - Reference: "Read the links of the element defaults of this type instead of an element."
  - Definition: "The type of an element."
- `/definitions/LinkedPropertyObjectsByToolDefault/properties/elementType` → `ElementType`
  - Reference: "Set the links of the element defaults of this type instead of an element."
  - Definition: "The type of an element."
- `/definitions/DefaultCategoryValueData/properties/categoryValueId` → `ElementCategoryValueId`
  - Reference: "A value of the category given by type, as GetElementCategories lists them."
  - Definition: "The identifier of a value of an element category."

### MEP preferences and routing

- `/definitions/MEPTransitionDefaults/properties/preferenceTableId` → `Guid`
  - Reference: "A transition preference table of the routing domain, as returned by GetMEPPreferenceTables with includeFittingTables."
  - Definition: "A Globally Unique Identifier (or Universally Unique Identifier) in its string representation as defined in RFC 4122."
- `/definitions/MEPElbowDefaults/properties/preferenceTableId` → `Guid`
  - Reference: "The guid of an elbow preference table of the domain (see GetMEPPreferenceTables with includeFittingTables)."
  - Definition: "A Globally Unique Identifier (or Universally Unique Identifier) in its string representation as defined in RFC 4122."
- `/definitions/MEPFlexibleSegmentPolylinePart/properties/begin` → `Coordinate3D`
  - Reference: "The beginning of a line part."
  - Definition: "3D coordinate."
- `/definitions/MEPFlexibleSegmentPolylinePart/properties/end` → `Coordinate3D`
  - Reference: "The end of a line part."
  - Definition: "3D coordinate."
- `/definitions/MEPRoutingElementRebuildData/properties/routingElementId` → `ElementId`
  - Reference: "The routing element (duct, pipe or cable carrier route) to rebuild."
  - Definition: "The identifier of an element."
- `/definitions/RebuiltMEPRoutingElement/properties/elementId` → `ElementId`
  - Reference: "The rebuilt route: its old guid when Archicad let it keep it, else a new one."
  - Definition: "The identifier of an element."
- `/definitions/MEPRoutingRebuildGuidMapItem/properties/oldGuid` → `Guid`
  - Reference: "The guid of the part of the old route. Left out for a new part without an old counterpart."
  - Definition: "A Globally Unique Identifier (or Universally Unique Identifier) in its string representation as defined in RFC 4122."
- `/definitions/MEPRoutingRebuildGuidMapItem/properties/newGuid` → `Guid`
  - Reference: "The guid of the part of the rebuilt route. Left out for an old part without a new counterpart."
  - Definition: "A Globally Unique Identifier (or Universally Unique Identifier) in its string representation as defined in RFC 4122."
- `/commands/GetMEPPreferenceTableRows/response/properties/sizes` → `MEPPreferenceTableSizes`
  - Reference: "Archicad 27 only: the number of rows of each shape."
  - Definition: "The number of rows of each shape."

### Openings and markers

- `/definitions/OpeningModificationData/properties/parentElementId` → `ElementId`
  - Reference: "The new element the opening belongs to."
  - Definition: "The identifier of an element."
- `/definitions/OpeningDetails/properties/parentElementId` → `ElementId`
  - Reference: "The element the opening was placed in. Left out when the opening has none."
  - Definition: "The identifier of an element."
- `/definitions/OpeningTransformation/properties/origin` → `Coordinate3D`
  - Reference: "The origin of the opening's local coordinate system in world coordinates, from localToGlobal. For an Opening element this is its anchor point."
  - Definition: "3D coordinate."
- `/definitions/OpeningTransformation/properties/xAxis` → `Coordinate3D`
  - Reference: "The local X axis in world coordinates, from localToGlobal."
  - Definition: "3D coordinate."
- `/definitions/OpeningTransformation/properties/yAxis` → `Coordinate3D`
  - Reference: "The local Y axis in world coordinates, from localToGlobal."
  - Definition: "3D coordinate."
- `/definitions/OpeningTransformation/properties/zAxis` → `Coordinate3D`
  - Reference: "The local Z axis in world coordinates, from localToGlobal. For an Opening element it is X × Y, which points against its extrusion direction."
  - Definition: "3D coordinate."
- `/definitions/OpeningGeometry/properties/anchorPoint` → `Coordinate3D`
  - Reference: "The anchor point of the opening in world coordinates."
  - Definition: "3D coordinate."
- `/definitions/OpeningGeometry/properties/extrusionDirection` → `Coordinate3D`
  - Reference: "The direction the opening is extruded in."
  - Definition: "3D coordinate."
- `/definitions/OpeningGeometry/properties/xAxis` → `Coordinate3D`
  - Reference: "The X axis of the plane of the opening's polygon."
  - Definition: "3D coordinate."
- `/definitions/OpeningGeometry/properties/yAxis` → `Coordinate3D`
  - Reference: "The Y axis of the plane of the opening's polygon."
  - Definition: "3D coordinate."
- `/definitions/OpeningExtrusionParameters/properties/extrusionSurfaceId` → `AttributeId`
  - Reference: "The surface of the extrusion faces. Only given when it is overridden."
  - Definition: "The identifier of an attribute."
- `/definitions/OpeningExtrusionParameters/properties/endSurfaceId` → `AttributeId`
  - Reference: "The surface of the end faces. Only given when it is overridden."
  - Definition: "The identifier of an attribute."
- `/definitions/OpeningExtrusionParametersUpdate/properties/linkedStatus` → `OpeningLinkedStatus`
  - Reference: "Whether the opening's width and height are linked. While they are linked, giving both width and height makes a square of the height; give NotLinked with them to get a different width and height."
  - Definition: "Whether the opening's width and height are linked. Left out when Archicad gives none."
- `/definitions/OpeningExtrusionParametersUpdate/properties/extrusionSurfaceId` → `AttributeId`
  - Reference: "The surface of the extrusion faces. Only used when the surface is overridden."
  - Definition: "The identifier of an attribute."
- `/definitions/OpeningExtrusionParametersUpdate/properties/endSurfaceId` → `AttributeId`
  - Reference: "The surface of the end faces. Only used when the surface is overridden."
  - Definition: "The identifier of an attribute."
- `/definitions/OpeningDefaultFloorPlanParameters/properties/referenceAxisLineTypeId` → `AttributeId`
  - Reference: "The line type of the reference axis."
  - Definition: "The identifier of an attribute."
- `/definitions/OpeningDefaultFloorPlanParameters/properties/coverFillId` → `AttributeId`
  - Reference: "The fill of the cover fills."
  - Definition: "The identifier of an attribute."
- `/definitions/OpeningDefaultFloorPlanParameters/properties/coverFillTransformation` → `CoverFillTransformation`
  - Reference: "The orientation and distortion of the cover fill. Left out when Archicad gives none."
  - Definition: "Orientation and distortion parameters of a cover fill."
- `/definitions/OpeningDefaultFloorPlanParameters/properties/cutSymbolLibPartId` → `Guid`
  - Reference: "The id of the library part drawn as the symbol of the cut opening. Left out when the opening has no cut symbol."
  - Definition: "A Globally Unique Identifier (or Universally Unique Identifier) in its string representation as defined in RFC 4122."
- `/definitions/OpeningDefaultFloorPlanParameters/properties/unCutSymbolLibPartId` → `Guid`
  - Reference: "The id of the library part drawn as the symbol of the uncut opening. Left out when the opening has no uncut symbol."
  - Definition: "A Globally Unique Identifier (or Universally Unique Identifier) in its string representation as defined in RFC 4122."
- `/definitions/OpeningFloorPlanParameters/properties/referenceAxisLineTypeId` → `AttributeId`
  - Reference: "The line type of the reference axis."
  - Definition: "The identifier of an attribute."
- `/definitions/OpeningFloorPlanParameters/properties/coverFillId` → `AttributeId`
  - Reference: "The fill of the cover fills."
  - Definition: "The identifier of an attribute."
- `/definitions/OpeningFloorPlanParameters/properties/coverFillTransformation` → `CoverFillTransformation`
  - Reference: "The orientation and distortion of the cover fill. Left out when Archicad gives none."
  - Definition: "Orientation and distortion parameters of a cover fill."
- `/definitions/OpeningFloorPlanParameters/properties/cutSymbolLibPartId` → `Guid`
  - Reference: "The id of the library part drawn as the symbol of the cut opening. Left out when the opening has no cut symbol."
  - Definition: "A Globally Unique Identifier (or Universally Unique Identifier) in its string representation as defined in RFC 4122."
- `/definitions/OpeningFloorPlanParameters/properties/unCutSymbolLibPartId` → `Guid`
  - Reference: "The id of the library part drawn as the symbol of the uncut opening. Left out when the opening has no uncut symbol."
  - Definition: "A Globally Unique Identifier (or Universally Unique Identifier) in its string representation as defined in RFC 4122."
- `/definitions/OpeningFloorPlanParametersUpdate/properties/referenceAxisLineTypeId` → `AttributeId`
  - Reference: "The line type of the reference axis."
  - Definition: "The identifier of an attribute."
- `/definitions/OpeningFloorPlanParametersUpdate/properties/coverFillId` → `AttributeId`
  - Reference: "The fill of the cover fills."
  - Definition: "The identifier of an attribute."
- `/definitions/OpeningFloorPlanParametersUpdate/properties/coverFillTransformation` → `CoverFillTransformation`
  - Reference: "The orientation and distortion of the cover fill. Left out when Archicad gives none."
  - Definition: "Orientation and distortion parameters of a cover fill."
- `/definitions/OpeningFloorPlanParametersUpdate/properties/cutSymbolLibPartId` → `Guid`
  - Reference: "The id of the library part drawn as the symbol of the cut opening. Left out when the opening has no cut symbol."
  - Definition: "A Globally Unique Identifier (or Universally Unique Identifier) in its string representation as defined in RFC 4122."
- `/definitions/OpeningFloorPlanParametersUpdate/properties/unCutSymbolLibPartId` → `Guid`
  - Reference: "The id of the library part drawn as the symbol of the uncut opening. Left out when the opening has no uncut symbol."
  - Definition: "A Globally Unique Identifier (or Universally Unique Identifier) in its string representation as defined in RFC 4122."
- `/definitions/FavoriteSettings/properties/marker` → `MarkerParametersOfElement`
  - Reference: "The marker stored with a Window or Door Favorite. Absent when the Favorite has no marker - that is not an error."
  - Definition: "The marker parameters returned for one element."
- `/commands/SetOpeningDefault/input/properties/floorPlanParameters` → `OpeningFloorPlanParametersUpdate`
  - Reference: "The floor plan settings to change, with the names GetOpeningDefault returns. The ones left out are not changed."
  - Definition: "The floor plan parameters to change, with the names GetOpeningFloorPlanParameters returns. The ones left out are not changed."
- `/commands/PlaceOpenings/input/properties/openingsData/items/properties/floorPlanParameters` → `OpeningFloorPlanParametersUpdate`
  - Reference: "The floor plan settings to change, with the names GetOpeningDefault returns. The ones left out are not changed."
  - Definition: "The floor plan parameters to change, with the names GetOpeningFloorPlanParameters returns. The ones left out are not changed."

### Building structures and profiles

- `/definitions/ShellEdgeTrim/properties/trimType` → `EdgeTrimTypeUpdate`
  - Reference: "Vertical, Perpendicular or Horizontal to the shell, or at 'angle' (CustomAngle)."
  - Definition: "The trim direction of a roof or shell edge: Vertical, Perpendicular to its plane, Horizontal, or at angle (CustomAngle)."
- `/definitions/RoofPivotEdgeLevel/properties/topMaterialId` → `AttributeId`
  - Reference: "The plane's own top surface (Custom Plane Settings). Omitted when it names no surface."
  - Definition: "The identifier of an attribute."
- `/definitions/RoofPivotEdgeLevel/properties/bottomMaterialId` → `AttributeId`
  - Reference: "The plane's own bottom surface (Custom Plane Settings). Omitted when it names no surface."
  - Definition: "The identifier of an attribute."
- `/definitions/RoofPivotEdgeLevel/properties/coverFillId` → `AttributeId`
  - Reference: "The plane's own cover fill (Custom Plane Settings). Omitted when it names no fill."
  - Definition: "The identifier of an attribute."
- `/definitions/RoofPivotEdgeLevelUpdate/properties/topMaterialId` → `AttributeId`
  - Reference: "The plane's own top surface (Custom Plane Settings). The roof is read back after the change, and the item fails if Archicad did not apply it (CreateRoofs then does not create the roof)."
  - Definition: "The identifier of an attribute."
- `/definitions/RoofPivotEdgeLevelUpdate/properties/bottomMaterialId` → `AttributeId`
  - Reference: "The plane's own bottom surface (Custom Plane Settings). Read back like topMaterialId."
  - Definition: "The identifier of an attribute."
- `/definitions/RoofPivotEdgeLevelUpdate/properties/coverFillId` → `AttributeId`
  - Reference: "The plane's own cover fill (Custom Plane Settings). Read back like topMaterialId."
  - Definition: "The identifier of an attribute."
- `/definitions/ProfileModifierCreationData/properties/begin` → `ProfileModifierAnchor`
  - Reference: "The anchor the modifier's dimension starts at, usually a Fixed point or a Vertex that does not move."
  - Definition: "One end of an offset modifier's dimension. Fixed: a point (position). Vertex: a vertex of a skin (skinId, vertexIndex: a position in GetProfiles' skins[].outlineCoords, 1 or more). Edge: an edge of a skin (skinId, edgeIndex, as in ProfileModifierEdge), measured perpendicular to it. The other types follow the profile's bounding box corners or stretch zone limits and need nothing else."
- `/definitions/ProfileModifierCreationData/properties/end` → `ProfileModifierAnchor`
  - Reference: "The anchor the modifier's dimension ends at, usually an Edge anchor on one of the moved edges."
  - Definition: "One end of an offset modifier's dimension. Fixed: a point (position). Vertex: a vertex of a skin (skinId, vertexIndex: a position in GetProfiles' skins[].outlineCoords, 1 or more). Edge: an edge of a skin (skinId, edgeIndex, as in ProfileModifierEdge), measured perpendicular to it. The other types follow the profile's bounding box corners or stretch zone limits and need nothing else."
- `/definitions/ProfileStretchZonesData/properties/horizontal` → `ProfileStretchZone`
  - Reference: "The horizontal stretch zone (width): the x range of the profile that stretches when the element's width differs from the profile's."
  - Definition: "One stretch zone of a profile: the range between min and max is the part of the profile that stretches."
- `/definitions/ProfileStretchZonesData/properties/vertical` → `ProfileStretchZone`
  - Reference: "The vertical stretch zone (height): the y range of the profile that stretches when the element's height differs from the profile's."
  - Definition: "One stretch zone of a profile: the range between min and max is the part of the profile that stretches."
- `/definitions/RoofDetails/properties/cutBodyType` → `ShellBaseCutBodyType`
  - Reference: "A roof uses ContoursDown or PivotLinesDown; ModifyRoofs sets these values."
  - Definition: "How a roof or shell body is extended for connections with other elements (API_ShellBaseType::cutBodyType, the Trimming Body on the Model panel)."
- `/definitions/RoofDetails/properties/segmentType` → `RoofSegmentType`
  - Reference: "Multi-plane: how the curved edges of the pivot polygon are resolved into planes. SegmentsByCircle cuts a whole circle into segmentsByCircle segments and uses as many as the arc covers; SegmentsByArc cuts each arc into segmentsByArc segments."
  - Definition: "Multi-plane roofs only: how the curved edges of the pivot polygon (polygonArcs) are resolved into planes, as GetDetailsOfElements reports it. SegmentsByCircle cuts a whole circle into segmentsByCircle segments and uses as many as the arc covers; SegmentsByArc cuts each arc into segmentsByArc segments. Written to the roof and to every edge of its pivot polygon; the roof is read back and the item fails when Archicad did not apply it. Cannot be combined with contourPolygon, as none of segmentsByArc and segmentsByCircle can."
- `/definitions/ShellDetails/properties/cutBodyType` → `ShellBaseCutBodyType`
  - Reference: "A shell uses Editable, UpwardsExtrusion or DownwardsExtrusion; ModifyShells sets UpwardsExtrusion or DownwardsExtrusion."
  - Definition: "How a roof or shell body is extended for connections with other elements (API_ShellBaseType::cutBodyType, the Trimming Body on the Model panel)."
- `/definitions/SkylightDetails/properties/anchorPoint` → `SkylightAnchorPoint`
  - Reference: "Which point of the skylight anchorPosition places."
  - Definition: "Which point of the skylight anchorPosition places (API_SkylightType::anchorPoint)."
- `/definitions/SkylightDetails/properties/fixMode` → `SkylightFixMode`
  - Reference: "What the skylight keeps when the angle or the height of its owner changes."
  - Definition: "What the skylight keeps when the angle or the height of its owner changes (API_SkylightType::fixMode)."
- `/commands/ModifyRoofs/input/properties/roofsWithDetails/items/properties/edgeTrims/items/properties/trimType` → `EdgeTrimTypeUpdate`
  - Reference: "Vertical, Perpendicular to the roof plane, Horizontal, or at 'angle' (CustomAngle)."
  - Definition: "The trim direction of a roof or shell edge: Vertical, Perpendicular to its plane, Horizontal, or at angle (CustomAngle)."
- `/commands/ModifyShells/input/properties/shellsWithDetails/items/properties/morphingRule` → `ShellMorphingRule`
  - Reference: "Ruled shells only: how the two profiles are joined, segment by segment (Paired) or smoothly."
  - Definition: "Ruled only: how the two profiles are joined, segment by segment (Paired) or smoothly."
- `/commands/ModifyShells/input/properties/shellsWithDetails/items/properties/segmentType` → `ShellSegmentType`
  - Reference: "Revolved shells only: how the curve is resolved into segments, by the segments of a full circle (segmentsByCircle) or of the revolution arc (segmentsByArc)."
  - Definition: "Revolved only: how the curve is resolved into segments, by the segments of a full circle (segmentsByCircle) or of the revolution arc (segmentsByArc)."

### Attributes and favorites

- `/definitions/AttributeReplacementResult/properties/attributeId` → `AttributeId`
  - Reference: "The deleted attribute (with dryRun, the attribute that would be deleted)."
  - Definition: "The identifier of an attribute."
- `/definitions/AttributeReplacementResult/properties/replacementAttributeId` → `AttributeId`
  - Reference: "The attribute that took its place."
  - Definition: "The identifier of an attribute."
- `/definitions/AttributeReplacementResult/properties/elements` → `Elements`
  - Reference: "The elements that referred to the deleted attribute, in the floor plan and in every section, elevation, interior elevation, detail, worksheet, 3D document, layout and master layout: in their own fields, their library part parameters or their memo data (column and beam segments, side surfaces, roof levels, morph faces, cutting planes). They refer to the replacement now, unless dryRun is true."
  - Definition: "A list of elements."
- `/definitions/AttributeReplacementResult/properties/hotlinkElements` → `Elements`
  - Reference: "Elements from hotlinked modules that refer to the deleted attribute. They cannot be changed; replace the attribute in their module file."
  - Definition: "A list of elements."
- `/definitions/AttributeReplacementResult/properties/viewsToRebuild` → `Databases`
  - Reference: "Only for Layer: the sections, elevations, interior elevations and 3D documents that show elements of the deleted layer. The model elements they show are deleted with the layer and come back on the replacement layer when the view is rebuilt: Archicad does that when the view is opened, unless it is set to be rebuilt manually. To rebuild one at once, call ChangeWindow with its databaseId and then RebuildCurrentDatabase."
  - Definition: "A list of Archicad databases."
- `/definitions/AttributeReindexResult/properties/attributeId` → `AttributeId`
  - Reference: "The attribute at its new index. Archicad cannot renumber an attribute in place, so this is a new attribute with a new id; with dryRun it is the attribute's current id."
  - Definition: "The identifier of an attribute."
- `/definitions/AttributeReindexResult/properties/elements` → `Elements`
  - Reference: "The elements that refer to the attribute, in the floor plan and in every section, elevation, interior elevation, detail, worksheet, 3D document, layout and master layout: in their own fields, their library part parameters or their memo data (side surfaces, roof levels, morph faces, cutting planes). Rewritten to the new index unless dryRun is true."
  - Definition: "A list of elements."
- `/definitions/AttributeReindexResult/properties/hotlinkElements` → `Elements`
  - Reference: "Elements from hotlinked modules that refer to the attribute. They cannot be changed and keep the old index until their module file is reindexed."
  - Definition: "A list of elements."
- `/definitions/DeleteAndReplaceAttributeData/properties/attributeId` → `AttributeId`
  - Reference: "The attribute to delete."
  - Definition: "The identifier of an attribute."
- `/definitions/DeleteAndReplaceAttributeData/properties/replacementAttributeId` → `AttributeId`
  - Reference: "The attribute of the same type that replaces it wherever it is used. It must be another attribute than the one to delete."
  - Definition: "The identifier of an attribute."
- `/definitions/MissingAttribute/properties/elementId` → `ElementId`
  - Reference: "The placed element. Only for source element."
  - Definition: "The identifier of an element."
- `/definitions/MissingAttribute/properties/modelViewOptionId` → `ModelViewOptionId`
  - Reference: "The Model View Options combination, the id GetModelViewOptionDetails returns. Only for source modelViewOption."
  - Definition: "The identifier of the model view option combination."
- `/definitions/MissingAttribute/properties/ownerAttributeId` → `AttributeId`
  - Reference: "The attribute that refers to the missing one. Only for source attribute."
  - Definition: "The identifier of an attribute."
- `/definitions/MissingAttribute/properties/parentElementId` → `ElementId`
  - Reference: "The element this one is part of (the curtain wall of a frame, the column of a segment, ...). Missing for an element that is not part of another one."
  - Definition: "The identifier of an element."
- `/definitions/MissingAttribute/properties/databaseId` → `DatabaseId`
  - Reference: "The database the element is in, the same id GetDatabases returns. Only for source element."
  - Definition: "The identifier of a database"
- `/definitions/ImportedAttribute/properties/attributeId` → `AttributeId`
  - Reference: "The attribute in the open project. Missing when it was not created (failed, or created with dryRun)."
  - Definition: "The identifier of an attribute."
- `/definitions/AttributeReindexData/properties/attributeId` → `AttributeId`
  - Reference: "The attribute to move."
  - Definition: "The identifier of an attribute."
- `/definitions/ImportedAttributeReference/properties/attributeId` → `AttributeId`
  - Reference: "The attribute of the open project referred to after the import. Missing when not mapped, or when it is created by the same dry run."
  - Definition: "The identifier of an attribute."
- `/commands/ChangeFavorite/input/properties/source` → `FavoriteSettingsSource`
  - Reference: "Where the new settings of the Favorite come from: exactly one of favoriteName and toolDefault."
  - Definition: "Where the settings of the new Favorite come from: exactly one of favoriteName and toolDefault."
- `/commands/PickAttribute/input/properties/attributeType` → `PickableAttributeType`
  - Reference: "The type of the attribute to pick. Fill and Line need Archicad 27 or newer. Composite lists the composites only."
  - Definition: "The type of the attributes whose folders the picker lists. Fill and Line need Archicad 27 or newer."

### Project navigation and utilities

- `/definitions/AddOnViewpointDetails/properties/viewpointId` → `AddOnViewpointId`
  - Reference: "The identifier of the add-on viewpoint item."
  - Definition: "The identifier of an add-on viewpoint item."
- `/definitions/AddOnViewpointDetails/properties/parentViewpointId` → `AddOnViewpointId`
  - Reference: "The identifier of the root or group the item is in. Missing when Archicad reports no parent, as for a root."
  - Definition: "The identifier of an add-on viewpoint item."
- `/definitions/DesignOptionMoveCapability/properties/error` → `Error`
  - Reference: "The reason why the element cannot be moved. Only present when canMove is false."
  - Definition: "The details of an error."
- `/definitions/AddOnViewpointIdArrayItem/properties/viewpointId` → `AddOnViewpointId`
  - Reference: "The identifier of an add-on viewpoint item."
  - Definition: "The identifier of an add-on viewpoint item."
- `/definitions/ElementSetDetails/properties/elements` → `Elements`
  - Reference: "The elements of the element set."
  - Definition: "A list of elements."
- `/definitions/HotlinkDesignOptionTableDetails/properties/nodeGuid` → `GuidId`
  - Reference: "The node guid the design option table belongs to."
  - Definition: "Identifier."
- `/definitions/DesignOptionSetMove/properties/designOptionSetId` → `DesignOptionSetId`
  - Reference: "The design option set to move."
  - Definition: "The identifier of a design option set."
- `/definitions/DesignOptionSetMove/properties/beforeDesignOptionSetId` → `DesignOptionSetId`
  - Reference: "The design option set to move it before. When it is not given, the set is moved to the end."
  - Definition: "The identifier of a design option set."
- `/definitions/DesignOptionMove/properties/designOptionId` → `DesignOptionId`
  - Reference: "The design option to move within its set."
  - Definition: "The identifier of a design option."
- `/definitions/DesignOptionMove/properties/beforeDesignOptionId` → `DesignOptionId`
  - Reference: "The design option of the same set to move it before. When it is not given, the design option is moved to the end of its set."
  - Definition: "The identifier of a design option."
- `/definitions/ProjectInfoFieldMove/properties/projectInfoGroupId` → `ProjectInfoGroupId`
  - Reference: "The group to move the field to. To reorder a field within its group, give its current group."
  - Definition: "The identifier of a Project Info group. Available from Archicad 30."
- `/definitions/ProjectInfoFieldMove/properties/beforeProjectInfoFieldId` → `ProjectInfoFieldId`
  - Reference: "The field of the target group to move the field before. When omitted, the field is moved to the end of the group."
  - Definition: "The identifier of a field of a Project Info group. It is not the autotext key that GetProjectInfoFields returns as projectInfoId. Available from Archicad 30."
- `/definitions/HotlinkDesignOptionTableUpdate/properties/filterMode` → `HotlinkDesignOptionFilterMode`
  - Reference: "Which elements of the hotlinked module are shown: only its main model, the main model and the active option of each set, or the main model and the options of the active combination."
  - Definition: "What the node shows: only the main model of the source, the active option of each set, or the active combination."
- `/definitions/HotlinkDesignOptionTable/properties/hotlinkNodeId` → `HotlinkNodeId`
  - Reference: "The hotlink node the table belongs to; for an instance, the node it is placed from."
  - Definition: "The identifier of a hotlink node - the reference to a module source file, which instances are placed from."
- `/definitions/ViewDesignOptionCombination/properties/designOptionCombinationId` → `DesignOptionCombinationId`
  - Reference: "The design option combination the view shows. Given for the Standard status and, on Archicad 27 and 28, also for the Custom status (the combination the custom set was made from). On Archicad 29 and newer it is given only when exactly one combination has the name of the view's settings."
  - Definition: "The identifier of a design option combination."
- `/definitions/NameToResolve/properties/kind` → `NameKind`
  - Reference: "The kind of item the word names. When it is left out, every kind is searched."
  - Definition: "The kind of an item of the project that ResolveNames looks a name up among: a story, an attribute of the given type, an element type (matched by its API name and, from Archicad 27, by the name the Archicad interface shows), a property (built-in or custom; matched by its name and by its group and name together), or a classification (a classification system, matched by its name and by its name and version together, or an item of any system at any depth, matched by its name, by its ID and by both together)."
- `/definitions/LayoutSubsetSettingsChange/properties/navigatorItemId` → `NavigatorItemId`
  - Reference: "The subset to change, from GetNavigatorItemTree or CreateLayoutSubset."
  - Definition: "The identifier of a navigator item."
- `/definitions/LayoutSubsetSettingsChange/properties/settings` → `LayoutSubsetSettingsData`
  - Reference: "The settings to change. The ones not given keep the value the subset has."
  - Definition: "Settings of a Layout Book subset to write, with the field names of CreateLayoutSubset and GetLayoutSubsetSettings. Every field is optional; one that is not given is left as it is."
- `/definitions/ChangedLayoutSubset/properties/navigatorItemId` → `NavigatorItemId`
  - Reference: "The new subset, with the new settings, holding the layouts and subsets of the old one in their order, right after the old one in the Layout Book."
  - Definition: "The identifier of a navigator item."
- `/definitions/ChangedLayoutSubset/properties/oldNavigatorItemId` → `NavigatorItemId`
  - Reference: "The old subset, now empty. The Archicad API cannot delete a subset: delete it in Archicad."
  - Definition: "The identifier of a navigator item."
- `/commands/ShowNotificationBubble/response/properties/largeIcon` → `NotificationBubbleIcon`
  - Reference: "The icon shown when the \"Use large alert cues\" option is on in Work Environment."
  - Definition: "The icon of the bubble."
- `/commands/CaptureElementState/response/properties/type` → `ElementStateType`
  - Reference: "The type the state was captured with."
  - Definition: "How GetElementChangesSince finds the changed elements between this state and another one. ModificationStamp (the default) compares the modification stamps of the elements, so any change to a tracked element counts. 3DModel compares the 3D model of the elements, so only a change that alters the 3D model counts, and capturing it generates the 3D model of the project. Two states can only be compared when they were captured with the same type. With either type the changes come from Archicad's element difference generator, which tracks the model elements: 2D elements such as texts, labels and hatches can be missing from the result even when they were created, modified or deleted."
- `/commands/GetElementChangesSince/input/properties/stateId` → `ElementStateId`
  - Reference: "The state to compare from, as returned by CaptureElementState."
  - Definition: "The identifier of the captured state, accepted by GetElementChangesSince and ReleaseElementState. It is only valid in the Archicad session and project it was captured in."
- `/commands/GetElementChangesSince/input/properties/toStateId` → `ElementStateId`
  - Reference: "The state to compare to, as returned by CaptureElementState with the same type as stateId. If omitted, the current state of the project is used, so the response lists what changed since stateId was captured."
  - Definition: "The identifier of the captured state, accepted by GetElementChangesSince and ReleaseElementState. It is only valid in the Archicad session and project it was captured in."
- `/commands/ReleaseElementState/input/properties/stateId` → `ElementStateId`
  - Reference: "The state to free, as returned by CaptureElementState."
  - Definition: "The identifier of the captured state, accepted by GetElementChangesSince and ReleaseElementState. It is only valid in the Archicad session and project it was captured in."
- `/commands/GetAddOnViewpointChildren/input/properties/viewpointId` → `AddOnViewpointId`
  - Reference: "The add-on viewpoint root or group to list the children of."
  - Definition: "The identifier of an add-on viewpoint item."
- `/commands/CreateAddOnViewpoints/input/properties/viewpoints/items/properties/parentViewpointId` → `AddOnViewpointId`
  - Reference: "The root or group to create the item in. Required for a group or a leaf node, ignored for a root."
  - Definition: "The identifier of an add-on viewpoint item."

### Views, annotation and rendering

- `/definitions/GridElementDetails/properties/elementId` → `ElementId`
  - Reference: "The grid element. The zero GUID for the tool defaults."
  - Definition: "The identifier of an element."
- `/definitions/GridElementDetails/properties/pos` → `Coordinate2D`
  - Reference: "Insertion point: the start of the grid line."
  - Definition: "2D coordinate."
- `/definitions/AxonometricProjectionParameters/properties/sun` → `ProjectionSunSettings`
  - Reference: "The sun position of the axonometry."
  - Definition: "The sun position of a 3D projection, the Sun Position of the 3D Projection Settings dialog (API_SunAngleSettings). Each perspective and axonometry has its own, independent of the project's date and time (SetSunSettings). The 3D shading and shadows of the projection come from it."
- `/definitions/ActiveGraphicalOverrideCombinationById/properties/combinationId` → `GraphicOverrideCombinationId`
  - Reference: "The identifier of the graphic override combination, as returned by GetActiveGraphicalOverrideCombination."
  - Definition: "The identifier of a graphic override combination."
- `/definitions/ActiveGraphicalOverrideCombinationByName/properties/combinationId` → `GraphicOverrideCombinationId`
  - Reference: "The identifier of the graphic override combination, as returned by GetActiveGraphicalOverrideCombination."
  - Definition: "The identifier of a graphic override combination."
- `/definitions/TextDataWithText/properties/coordinate` → `Coordinate3D`
  - Reference: "The placement position of the text. The z value is used to determine the floor when floorIndex is omitted."
  - Definition: "3D coordinate."
- `/definitions/TextDataWithText/properties/justification` → `Justification`
  - Reference: "Optional; equivalent to style.justification."
  - Definition: "Text justification."
- `/definitions/TextDataWithText/properties/style` → `TextStyleSettableDetails`
  - Reference: "height/pen/angle/justification above take precedence over the same fields here if both are given."
  - Definition: "Every user-configurable style setting of a Text or a text-class Label (API_TextType). Shared by CreateTexts/CreateLabels ('style'), ModifyTexts/ModifyLabels ('style'), and the Get response."
- `/definitions/TextDataWithRuns/properties/coordinate` → `Coordinate3D`
  - Reference: "The placement position of the text. The z value is used to determine the floor when floorIndex is omitted."
  - Definition: "3D coordinate."
- `/definitions/TextDataWithRuns/properties/justification` → `Justification`
  - Reference: "Optional; equivalent to style.justification."
  - Definition: "Text justification."
- `/definitions/TextDataWithRuns/properties/style` → `TextStyleSettableDetails`
  - Reference: "height/pen/angle/justification above take precedence over the same fields here if both are given."
  - Definition: "Every user-configurable style setting of a Text or a text-class Label (API_TextType). Shared by CreateTexts/CreateLabels ('style'), ModifyTexts/ModifyLabels ('style'), and the Get response."
- `/definitions/ActiveRenovationFilterById/properties/renovationFilterId` → `GuidId`
  - Reference: "Identifier of the renovation filter, as listed by GetRenovationFilters. Takes precedence over name when both are given."
  - Definition: "Identifier."
- `/definitions/ActiveRenovationFilterByName/properties/renovationFilterId` → `GuidId`
  - Reference: "Identifier of the renovation filter, as listed by GetRenovationFilters. Takes precedence over name when both are given."
  - Definition: "Identifier."
- `/definitions/ModelViewOptionDetailsById/properties/modelViewOptionId` → `ModelViewOptionId`
  - Reference: "The identifier of the model view option combination (see FindModelViewOption)."
  - Definition: "The identifier of the model view option combination."
- `/definitions/ModelViewOptionDetailsByName/properties/modelViewOptionId` → `ModelViewOptionId`
  - Reference: "The identifier of the model view option combination (see FindModelViewOption)."
  - Definition: "The identifier of the model view option combination."
- `/definitions/PerspectiveProjectionSettings/properties/axonometry/properties/sun` → `ProjectionSunSettings`
  - Reference: "The sun position of the axonometry. Only the values given change."
  - Definition: "The sun position of a 3D projection, the Sun Position of the 3D Projection Settings dialog (API_SunAngleSettings). Each perspective and axonometry has its own, independent of the project's date and time (SetSunSettings). The 3D shading and shadows of the projection come from it."
- `/definitions/AxonometricProjectionSettings/properties/axonometry/properties/sun` → `ProjectionSunSettings`
  - Reference: "The sun position of the axonometry. Only the values given change."
  - Definition: "The sun position of a 3D projection, the Sun Position of the 3D Projection Settings dialog (API_SunAngleSettings). Each perspective and axonometry has its own, independent of the project's date and time (SetSunSettings). The 3D shading and shadows of the projection come from it."
- `/definitions/ModelViewOptionDetails/properties/modelViewOptions` → `ModelViewOptions`
  - Reference: "The fields of API_ModelViewOptions stored in the combination, with the curtainWall, stair and railing parts as nested objects: the same fields as viewOptions.modelViewOptions of GetViewOptions. Values are the numeric API constants; attribute indices are plain integers."
  - Definition: "Fields of API_ModelViewOptions, with the curtainWall, stair and railing parts as nested objects."
- `/definitions/LevelDimensionDetails/properties/textContent` → `LevelDimensionTextContent`
  - Reference: "Content of the dimension text: 'Measured' (the level value) or 'Custom' (customText)."
  - Definition: "Content of the dimension text: 'Measured' shows the level value, 'Custom' shows customText. Optional parameter; giving customText alone also switches to 'Custom'."
- `/definitions/LevelDimensionDetails/properties/secondTextContent` → `LevelDimensionTextContent`
  - Reference: "Content of the second text, shown by the marker types with two texts: 'Measured' or 'Custom' (secondCustomText)."
  - Definition: "Content of the dimension text: 'Measured' shows the level value, 'Custom' shows customText. Optional parameter; giving customText alone also switches to 'Custom'."
- `/definitions/DimensionDetails/properties/appearance` → `DimensionAppearance`
  - Reference: "The dimension type, as in the Dimension Settings."
  - Definition: "Optional dimension type, as in the Dimension Settings. A new dimension is Linear without it, whatever favoriteName or the Dimension tool defaults say. Elevation gives level marks, e.g. on a vertical chain in a section."
- `/definitions/DimensionDetails/properties/defaultWitnessForm` → `DimensionWitnessFormOrUnknown`
  - Reference: "The witness line form of the dimension's settings; each witness point has its own witnessForm."
  - Definition: "The witness line form of the dimension's settings (None, Small, Large or Fix); each witness point has its own witnessForm."
- `/definitions/DimensionWitnessPointText/properties/content` → `DimensionWitnessTextContent`
  - Reference: "Optional."
  - Definition: "Whether dimension text shows the measured value or custom text (API note contentType)."
- `/definitions/DimensionData/properties/appearance` → `DimensionAppearance`
  - Reference: "The dimension type, as in the Dimension Settings."
  - Definition: "Optional dimension type, as in the Dimension Settings. A new dimension is Linear without it, whatever favoriteName or the Dimension tool defaults say. Elevation gives level marks, e.g. on a vertical chain in a section."
- `/commands/GetNoteAutotexts/input/properties/dimensionAppearance` → `DimensionAppearance`
  - Reference: "Optional dimension type, as in the Dimension Settings, whose note autotexts are listed when noteOwnerType is 'Dimension'. Defaults to Linear. Not allowed with other owner types."
  - Definition: "Optional dimension type, as in the Dimension Settings. A new dimension is Linear without it, whatever favoriteName or the Dimension tool defaults say. Elevation gives level marks, e.g. on a vertical chain in a section."
- `/commands/PhotoRender/input/properties/format` → `PhotoRenderFormat`
  - Reference: "Optional. When omitted, inferred from the extension of imageFilePath (.png, .jpg or .jpeg, .bmp, .tif or .tiff, .gif)."
  - Definition: "The format of a rendered image file."
- `/commands/SaveCurrentWindowAsImage/input/properties/format` → `ImageFormat`
  - Reference: "Optional. When omitted, inferred from the extension of imageFilePath (.png, .jpg or .jpeg, .bmp, .tif or .tiff, .gif)."
  - Definition: "The format of an image file."
- `/commands/SaveCurrentWindowAsImage/input/properties/colorDepth` → `ImageColorDepth`
  - Reference: "Optional, trueColor by default, as in the Save as picture dialog."
  - Definition: "The color depth of an image."
- `/commands/GetSunSettings/response/properties/sunLight` → `SunLightSettings`
  - Reference: "Missing when Archicad cannot report them."
  - Definition: "The sun and ambient light settings of the project."
- `/commands/CreateAssociativeDimensions/input/properties/dimensionsData/items/properties/defaultWitnessForm` → `DimensionWitnessForm`
  - Reference: "Optional. Applied to every witness point, as in the Dimension Settings."
  - Definition: "The witness line form of a dimension."
- `/commands/ModifyAssociativeDimensions/input/properties/dimensionsWithDetails/items/properties/defaultWitnessForm` → `DimensionWitnessForm`
  - Reference: "Optional. Applied to every witness point, as in the Dimension Settings."
  - Definition: "The witness line form of a dimension."
- `/commands/CreateLevelDimensions/input/properties/levelDimensionsData/items/properties/secondTextContent` → `LevelDimensionTextContent`
  - Reference: "Content of the second text, shown by the marker types with two texts: 'Measured' or 'Custom' (secondCustomText). Optional parameter; giving secondCustomText alone also switches to 'Custom'."
  - Definition: "Content of the dimension text: 'Measured' shows the level value, 'Custom' shows customText. Optional parameter; giving customText alone also switches to 'Custom'."
- `/commands/CreateRadialDimensions/input/properties/radialDimensionsData/items/properties/textPosition` → `RadialDimensionTextPosition`
  - Reference: "Optional."
  - Definition: "The position of radial dimension text relative to the dimension line (textPos)."
- `/commands/CreateRadialDimensions/input/properties/radialDimensionsData/items/properties/textDirection` → `RadialDimensionTextDirection`
  - Reference: "Optional."
  - Definition: "The direction of radial dimension text (textWay)."
- `/commands/ModifyLevelDimensions/input/properties/levelDimensionsWithDetails/items/properties/secondTextContent` → `LevelDimensionTextContent`
  - Reference: "Content of the second text, shown by the marker types with two texts: 'Measured' or 'Custom' (secondCustomText). Optional parameter; giving secondCustomText alone also switches to 'Custom'."
  - Definition: "Content of the dimension text: 'Measured' shows the level value, 'Custom' shows customText. Optional parameter; giving customText alone also switches to 'Custom'."
- `/commands/GetActiveGraphicalOverrideCombination/response/properties/combinationId` → `GraphicOverrideCombinationId`
  - Reference: "The identifier of the graphic override combination."
  - Definition: "The identifier of a graphic override combination."
- `/commands/Get3DProjectionSettings/response/properties/axonometric` → `AxonometricProjectionParameters`
  - Reference: "Present only when isPersp is false."
  - Definition: "The parameters of an axonometric projection."
- `/commands/CreateGraphicalOverrideRule/input/properties/surfaceRGB` → `ColorRGB`
  - Reference: "Optional color override of the cut and uncut surfaces. Components are in the 0..1 range."
  - Definition: "RGB color."

### Geometry and analytical operations

- `/definitions/Body3DPolygon/properties/surfaceId` → `AttributeId`
  - Reference: "The surface attribute of the face. Left out when the face's material is not a project attribute (for example one defined by a GDL script)."
  - Definition: "The identifier of an attribute."
- `/definitions/ElementComponentQuantities/properties/subElementId` → `ElementId`
  - Reference: "The sub-element (for example a column or beam segment) the skin belongs to. Present only when Archicad attaches the skin to a sub-element."
  - Definition: "The identifier of an element."
- `/definitions/SolidOperationResult/properties/elements` → `Elements`
  - Reference: "The morphs created by the operation."
  - Definition: "A list of elements."
- `/definitions/BodyMaterialDetails/properties/buildingMaterialId` → `AttributeId`
  - Reference: "The building material of the body. Left out when it cannot be found among the attributes of the project."
  - Definition: "The identifier of an attribute."
- `/definitions/ElementCutPlane/properties/basePoint` → `Coordinate3D`
  - Reference: "A point of the plane, the origin of the returned 2D coordinates."
  - Definition: "3D coordinate."
- `/definitions/ElementCutPlane/properties/axisX` → `Coordinate3D`
  - Reference: "The direction of the x axis of the returned 2D coordinates."
  - Definition: "3D coordinate."
- `/definitions/ElementCutPlane/properties/axisY` → `Coordinate3D`
  - Reference: "The direction of the y axis of the returned 2D coordinates."
  - Definition: "3D coordinate."
- `/definitions/ElementCutPlane/properties/axisZ` → `Coordinate3D`
  - Reference: "The normal of the plane."
  - Definition: "3D coordinate."
- `/definitions/BodyCutPolygons/properties/buildingMaterialId` → `AttributeId`
  - Reference: "The building material of the body. Left out when it cannot be found among the attributes of the project."
  - Definition: "The identifier of an attribute."
- `/definitions/TextureCoordinate/properties/point` → `Coordinate3D`
  - Reference: "The first vertex of the face, in world coordinates."
  - Definition: "3D coordinate."
- `/definitions/SplitElementParts/properties/elements` → `Elements`
  - Reference: "The parts, first the original element, then the new ones (copies of it). A wall, beam or line gives two parts: the original keeps the part from its begin point to the split line. A slab, mesh or fill gives one part per piece of its polygon on each side of the line (more than two when the line crosses a concave polygon more than twice); the original keeps the largest. A polyline is cut at every crossing; the original keeps the part with its begin point."
  - Definition: "A list of elements."
- `/definitions/SplineDistanceInput/properties/elementId` → `ElementId`
  - Reference: "A Spline element."
  - Definition: "The identifier of an element."
- `/definitions/DrawingPrimitive/properties/destBox` → `BoundingBox2D`
  - Reference: "Pict: the bounding box of the picture."
  - Definition: "A two-dimensional bounding box defined by its minimum and maximum coordinates."
- `/commands/GetVisibleSkinStatus/input/properties/structureDisplay` → `PartialStructureDisplay`
  - Reference: "The Partial Structure Display mode to check the elements in. The current window is not changed."
  - Definition: "The Partial Structure Display mode of the current window."


### Database selector sharing

- `/definitions/DatabaseIdAndWindowType/properties/databaseId` → `DatabaseId`
  - Reference: "The database to activate. When windowType is omitted, the window type is taken from the database; when both are given, they must match."
  - Definition: "The identifier of a database"
