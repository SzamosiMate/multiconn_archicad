# Tapir 2.0.2 upstream refinements

Run started 2026-11-30; continued 2026-12-01 in the same record. The user combined inventory tasks 5, 6 and 7 into one batch and authorized draft publication with Claude review. No upstream merge is authorized.

## Inputs and source state

Client: Tapir **2.0.2**, patch baseline `e5d598ff9be4791b9fb37ceffe54d072ca994343`. Released inputs and adoption decisions are recorded in [the 2.0.2 generation report](../codegen/tapir-2.0.2.md). The active queue is [schema-patch-tracking.md](../../schema-patch-tracking.md).

Initial source baseline: `dee105065d4dd589dc436e8fff8fc817d6b8de7a`. Refreshed upstream main: `1c99c9cc2518718cc4cdbb860d69980bee53b77c`. The five independent branches were rebased before publication for the separate roof-angle correction in #3216. After #3211 merged, current-main synthetic comparisons were refreshed without rewriting published history. The current source generator supplies 836 commands and 1,512 existing common definitions. Released consolidated client schemas are not upstream-main snapshots.

The existing Tapir checkout remains on its unrelated user branch. Work is isolated in five topic worktrees. No generated documentation, client models, aliases or release pin are changed. MultiConn changes are the explicit patch-stage reclassification, its tests and documentation; no MultiConn commit is requested.

## Reference-validation gate — 2026-12-01

The user selected a narrow gate: **bare references replacing alternatives of a `oneOf` or `anyOf` written inline in a command input schema**, tracing through local enclosing-record extractions, plus dependent operations. Ordinary extractions remain eligible even when input-reachable; unions inside existing shared definitions are not automatically gated. The earlier broad input-reachability interpretation was rejected by the user.

