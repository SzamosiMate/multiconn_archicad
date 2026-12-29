"""Bound the elements that a query expression can match."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from multiconn_archicad.models.tapir.types import ElementType


def _intersect[T](first: frozenset[T] | None, second: frozenset[T] | None) -> frozenset[T] | None:
    if first is None or second is None:
        return second if first is None else first
    return first & second


def _unite[T](first: frozenset[T] | None, second: frozenset[T] | None) -> frozenset[T] | None:
    return None if first is None or second is None else first | second


@dataclass(frozen=True, slots=True)
class Candidates:
    """Limit what a search has to list. Listed elements still have to be evaluated.

    None means no limit. An empty set means that nothing can match. ``databases`` covers
    those that the Navigator shows.
    """

    types: frozenset[ElementType] | None = None
    databases: frozenset[UUID] | None = None

    def __and__(self, other: Candidates) -> Candidates:
        return Candidates(_intersect(self.types, other.types), _intersect(self.databases, other.databases))

    def __or__(self, other: Candidates) -> Candidates:
        return Candidates(_unite(self.types, other.types), _unite(self.databases, other.databases))
