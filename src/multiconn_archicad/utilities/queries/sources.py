"""Load raw query columns, project metadata, and element-type membership."""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import UUID

from multiconn_archicad.models.official import types as official
from multiconn_archicad.models.tapir import types as tapir
from multiconn_archicad.utilities.results.batch_results import BatchGrid, BatchResult, BatchSlot
from multiconn_archicad.utilities.identifiers import normalize_attribute_id

from .context import ContextSource
from .layer_data import LayerAttribute, LayerCombinationData
from .project_databases import DatabaseItemInfo, ProjectDatabases

if TYPE_CHECKING:
    from multiconn_archicad.clients.unified_api.api import UnifiedApi

    from .fields import ClassificationInfo


@dataclass(frozen=True, slots=True)
class ColumnData[T]:
    """View one typed column, sharing the grid and row index with other columns."""

    grid: BatchGrid[T]
    row_indices: Mapping[UUID, int]
    column: int

    def value(self, element_id: UUID) -> BatchSlot[T]:
        """Return the original successful/error slot for one element."""
        return self.grid.rows[self.row_indices[element_id]].slots[self.column]


class PropertyValuesSource(ContextSource[UUID, ColumnData[str]]):
    """Read every distinct requested property in one batch for all candidates."""

    def load(
        self, api: UnifiedApi, elements: Sequence[tapir.ElementIdArrayItem], keys: Sequence[UUID]
    ) -> Mapping[UUID, ColumnData[str]]:
        grid = api.utilities.property.get_property_values_per_element_result(elements, keys, use_si_units=True)
        rows = {element.elementId.guid: index for index, element in enumerate(elements)}
        return {key: ColumnData(grid, rows, column) for column, key in enumerate(keys)}


class ClassificationValuesSource(ContextSource[UUID, ColumnData[UUID | None]]):
    """Read all requested systems together, retaining row and cell errors."""

    def load(
        self,
        api: UnifiedApi,
        elements: Sequence[tapir.ElementIdArrayItem],
        keys: Sequence[UUID],
    ) -> Mapping[UUID, ColumnData[UUID | None]]:
        grid = api.utilities.classification.get_classifications_per_element_result(elements, keys)
        rows = {element.elementId.guid: index for index, element in enumerate(elements)}
        return {key: ColumnData(grid, rows, column) for column, key in enumerate(keys)}


class ClassificationFieldsSource(ContextSource[UUID, "ClassificationInfo"]):
    """Identify per-execution classification metadata; this object stores no data.

    Normal search/filter execution provides the validation snapshot to the builder,
    so load() is skipped. Direct prepare/build callers load missing metadata here.
    """

    def load(
        self,
        api: UnifiedApi,
        elements: Sequence[tapir.ElementIdArrayItem],
        keys: Sequence[UUID],
    ) -> Mapping[UUID, ClassificationInfo]:
        catalogue = api.utilities.classification.discover_query_fields(keys)
        return {key: catalogue[key] for key in keys}


class TypeMembershipSource(ContextSource[frozenset[tapir.ElementType], frozenset[UUID]]):
    """Use FilterElements to obtain matching GUIDs for each distinct type set."""

    def load(
        self,
        api: UnifiedApi,
        elements: Sequence[tapir.ElementIdArrayItem],
        keys: Sequence[frozenset[tapir.ElementType]],
    ) -> Mapping[frozenset[tapir.ElementType], frozenset[UUID]]:
        candidates = list(elements)
        memberships: dict[frozenset[tapir.ElementType], frozenset[UUID]] = {}
        for types in keys:
            # Enum declaration order makes request payloads reproducible.
            ordered_types = [kind for kind in tapir.ElementType if kind in types]
            matching_elements = api.tapir.element.filter_elements(candidates, element_types=ordered_types)
            memberships[types] = frozenset(item.elementId.guid for item in matching_elements)
        return memberships


def read_attribute_choices(api: UnifiedApi, attribute_type: tapir.AttributeType) -> tuple[LayerAttribute, ...]:
    headers = api.tapir.attribute.get_attributes_by_type(attribute_type).attributes
    return tuple(LayerAttribute(item.attributeId.guid, int(item.index), item.name) for item in headers)


class AttributeChoicesSource(ContextSource[tapir.AttributeType, Mapping[int, LayerAttribute]]):
    """Read GUID/index/name headers for each requested attribute domain once."""

    def load(
        self, api: UnifiedApi, elements: Sequence[tapir.ElementIdArrayItem], keys: Sequence[tapir.AttributeType]
    ) -> Mapping[tapir.AttributeType, Mapping[int, LayerAttribute]]:
        return {
            attribute_type: {item.index: item for item in read_attribute_choices(api, attribute_type)}
            for attribute_type in keys
        }


