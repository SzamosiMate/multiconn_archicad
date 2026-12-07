"""Internal Unified API parsing for full and projected element details."""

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


def _parse_details_response[DetailsT: APIModel](
    response: Any,
    model: type[DetailsT],
) -> list[DetailsT | ElementHeaderFromOtherDatabase | ErrorItem]:
    result: list[DetailsT | ElementHeaderFromOtherDatabase | ErrorItem] = []
    for index, raw in enumerate(_DetailsResponse.model_validate(response).detailsOfElements):
        row = _normalize_element_id(raw)
        try:
            # An optional success model must never consume errors or headers.
            if "error" in row:
                result.append(ErrorItem.model_validate(row))
            elif "fromOtherDatabase" in row:
                result.append(ElementHeaderFromOtherDatabase.model_validate(row))
            else:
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


def parse_element_details_response(
    response: Any,
) -> list[DetailsOfElement | ElementHeaderFromOtherDatabase | ErrorItem]:
    """Parse full reads using the original details model."""
    return _parse_details_response(response, DetailsOfElement)


def require_projected_fields(params: GetDetailsOfElementsParameters) -> list[ElementDetailsField]:
    """Reject an explicit None before sending a projected read to Archicad."""
    if params.fields is None:
        raise ValidationError.from_exception_data(
            "GetDetailsOfElementsParameters", [InitErrorDetails(type="list_type", loc=("fields",), input=None)]
        )
    return params.fields


def parse_projected_element_details_response(
    response: Any,
) -> list[ProjectedDetailsOfElement | ElementHeaderFromOtherDatabase | ErrorItem]:
    """Parse returned fields without checking Tapir's field-selection behavior."""
    return _parse_details_response(response, ProjectedDetailsOfElement)
