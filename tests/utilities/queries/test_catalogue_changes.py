"""Tell which project changes can make a catalogue out of date."""

import pytest

from multiconn_archicad.orchestration.project_changes import ChangeKind
from multiconn_archicad.utilities.queries import (
    ClassificationCatalogue,
    LayerInfo,
    PropertyCatalogue,
    PropertyTest,
    QueryFieldCatalogue,
)
from multiconn_archicad.utilities.queries import TestRegistry as Registry

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("catalogue", "affecting"),
    [
        (QueryFieldCatalogue([PropertyCatalogue([], Registry.from_union(PropertyTest))]), {ChangeKind.PROPERTIES}),
        (QueryFieldCatalogue([ClassificationCatalogue([])]), {ChangeKind.CLASSIFICATIONS}),
        (QueryFieldCatalogue(fields=[LayerInfo([])]), {ChangeKind.ATTRIBUTES}),
        (QueryFieldCatalogue(), set()),
    ],
)
def test_catalogue_is_affected_only_by_changes_of_its_sources(catalogue, affecting):
    for kind in ChangeKind:
        assert catalogue.is_affected_by({kind}) == (kind in affecting | {ChangeKind.PROJECT})
    assert not catalogue.is_affected_by(set())
