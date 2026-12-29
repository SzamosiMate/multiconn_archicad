# Active Tapir schema refinements

MultiConn targets **Tapir 3.2.0**. The [patch stages](../shared/schema_patching.py) apply 17 Permanent and 19 Temporary operations, counting each item mapping and conditional family once. Neither breaking category has active operations. See the [3.2.0 adoption record](reports/codegen/tapir-3.2.0.md) and [public aliases](../shared/model_aliases.py).

## Temporary naming and sharing

Retire each extraction when the released documentation defines the same contract and references it from the indicated consumer. Check required fields, bounds, union branches and both Python representations. Preserve published names through aliases if upstream chooses other names.

- Name the list items in `ShowQuickPick.items` and `MoveClassificationItems.classificationItemsToMove`, including the latter’s `position`. Keep the order selector separate from the wall endpoint at `CreateWallEnds.wallEndsData[].end`.
- Name `SetProfileValuesOfElements.elementsWithProfileValues[].profileModifiers[]` separately from read values. Preserve the optional reset and value fields.
- Name `Model3DElementBodies.status`, `Model3DElementBodies.absenceReasons[]`, `DrawingDetails.linkContentType`, `GDLParameterReadBack.outcome`, `RecreateCarriedOver.relation` and `SetMarkerLibraryPartOfElements.elementsWithMarkerLibraryPart[].marker`. The carried and lost relations have different value sets.
- Name branches 0 and 2 of `SetGDLParametersOfElementsResult.executionResults.items.oneOf`. Keep optional readback on both, the required error on failure and the distinct preview branch. Name branch 0 of `CurtainWallClassModificationResult.oneOf` and its `addedPanelClasses[]` records. Keep the existing failure reference.
- Two local renames keep the published three-value `RenovationStatus` distinct from `RenovationStatusOrUndefined`. The release already shares `RenovationStatusWrite` at both writable consumers. Retire the renames only if the released names preserve those client identities. No further upstream extraction is needed.

## Breaking source review

The released documentation now supplies the seven object types and bounded RGB reference from the [previous proposals](reports/upstream-patches/upstream-refinements-3.1.0-2026-12-22.md#five-draft-proposals). The marker and analytical load selectors also use released references. Schema adoption alone does not establish native behavior on older Archicad versions.

## Other source-review questions

- `FavoriteContents.classifications`: current execution emits wrapped `classificationId` items, matching `ClassificationIdsOrErrors`. Its comparison with direct element-classification reads is a description issue; do not replace the schema with direct IDs on that basis. No correction is included in this batch.
- `DimensionMarker`: the released read model leaves fields optional although its description says reads return all fields. Keep the released contract pending separate execution/SDK review.

<a id="permanent-item-mappings-selected-for-upstream-review"></a>

## Temporary creation and modification items

The [earlier upstream decision](reports/upstream-patches/upstream-refinements-3.1.0-2026-12-22.md#creation-and-modification-feasibility) applies to new item mappings too. Retire these two extractions when released documentation references equivalent records. Update the dependent field paths and preserve public names through aliases if needed.

- `CreateWallEndsParameters.wallEndsData[]` → `WallEndCreationData`. Preserve required `ownerWallId` and `end`, including the two endpoint choices.
- `SetProfileValuesOfElementsParameters.elementsWithProfileValues[]` → `ElementProfileValuesUpdate`. Preserve required `elementId`, optional segment and dimensions, and the nested modifier edits.