[#3211](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3211) restores inline input alternatives for six commands. [The reporter’s AC30 macOS test](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3211#issuecomment-7304210062) confirms that the GetLibraryPartScripts workaround returns validation error 4002 for an invalid selector and leaves Archicad running. This verifies that workaround for that command, not the exact validator root cause.

[#2520](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/2520) corrects the native definition reference locations. [Its regression discussion](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/2520#issuecomment-7273903127) separately reports lost enforcement of ordinary shared constraints. Unresolved references plausibly explain the union-validator problem, but no local test establishes that causal link or demonstrates the crash fixed by #2520 itself. Archicad crashing on invalid schemas/requests remains a host-validator failure.

`apply_ref_validation_gated_patches` now owns exactly two operations: `MarkerParameterUpdateByName` and `MarkerParameterUpdateByIndex`. Their original location is `SetMarkerParametersOfElementsParameters/elementsWithMarkerParameters/items/markerParameters/items/oneOf/{0,1}`. `MarkerParameterUpdate` and its enclosing record remain ordinary Temporary producers; its two alternatives stay inline in the upstream proposal. The new stage runs after Temporary producers and before Permanent conditional naming. It always runs locally because the consolidated client uses resolved `#/$defs/…` references.

Current local inventory: **130 Permanent, 246 ordinary Temporary, two reference-validation-gated Temporary and seven Breaking source-review operations**. Total operations and the generated client contract are unchanged. The two full-schema regression tests verify the eligible-stage boundary and reproduce the stored 3,375-definition master schema, including definition/field order. All 38 patch-helper tests pass.

Upstream eligibility requires #2520 to merge and the relevant native union regression cases to be checked. #3211 merging alone does not lift this gate. Release adoption still owns retirement: confirm equivalent named definitions and all consumer references in released documentation before removing a client call. Permanent required-only naming policy and the seven acceptance corrections keep their existing classifications.

## Five proposals

| Batch | Definitions | Branch head | Draft PR | Validation / review |
| --- | ---: | --- | --- | --- |
| Openings, markers and GDL | 31 | `86a5e9c9a707053a34b369453d80e335a58050db` | [Draft #3217](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3217) | Fresh individual and joint checks passed; [Clean; optional future floor-plan sharing retains distinct requiredness and partial-update contracts.](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3217#issuecomment-7307364552) |
| Dimensions and annotation | 21 | `171af00616ffbc5fa8a4a6c56895aff00ba58a29` | [Draft #3218](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3218) | Fresh individual and joint checks passed; [Clean follow-up after actual-renderer evidence; optional enum consolidation deferred.](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3218#issuecomment-7307530932) |
| Views, grids and images | 30 | `5f13f9ba554bacc897475d5c21b707139b118b97` | [Draft #3219](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3219) | Fresh individual and joint checks passed; [Clean follow-up; place-settings readback restored and existing AC29 railing warning verified with renderer.](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3219#issuecomment-7308196766) |
| Stair settings and railings | 39 | `21ef874f19d40629a3f63bfdaf93c55237c47bd7` | [Draft #3220](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3220) | Fresh individual and joint checks passed; [Follow-up withheld approval because review shell commands were denied. No source defect identified; complete local contract and renderer checks pass. Human review remains.](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3220#issuecomment-7307943590) |
| Preferences, records and 3D settings | 31 | `0738452777f00afbac423360927c1aa50b82952d` | [Draft #3221](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3221) | Fresh individual and joint checks passed; [Clean follow-up after sharing equivalent modern/AC25 subrecords and existing enums; caller descriptions verified with renderer.](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3221#issuecomment-7308197695) |

Branches use `schema/refinements-2.0.2-<topic>` in ENZYME-APD/tapir-archicad-automation and are based independently on fetched main. Views and preferences include focused follow-up commits after review. The proposals introduce **152 common definitions**, covering 243 ordinary Temporary operations; three further ordinary Temporary polygon-vertex operations are deferred for #3172, and the two gated marker branch operations are excluded. Exact names and command consumers are in each PR description; the active queue owns retirement paths.

Sharing decisions: equivalent stair create/modify settings share three neutral settings definitions; opening-symbol/user-global GDL values and library/opening parameter updates share their existing C++ fragments and named leaf contracts; witness content and equivalent witness forms are shared. Grid settings and 3D-filter settings retain shared read/update helpers. Complete preference pages and partial updates stay distinct. 3D Document settings use separate AC25 and AC26–30 definitions, with a shared filter mode and projection contract. The current railing panel `symbolId` is preserved.

The seven missing-object-type acceptance corrections remain outside these PRs. FavoriteContents execution emits wrapped `classificationId` objects, matching its schema reference; a future description correction can clarify its inaccurate comparison with direct element classifications. The existing DimensionMarker read-requiredness question remains separate source review.

## Compatibility aliases for later release adoption

These are prospective alias needs, not client edits made by this run. Preserve existing public names when adopting the source definitions.

| Existing client name | Source definition |
| --- | --- |
| `OpeningSymbolParameter` | `GDLParameterValue` |
| `GDLUserGlobal` | `GDLParameterValue` |
| `OpeningSymbolParameterType` | `GDLParameterValueType` |
| `GDLUserGlobalType` | `GDLParameterValueType` |
| `OpeningSymbolParameterUpdate` | `GDLParameterValueUpdate` |
| `LibraryPartParameterUpdate` | `GDLParameterValueUpdate` |
| `DimensionWitnessPointContent` | `DimensionWitnessTextContent` |
| `WitnessForm` | `DimensionWitnessFormOrUnknown` |
| `GridSettingsUpdate` | `GridSettings` |
| `GridColorUpdate` | `GridColor` |
| `Filter3DSettingsUpdate` | `Filter3DSettings` |
| `Role` | `StairPartRole` |
| `Position` | `StairRiserPositionInput` |
| `CrossSection` | `StairRiserCrossSection` |
| `NosingType` | `StairTreadNosingType` |
| `Side` | `StairStructureSideInput` |
| `BottomType` | `StairStructureBottomTypeInput` |
| `WalkingLinePosition` | `StairWalkingLinePosition` |
| `NumberingType` | `StairNumberingType` |
| `InputDirection` | `StairInputDirection` |
| `StairTreadData` | `StairTreadSettings` |
| `StairTreadUpdate` | `StairTreadSettings` |
| `StairRiserData` | `StairRiserSettings` |
| `StairRiserUpdate` | `StairRiserSettings` |
| `StairStructureData` | `StairStructureSettings` |
| `StairStructureUpdate` | `StairStructureSettings` |
| `CutSetting` | `Document3DCutSettings` |
| `Window3DInfo` | `Document3DWindowSettings` |
| `DrawRect` | `Document3DDrawRectangle` |
| `AttributeOptions` | `Document3DAttributeSettings` |
| `CurrPlanConn` | `Document3DPlanConnection` |
| `IntPlanConn` | `Document3DPlanConnection` |
| `DocSrc` | `Document3DSource` |
| `SkeletonOptions` | `Document3DSkeletonOptions` |
| `BoundaryDisplay` | `Document3DBoundaryDisplay` |

## Validation and integration

Fresh validation passed on the exact heads above.

- Run the skill’s committed synthetic-merge comparison for each proposal against the fetched base. Cache the source-generated baseline once; use the revision’s own documentation interpreter with equivalent indexed/cached function lookup. No committed generated docs are used as the current-source baseline.
- Preserve all 836 command and 1,512 existing-definition contracts, including union semantics, bounds, requiredness and additional properties. Check references and duplicate JSON keys. Compare generated candidate snapshots with the exact union of intended definitions and references.
- Check the affected getters on AC25–30. The original source comparison passed 414 getter evaluations; the deferred polygon getter was restored exactly to baseline, and the later main update only changed separate roof-angle input getters.
- Trial-merge all ten topic pairs in both orders and the full order `openings → dimensions → views → stairs-railings → preferences-records`. Preserve all 152 added definitions and their references. Record the pinned base and heads above; do not infer joint success from separate branch checks.
- Audit command input schemas for newly introduced bare-reference `oneOf`/`anyOf` alternatives. The two gated operations must remain absent.
- Render every non-null command schema with current `renderer.js`; preserve both caller and definition descriptions without mutating definitions.
- No local SDK build or live Archicad test was performed. Structural equivalence concerns resolved schema contracts, not proof of Archicad’s current handling of malformed native references. Native build CI and Claude review are recorded on the drafts.

Final integration tree: `1530280f573a7c87ed8c7d3a2d37bda5d03dcd2d`. All individual and combined comparisons report zero structural differences. All ten pairs pass in both orders. The six rendered snapshots each contain 1,557 non-null command schemas.

### Related proposals (including merged #3211)

- [#3211](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3211) at `5741f873532e9856773d2ffcf6cd129f77e839d1`: all five pairs and combined tree merge cleanly; new definitions preserved.
- [#2755](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/2755) at `af33cc946441b63abd6e9d5f357b24ee6f60ef6d`: already conflicts with fetched main before these batches.
- [#3172](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3172) at `6194f12de1e5f162f8e2c8b164edab070224d0b8`: all five pairs and combined tree merge cleanly; new definitions preserved.
- [#2712](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/2712) at `b16a352a6c3ceacdf42ae99fdd87b29e7c2bdb77`: already conflicts with fetched main before these batches.
- [#2520](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/2520) at `e07dca786045c4bdd509583fe764eafa4e1893d5`: all five pairs and combined tree merge cleanly; new definitions preserved.

The three polygon record extractions were deferred specifically to resolve the #3172 overlap. No other PR branch was modified.

## Retained definition and reference descriptions

These changed locations retain both full strings. General meaning stays on the definition; defaults, restrictions, presence conditions and effects stay at the referencing field.

- `/definitions/FavoriteDefaults/properties/marker` → `FavoriteDefaultMarker`
  - Definition: The marker stored with a Favorite for element types that have one.
  - Reference: Absent when the Favorite has no marker; that is not an error.
- `/definitions/FavoriteSettings/properties/marker` → `MarkerParametersOfElement`
  - Definition: The marker parameters returned for one element.
  - Reference: The marker stored with a Window or Door Favorite. Absent when the Favorite has no marker - that is not an error.
- `/definitions/OpeningModificationData/properties/parentElementId` → `ElementId`
  - Definition: The identifier of an element.
  - Reference: The new element the opening belongs to.
- `/definitions/OpeningDetails/properties/parentElementId` → `ElementId`
  - Definition: The identifier of an element.
  - Reference: The element the opening was placed in. Left out when the opening has none.
- `/definitions/OpeningTransformation/properties/origin` → `Coordinate3D`
  - Definition: 3D coordinate.
  - Reference: The origin of the opening's local coordinate system in world coordinates, from localToGlobal. For an Opening element this is its anchor point.
- `/definitions/OpeningTransformation/properties/xAxis` → `Coordinate3D`
  - Definition: 3D coordinate.
  - Reference: The local X axis in world coordinates, from localToGlobal.
- `/definitions/OpeningTransformation/properties/yAxis` → `Coordinate3D`
  - Definition: 3D coordinate.
  - Reference: The local Y axis in world coordinates, from localToGlobal.
- `/definitions/OpeningTransformation/properties/zAxis` → `Coordinate3D`
  - Definition: 3D coordinate.
  - Reference: The local Z axis in world coordinates, from localToGlobal. For an Opening element it is X × Y, which points against its extrusion direction.
- `/definitions/OpeningGeometry/properties/anchorPoint` → `Coordinate3D`
  - Definition: 3D coordinate.
  - Reference: The anchor point of the opening in world coordinates.
- `/definitions/OpeningGeometry/properties/extrusionDirection` → `Coordinate3D`
  - Definition: 3D coordinate.
  - Reference: The direction the opening is extruded in.
- `/definitions/OpeningGeometry/properties/xAxis` → `Coordinate3D`
  - Definition: 3D coordinate.
  - Reference: The X axis of the plane of the opening's polygon.
- `/definitions/OpeningGeometry/properties/yAxis` → `Coordinate3D`
  - Definition: 3D coordinate.
  - Reference: The Y axis of the plane of the opening's polygon.
- `/definitions/OpeningExtrusionParameters/properties/linkedStatus` → `OpeningLinkedStatus`
  - Definition: Whether the opening's width and height are linked.
  - Reference: Left out when Archicad gives none.
- `/definitions/OpeningExtrusionParameters/properties/extrusionSurfaceId` → `AttributeId`
  - Definition: The identifier of an attribute.
  - Reference: The surface of the extrusion faces. Only given when it is overridden.
- `/definitions/OpeningExtrusionParameters/properties/endSurfaceId` → `AttributeId`
  - Definition: The identifier of an attribute.
  - Reference: The surface of the end faces. Only given when it is overridden.
- `/definitions/OpeningExtrusionParametersUpdate/properties/linkedStatus` → `OpeningLinkedStatus`
  - Definition: Whether the opening's width and height are linked.
  - Reference: Whether the opening's width and height are linked. While they are linked, giving both width and height makes a square of the height; give NotLinked with them to get a different width and height.
- `/definitions/OpeningExtrusionParametersUpdate/properties/extrusionSurfaceId` → `AttributeId`
  - Definition: The identifier of an attribute.
  - Reference: The surface of the extrusion faces. Only used when the surface is overridden.
- `/definitions/OpeningExtrusionParametersUpdate/properties/endSurfaceId` → `AttributeId`
  - Definition: The identifier of an attribute.
  - Reference: The surface of the end faces. Only used when the surface is overridden.
- `/definitions/OpeningDefaultFloorPlanParameters/properties/referenceAxisLineTypeId` → `AttributeId`
  - Definition: The identifier of an attribute.
  - Reference: The line type of the reference axis.
- `/definitions/OpeningDefaultFloorPlanParameters/properties/coverFillId` → `AttributeId`
  - Definition: The identifier of an attribute.
  - Reference: The fill of the cover fills.
- `/definitions/OpeningDefaultFloorPlanParameters/properties/coverFillTransformation` → `CoverFillTransformation`
  - Definition: Orientation and distortion parameters of a cover fill.
  - Reference: The orientation and distortion of the cover fill. Left out when Archicad gives none.
- `/definitions/OpeningDefaultFloorPlanParameters/properties/cutSymbolLibPartId` → `Guid`
  - Definition: A Globally Unique Identifier (or Universally Unique Identifier) in its string representation as defined in RFC 4122.
  - Reference: The id of the library part drawn as the symbol of the cut opening. Left out when the opening has no cut symbol.
- `/definitions/OpeningDefaultFloorPlanParameters/properties/unCutSymbolLibPartId` → `Guid`
  - Definition: A Globally Unique Identifier (or Universally Unique Identifier) in its string representation as defined in RFC 4122.
  - Reference: The id of the library part drawn as the symbol of the uncut opening. Left out when the opening has no uncut symbol.
- `/definitions/OpeningFloorPlanParameters/properties/referenceAxisLineTypeId` → `AttributeId`
  - Definition: The identifier of an attribute.
  - Reference: The line type of the reference axis.
- `/definitions/OpeningFloorPlanParameters/properties/coverFillId` → `AttributeId`
  - Definition: The identifier of an attribute.
  - Reference: The fill of the cover fills.
- `/definitions/OpeningFloorPlanParameters/properties/coverFillTransformation` → `CoverFillTransformation`
  - Definition: Orientation and distortion parameters of a cover fill.
  - Reference: The orientation and distortion of the cover fill. Left out when Archicad gives none.
- `/definitions/OpeningFloorPlanParameters/properties/cutSymbolLibPartId` → `Guid`
  - Definition: A Globally Unique Identifier (or Universally Unique Identifier) in its string representation as defined in RFC 4122.
  - Reference: The id of the library part drawn as the symbol of the cut opening. Left out when the opening has no cut symbol.
- `/definitions/OpeningFloorPlanParameters/properties/unCutSymbolLibPartId` → `Guid`
  - Definition: A Globally Unique Identifier (or Universally Unique Identifier) in its string representation as defined in RFC 4122.
  - Reference: The id of the library part drawn as the symbol of the uncut opening. Left out when the opening has no uncut symbol.
- `/definitions/OpeningFloorPlanParametersUpdate/properties/referenceAxisLineTypeId` → `AttributeId`
  - Definition: The identifier of an attribute.
  - Reference: The line type of the reference axis.
- `/definitions/OpeningFloorPlanParametersUpdate/properties/coverFillId` → `AttributeId`
  - Definition: The identifier of an attribute.
  - Reference: The fill of the cover fills.
- `/definitions/OpeningFloorPlanParametersUpdate/properties/coverFillTransformation` → `CoverFillTransformation`
  - Definition: Orientation and distortion parameters of a cover fill.
  - Reference: The orientation and distortion of the cover fill. Left out when Archicad gives none.
- `/definitions/OpeningFloorPlanParametersUpdate/properties/cutSymbolLibPartId` → `Guid`
  - Definition: A Globally Unique Identifier (or Universally Unique Identifier) in its string representation as defined in RFC 4122.
  - Reference: The id of the library part drawn as the symbol of the cut opening. Left out when the opening has no cut symbol.
- `/definitions/OpeningFloorPlanParametersUpdate/properties/unCutSymbolLibPartId` → `Guid`
  - Definition: A Globally Unique Identifier (or Universally Unique Identifier) in its string representation as defined in RFC 4122.
  - Reference: The id of the library part drawn as the symbol of the uncut opening. Left out when the opening has no uncut symbol.
- `/commands/SetOpeningDefault/input/properties/floorPlanParameters` → `OpeningFloorPlanParametersUpdate`
  - Definition: The floor plan parameters to change, with the names GetOpeningFloorPlanParameters returns. The ones left out are not changed.
  - Reference: The floor plan settings to change, with the names GetOpeningDefault returns. The ones left out are not changed.
- `/commands/PlaceOpenings/input/properties/openingsData/items/properties/floorPlanParameters` → `OpeningFloorPlanParametersUpdate`
  - Definition: The floor plan parameters to change, with the names GetOpeningFloorPlanParameters returns. The ones left out are not changed.
  - Reference: The floor plan settings to change, with the names GetOpeningDefault returns. The ones left out are not changed.
- `/definitions/CoordinateWitnessPoint/properties/content` → `DimensionWitnessTextContent`
  - Definition: Whether dimension text shows the measured value or custom text (API note contentType).
  - Reference: Uses the same content values as ModifyAssociativeDimensions.witnessPointTexts.
- `/definitions/LevelDimensionDetails/properties/textContent` → `LevelDimensionTextContent`
  - Definition: Content of dimension text: Measured shows the level value; Custom shows customText.
  - Reference: Content of the dimension text: 'Measured' (the level value) or 'Custom' (customText).
- `/definitions/LevelDimensionDetails/properties/secondTextContent` → `LevelDimensionTextContent`
  - Definition: Content of dimension text: Measured shows the level value; Custom shows customText.
  - Reference: Content of the second text, shown by the marker types with two texts: 'Measured' or 'Custom' (secondCustomText).
- `/definitions/AngleDimensionDetails/properties/witnessForm` → `DimensionWitnessFormOrUnknown`
  - Definition: The witness line form, including Unknown for an unrecognized value.
  - Reference: The witness line form (API witnessForm). Unknown is only returned, for a value the angle dimension commands do not take.
- `/definitions/DimensionDetails/properties/appearance` → `DimensionAppearance`
  - Definition: The dimension type, as in the Dimension Settings.
  - Reference: The dimension type, as in the Dimension Settings.
- `/definitions/DimensionDetails/properties/defaultWitnessForm` → `DimensionWitnessFormOrUnknown`
  - Definition: The witness line form, including Unknown for an unrecognized value.
  - Reference: The dimension's default witness form; each witness point can have its own witnessForm.
- `/definitions/DimensionData/properties/appearance` → `DimensionAppearance`
  - Definition: The dimension type, as in the Dimension Settings.
  - Reference: The dimension type, as in the Dimension Settings.
- `/definitions/DimensionData/properties/defaultWitnessForm` → `DimensionWitnessFormOrUnknown`
  - Definition: The witness line form, including Unknown for an unrecognized value.
  - Reference: The dimension's default witness form; each witness point can have its own witnessForm.
- `/commands/GetNoteAutotexts/input/properties/dimensionAppearance` → `DimensionAppearance`
  - Definition: The dimension type, as in the Dimension Settings.
  - Reference: Optional dimension type, as in the Dimension Settings, whose note autotexts are listed when noteOwnerType is 'Dimension'. Defaults to Linear. Not allowed with other owner types.
- `/commands/CreateAssociativeDimensions/input/properties/dimensionsData/items/properties/appearance` → `DimensionAppearance`
  - Definition: The dimension type, as in the Dimension Settings.
  - Reference: Optional. A new dimension is Linear without it, whatever favoriteName or the Dimension tool defaults say. Elevation gives level marks, e.g. on a vertical chain in a section.
- `/commands/CreateAssociativeDimensions/input/properties/dimensionsData/items/properties/defaultWitnessForm` → `DimensionWitnessForm`
  - Definition: The witness line form of a dimension.
  - Reference: Optional. Applied to every witness point, as in the Dimension Settings.
- `/commands/CreateAssociativeDimensionsOnSection/input/properties/dimensionsData/items/properties/appearance` → `DimensionAppearance`
  - Definition: The dimension type, as in the Dimension Settings.
  - Reference: Optional. A new dimension is Linear without it, whatever favoriteName or the Dimension tool defaults say. Elevation gives level marks, e.g. on a vertical chain in a section.
- `/commands/CreateAssociativeDimensionsOnSection/input/properties/dimensionsData/items/properties/defaultWitnessForm` → `DimensionWitnessForm`
  - Definition: The witness line form of a dimension.
  - Reference: Optional. Applied to every witness point, as in the Dimension Settings.
- `/commands/CreateWallThicknessDimensions/input/properties/dimensionsData/items/properties/appearance` → `DimensionAppearance`
  - Definition: The dimension type, as in the Dimension Settings.
  - Reference: Optional. A new dimension is Linear without it, whatever favoriteName or the Dimension tool defaults say. Elevation gives level marks, e.g. on a vertical chain in a section.
- `/commands/CreateWallThicknessDimensions/input/properties/dimensionsData/items/properties/defaultWitnessForm` → `DimensionWitnessForm`
  - Definition: The witness line form of a dimension.
  - Reference: Optional. Applied to every witness point, as in the Dimension Settings.
- `/commands/ModifyAssociativeDimensions/input/properties/dimensionsWithDetails/items/properties/appearance` → `DimensionAppearance`
  - Definition: The dimension type, as in the Dimension Settings.
  - Reference: Optional. A new dimension is Linear without it, whatever favoriteName or the Dimension tool defaults say. Elevation gives level marks, e.g. on a vertical chain in a section.
- `/commands/ModifyAssociativeDimensions/input/properties/dimensionsWithDetails/items/properties/defaultWitnessForm` → `DimensionWitnessForm`
  - Definition: The witness line form of a dimension.
  - Reference: Optional. Applied to every witness point, as in the Dimension Settings.
- `/commands/CreateLevelDimensions/input/properties/levelDimensionsData/items/properties/textContent` → `LevelDimensionTextContent`
  - Definition: Content of dimension text: Measured shows the level value; Custom shows customText.
  - Reference: Optional. Giving customText alone also switches to Custom.
- `/commands/CreateLevelDimensions/input/properties/levelDimensionsData/items/properties/secondTextContent` → `LevelDimensionTextContent`
  - Definition: Content of dimension text: Measured shows the level value; Custom shows customText.
  - Reference: Content of the second text, shown by the marker types with two texts: 'Measured' or 'Custom' (secondCustomText). Optional parameter; giving secondCustomText alone also switches to 'Custom'.
- `/commands/CreateAngleDimensions/input/properties/angleDimensionsData/items/properties/textDirection` → `AngleDimensionTextDirection`
  - Definition: The direction of dimension text: parallel or perpendicular to the dimension arc, or horizontal (API textWay).
  - Reference: Optional.
- `/commands/CreateAngleDimensions/input/properties/angleDimensionsData/items/properties/witnessForm` → `DimensionWitnessForm`
  - Definition: The witness line form of a dimension.
  - Reference: The witness line form: none, small, large (witnessValue is their length) or fixed gap (witnessValue is the gap) (API witnessForm). Optional parameter.
- `/commands/CreateRadialDimensions/input/properties/radialDimensionsData/items/properties/textPosition` → `RadialDimensionTextPosition`
  - Definition: The position of radial dimension text relative to the dimension line (textPos).
  - Reference: Optional.
- `/commands/CreateRadialDimensions/input/properties/radialDimensionsData/items/properties/textDirection` → `RadialDimensionTextDirection`
  - Definition: The direction of radial dimension text (textWay).
  - Reference: Optional.
- `/commands/CreateRadialDimensions/input/properties/radialDimensionsData/items/properties/textContent` → `RadialDimensionTextContent`
  - Definition: Whether the text shows the measured radius or a custom text.
  - Reference: Optional. Whether the text shows the measured radius or a custom text (note.contentType), as GetDetailsOfElements returns it. Custom without customText keeps the custom text the dimension has; Measured cannot be given with customText.
- `/commands/ModifyRadialDimensions/input/properties/radialDimensionsWithDetails/items/properties/textPosition` → `RadialDimensionTextPosition`
  - Definition: The position of radial dimension text relative to the dimension line (textPos).
  - Reference: Optional.
- `/commands/ModifyRadialDimensions/input/properties/radialDimensionsWithDetails/items/properties/textDirection` → `RadialDimensionTextDirection`
  - Definition: The direction of radial dimension text (textWay).
  - Reference: Optional.
- `/commands/ModifyRadialDimensions/input/properties/radialDimensionsWithDetails/items/properties/textContent` → `RadialDimensionTextContent`
  - Definition: Whether the text shows the measured radius or a custom text.
  - Reference: Optional. Whether the text shows the measured radius or a custom text (note.contentType), as GetDetailsOfElements returns it. Custom without customText keeps the custom text the dimension has; Measured cannot be given with customText.
- `/commands/ModifyAngleDimensions/input/properties/angleDimensionsWithDetails/items/properties/textDirection` → `AngleDimensionTextDirection`
  - Definition: The direction of dimension text: parallel or perpendicular to the dimension arc, or horizontal (API textWay).
  - Reference: Optional.
- `/commands/ModifyAngleDimensions/input/properties/angleDimensionsWithDetails/items/properties/witnessForm` → `DimensionWitnessForm`
  - Definition: The witness line form of a dimension.
  - Reference: The witness line form: none, small, large (witnessValue is their length) or fixed gap (witnessValue is the gap) (API witnessForm). Optional parameter.
- `/commands/ModifyLevelDimensions/input/properties/levelDimensionsWithDetails/items/properties/textContent` → `LevelDimensionTextContent`
  - Definition: Content of dimension text: Measured shows the level value; Custom shows customText.
  - Reference: Optional. Giving customText alone also switches to Custom.
- `/commands/ModifyLevelDimensions/input/properties/levelDimensionsWithDetails/items/properties/secondTextContent` → `LevelDimensionTextContent`
  - Definition: Content of dimension text: Measured shows the level value; Custom shows customText.
  - Reference: Content of the second text, shown by the marker types with two texts: 'Measured' or 'Custom' (secondCustomText). Optional parameter; giving secondCustomText alone also switches to 'Custom'.
- `/definitions/GridElementDetails/properties/elementId` → `ElementId`
  - Definition: The identifier of an element.
  - Reference: The grid element. The zero GUID for the tool defaults.
- `/definitions/GridElementDetails/properties/pos` → `Coordinate2D`
  - Definition: 2D coordinate.
  - Reference: Insertion point: the start of the grid line.
- `/definitions/AxonometricProjectionParameters/properties/sun` → `ProjectionSunSettings`
  - Definition: The sun position of a 3D projection, the Sun Position of the 3D Projection Settings dialog (API_SunAngleSettings). Each perspective and axonometry has its own, independent of the project's date and time (SetSunSettings). The 3D shading and shadows of the projection come from it.
  - Reference: The sun position of the axonometry.
- `/definitions/ModelViewOptionDetails/properties/modelViewOptions` → `ModelViewOptions`
  - Definition: Fields of API_ModelViewOptions, with the curtainWall, stair and railing parts as nested objects.
  - Reference: The fields of API_ModelViewOptions stored in the combination, with the curtainWall, stair and railing parts as nested objects: the same fields as viewOptions.modelViewOptions of GetViewOptions. Values are the numeric API constants; attribute indices are plain integers.
- `/commands/PhotoRender/input/properties/format` → `PhotoRenderFormat`
  - Definition: The format of a rendered image file.
  - Reference: Optional. When omitted, inferred from the extension of imageFilePath (.png, .jpg or .jpeg, .bmp, .tif or .tiff, .gif).
- `/commands/SaveCurrentWindowAsImage/input/properties/format` → `ImageFormat`
  - Definition: The format of an image file.
  - Reference: Optional. When omitted, inferred from the extension of imageFilePath (.png, .jpg or .jpeg, .bmp, .tif or .tiff, .gif).
- `/commands/SaveCurrentWindowAsImage/input/properties/colorDepth` → `ImageColorDepth`
  - Definition: The color depth of an image, as in the Save as picture dialog.
  - Reference: Optional, trueColor by default.
- `/commands/SetPlaceSettings/response/properties/placeInfo` → `PlaceInfo`
  - Definition: The geographic place, date and time settings. sunAngXY and sunAngZ are the sun position Archicad calculates for them, in radians.
  - Reference: Read back after the change.
- `/commands/GetSunSettings/response/properties/sunLight` → `SunLightSettings`
  - Definition: The sun and ambient light settings of the project.
  - Reference: Missing when Archicad cannot report them.
- `/commands/GetModelViewOptionDetails/input/properties/modelViewOptions/items/properties/modelViewOptionId` → `ModelViewOptionId`
  - Definition: The identifier of the model view option combination.
  - Reference: The identifier of the model view option combination (see FindModelViewOption).
- `/commands/GetActiveGraphicalOverrideCombination/response/properties/combinationId` → `GraphicOverrideCombinationId`
  - Definition: The identifier of a graphic override combination.
  - Reference: The identifier of the graphic override combination.
- `/commands/SetActiveGraphicalOverrideCombination/input/properties/combinationId` → `GraphicOverrideCombinationId`
  - Definition: The identifier of a graphic override combination.
  - Reference: The identifier of the graphic override combination, as returned by GetActiveGraphicalOverrideCombination.
- `/commands/Get3DProjectionSettings/response/properties/axonometric` → `AxonometricProjectionParameters`
  - Definition: The parameters of an axonometric projection.
  - Reference: Present only when isPersp is false.
- `/commands/Set3DFilterAndCutSettings/input/properties/settings` → `Filter3DSettings`
  - Definition: The element and story filter settings of the 3D window.
  - Reference: The settings to change, in the form Get3DFilterAndCutSettings returns. Only the given keys are changed.
- `/commands/SetGridSettings/input/properties/settings` → `GridSettings`
  - Definition: The project grid settings. Each field and each color component can be changed independently.
  - Reference: The grid settings to change, in the form GetGridSettings returns. Only the given keys are changed; a color may give only some of its components.
- `/commands/CreateGraphicalOverrideRule/input/properties/surfaceRGB` → `ColorRGB`
  - Definition: RGB color.
  - Reference: Optional color override of the cut and uncut surfaces. Components are in the 0..1 range.
- `/definitions/RailingRailEndDetails/properties/baseConnection` → `RailingRailConnectionBase`
  - Definition: How the connection meets the rail (API_RailBaseBaseConnectionID).
  - Reference: How the end connects to the rail (API_RailEndBaseConnectionID).
- `/definitions/StairTreadDetails/properties/role` → `StairPartRole`
  - Definition: The part of the stair: the flights (Run) or the landings (Landing).
  - Reference: Whether the tread is on a flight (Run) or a landing.
- `/definitions/StairTreadDetails/properties/nosingType` → `StairTreadNosingType`
  - Definition: Whether the nosing is given by its length (nosingValue) or by the slant of the riser (nosingSlant).
  - Reference: How the nosing is defined: by a value (nosingValue) or by slanting the riser (nosingSlant).
- `/definitions/StairRiserDetails/properties/role` → `StairPartRole`
  - Definition: The part of the stair: the flights (Run) or the landings (Landing).
  - Reference: Whether the riser is on a flight (Run) or a landing.
- `/definitions/StairRiserDetails/properties/crossSection` → `StairRiserCrossSection`
  - Definition: The cross section of the risers.
  - Reference: The cross section of the riser.
- `/definitions/StairDetails/properties/walkingLinePosition` → `StairWalkingLinePosition`
  - Definition: Where the walking line runs on the flight: offset from the left or the right side (walkingLineOffset), centered, or placed by Archicad (Auto). CreateStairs and ModifyStairs read it back and fail the item when Archicad did not keep it (CreateStairs then deletes the new stair).
  - Reference: Where the walking line runs on the flight, as CreateStairs and ModifyStairs take it.
- `/definitions/StairDetails/properties/numberingType` → `StairNumberingType`
  - Definition: Whether the steps are numbered on their treads or on their risers.
  - Reference: Whether the steps are numbered on their treads or on their risers, as CreateStairs and ModifyStairs take it.
- `/definitions/StairDetails/properties/inputDirection` → `StairInputDirection`
  - Definition: The walking direction along the baseline: upward from its first point, or inverse (downward). CreateStairs and ModifyStairs read it back and fail the item when Archicad did not keep it (CreateStairs then deletes the new stair).
  - Reference: The walking direction along the baseline, as CreateStairs and ModifyStairs take it. Upward: baseLinePoints run from the bottom of the stair to its top. Inverse: they run from the top down. The walking lines and the boundaries run from the bottom up either way (seen on a stair drawn in Archicad 27); Archicad 29 creates and keeps stairs Upward even when Inverse is given.
- `/definitions/StairStructureSettings/properties/monolith` → `StairMonolithStructureSettings`
  - Definition: The data of a monolithic stair structure that CreateStairs and ModifyStairs write (API_MonolithStairStructData), with the keys GetDetailsOfElements reads in StairMonolithStructure. Only the given fields are changed. An attribute is given by the id of an existing attribute of its type; an unknown id is refused.
  - Reference: The monolith data of the structure: only for a Monolith structure (its structureType, given in the same item or already set), refused otherwise.
- `/definitions/StairStructureSettings/properties/sideStair` → `StairSideStructureSettings`
  - Definition: The data of a side (stringer) stair structure that CreateStairs and ModifyStairs write (API_SideStairStructData), with the keys GetDetailsOfElements reads in StairSideStructure. Only the given fields are changed.
  - Reference: The stringer data of the structure: only for a Side structure (its structureType, given in the same item or already set), refused otherwise.
- `/definitions/RailingSegmentPattern/properties/segmentId` → `ElementId`
  - Definition: The identifier of an element.
  - Reference: The RailingSegment subelement.
- `/definitions/RailingPatternInstances/properties/patterns` → `Elements`
  - Definition: A list of elements.
  - Reference: The RailingPattern subelements the segment owns.
- `/definitions/RailingPatternInstances/properties/panels` → `Elements`
  - Definition: A list of elements.
  - Reference: The RailingPanel subelements owned by the segment or by one of its patterns.
- `/definitions/RailingPatternInstances/properties/balusterSets` → `Elements`
  - Definition: A list of elements.
  - Reference: The RailingBalusterSet subelements owned by the segment or by one of its patterns.
- `/definitions/RailingPatternInstances/properties/innerPosts` → `Elements`
  - Definition: A list of elements.
  - Reference: The RailingInnerPost subelements owned by the segment or by one of its patterns.
- `/definitions/RailingSegmentUpdate/properties/referenceLineLocation` → `RailingReferenceLineLocation`
  - Definition: Where the segment lies relative to the reference line of the railing (API_RailingSegmentType::refLineLocation): Center on the line, Left or Right of it. A lateralOffset only takes effect with Left or Right. Switching between Left and Right turns the sign of lateralOffset (Archicad 29), so the segment moves to the other side of the line by the same distance.
  - Reference: The new location of this segment relative to the reference line. Applied before lateralOffset.
- `/definitions/RailingSegmentUpdate/properties/toprail` → `RailingToprailUpdate`
  - Definition: Changes to the top rail of a segment (API_RailingToprailType).
  - Reference: Applied after the fields of the segment.
- `/definitions/RailingSegmentUpdate/properties/pattern` → `RailingPatternUpdate`
  - Definition: The railing pattern of a segment (API_RailingSegmentType::defPattern): the models of its inner posts, panels and baluster sets and its distribution. The model is written, then the inner posts, panels and baluster sets the railing already has are changed through the railing's memo, and each of them is read back. Archicad 29 does not take a change to a single one of them (innerPosts, panels, balusterSets), and makes every segment of a railing follow the pattern of its first segment: a pattern change of segment 0 reaches every segment, one of another segment is not kept and is reported as a failure.
  - Reference: Applied after balusterSets.
- `/definitions/RailingPatternUpdate/properties/distribution` → `RailingDistributionChange`
  - Definition: Changes to how a baluster set is repeated (API_RailingDistributionData), with the fields GetDetailsOfElements returns in distribution. Only the given fields change.
  - Reference: How the pattern repeats along the segment (API_RailingPatternType::distribution).
- `/definitions/RailingNodeUpdate/properties/post` → `RailingNodePostUpdate`
  - Definition: The post model of a node (API_RailingNodeType::defPost). Archicad generates the posts of a node from it; Archicad 29 does not take a change to a single post (posts) and regenerates it from this model.
  - Reference: Applied after posts.
- `/commands/CreateStairs/input/properties/stairsData/items/properties/walkingLineSymbolPosition` → `StairWalkingLineSymbolPosition`
  - Definition: Where the symbol of the walking line is placed (API_StairType::walkLineSymbPos), as CreateStairs and ModifyStairs take it.
  - Reference: Where the symbol of the walking line is placed (API_StairType::walkLineSymbPos): by Archicad (Auto), centered, or where it was placed by hand (Custom).
- `/commands/ModifyStairs/input/properties/stairsWithDetails/items/properties/walkingLineSymbolPosition` → `StairWalkingLineSymbolPosition`
  - Definition: Where the symbol of the walking line is placed (API_StairType::walkLineSymbPos), as CreateStairs and ModifyStairs take it.
  - Reference: Where the symbol of the walking line is placed (API_StairType::walkLineSymbPos): by Archicad (Auto), centered, or where it was placed by hand (Custom).
- `/definitions/AttributeDuplicationData/properties/attributeId` → `AttributeId`
  - Definition: The identifier of an attribute.
  - Reference: The attribute to duplicate. Either attributeId, or attributeType together with attributeIndex, must be given.
- `/definitions/AttributeDuplicationData/properties/attributeType` → `AttributeType`
  - Definition: The type of an attribute.
  - Reference: The type of the attribute to duplicate, used with attributeIndex when attributeId is not given.
- `/definitions/DuplicatedAttribute/properties/attributeId` → `AttributeId`
  - Definition: The identifier of an attribute.
  - Reference: The identifier of the copy.
- `/definitions/CalculationRulePreferences/properties/wallInsulationFills` → `AttributeIds`
  - Definition: A list of attributes.
  - Reference: The fills counted as insulation in walls.
- `/definitions/CalculationRulePreferences/properties/wallAirFills` → `AttributeIds`
  - Definition: A list of attributes.
  - Reference: The fills counted as air in walls.
- `/definitions/CalculationRulePreferences/properties/roofInsulationFills` → `AttributeIds`
  - Definition: A list of attributes.
  - Reference: The fills counted as insulation in roofs.
- `/definitions/CalculationRulePreferences/properties/shellInsulationFills` → `AttributeIds`
  - Definition: A list of attributes.
  - Reference: The fills counted as insulation in shells.
- `/definitions/CalculationRulePreferencesUpdate/properties/wallInsulationFills` → `AttributeIds`
  - Definition: A list of attributes.
  - Reference: The fills counted as insulation in walls.
- `/definitions/CalculationRulePreferencesUpdate/properties/wallAirFills` → `AttributeIds`
  - Definition: A list of attributes.
  - Reference: The fills counted as air in walls.
- `/definitions/CalculationRulePreferencesUpdate/properties/roofInsulationFills` → `AttributeIds`
  - Definition: A list of attributes.
  - Reference: The fills counted as insulation in roofs.
- `/definitions/CalculationRulePreferencesUpdate/properties/shellInsulationFills` → `AttributeIds`
  - Definition: A list of attributes.
  - Reference: The fills counted as insulation in shells.
- `/definitions/LayoutPreferences/properties/masterItemsColor` → `ColorRGB`
  - Definition: RGB color.
  - Reference: The color master items are shown in on layouts, when useOwnMasterItemsColor is false.
- `/definitions/LayoutPreferencesUpdate/properties/masterItemsColor` → `ColorRGB`
  - Definition: RGB color.
  - Reference: The color master items are shown in on layouts, when useOwnMasterItemsColor is false.
- `/definitions/LegacyPreferences/properties/aboveHomeStoryLineTypeId` → `AttributeId`
  - Definition: The identifier of an attribute.
  - Reference: The line type of construction elements shown above their home story. It affects library parts only when their Use Symbol Linetypes checkbox is off, and not ghost story elements.
- `/definitions/LegacyPreferences/properties/belowHomeStoryLineTypeId` → `AttributeId`
  - Definition: The identifier of an attribute.
  - Reference: The line type of construction elements shown below their home story. It affects library parts only when their Use Symbol Linetypes checkbox is off, and not ghost story elements.
- `/definitions/LegacyPreferencesUpdate/properties/aboveHomeStoryLineTypeId` → `AttributeId`
  - Definition: The identifier of an attribute.
  - Reference: The line type of construction elements shown above their home story. It affects library parts only when their Use Symbol Linetypes checkbox is off, and not ghost story elements.
- `/definitions/LegacyPreferencesUpdate/properties/belowHomeStoryLineTypeId` → `AttributeId`
  - Definition: The identifier of an attribute.
  - Reference: The line type of construction elements shown below their home story. It affects library parts only when their Use Symbol Linetypes checkbox is off, and not ghost story elements.
- `/definitions/Document3DProjectionSetting/properties/persp/properties/pos` → `Coordinate2D`
  - Definition: 2D coordinate.
  - Reference: The position of the camera.
- `/definitions/Document3DProjectionSetting/properties/persp/properties/target` → `Coordinate2D`
  - Definition: 2D coordinate.
  - Reference: The position of the target.
- `/commands/GetZoneStampOfDefaults/response/properties/category` → `ZoneStampCategory`
  - Definition: The Zone Category used by the Zone tool defaults.
  - Reference: Absent when the defaults refer to no existing Zone Category.
- `/commands/ModifyBeams/input/properties/beamsWithDetails/items/properties/beamShape` → `BeamShape`
  - Definition: The geometric shape of a beam.
  - Reference: HorizontallyCurved needs a non-zero arcAngle, stored already or given in the same call; otherwise the beam stays as it was and the item's result carries a warning.
- `/commands/Get3DDocumentSettings/response/properties/settings` → `Document3DSettings`
  - Definition: The settings of a 3D Document on Archicad 26 and later, using API_DocumentFrom3DType field names.
  - Reference: The settings of the 3D Document, with the field names of API_DocumentFrom3DType.
- `/commands/Set3DDocumentSettings/input/properties/settings` → `Document3DSettings`
  - Definition: The settings of a 3D Document on Archicad 26 and later, using API_DocumentFrom3DType field names.
  - Reference: The settings to change, in the form Get3DDocumentSettings returns. Only the given keys are changed; arrays other than elemTypeFilter are replaced.
- `/commands/Set3DDocumentSettings/response/properties/settings` → `Document3DSettings`
  - Definition: The settings of a 3D Document on Archicad 26 and later, using API_DocumentFrom3DType field names.
  - Reference: The settings of the 3D Document, with the field names of API_DocumentFrom3DType.

## Description-expander correction and review disposition

The user identified that `tools/expand_schemas.py` predates the renderer description merge. [Draft #3222](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3222) updates the tool independently of the schema proposals. It combines distinct nonempty definition and caller descriptions in renderer order with a blank paragraph separator; `--ignore-descriptions` omits reference annotations too. Constraint siblings preserve their existing behavior. Recursive marker descriptions are retained and boolean targets stay boolean.

Tooling branch: `codex/expand-schema-descriptions`, final head `eac1d6514fc5b69cbb8ee23e2a7258d26ba6f093`. All **20 focused unit tests pass**, including direct parity with the actual JavaScript renderer, chains, recursion, empty/duplicate descriptions, caller isolation, annotation omission, constraint siblings, boolean targets and definition immutability. Using this updated expander on each source-generated candidate and the combined candidate confirms identical resolved contracts for all 836 commands.

Initial tooling Claude review was [clean](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3222#issuecomment-7307875360). The single [follow-up run](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/46626258319) covers the subsequent boolean-schema regression fix and also returned a [clean final verdict](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3222#issuecomment-7308234998). All six review discussions were read; no inline review threads were present.

Review corrections: views restored the SetPlaceSettings readback note. Preferences now share five equivalent AC25/modern 3D settings objects and their source enum, reusing the existing plan-connection and boundary-display enums; the narrower creation attribute contract remains separate. These add six new definitions, bringing the batch total to **152**. Claims that reference descriptions erase generic text were checked against actual renderer output and are not source defects.

Railing observation provenance inherited from the source: **Archicad 29 build 5101**. The schema retains the AC29 restrictions (single component edits not kept; segment 0 pattern reaches all segments; other segment patterns fail readback). Investigation-build wording is retained here rather than repeated as schema prose. No live verification was performed in this run.

The stairs/railings follow-up did not identify a source defect but retained a blocking verdict because its shell checks were refused by its tool permissions. Local current-main synthetic comparisons, enum/bounds/requiredness checks, renderer checks and updated-expander comparisons all pass. That verdict remains visible for human review; no third review was requested. This review-run tool restriction is separate from local sandbox approvals.

### Focused renderer evidence

- Dimensions and annotation, `Radial textPosition`: The position of radial dimension text relative to the dimension line (textPos).  Optional.
- Dimensions and annotation, `Radial textDirection`: The direction of radial dimension text (textWay).  Optional.
- Dimensions and annotation, `Angle textDirection`: The direction of dimension text: parallel or perpendicular to the dimension arc, or horizontal (API textWay).  Optional.
- Dimensions and annotation, `Level textContent`: Content of dimension text: Measured shows the level value; Custom shows customText.  Optional. Giving customText alone also switches to Custom.
- Dimensions and annotation, `Witness-point content`: Whether dimension text shows the measured value or custom text (API note contentType).  Uses the same content values as ModifyAssociativeDimensions.witnessPointTexts.
- Dimensions and annotation, `Default witness form`: The witness line form, including Unknown for an unrecognized value.  The dimension's default witness form; each witness point can have its own witnessForm.
- Stair settings and railings, `Railing pattern`: The railing pattern of a segment (API_RailingSegmentType::defPattern): the models of its inner posts, panels and baluster sets and its distribution. The model is written, then the inner posts, panels and baluster sets the railing already has are changed through the railing's memo, and each of them is read back. Archicad 29 does not take a change to a single one of them (innerPosts, panels, balusterSets), and makes every segment of a railing follow the pattern of its first segment: a pattern change of segment 0 reaches every segment, one of another segment is not kept and is reported as a failure.  Applied after balusterSets.
- Stair settings and railings, `Railing node post`: The post model of a node (API_RailingNodeType::defPost). Archicad generates the posts of a node from it; Archicad 29 does not take a change to a single post (posts) and regenerates it from this model.  Applied after posts.
- Stair settings and railings, `Railing toprail`: Changes to the top rail of a segment (API_RailingToprailType).  Applied after the fields of the segment.
- Preferences, records and 3D settings, `Zone-stamp category`: The Zone Category used by the Zone tool defaults.  Absent when the defaults refer to no existing Zone Category.
- Views, grids and images, `Shared railing options`: The railing options of the model view options (API_RailingModelViewOptions; Model View Options > Railing Options), every field by its API name: the railing components shown in the floor plan and the schematic 3D display. GetViewOptions and GetModelViewOptionDetails return all of them; SetViewOptions takes any of them and reads them back. Archicad 29 does not keep the railing2DDisplayComp* fields changed through ACAPI_Navigator_ChangeViewOptions, so SetViewOptions reports such a change as not kept.
- Views, grids and images, `Place-settings readback`: The geographic place, date and time settings. sunAngXY and sunAngZ are the sun position Archicad calculates for them, in radians.  Read back after the change.
- Openings, markers and GDL, `Opening linkedStatus`: Whether the opening's width and height are linked.  Left out when Archicad gives none.
- Openings, markers and GDL, `Favorite marker`: The marker stored with a Favorite for element types that have one.  Absent when the Favorite has no marker; that is not an error.

### Native CI snapshot

Checks are pinned to each final PR head; pending jobs are not counted as passes. No local SDK build was run.

| Draft | Successful | Pending | Failed |
| --- | ---: | ---: | ---: |
| [#3217](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3217) | 18 | 1 | 0 |
| [#3218](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3218) | 16 | 3 | 0 |
| [#3219](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3219) | 5 | 14 | 0 |
| [#3220](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3220) | 13 | 6 | 0 |
| [#3221](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3221) | 5 | 14 | 0 |
| [#3222](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3222) | 9 | 10 | 0 |

All proposals remain drafts for human review. No merge or ready-for-review action was requested.

## Rebase after #2520 — 2026-12-10

#2520 and #3230 merged on 2026-12-02, which ended the hold. All five drafts were 1,627 commits behind main `12e3991ec866fe6e22dc794b5667b8bd5fae0417`. #3218 still merged cleanly and is unchanged. #3217, #3219, #3220 and #3221 were rebased and force-pushed with a lease on their recorded tips.

| Draft | New head | Change |
| --- | --- | --- |
| [#3217](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3217) | `7c22b1fb3` | Conflict in `SetOpeningDetails`. Main's `not: {enum: [0.0]}` width/height, its new `linkedStatus` text and its shorter `transformation` text were moved into `OpeningExtrusionParametersUpdate` and `OpeningModificationData`. |
| [#3219](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3219) | `8234f99fc` | Conflicts carried into `ModelViewOptionDetails` (optional `modelViewOptionId`) and `PlaceInfo` (field descriptions). `PhotoRenderFormat` became `ImageFormat` (shared `ParseImageFileType`). `GridParameter` became `ElementGDLParameterData` (shared `ApplyParameter`). `Filter3DMode` is now generic. The `SetViewOptions` railing note was restored. Main's own `RenovationStatus` (with `Undefined`) collided, so the three-value enum stays inline in `RenovationStatusName`. `surfaceRGB` stays inline because main's 0–1 bounds on `ColorRGB` would otherwise narrow `CreateGraphicalOverrideRule`. 27 definitions. |
| [#3220](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3220) | `b113b1fe6` | Main's segment `height` bound and `finishSymbolId` were carried over. `StairRiserPositionInput` became `StairRiserPosition`: the reader writes only two values, the setter accepts the same two, and `StairRiserPartSettings` is also a read shape. The "confirmed on Archicad 29 build 5101" evidence was restored. 38 definitions. |
| [#3221](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3221) | `01133ba32` | Stacked on #3219. `Document3DFilterMode` became `Filter3DMode` (the same `API_3DFilterModeID` names). 30 definitions. Merge #3219 first. |

Validation with the schema merge check: each branch against main, #3221 against #3219, and all five merged in queue order against main. Each run compared 846 commands and 1,538 definitions and found 0 structural differences. A renderer-style description comparison found only intended rewording and the new `ElementGDLParameterData` text. No SDK build or live Archicad test was run.

Claude review was not run: `claude_pr_review.yml` is `disabled_manually` in Tapir, and all four dispatches returned HTTP 422. It needs a maintainer to re-enable it, or a human review instead.

Follow-ups: a separate acceptance PR to point `CreateGraphicalOverrideRule.surfaceRGB` at the bounded `ColorRGB`. Name the #3217 marker-update `oneOf` branches.
