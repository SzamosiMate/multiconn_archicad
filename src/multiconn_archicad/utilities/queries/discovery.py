"""Store searchable field snapshots and adapt source-specific metadata."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Iterator, Mapping
from typing import TYPE_CHECKING, Any, TypeAlias
from uuid import UUID

from multiconn_archicad.models.official import types as official
from multiconn_archicad.models.tapir.types import (
    ElementType,
    AttributeType,
    PropertyDetails,
    ToolDefaultProperties,
    ToolDefaultPropertyFilter,
)
from multiconn_archicad.utilities.identifiers import (
    ClassificationSystemIdLike,
    PropertyIdLike,
    normalize_classification_system_id,
    normalize_property_id,
)

from multiconn_archicad.utilities.server_versions import read_archicad_major

from .catalogue import FieldCatalogue, QueryFieldCatalogue, _reference_key
from .fields import (
    ClassificationCodeInfo,
    ClassificationInfo,
    ClassificationNameInfo,
    DatabaseInfo,
    DatabaseNameInfo,
    DatabaseReferenceIdInfo,
    ElementTypeInfo,
    FieldInfo,
    PropertyInfo,
    UnsupportedPropertyInfo,
    LayerInfo,
    LayerNameInfo,
    LayerCombinationInfo,
    LayerCombinationNameInfo,
)
from .sources import read_attribute_choices, read_project_databases
from .registry import TestRegistry
from .errors import UnsupportedPropertyTypeError
from .retired_properties import retired_property_ids
from .versioning import require_query_tapir_version

if TYPE_CHECKING:
    from multiconn_archicad.clients.unified_api.api import UnifiedApi

DiscoveredProperty: TypeAlias = PropertyInfo | UnsupportedPropertyInfo

BUILTIN_QUERY_FIELDS: tuple[FieldInfo[Any], ...] = (ElementTypeInfo(),)
CLASSIFICATION_FIELD_KINDS = ("classification", "classification_name", "classification_code")
LAYER_FIELD_KINDS = frozenset({"layer", "layer_name", "layer_combination", "layer_combination_name"})
DATABASE_FIELD_KINDS = frozenset({"database", "database_name", "database_reference_id"})


class PropertyCatalogue(FieldCatalogue[DiscoveredProperty, PropertyIdLike]):
    """Adapt property definitions through a registry, retaining unsupported fields."""

    kind = "property"

    def __init__(self, properties: Iterable[PropertyDetails], registry: TestRegistry):
        super().__init__(self._discover_properties(properties, registry))

    @staticmethod
    def _discover_properties(
        properties: Iterable[PropertyDetails],
        registry: TestRegistry,
    ) -> Iterator[tuple[UUID, DiscoveredProperty]]:
        for details in properties:
            field: DiscoveredProperty
            try:
                field = PropertyInfo(details, registry)
            except UnsupportedPropertyTypeError as error:
                field = UnsupportedPropertyInfo(details, str(error))
            yield details.propertyId.guid, field

    @staticmethod
    def _normalize_id(identifier: PropertyIdLike) -> UUID:
        return normalize_property_id(identifier).propertyId.guid

    # Narrow these selections to their concrete property types for callers.
    @property
    def supported(self) -> tuple[PropertyInfo, ...]:
        return tuple(field for field in self if isinstance(field, PropertyInfo))

    @property
    def unsupported(self) -> tuple[UnsupportedPropertyInfo, ...]:
        return tuple(field for field in self if isinstance(field, UnsupportedPropertyInfo))


class ClassificationCatalogue(FieldCatalogue[ClassificationInfo, ClassificationSystemIdLike]):
    """Index captured system fields, using the common catalogue operations."""

    kind = "classification"

    def __init__(self, fields: Iterable[ClassificationInfo]):
        super().__init__((field.system_id, field) for field in fields)

    def query_fields(self) -> Iterator[FieldInfo[Any]]:
        """Follow each system with the text fields for the names and IDs of its items."""
        for field in self:
            yield from (field, ClassificationNameInfo(field), ClassificationCodeInfo(field))

    @staticmethod
    def _normalize_id(identifier: ClassificationSystemIdLike) -> UUID:
        return normalize_classification_system_id(identifier).classificationSystemId.guid


def discover_row_catalogue(api: UnifiedApi, references: Iterable[Mapping[str, object]] | None) -> QueryFieldCatalogue:
    """Discover every field for browsing, or only the referenced ones."""
    metadata = api.read_header_metadata()
    require_query_tapir_version(api, metadata)
    if references is None:
        return _discover_browse_catalogue(api, read_archicad_major(api, metadata))
    return discover_referenced_catalogue(api, references)


def _discover_browse_catalogue(api: UnifiedApi, archicad_major: int) -> QueryFieldCatalogue:
    """Discover every field, and which of them a picker should offer."""
    properties = api.utilities.property.discover_query_fields()
    classifications = api.utilities.classification.discover_query_fields()

    # Below Archicad 28 the properties include fundamental built-ins, which repeat the user level ones.
    # They stay in the catalogue, so saved references to them resolve, but are not offered.
    browse_ids_by_kind = None
    if archicad_major < 28:
        browse_ids_by_kind = {"property": _property_ids_offered_before_28(api)}

    return QueryFieldCatalogue(
        [properties, classifications],
        fields=[
            *BUILTIN_QUERY_FIELDS,
            *_discover_layer_fields(api, LAYER_FIELD_KINDS),
            *_discover_database_fields(api, DATABASE_FIELD_KINDS),
        ],
        browse_ids_by_kind=browse_ids_by_kind,
        retired_ids=retired_property_ids(archicad_major),
    )


def _property_ids_offered_before_28(api: UnifiedApi) -> set[UUID]:
    """Return the custom and user level built-in properties, without the fundamental built-ins."""
    # API.GetAllPropertyIds would do this in one call, but Archicad 25 does not have it.
    names = api.official.property.get_all_property_names()
    resolved = api.official.property.get_property_ids(names)
    ids = {item.propertyId.guid for item in resolved if not isinstance(item, official.ErrorItem)}
    defaults = api.tapir.property.get_properties_of_tool_defaults(
        [kind for kind in ElementType if kind is not ElementType.UNKNOWN],
        filter=ToolDefaultPropertyFilter.USER_LEVEL_BUILT_IN,
    )
    for result in defaults:
        if isinstance(result, ToolDefaultProperties):
            ids.update(prop.propertyId.guid for prop in result.properties)
    return ids


def discover_referenced_catalogue(
    api: UnifiedApi, references: Iterable[Mapping[str, object]]
) -> QueryFieldCatalogue:
    """Discover each distinct referenced field once, for drafts or execution."""
    ids_by_kind: dict[str, dict[UUID, None]] = {}
    fixed_kinds: set[str] = set()
    for reference in references:
        key = _reference_key(reference)
        if key is None:
            continue
        kind, field_id = key
        if field_id is None:
            fixed_kinds.add(kind)
        else:
            ids_by_kind.setdefault(kind, {}).setdefault(field_id, None)

    catalogues: list[FieldCatalogue[Any, Any]] = []
    if property_ids := tuple(ids_by_kind.get("property", ())):
        catalogues.append(api.utilities.property.discover_query_fields(property_ids=property_ids))
    if system_ids := [guid for kind in CLASSIFICATION_FIELD_KINDS for guid in ids_by_kind.get(kind, ())]:
        catalogues.append(api.utilities.classification.discover_query_fields(system_ids))
    return QueryFieldCatalogue(
        catalogues,
        fields=[
            *BUILTIN_QUERY_FIELDS,
            *_discover_layer_fields(api, fixed_kinds & LAYER_FIELD_KINDS),
            *_discover_database_fields(api, fixed_kinds & DATABASE_FIELD_KINDS),
        ],
    )


def _discover_database_fields(api: UnifiedApi, kinds: Collection[str]) -> Iterator[FieldInfo[Any]]:
    """Build the requested database fields from one read of the Navigator."""
    selected = [model for model in (DatabaseInfo, DatabaseNameInfo, DatabaseReferenceIdInfo) if model._kind in kinds]
    if selected:
        databases = read_project_databases(api)
        yield from (model(databases) for model in selected)


def _discover_layer_fields(api: UnifiedApi, kinds: Collection[str]) -> Iterator[FieldInfo[Any]]:
    """Build the requested layer fields, reading each attribute type at most once."""
    for attribute_type, field_models in (
        (AttributeType.LAYER, (LayerInfo, LayerNameInfo)),
        (AttributeType.LAYER_COMBINATION, (LayerCombinationInfo, LayerCombinationNameInfo)),
    ):
        selected = [model for model in field_models if model._kind in kinds]
        if selected:
            attributes = read_attribute_choices(api, attribute_type)
            yield from (model(attributes) for model in selected)