class ElementLayerIndicesSource(ContextSource[None, Mapping[UUID, BatchSlot[int]]]):
    """Read only element layer indices, preserving each element's errors."""

    def load(
        self, api: UnifiedApi, elements: Sequence[tapir.ElementIdArrayItem], keys: Sequence[None]
    ) -> Mapping[None, Mapping[UUID, BatchSlot[int]]]:
        details = api.tapir.element.get_projected_details_of_elements(
            list(elements), fields=[tapir.ElementDetailsField.LAYER_INDEX]
        )
        batch: BatchResult[float | None] = BatchResult.from_items(details, accessor=lambda item: item.layerIndex)
        values: dict[UUID, BatchSlot[int]] = {}
        for element, value in zip(elements, batch.slots, strict=True):
            guid = element.elementId.guid
            if value.is_error:
                values[guid] = BatchSlot.failure(value.error)
                continue
            index = value.value
            if index is None or not index.is_integer():
                values[guid] = BatchSlot.failure(f"Cannot interpret layer index {index!r} as an integer")
            else:
                values[guid] = BatchSlot.success(int(index))
        return {None: values}


class LayerCombinationsSource(ContextSource[None, Mapping[UUID, LayerCombinationData]]):
    """Read saved combination names and visibility without evaluating queries."""

    def load(
        self, api: UnifiedApi, elements: Sequence[tapir.ElementIdArrayItem], keys: Sequence[None]
    ) -> Mapping[None, Mapping[UUID, LayerCombinationData]]:
        attributes = read_attribute_choices(api, tapir.AttributeType.LAYER_COMBINATION)
        if not attributes:
            return {None: {}}
        results = api.tapir.attribute.get_layer_combinations([normalize_attribute_id(item.guid) for item in attributes])
        batch: BatchResult[tapir.LayerCombinationAttributeDetails] = BatchResult.from_items(
            results, accessor=lambda item: item.layerCombination
        )
        batch.raise_for_errors("Query layer combination visibility")
        combinations = {
            details.attributeId.guid: LayerCombinationData(
                details.name,
                frozenset(layer.attributeId.guid for layer in details.layers if not layer.isHidden),
            )
            for details in batch.successes
        }
        return {None: combinations}


_VIEWPOINT_TYPES = frozenset(
    {
        official.NavigatorItemType.SECTION_ITEM,
        official.NavigatorItemType.ELEVATION_ITEM,
        official.NavigatorItemType.INTERIOR_ELEVATION_ITEM,
        official.NavigatorItemType.WORKSHEET_ITEM,
        official.NavigatorItemType.DETAIL_ITEM,
        official.NavigatorItemType.DOCUMENT_FROM3_D_ITEM,
        official.NavigatorItemType.LAYOUT_ITEM,
        official.NavigatorItemType.MASTER_LAYOUT_ITEM,
    }
)
_LAYOUT_GROUP_TYPES = frozenset(
    {
        official.NavigatorItemType.LAYOUT_BOOK_ROOT_ITEM,
        official.NavigatorItemType.SUBSET_ITEM,
        official.NavigatorItemType.MASTER_FOLDER_ITEM,
    }
)
# Archicad gives these Project Map groups the same GUID in every project. Naming them keeps a
# query for "Sections" valid in a project without sections. Their names are localized.
_PROJECT_MAP_GROUP_IDS = frozenset(
    UUID(value)
    for value in (
        "bb0f0cc3-23d7-422d-80a9-243fd993e3a3",  # Sections
        "c7294757-6640-4b47-b4e9-7fc9275f9e6d",  # Elevations
        "2a9bbf8f-b33a-47aa-87ba-928e007756df",  # Interior Elevations
        "ee0277c1-eca7-49c6-a0f8-e2a96a3e82d1",  # Worksheets
        "2afa9dd8-39b8-46f8-b83f-90632ab714e8",  # Details
        "23ddf3d7-fe29-465f-a9db-923c58d19ab8",  # 3D Documents
    )
)


def _find_navigator_item(root: official.NavigatorItem, kind: official.NavigatorItemType) -> official.NavigatorItem:
    pending = [root]
    while pending:
        item = pending.pop()
        if item.type is kind:
            return item
        pending.extend(child.navigatorItem for child in item.children or ())
    raise ValueError(f"Archicad returned a navigator tree without a {kind.value}")


