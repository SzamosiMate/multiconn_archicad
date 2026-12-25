# Tapir 3.1.0 upstream review, 2026-12-22

MultiConn ef607af uses [3.1.0](../codegen/tapir-3.1.0.md) with patch revision 8e3107a. See [active tracking](../../schema-patch-tracking.md) for consumers and aliases.

Compared [main b7e605857](https://github.com/ENZYME-APD/tapir-archicad-automation/commit/b7e605857e9a52626ba9eba881f51cd139066a69) with both existing PRs.

- [#4042](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4042) remained at 735fa406. The invalid selector check passed on AC28 and AC30. AC26 skipped it and the hotlink command lacks direct coverage.
- [#4044](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4044) advanced from 87a7ccd69 to bf3a39bab. Squashing the two updates preserved the tested tree of 3a43863cf. Preserved all four jamb depths and wallCutUsing on modification only. Document3DCreationData can evolve independently of DetailWorksheetCreationData.

The merge check preserved 849 commands and 1,750 existing definitions separately and together. Both orders produced tree e451428d2e219605cd3f6dcce7e670225dc6202a. Strict contract checks on #4044 reported no errors or notes across 776 checks. No new local native build or live test. Both PRs subsequently merged. The tree on main matches the tested combined tree.

The paired contour descriptions remain as in the submitted proposal.

- ModifyCurtainWallClasses.curtainWallsWithClasses[].frameClasses[].frameContour — "The contour of the frames of the class: a1 and a2 are each half of the frame width (a 60 mm wide frame has a1 and a2 of 0.03), b2 is the depth outside and b1 + b2 the whole depth."
- CurtainWallFrameContourUpdate — "The contour of the frame, as GetDetailsOfElements returns it. Only the given keys are changed."

## Creation and modification feasibility

Reviewed [Tapir main e4c2d6722](https://github.com/ENZYME-APD/tapir-archicad-automation/commit/e4c2d6722b64be07a7a3557d133ad82e59937a18) after both merges. See the [115 input paths and proposed names](../../schema-patch-tracking.md#permanent-item-mappings-selected-for-upstream-review). This initial assessment preceded implementation. See [the published drafts](#five-draft-proposals) for final scope.

Generated the 849 command schemas and 1,755 definitions from this revision. After applying MultiConn's numeric bound normalization, all 115 item contracts matched the unpatched 3.1.0 input. Nine paths already reference #4044 definitions. Simulated the remaining moves in memory with Tapir's reference checker and structural comparator. Each batch separately and both orders together produced zero structural differences. Both orders gave identical schema dictionaries.

- Creation covers 66 inline items and adds 65 definitions. Reuse `ElementsWrapper` for `CreateElementSets`, retaining the purpose on the array. Use `LineAttributeCreationData` for the attribute and `LineElementCreationData` for the drawing element. Enable `CommonSchema::Used` on `CloneProjectMapItemToViewMap` and `CreateViewsInViewMap`.
- Modification covers 40 inline items and adds 39 definitions. Share `WindowDoorRecreationData`, preserving both tools' wall restrictions and the default center offset. Use `MeshModificationItem` for the outer item because `MeshModificationData` already names its nested payload. Retain the eight recreation paths in their existing dictionary.
- For release adoption, 89 of the 106 new paths and all nine already covered paths have different client and proposed upstream names. Resolve the legacy names and nested patch paths before retiring local extractions. Leave required-only variants local.
- The two batches touch seven of the same C++ files plus the shared JSON. Of the 106 inline paths, 63 have a directly readable schema literal and 43 need inspection of C++ assembly. Twelve schema helpers appear in both batches. Prefer creation first, then modification against the updated source so unused helpers can be removed after the last caller moves. Check for additional callers and retain shared fragments while needed.
- This simulation assessed schema structure only. Later checks are recorded below. Preserve the existing text/runs selector. Avoid new bare references inside command input union alternatives.

## Separate acceptance changes

The local RGB substitution now runs with the seven missing object types in breaking source review. The published client schema is unchanged. Simulating the eight corrections on the same baseline produced 59 type additions through reference paths and six RGB bounds. The comparator reported 44 definition paths, eight input paths across `GetHotlinkDesignOptionTables` and `CreateGraphicalOverrideRule`, and 13 response paths. Keep these changes in one dedicated breaking PR. Analytical load alternatives remain deferred to a different PR.

## Five draft proposals

Based on [e4c2d6722](https://github.com/ENZYME-APD/tapir-archicad-automation/commit/e4c2d6722b64be07a7a3557d133ad82e59937a18). [Active tracking](../../schema-patch-tracking.md) records the affected input paths, aliases and release conditions. Analytical loads remain deferred.

| Draft and branch | Head | Claude review |
| --- | --- | --- |
| [#4453](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4453) `schema/creation-inputs` | [`024c06e03`](https://github.com/ENZYME-APD/tapir-archicad-automation/commit/024c06e0346418e8c55357d03604cc8edef533d5) | [Initial](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/51135874468). Clean. Common schema access now enables validation of existing navigator IDs. |
| [#4454](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4454) `schema/modification-inputs` | [`bbc456d36`](https://github.com/ENZYME-APD/tapir-archicad-automation/commit/bbc456d3602bfd3824a9271e60d557cb6e16f820) | [Initial](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/51135880332) and [follow-up](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/51147145488). Initial review clean. The later description edit was reverted to the original tree. |
| [#4455](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4455) `schema/shared-fields` | [`02217d672`](https://github.com/ENZYME-APD/tapir-archicad-automation/commit/02217d672b5dd1abd23d55b72dd93ec183dedb9a) | [Initial](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/51135887349) and [follow-up](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/51147152221). Initial review flagged hidden general text. The follow-up cleared the workaround, which was then reverted. The renderer issue remains open. |
| [#4456](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4456) `schema/input-selectors` | [`769521eef`](https://github.com/ENZYME-APD/tapir-archicad-automation/commit/769521eeffd24fa0a6c2b523dd3330220e3e2dd9) | [Initial](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/51135892429). Clean. The property column explanation moves to the branch that uses the shared ID wrapper. |
| [#4457](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4457) `schema/object-and-color-constraints` | [`4a8762bd5`](https://github.com/ENZYME-APD/tapir-archicad-automation/commit/4a8762bd596c65804f38619716f062a176222348) | [Initial](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/51135899109). Clean. The range tightening is intentional. |

### Integration and compatibility

- #4453 adds 65 definitions. #4454 is based on #4453 and adds 44 more, including the nested edits and `RenovationStatusWrite`. Check its base after #4453 merges. The two navigator commands in #4453 now supply definitions for their existing references, so malformed navigator IDs may be refused earlier by native validation.
- #4455 adds ten definitions. #4456 adds five. The direct `GetElementTable` oneOf references warrant native tests following #3211 and #4042. The marker alternatives and window selector remain in shared definitions. No generated client code, release pin or analytical load schema changed.
- All ten pairs produced identical merge trees in both directions. Merging #4453, #4454, #4455, #4456, #4457 and reversing the independent groups (#4457, #4456, #4455, #4453, #4454) produced tree `d3cbddff7c7311aa44428b5f285e15f02ea38933`. Verified exact definition contents against the union of branch edits and all 115 item references. The combined schema contains 1,879 definitions.
- Each of #4453–#4456 passed the source merge check with zero structural changes across 849 commands and 1,755 base definitions. #4457 and the full set reported the same 65 paths. Each was checked against the expected object type or RGB endpoint. The eight changed input paths belong to `GetHotlinkDesignOptionTables` and `CreateGraphicalOverrideRule`. The 13 response paths involve classification, favorite, property, railing, library and marker results. This intentional tightening requires separate human review outside the equivalent-schema queue.
- On the combined source, 9,109 recorded steps across 776 checks reported zero errors and zero notes. The contract checker skips 1,720 deliberate refusals. Separately, 77 Draft 4 cases covered selectors, renovation values, object types and RGB bounds. No local SDK build or live Archicad test. GitHub reported successful Windows builds for Archicad 25–30 on the initial heads. The revert commits on #4454 and #4455 skipped CI. Both require fresh checks before queueing. The other three heads passed their builds.
- The documentation table prefers caller text. Raw schema rendering combines both texts. Tested both rendering paths on 614 pairs without mutation. The follow-up edits duplicated general text to accommodate the table. The user chose to keep general and contextual text separate and address composition in the renderer and expander. The table can hide the general meaning until then. Check the renovation lookup and default node symbol guidance separately for missing source text.

<details>
<summary>New or revised reference and definition descriptions</summary>

- `ModelViewOptionGDLOptionUpdate/properties/supersetGuid` — Accepted as GetModelViewOptionDetails returns it, and not used.
  - `SupersetGuid` — The id of another option set that has all of the functionality of this one. When it is given, this set is filled but not shown in the Model View Options dialog.
- `ZoneDetails/properties/boundaryMethod` — Only present when isManual is false. A ReferenceLine zone's polygon can differ from the inner faces of the walls. Only such a zone uses polygonDisplay.
  - `ZoneBoundaryMethod` — How an automatic zone finds its boundary. ReferenceLine follows the reference lines of surrounding walls. InnerEdge follows their inner faces.
- `RailingRailEndChange/properties/baseConnection` — Controls how the end connects to the rail (API_RailingRailEndType::baseConnection).
  - `RailingRailConnectionBase` — How the connection meets the rails: horizontally or tangentially (API_RailingRailConnectionType::baseConnection).
- `RailingRailEndChange/properties/secondExtrusionMode` — Archicad sets ToHandrailSibling on both handrail ends when it is set on one.
  - `RailingRailEndSecondExtrusionMode` — How the length of the second extrusion is set: secondExtrusionLength, to the reference line, or to the other handrail (API_RailingRailEndType::secondExtrusionMode).
- `RailingNodePost/properties/symbolId` — Archicad's identifier of the symbol the posts of the node are drawn with (API_RailingPostType::symbID), as Archicad stores it. Left out when it is empty. ModifyRailings changes it with nodes[].post.symbolId.
  - `Guid` — A Globally Unique Identifier (or Universally Unique Identifier) in its string representation as defined in RFC 4122.
- `RailingNodeDetails/properties/post` — ModifyRailings changes it with nodes[].post.
  - `RailingNodePost` — The post model of the node (API_RailingNodeType::defPost), from which Archicad generates its posts.
- `CurtainWallSegmentDefaults/properties/segmentType` — Omitted when Archicad reports it as invalid.
  - `CurtainWallSegmentType` — Whether the segment is straight or an arc (API_CWSegmentType::segmentType).
- `CurtainWallSegmentDetails/properties/segmentType` — Omitted when Archicad reports it as invalid.
  - `CurtainWallSegmentType` — Whether the segment is straight or an arc (API_CWSegmentType::segmentType).
- `SectionElevationSettableDetails/properties/distantAreaUncutSurfaceFillType` — Not taken when a Section or an Elevation is made. Archicad keeps no value of its own written through the API (it keeps the shadow's). The item fails and the element is put back.
  - `DistantAreaUncutSurfaceFillType` — Method for displaying fills of uncut surfaces in the distant area.
- `SectionElevationDetails/properties/distantAreaUncutSurfaceFillType` — Reads back PenColor regardless of the value written in Archicad 27 and 30. A write is refused (see distantAreaShadowFillId).
  - `DistantAreaUncutSurfaceFillType` — Method for displaying fills of uncut surfaces in the distant area.
- `WindowDoorRecreationData/properties/elementId` — The window or door to recreate.
  - `ElementId` — The identifier of an element.
- `WindowDoorRecreationData/properties/ownerWallId` — The wall to place the new window or door in, as CreateWindows or CreateDoors takes it. It may be the current host wall. Polygonal walls are not supported.
  - `ElementId` — The identifier of an element.
- `ZoneModificationData/properties/boundaryMethod` — Written alone, last, and read back. Archicad keeps it on an automatic zone. On a manual zone the item fails, names the field and restores the zone.
  - `ZoneBoundaryMethod` — How an automatic zone finds its boundary. ReferenceLine follows the reference lines of surrounding walls. InnerEdge follows their inner faces.
- `GetElementTable/input/properties/columns/items/oneOf/1` — A property, its value as Archicad displays it (GetPropertyIds finds the id).
  - `PropertyIdArrayItem` — A wrapper containing the property identifier.
- `CreateGraphicalOverrideRule/input/properties/surfaceRGB` — Optional color override of the cut and uncut surfaces.
  - `ColorRGB` — RGB color.

</details>

## Analytical loads follow-up

[Draft #4460](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4460) on `3ce1945fda2a`, head `d9d244f9007a`, replaces three inline alternatives with identical named load records. [#2520](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/2520) corrected reference paths and [#4042](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4042) tested the pattern elsewhere. [#4056](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4056) layer handling remains intact. No local substitutions retired.

Preflight found zero structural changes across 849 commands and 1,879 definitions. Regenerated docs passed strict contracts across 776 checks with zero errors or notes. [Claude review](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/51287650636) flagged missing malformed-input coverage as blocking. The three related scenarios selected for `needs-test` do not exercise that failure path. The draft holds auto-merge. The schema queue excludes check files, so the PR description includes a standalone check for both malformed inputs and a liveness probe after each. Both schemas reject those inputs locally. Native confirmation remains outstanding.
