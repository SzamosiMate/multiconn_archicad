"""Capture the databases of a project as the Project Map and Layout Book show them."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from uuid import UUID

# Tapir's DatabaseIdResolver gives the main database this fixed ID. Every story is in it.
MAIN_DATABASE_ID = UUID("d5d16dd4-093f-4674-895d-410d634d8c7e")


@dataclass(frozen=True, slots=True)
class DatabaseItemInfo:
    """Describe the main database, one viewpoint, one layout, or a group of them.

    ``database_id`` is None for a group.
    """

    item_id: UUID
    reference_id: str
    name: str
    parent_id: UUID | None
    children: tuple[UUID, ...]
    database_id: UUID | None

    @property
    def label(self) -> str:
        """Return the ID and name as the Navigator shows them, or explain the main database."""
        if self.database_id == MAIN_DATABASE_ID:
            return f"{self.name} (3D, Floor Plan)"
        if self.reference_id == self.name:  # master layouts
            return self.name
        return " ".join(part for part in (self.reference_id, self.name) if part)


# The Navigator has no item for it: it shows the stories, which have no databases of their own.
MAIN_DATABASE = DatabaseItemInfo(
    item_id=MAIN_DATABASE_ID,
    reference_id="",
    name="Main Database",
    parent_id=None,
    children=(),
    database_id=MAIN_DATABASE_ID,
)


class ProjectDatabases:
    """Keep the main database and the Navigator items, and find the item an element is on."""

    def __init__(self, navigator_items: Iterable[DatabaseItemInfo]):
        self._items = {item.item_id: item for item in (MAIN_DATABASE, *navigator_items)}
        self._by_database = {item.database_id: item for item in self.locations}

    @property
    def items(self) -> tuple[DatabaseItemInfo, ...]:
        """Return the main database, then items in depth-first Navigator order."""
        return tuple(self._items.values())

    @property
    def locations(self) -> tuple[DatabaseItemInfo, ...]:
        """Return the items that can hold elements, without the groups."""
        return tuple(item for item in self._items.values() if item.database_id is not None)

    @property
    def database_ids(self) -> tuple[UUID, ...]:
        """Return the databases in the order of the items."""
        return tuple(item.database_id for item in self.locations if item.database_id is not None)

    def __contains__(self, item_id: UUID) -> bool:
        return item_id in self._items

    def item(self, item_id: UUID) -> DatabaseItemInfo:
        return self._items[item_id]

    def item_of_database(self, database_id: UUID) -> DatabaseItemInfo | None:
        """Find an item, or None for a database that the Navigator does not show."""
        return self._by_database.get(database_id)

    def path(self, item: DatabaseItemInfo) -> str:
        """Join the labels from the top group down to the item."""
        labels = [item.label]
        while item.parent_id is not None:
            item = self._items[item.parent_id]
            labels.append(item.label)
        return " / ".join(reversed(labels))

    def is_in(self, item: DatabaseItemInfo, container_id: UUID) -> bool:
        """Report whether the item is the container or anywhere under it."""
        while item.item_id != container_id:
            if item.parent_id is None:
                return False
            item = self._items[item.parent_id]
        return True