def _navigator_children(item: official.NavigatorItem) -> list[official.NavigatorItem]:
    """Keep the children that hold elements, or can group items that do."""
    children = [child.navigatorItem for child in item.children or ()]
    return [
        child
        for child in children
        if child.type in _VIEWPOINT_TYPES
        or child.type in _LAYOUT_GROUP_TYPES
        or child.navigatorItemId.guid in _PROJECT_MAP_GROUP_IDS
        or _navigator_children(child)  # groups the segments of one interior elevation
    ]


def _walk_navigator_items(
    items: Sequence[official.NavigatorItem], parent_id: UUID | None = None
) -> Iterator[tuple[official.NavigatorItem, UUID | None, tuple[UUID, ...]]]:
    """Yield each kept item with its parent and kept children, depth first."""
    for item in items:
        children = _navigator_children(item)
        yield item, parent_id, tuple(child.navigatorItemId.guid for child in children)
        yield from _walk_navigator_items(children, item.navigatorItemId.guid)


def read_project_databases(api: UnifiedApi) -> ProjectDatabases:
    """Read the Project Map and Layout Book items that hold elements, and their groups."""
    maps = official.NavigatorItemMapType
    project_map, layout_book = (
        api.official.navigator_tree.get_navigator_item_tree(official.OtherNavigatorTreeId(type=kind)).rootItem
        for kind in (maps.PROJECT_MAP, maps.LAYOUT_BOOK)
    )
    types = official.NavigatorItemType
    roots = [
        *_navigator_children(_find_navigator_item(project_map, types.PROJECT_MAP_ROOT_ITEM)),
        # Archicad names this item after the project.
        _find_navigator_item(layout_book, types.LAYOUT_BOOK_ROOT_ITEM).model_copy(
            update={"prefix": "", "name": "Layout Book"}
        ),
    ]
    entries = list(_walk_navigator_items(roots))

    viewpoints = [item for item, _, _ in entries if item.type in _VIEWPOINT_TYPES]
    database_ids: dict[UUID, UUID] = {}
    if viewpoints:
        databases = api.tapir.navigator.get_database_id_from_navigator_item_id(
            [
                tapir.NavigatorItemIdArrayItem(navigatorItemId=tapir.NavigatorItemId(guid=item.navigatorItemId.guid))
                for item in viewpoints
            ]
        )
        for item, database in zip(viewpoints, databases, strict=True):
            database_ids[item.navigatorItemId.guid] = database.databaseId.guid

    return ProjectDatabases(
        (
            DatabaseItemInfo(
                item_id=item.navigatorItemId.guid,
                reference_id=item.prefix,
                name=item.name,
                parent_id=parent_id,
                children=children,
                database_id=database_ids.get(item.navigatorItemId.guid),
            )
            for item, parent_id, children in entries
        )
    )


class ProjectDatabasesSource(ContextSource[None, ProjectDatabases]):
    """Identify the project's databases; bound execution provides the discovered ones."""

    def load(
        self, api: UnifiedApi, elements: Sequence[tapir.ElementIdArrayItem], keys: Sequence[None]
    ) -> Mapping[None, ProjectDatabases]:
        return {None: read_project_databases(api)}


class DatabaseByElementSource(ContextSource[None, Mapping[UUID, BatchSlot[UUID]]]):
    """Map each element to the one database it belongs to, or to the error of reading it.

    A section also lists the model elements it shows. Those belong to the main database.
    """

    def load(
        self, api: UnifiedApi, elements: Sequence[tapir.ElementIdArrayItem], keys: Sequence[None]
    ) -> Mapping[None, Mapping[UUID, BatchSlot[UUID]]]:
        databases = api.tapir.application.get_containing_databases(list(elements))
        batch: BatchResult[UUID] = BatchResult.from_items(databases, accessor=lambda item: item.databaseId.guid)
        return {None: {element.elementId.guid: slot for element, slot in zip(elements, batch.slots, strict=True)}}


PROPERTY_VALUES = PropertyValuesSource()
CLASSIFICATION_VALUES = ClassificationValuesSource()
CLASSIFICATION_FIELDS = ClassificationFieldsSource()
TYPE_MEMBERSHIP = TypeMembershipSource()
ATTRIBUTE_CHOICES = AttributeChoicesSource()
ELEMENT_LAYER_INDICES = ElementLayerIndicesSource()
LAYER_COMBINATIONS = LayerCombinationsSource()
PROJECT_DATABASES = ProjectDatabasesSource()
DATABASE_BY_ELEMENT = DatabaseByElementSource()
