"""Build and validate all four Layer criteria offline; no Archicad is contacted."""

from uuid import UUID

from multiconn_archicad.utilities.queries import (
    LayerAttribute,
    LayerCombinationInfo,
    LayerCombinationNameInfo,
    LayerCombinationNamePredicate,
    LayerCombinationPredicate,
    LayerInfo,
    LayerNameInfo,
    LayerNamePredicate,
    LayerPredicate,
    Query,
    QueryFieldCatalogue,
    TextTest,
    TextOperator,
    validate_query,
)


def main() -> None:
    layers = (
        LayerAttribute(UUID(int=1), 1, "Archicad Layer"),
        LayerAttribute(UUID(int=2), 33, "A-Walls"),
    )
    combinations = (LayerAttribute(UUID(int=3), 5, "Documentation - Floor Plans"),)
    layer = LayerInfo(layers)
    combination = LayerCombinationInfo(combinations)
    fields = QueryFieldCatalogue(
        fields=[
            layer,
            LayerNameInfo(layers),
            combination,
            LayerCombinationNameInfo(combinations),
        ]
    )
    predicates = (
        LayerPredicate(test=layer.create_test(operator="is", value=layers[1].guid)),
        LayerNamePredicate(test=TextTest(operator=TextOperator.STARTS_WITH, value="A-")),
        LayerCombinationPredicate(test=combination.create_test(operator="is not", value=combinations[0].guid)),
        LayerCombinationNamePredicate(test=TextTest(operator=TextOperator.CONTAINS, value="Documentation")),
    )
    for predicate in predicates:
        query = Query(where=predicate)
        validate_query(query, fields).raise_for_errors()
        saved = query.model_dump_json()
        assert Query.model_validate_json(saved) == query
        print(saved)


if __name__ == "__main__":
    main()
