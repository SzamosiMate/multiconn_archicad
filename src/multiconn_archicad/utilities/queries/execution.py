"""Share read-only candidate listing, batch reads, and query evaluation."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, cast
from uuid import UUID

from multiconn_archicad.models.tapir import types as tapir
from multiconn_archicad.utilities.results.batch_results import BatchError, BatchResult, BatchSlot
from multiconn_archicad.utilities.results.query_results import FindElementsResult

from .context import ContextBuilder, EvaluationContext
from .discovery import DATABASE_FIELD_KINDS, discover_referenced_catalogue
from .fields import _DatabaseFieldInfo
from .models import Predicate, Query
from .project_databases import MAIN_DATABASE_ID, ProjectDatabases
from .sources import DATABASE_BY_ELEMENT, TYPE_MEMBERSHIP
from .validation import validate_query
from .versioning import require_query_tapir_version, validate_query_version

if TYPE_CHECKING:
    from multiconn_archicad.clients.unified_api.api import UnifiedApi


_DEFAULT_LISTING_FILTERS = (
    tapir.ElementFilter.INCLUDE_SUB_ELEM_OBJECTS,
    tapir.ElementFilter.IS_INDEPENDENT,
)


@dataclass(frozen=True, slots=True)
class PreparedQuery:
    """Carry the validated expression to evaluate, its source requests and database metadata.

    ``databases`` is None when the query has no database condition.
    """

    where: Predicate
    builder: ContextBuilder
    databases: ProjectDatabases | None


def prepare_query_execution(api: UnifiedApi, query: Query) -> PreparedQuery:
    """Validate the query, read field metadata, and prepare batched source requests."""
    if not isinstance(query, Query):
        raise TypeError("Expected a Query instance; parse query JSON with Query.model_validate_json() first")
    validate_query_version(query.schema_version)
    require_query_tapir_version(api, api.read_header_metadata())
    catalogue = discover_referenced_catalogue(api, query.where.field_references())
    validate_query(query, catalogue).raise_for_errors()
    builder = ContextBuilder()
    query.where.prepare(builder, fields=catalogue)
    database_fields = (catalogue.resolve({"kind": kind}) for kind in DATABASE_FIELD_KINDS)
    databases = next(
        (cast(_DatabaseFieldInfo[Any], field).databases for field in database_fields if field is not None), None
    )
    return PreparedQuery(query.where, builder, databases)


def _database_id(guid: UUID) -> tapir.DatabaseIdArrayItem:
    return tapir.DatabaseIdArrayItem(databaseId=tapir.DatabaseId(guid=guid))


def _listed_elements(
    response: tapir.ElementsWithExecutionResults, database_names: Sequence[str]
) -> list[tapir.ElementIdArrayItem]:
    """Return the listing, naming each database that Archicad could not read."""
    results: BatchResult[Any] = BatchResult.from_items(response.executionResultForDatabases or ())
    if len(database_names) == len(results.slots):
        results = BatchResult(
            tuple(
                BatchSlot.failure(BatchError.aggregate((slot.error,), context=name)) if slot.is_error else slot
                for name, slot in zip(database_names, results.slots)
            )
        )
    results.raise_for_errors("List query candidate databases")
    return response.elements


def _list_elements(
    api: UnifiedApi,
    type_bound: frozenset[tapir.ElementType] | None,
    databases: Sequence[tapir.DatabaseIdArrayItem],
    filters: Sequence[tapir.ElementFilter],
    database_names: Sequence[str] = (),
) -> list[tapir.ElementIdArrayItem]:
    if type_bound is None:
        response = api.tapir.element.get_all_elements(databases=list(databases), filters=list(filters))
        return list(_listed_elements(response, database_names))
    elements: list[tapir.ElementIdArrayItem] = []
    # Enum declaration order keeps results independent of set iteration.
    for element_type in tapir.ElementType:
        if element_type in type_bound:
            response = api.tapir.element.get_elements_by_type(
                element_type, databases=list(databases), filters=list(filters)
            )
            elements.extend(_listed_elements(response, database_names))
    return elements


def list_query_candidates(
    api: UnifiedApi,
    prepared: PreparedQuery,
    *,
    databases: Sequence[tapir.DatabaseIdArrayItem] | None,
    filters: Sequence[tapir.ElementFilter] | None,
) -> list[tapir.ElementIdArrayItem]:
    """List the element types and databases in which the expression can match.

    Without any database condition, search the main database only. The expression still has to
    be evaluated for the listed elements.
    """
    bound = prepared.where.candidates(prepared.databases)
    if bound.types == frozenset():
        return []
    filter_list = list(filters) if filters is not None else list(_DEFAULT_LISTING_FILTERS)
    if databases is not None:
        return _list_elements(api, bound.types, databases, filter_list)
    if prepared.databases is None:
        return _list_elements(api, bound.types, [_database_id(MAIN_DATABASE_ID)], filter_list)

    ordered = [guid for guid in prepared.databases.database_ids if bound.databases is None or guid in bound.databases]
    if not ordered:
        return []
    listed = _list_elements(
        api,
        bound.types,
        [_database_id(guid) for guid in ordered],
        filter_list,
        [_database_label(prepared.databases, guid) for guid in ordered],
    )
    return _keep_members(api, prepared.builder, listed, frozenset(ordered))


def _database_label(databases: ProjectDatabases, guid: UUID) -> str:
    item = databases.item_of_database(guid)
    return str(guid) if item is None else databases.path(item)


def _keep_members(
    api: UnifiedApi,
    builder: ContextBuilder,
    listed: Sequence[tapir.ElementIdArrayItem],
    searched: frozenset[UUID],
) -> list[tapir.ElementIdArrayItem]:
    """Drop elements that a searched database shows but does not contain.

    Sections and elevations also list the model elements they show. Elements whose
    database cannot be read stay, so that evaluation reports the error.
    """
    unique = list({item.elementId.guid: item for item in listed}.values())
    if not unique:
        return []
    memberships: Mapping[UUID, BatchSlot[UUID]] = DATABASE_BY_ELEMENT.load(api, unique, (None,))[None]
    builder.provide(DATABASE_BY_ELEMENT, None, memberships)
    return [
        item
        for item in unique
        if memberships[item.elementId.guid].is_error or memberships[item.elementId.guid].value in searched
    ]


def execute_query_candidates(
    api: UnifiedApi, prepared: PreparedQuery, elements: Sequence[tapir.ElementIdArrayItem]
) -> FindElementsResult:
    """Narrow candidates, load source data, and evaluate with validated field metadata."""
    if not elements:
        return FindElementsResult((), BatchResult(()))

    seen: set[UUID] = set()
    unique_candidates: list[tapir.ElementIdArrayItem] = []
    for element in elements:
        if element.elementId.guid not in seen:
            seen.add(element.elementId.guid)
            unique_candidates.append(element)

    type_bound = prepared.where.candidates(prepared.databases).types
    eligible_candidates = _narrow_candidates(api, unique_candidates, type_bound)
    context = _build_query_context(api, prepared.builder, eligible_candidates, type_bound)
    outcomes = _evaluate_candidates(prepared.where, unique_candidates, eligible_candidates, context)
    return FindElementsResult(tuple(unique_candidates), outcomes)


def _narrow_candidates(
    api: UnifiedApi,
    unique_candidates: list[tapir.ElementIdArrayItem],
    type_bound: frozenset[tapir.ElementType] | None,
) -> list[tapir.ElementIdArrayItem]:
    """Apply the overall type bound before preparing any predicate data."""
    if type_bound is None:
        return unique_candidates
    if not type_bound:
        return []
    return api.tapir.element.filter_elements(
        unique_candidates, element_types=[kind for kind in tapir.ElementType if kind in type_bound]
    )


def _build_query_context(
    api: UnifiedApi,
    builder: ContextBuilder,
    eligible_candidates: Sequence[tapir.ElementIdArrayItem],
    type_bound: frozenset[tapir.ElementType] | None,
) -> EvaluationContext:
    """Let predicates request data, reusing the completed candidate-bound filter."""
    if type_bound is not None:
        builder.provide(TYPE_MEMBERSHIP, type_bound, frozenset(item.elementId.guid for item in eligible_candidates))
    return builder.build(api, eligible_candidates)


def _evaluate_candidates(
    where: Predicate,
    unique_candidates: Sequence[tapir.ElementIdArrayItem],
    eligible_candidates: Sequence[tapir.ElementIdArrayItem],
    context: EvaluationContext,
) -> BatchResult[tapir.ElementIdArrayItem]:
    """Evaluate completed reads and translate Boolean decisions into element slots."""
    slots: list[BatchSlot[tapir.ElementIdArrayItem]] = []
    eligible_ids = {element.elementId.guid for element in eligible_candidates}
    for element in unique_candidates:
        guid = element.elementId.guid
        if guid not in eligible_ids:
            slots.append(BatchSlot.filtered())
            continue
        decision = where.evaluate(context, guid)
        if decision.is_error:
            slots.append(BatchSlot.failure(decision.error))
        elif decision.value:
            slots.append(BatchSlot.success(element))
        else:
            slots.append(BatchSlot.filtered())
    return BatchResult(tuple(slots))
