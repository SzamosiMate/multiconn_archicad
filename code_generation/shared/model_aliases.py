"""Python compatibility names emitted by both Tapir model splitters."""

TAPIR_TYPE_ALIASES = {
    "DrawingPrimitiveRenovationStatus": "RenovationStatusOrUndefined",
    "LineType": "LineTypeKind",
    "ElementPair": "ElementTrimPair",
    "CurtainWallFrameTypeUpdate": "CurtainWallFrameObjectType",
    "DimensionMarkerUpdate": "DimensionMarker",
    "RoofPivotEdgeUpdate": "RoofPivotEdgeChange",
    "StairBaselineEdgeData": "StairBaseLineEdge",
    "StairBaselineVertexData": "StairBaseLineVertex",
    "SymbolLabelTextDirection": "LabelTextDirection",
    "Angle": "AngleUnitFormat",
    "Area": "CalculationUnitAreaFormat",
    "ConflictPolicy": "FavoriteImportConflictPolicy",
    "FavoritesFromElement": "FavoriteFromElement",
    "FavoritesToApplyItem": "FavoriteToApply",
    "LibraryPart": "AvailableLibraryPart",
    "Settings": "CollisionCheckSettings",
    "SkippedSampleItem": "SkippedLibraryPart",
    "Volume": "CalculationUnitVolumeFormat",
    "GraphicOverrideRuleDetails": "GraphicOverrideRule",
    "MarkerGDLParameterDetails": "StoredGDLParameter",
    "MEPDomains": "MEPDomain",
    "MEPSystemDomain": "MEPDomain",
    "CoverFillOrientationType": "HatchOrientationType",
    "Level": "RoofLevel",
    "PivotLine": "RoofPivotLine",
    "PropertyExpressionUpdate": "PropertyDefinitionUpdate",
    "ElementIFCClassificationReferenceData": "ElementIFCClassificationReferenceUpdate",
    "FavoriteConflictPolicy": "FavoriteCreationConflictPolicy",
    "FavoriteSource": "FavoriteSettingsSource",
    "LibraryPartMetadataData": "LibraryPartMetadataUpdate",
    "LibraryPartScriptData": "LibraryPartScriptsUpdate",
    "AnalyticalExportElementPartId": "AnalyticalElementPartId",
    "ClassificationVisibilityElement": "ElementIdArrayItem",
    "ClassificationVisibilityAttribute": "AttributeIdArrayItem",
    "RoofCutBodyType": "ShellBaseCutBodyType",
    "ShellCutBodyType": "ShellBaseCutBodyType",
    "EdgeTrimType": "EdgeTrimTypeUpdate",
    "SegmentType": "StairBaselineSegmentType",
    "BreakLineAngleType": "StairBreakLineAngleType",
    "BreakLinePositionType": "StairBreakLinePositionType",
    "MorphingRule": "ShellMorphingRule",
    "RadialDimensionMarker": "DimensionMarker",
    "AnchorPoint": "SkylightAnchorPoint",
    "FixMode": "SkylightFixMode",
    "ElemPartId": "AnalyticalElementPartId",
}


def render_type_aliases(aliases: dict[str, str], definition_names: set[str]) -> str:
    """Render direct aliases after their targets, rejecting stale or conflicting names."""
    declarations = []
    for alias, target in sorted(aliases.items()):
        if alias in definition_names:
            raise ValueError(f"Compatibility alias '{alias}' conflicts with a generated definition.")
        if target not in definition_names:
            raise ValueError(f"Compatibility alias '{alias}' targets missing definition '{target}'.")
        declarations.append(f"{alias}: TypeAlias = {target}")
    return "\n\n\n".join(declarations)
