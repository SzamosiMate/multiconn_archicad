"""Validate GetDetailsOfElements using its requested fields and item variants."""

from typing import Any

from pydantic import ValidationError
from pydantic_core import InitErrorDetails

from multiconn_archicad.models.base import APIModel
from multiconn_archicad.models.tapir.commands import GetDetailsOfElementsParameters
from multiconn_archicad.models.tapir.types import (
    DetailsOfElement,
    ElementDetailsField,
    ElementHeaderFromOtherDatabase,
    ErrorItem,
    ProjectedDetailsOfElement,
)


class _DetailsResponse(APIModel):
    detailsOfElements: list[dict[str, Any]]


def _normalize_element_id(row: dict[str, Any]) -> dict[str, Any]:
    # Tapir 2.2.0 wraps this value twice, both for enumerated elements and when
    # elementId is selected explicitly. Accept the schema's flat value too.
    value = row.get("elementId")
    if isinstance(value, dict) and set(value) == {"elementId"}:
        inner = value["elementId"]
        if isinstance(inner, dict) and set(inner) == {"guid"}:
            return {**row, "elementId": inner}
    return row


def _require_fields(row: dict[str, Any], required: set[str]) -> None:
    errors: list[InitErrorDetails] = []
    for name in sorted(required):
        if name not in row:
            errors.append({"type": "missing", "loc": (name,), "input": row})
        elif row[name] is None:
            errors.append(
                {
                    "type": "value_error",
                    "loc": (name,),
                    "input": None,
                    "ctx": {"error": ValueError("A guaranteed returned field cannot be null")},
                }
            )
    if errors:
        raise ValidationError.from_exception_data("GetDetailsOfElements", errors)


def _validate_rows[DetailsT: APIModel](
    rows: list[dict[str, Any]],
    model: type[DetailsT],
    normal_required: set[str],
    header_required: set[str],
) -> list[DetailsT | ElementHeaderFromOtherDatabase | ErrorItem]:
    result: list[DetailsT | ElementHeaderFromOtherDatabase | ErrorItem] = []
    for index, raw in enumerate(rows):
        row = _normalize_element_id(raw)
        try:
            # An optional success model must never consume errors or headers.
            if "error" in row:
                result.append(ErrorItem.model_validate(row))
            elif "fromOtherDatabase" in row:
                _require_fields(row, header_required)
                result.append(ElementHeaderFromOtherDatabase.model_validate(row))
            else:
                _require_fields(row, normal_required)
                result.append(model.model_validate(row))
        except ValidationError as error:
            raise ValidationError.from_exception_data(
                "GetDetailsOfElements",
                [
                    InitErrorDetails(
                        type=item["type"],
                        loc=("detailsOfElements", index, *item["loc"]),
                        input=item["input"],
                        ctx=item.get("ctx", {}),
                    )
                    for item in error.errors(include_url=False)
                ],
            ) from error
    return result


def validate_element_details_response(
    response: Any,
    params: GetDetailsOfElementsParameters,
) -> list[DetailsOfElement | ElementHeaderFromOtherDatabase | ErrorItem]:
    """Validate complete reads with the original required details model."""
    rows = _DetailsResponse.model_validate(response).detailsOfElements
    identifiers = {"elementId"} if params.elements is None else set()
    return _validate_rows(rows, DetailsOfElement, identifiers, identifiers)


def require_projected_fields(params: GetDetailsOfElementsParameters) -> list[ElementDetailsField]:
    """Reject an explicit None before sending a projected read to Archicad."""
    if params.fields is None:
        raise ValidationError.from_exception_data(
            "GetDetailsOfElementsParameters", [InitErrorDetails(type="list_type", loc=("fields",), input=None)]
        )
    return params.fields


def validate_projected_element_details_response(
    response: Any,
    params: GetDetailsOfElementsParameters,
) -> list[ProjectedDetailsOfElement | ElementHeaderFromOtherDatabase | ErrorItem]:
    """Validate projections, requiring only fields guaranteed for each result variant."""
    fields = require_projected_fields(params)
    rows = _DetailsResponse.model_validate(response).detailsOfElements
    identifiers = {"elementId"} if params.elements is None else set()

    selected = {field.value for field in fields}
    if "elementId" in selected:
        identifiers.add("elementId")
    normal_required = {name for name, field in DetailsOfElement.model_fields.items() if field.is_required()} & selected
    header_required = selected & {"type", "floorIndex", "layerIndex", "drawIndex"}
    return _validate_rows(rows, ProjectedDetailsOfElement, normal_required | identifiers, header_required | identifiers)
