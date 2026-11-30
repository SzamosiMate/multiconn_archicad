from typing import Any, Literal

from .base import APIModel

class UnionModel(APIModel): ...

def bind_variants(
    model: type[UnionModel],
    variants: Any,
    *,
    operator: Literal["anyOf", "oneOf"] = "anyOf",
    groups: tuple[tuple[str, ...], ...] | None = None,
) -> None: ...
def union_variants(model: Any) -> tuple[type[UnionModel], ...]: ...
