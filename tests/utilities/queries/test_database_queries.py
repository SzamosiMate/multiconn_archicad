"""Exercise database conditions: the main database, Navigator items and the search scope."""

from uuid import UUID

import pytest
from jsonschema import Draft202012Validator

from multiconn_archicad.errors import BatchOperationError
from multiconn_archicad.models.official import types as official
from multiconn_archicad.models.tapir import types as tapir
from multiconn_archicad.utilities.queries import (
    AllOf,
    AnyOf,
    DatabaseInfo,
    DatabaseNameInfo,
    DatabaseNamePredicate,
    DatabasePredicate,
    DatabaseReferenceIdInfo,
    DatabaseReferenceIdPredicate,
    DatabaseTest,
    InvalidFieldTestError,
    Query,
    QueryValidationError,
    TextTest,
    TreeChoice,
)
from multiconn_archicad.utilities.queries.editing import QueryRow, QueryRows, build_query

from .support import FakeProject, element, floor_plan_database, guids, navigator_item, set_navigator_trees, type_node

pytestmark = pytest.mark.unit

Kind = official.NavigatorItemType
Type = tapir.ElementType
MAIN = floor_plan_database().databaseId.guid
STORIES = UUID("8a3bbc57-86d6-407e-8b3c-3a862e32df3a")
SECTIONS = UUID("bb0f0cc3-23d7-422d-80a9-243fd993e3a3")
INTERIOR_ELEVATIONS = UUID("2a9bbf8f-b33a-47aa-87ba-928e007756df")
WORKSHEETS = UUID("ee0277c1-eca7-49c6-a0f8-e2a96a3e82d1")

GROUND, SEGMENT_GROUP, SEGMENT_1, SEGMENT_2, SHEET_A, SHEET_B, SHEET_C = [UUID(int=i) for i in range(102, 109)]
BOOK, COVER, SUBSET, PLAN, NESTED, DETAIL_PLAN, MASTERS, MASTER, SECTION = [UUID(int=i) for i in range(111, 120)]
VIEWPOINTS = (SEGMENT_1, SEGMENT_2, SHEET_A, SHEET_B, SHEET_C, COVER, PLAN, DETAIL_PLAN, MASTER)
DATABASES = {item: UUID(int=item.int + 100) for item in (*VIEWPOINTS, SECTION)}

WALL_0, WALL_1, LINE_0, LINE_A, TEXT_A, LINE_B, LINE_C, LINE_SEGMENT, DRAWING, DRAWING_NESTED, LOGO, NOTE = [
    UUID(int=i) for i in range(1, 13)
]
# Element: type, item it is on
ELEMENTS = {
    WALL_0: (Type.WALL, MAIN),
    WALL_1: (Type.WALL, MAIN),
    LINE_0: (Type.LINE, MAIN),
    LINE_A: (Type.LINE, SHEET_A),
    TEXT_A: (Type.TEXT, SHEET_A),
    LINE_B: (Type.LINE, SHEET_B),
    LINE_C: (Type.LINE, SHEET_C),
    LINE_SEGMENT: (Type.LINE, SEGMENT_2),
    DRAWING: (Type.DRAWING, PLAN),
    DRAWING_NESTED: (Type.DRAWING, DETAIL_PLAN),
    LOGO: (Type.PICTURE, MASTER),
    NOTE: (Type.TEXT, COVER),
}
MAIN_ELEMENTS = [WALL_0, WALL_1, LINE_0]
ELSEWHERE = [guid for guid in ELEMENTS if guid not in MAIN_ELEMENTS]


class DatabaseProject(FakeProject):
    """Hold elements in several databases; an interior elevation also shows a wall."""

    def __init__(self):
        super().__init__()
        self.types = {guid: kind for guid, (kind, _) in ELEMENTS.items()}
        self.database_of = {guid: DATABASES.get(item, MAIN) for guid, (_, item) in ELEMENTS.items()}
        self.shown = {DATABASES[SEGMENT_2]: [WALL_0]}
        self.failed: set[UUID] = set()
        self.database_errors: dict[UUID, tapir.ErrorItem] = {}
        api = self.api
        api.official.basic.get_product_info.return_value.version = 29
        api.official.classification.get_all_classification_systems.return_value = []
        self.set_trees()
        api.tapir.navigator.get_database_id_from_navigator_item_id.side_effect = lambda items: [
            tapir.DatabaseIdArrayItem(databaseId=tapir.DatabaseId(guid=DATABASES[item.navigatorItemId.guid]))
            for item in items
        ]
        api.tapir.application.get_containing_databases.side_effect = lambda elements: [
            self.database_errors.get(item.elementId.guid)
            or tapir.ContainingDatabase(
                databaseId=tapir.DatabaseId(guid=self.database_of[item.elementId.guid]),
                windowType=tapir.WindowType.FLOOR_PLAN,
                name="",
            )
            for item in elements
        ]

    def set_trees(self, *sections):
        item = navigator_item
        set_navigator_trees(
            self.api,
            project_map=[
                item(
                    Kind.UNDEFINED_ITEM,
                    "Stories",
                    item(Kind.STORY_ITEM, "Ground Floor", prefix="0.", guid=GROUND),
                    guid=STORIES,
                ),
                item(Kind.UNDEFINED_ITEM, "Sections", *sections, guid=SECTIONS),
                item(
                    Kind.UNDEFINED_ITEM,
                    "Interior Elevations",
                    item(
                        Kind.UNDEFINED_ITEM,
                        "Kitchen",
                        item(Kind.INTERIOR_ELEVATION_ITEM, "Kitchen", prefix="IE", guid=SEGMENT_1),
                        item(Kind.INTERIOR_ELEVATION_ITEM, "Kitchen", prefix="IE", guid=SEGMENT_2),
                        prefix="IE",
                        guid=SEGMENT_GROUP,
                    ),
                    guid=INTERIOR_ELEVATIONS,
                ),
                item(
                    Kind.UNDEFINED_ITEM,
                    "Worksheets",
                    item(Kind.WORKSHEET_ITEM, "Sheet A", prefix="W-1", guid=SHEET_A),
                    item(Kind.WORKSHEET_ITEM, "Sheet B", prefix="W-2", guid=SHEET_B),
                    item(Kind.WORKSHEET_ITEM, "Sheet C", prefix="X-1", guid=SHEET_C),
                    guid=WORKSHEETS,
                ),
                item(Kind.UNDEFINED_ITEM, "3D", item(Kind.AXONOMETRY3_D_ITEM, "Generic Axonometry")),
                item(Kind.UNDEFINED_ITEM, "Schedules", item(Kind.SCHEDULE_ITEM, "Walls", prefix="IES-01")),
            ],
            layout_book_id=BOOK,
            layout_book=[
                item(Kind.LAYOUT_ITEM, "Cover", guid=COVER),
                item(
                    Kind.SUBSET_ITEM,
                    "Plans",
                    item(
                        Kind.LAYOUT_ITEM,
                        "Ground Floor",
                        item(Kind.DRAWING_ITEM, "Placed view"),
                        prefix="A.01",
                        guid=PLAN,
                    ),
                    item(
                        Kind.SUBSET_ITEM,
                        "Details",
                        item(Kind.LAYOUT_ITEM, "Stairs", prefix="A.D.01", guid=DETAIL_PLAN),
                        prefix="A.D",
                        guid=NESTED,
                    ),
                    prefix="A",
                    guid=SUBSET,
                ),
                item(
                    Kind.MASTER_FOLDER_ITEM,
                    "Masters",
                    item(Kind.MASTER_LAYOUT_ITEM, "A4", prefix="A4", guid=MASTER),
                    guid=MASTERS,
                ),
            ],
        )

    def list_databases(self, kind, databases):
        guids_, results = [], []
        for database in (item.databaseId.guid for item in databases):
            if database in self.failed:
                results.append(
                    tapir.FailedExecutionResult(
                        success=False, error=tapir.Error(code=-1, message="Failed to switch to database")
                    )
                )
                continue
            results.append(tapir.SuccessfulExecutionResult())
            guids_ += [guid for guid, owner in self.database_of.items() if owner == database]
            guids_ += self.shown.get(database, [])
        return tapir.ElementsWithExecutionResults(
            elements=[element(guid) for guid in guids_ if kind is None or self.types[guid] == kind],
            executionResultForDatabases=results,
        )

    def list_all(self, *, databases=None, filters=None):
        return self.list_databases(None, databases)

    def list_type(self, kind, *, databases=None, filters=None):
        return self.list_databases(kind, databases)

    def listed_databases(self):
        calls = [
            *self.api.tapir.element.get_all_elements.call_args_list,
            *self.api.tapir.element.get_elements_by_type.call_args_list,
        ]
        return [[item.databaseId.guid for item in call.kwargs["databases"]] for call in calls]


@pytest.fixture
def project():
    project = DatabaseProject()
    yield project
    project.api.tapir.element.change_selection_of_elements.assert_not_called()


def on(item, operator="is"):
    return DatabasePredicate(test=DatabaseTest(operator=operator, value=item))


def named(value, operator="is"):
    return DatabaseNamePredicate(test=TextTest(operator=operator, value=value))


def numbered(value, operator="is"):
    return DatabaseReferenceIdPredicate(test=TextTest(operator=operator, value=value))


def all_of(*items):
    return AllOf(items=items)


def any_of(*items):
    return AnyOf(items=items)


def find(project, where):
    """Compare without order: searches list by database, supplied IDs keep their order."""
    return sorted(guids(project.api.utilities.element.find_elements(Query(where=where))))


LINES = type_node(Type.LINE)

CONDITIONS = [
    pytest.param(on(SHEET_A), [LINE_A, TEXT_A], id="worksheet"),
    pytest.param(on(WORKSHEETS), [LINE_A, TEXT_A, LINE_B, LINE_C], id="project-map-group"),
    pytest.param(on(SECTIONS), [], id="empty-group"),
    pytest.param(on(INTERIOR_ELEVATIONS), [LINE_SEGMENT], id="shown-elements-do-not-belong"),
    pytest.param(on(SEGMENT_GROUP), [LINE_SEGMENT], id="segments-of-one-interior-elevation"),
    pytest.param(on(SEGMENT_1), [], id="other-segment"),
    pytest.param(on(MAIN), MAIN_ELEMENTS, id="main-database"),
    pytest.param(on(MAIN, "is directly in"), [], id="nothing-is-directly-in-the-main-database"),
    pytest.param(on(MAIN, "is not"), ELSEWHERE, id="not-in-the-main-database"),
    pytest.param(
        on(SHEET_A, "is not"),
        [guid for guid in ELEMENTS if guid not in (LINE_A, TEXT_A)],
        id="not-a-worksheet-searches-all-others",
    ),
    pytest.param(on(BOOK), [DRAWING, DRAWING_NESTED, LOGO, NOTE], id="whole-layout-book"),
    pytest.param(on(BOOK, "is directly in"), [NOTE], id="directly-in-layout-book"),
    pytest.param(on(SUBSET), [DRAWING, DRAWING_NESTED], id="subset-with-nested-subsets"),
    pytest.param(on(SUBSET, "is directly in"), [DRAWING], id="subset-without-nested-subsets"),
    pytest.param(on(NESTED, "is directly in"), [DRAWING_NESTED], id="nested-subset"),
    pytest.param(on(PLAN, "is directly in"), [], id="nothing-is-directly-in-a-layout"),
    pytest.param(
        on(SUBSET, "is not directly in"),
        [guid for guid in ELEMENTS if guid != DRAWING],
        id="not-directly-in-subset",
    ),
    pytest.param(on(MASTERS), [LOGO], id="master-layouts"),
    pytest.param(named("sheet", "starts with"), [LINE_A, TEXT_A, LINE_B, LINE_C], id="name"),
    pytest.param(named("ground floor"), [DRAWING], id="name-ignores-stories"),
    pytest.param(named("main database"), MAIN_ELEMENTS, id="name-of-the-main-database"),
    pytest.param(named("Floor Plan", "contains"), [], id="name-ignores-the-explanation-in-the-label"),
    pytest.param(named("Plans"), [], id="name-ignores-groups"),
    pytest.param(numbered("w-", "starts with"), [LINE_A, TEXT_A, LINE_B], id="reference-id"),
    pytest.param(numbered(""), [*MAIN_ELEMENTS, NOTE], id="empty-reference-id"),
]


@pytest.mark.parametrize(("where", "expected"), CONDITIONS)
def test_search_and_supplied_elements_agree_on_database_conditions(project, where, expected):
    assert find(project, where) == sorted(expected)
    supplied = project.api.utilities.element.filter_elements_by_query(list(ELEMENTS), Query(where=where))
    assert sorted(guids(supplied)) == sorted(expected)


def test_three_worksheets_with_a_type_each(project):
    where = any_of(
        all_of(on(SHEET_A), type_node(Type.TEXT)), all_of(on(SHEET_B), LINES), all_of(on(SHEET_C), type_node(Type.TEXT))
    )
    assert find(project, where) == [TEXT_A, LINE_B]


@pytest.mark.parametrize(
    ("where", "expected"),
    [
        pytest.param(
            # One database condition ends the default, so the second alternative means lines anywhere.
            any_of(all_of(on(SHEET_A), type_node(Type.TEXT)), LINES),
            [LINE_0, LINE_A, TEXT_A, LINE_B, LINE_C, LINE_SEGMENT],
            id="alternative",
        ),
        pytest.param(
            any_of(all_of(on(SHEET_A), type_node(Type.TEXT)), all_of(on(MAIN), LINES)),
            [LINE_0, TEXT_A],
            id="alternative-in-the-main-database",
        ),
        pytest.param(any_of(on(SHEET_B), type_node(Type.WALL)), [WALL_0, WALL_1, LINE_B], id="leaf-alternatives"),
        pytest.param(all_of(any_of(on(SHEET_A), type_node(Type.WALL)), LINES), [LINE_A], id="group-inside-all"),
        pytest.param(
            all_of(any_of(on(SHEET_A), LINES), any_of(on(SHEET_B, "is not"), type_node(Type.TEXT))),
            [LINE_0, LINE_A, TEXT_A, LINE_C, LINE_SEGMENT],
            id="two-groups",
        ),
        pytest.param(
            all_of(on(WORKSHEETS), any_of(type_node(Type.TEXT), all_of(on(SHEET_A), LINES))),
            [LINE_A, TEXT_A],
            id="nested-condition",
        ),
        pytest.param(
            all_of(on(WORKSHEETS), any_of(LINES, on(SHEET_A))), [LINE_A, TEXT_A, LINE_B, LINE_C], id="mixed-group"
        ),
        pytest.param(all_of(on(SHEET_A), on(SHEET_B)), [], id="contradiction"),
    ],
)
def test_search_with_a_database_condition_uses_the_plain_expression(project, where, expected):
    assert find(project, where) == expected
    supplied = project.api.utilities.element.filter_elements_by_query(list(ELEMENTS), Query(where=where))
    assert guids(supplied) == expected


def test_only_searches_default_to_the_main_database(project):
    assert find(project, LINES) == [LINE_0]
    assert project.listed_databases() == [[MAIN]]
    supplied = project.api.utilities.element.filter_elements_by_query(list(ELEMENTS), Query(where=LINES))
    assert guids(supplied) == [LINE_0, LINE_A, LINE_B, LINE_C, LINE_SEGMENT]


def test_explicit_database_outside_the_navigator_is_searched(project):
    unknown = UUID(int=999)
    project.database_of[LINE_A] = unknown
    databases = [tapir.DatabaseIdArrayItem(databaseId=tapir.DatabaseId(guid=unknown))]
    where = all_of(on(MAIN, "is not"), on(WORKSHEETS, "is not"), on(BOOK, "is not"), on(INTERIOR_ELEVATIONS, "is not"))
    assert guids(project.api.utilities.element.find_elements(Query(where=where), databases=databases)) == [LINE_A]
    assert find(project, where) == []


def test_explicit_databases_replace_the_default_and_the_named_databases(project):
    sheet_b = tapir.DatabaseIdArrayItem(databaseId=tapir.DatabaseId(guid=DATABASES[SHEET_B]))
    where = any_of(on(SHEET_A), LINES)
    matches = project.api.utilities.element.find_elements(Query(where=where), databases=[sheet_b])
    assert guids(matches) == [LINE_B]
    assert project.listed_databases() == [[DATABASES[SHEET_B]]]


@pytest.mark.parametrize(
    ("where", "searched"),
    [
        (on(SHEET_A), [DATABASES[SHEET_A]]),
        (all_of(on(SHEET_A), named("Sheet", "starts with")), [DATABASES[SHEET_A]]),
        (any_of(on(SHEET_A), all_of(type_node(Type.WALL), LINES)), [MAIN, *(DATABASES[item] for item in VIEWPOINTS)]),
        (all_of(on(WORKSHEETS), on(SHEET_A, "is not")), [DATABASES[SHEET_B], DATABASES[SHEET_C]]),
        (on(MAIN), [MAIN]),
        (on(MAIN, "is not"), [DATABASES[item] for item in VIEWPOINTS]),
    ],
)
def test_only_databases_that_can_match_are_searched(project, where, searched):
    find(project, where)
    assert project.listed_databases() == [searched]


def test_nothing_is_listed_when_no_database_can_match(project):
    result = project.api.utilities.element.find_elements_result(Query(where=all_of(on(SHEET_A), on(SHEET_B))))
    assert result.candidates == ()
    assert project.listed_databases() == []


def test_query_without_a_database_condition_reads_no_database_metadata(project):
    find(project, LINES)
    project.api.official.navigator_tree.get_navigator_item_tree.assert_not_called()
    project.api.tapir.application.get_containing_databases.assert_not_called()
    assert project.listed_databases() == [[MAIN]]


def test_conditions_share_their_reads(project):
    find(project, any_of(on(WORKSHEETS), on(MAIN), named("Sheet A"), numbered("W-1")))
    api = project.api
    assert api.official.navigator_tree.get_navigator_item_tree.call_count == 2
    api.tapir.application.get_containing_databases.assert_called_once()
    api.tapir.project.get_stories.assert_not_called()


def test_unreadable_database_raises_with_its_name(project):
    project.failed = {DATABASES[SHEET_B]}
    with pytest.raises(BatchOperationError, match="Worksheets / W-2 Sheet B.*Failed to switch to database"):
        find(project, on(WORKSHEETS))
    assert find(project, on(SHEET_A)) == [LINE_A, TEXT_A]


@pytest.mark.parametrize("operator", ["is", "is not"])
def test_element_database_error_is_kept_for_negative_tests_too(project, operator):
    project.database_errors[LINE_A] = tapir.ErrorItem(error=tapir.Error(code=5, message="No database"))
    result = project.api.utilities.element.find_elements_result(Query(where=on(SHEET_A, operator)))
    if operator == "is not":
        result = project.api.utilities.element.filter_elements_by_query_result(
            [LINE_A], Query(where=on(SHEET_A, operator))
        )
        (slot,) = result.slots
    else:
        slot = result.outcomes.slots[guids(result.candidates).index(LINE_A)]
    assert slot.is_error
    assert "No database" in slot.error.message


def test_database_outside_the_navigator_matches_only_negative_tests(project):
    project.database_of[LINE_A] = UUID(int=999)
    filter_elements = project.api.utilities.element.filter_elements_by_query
    assert filter_elements([LINE_A], Query(where=on(WORKSHEETS))) == []
    assert guids(filter_elements([LINE_A], Query(where=on(WORKSHEETS, "is not")))) == [LINE_A]


@pytest.mark.parametrize("operator", ["is", "is not", "is directly in", "is not directly in"])
@pytest.mark.parametrize("item", [SECTION, STORIES, GROUND], ids=["deleted", "stories", "story"])
def test_missing_item_is_invalid_even_without_elements(project, operator, item):
    with pytest.raises(QueryValidationError, match="is not present in the project"):
        project.api.utilities.element.filter_elements_by_query([], Query(where=on(item, operator)))


def test_empty_project_map_group_stays_selectable(project):
    project.set_trees(navigator_item(Kind.SECTION_ITEM, "Section", prefix="S-01", guid=SECTION))
    project.database_of[LINE_A] = DATABASES[SECTION]
    assert find(project, on(SECTIONS)) == [LINE_A]
    project.set_trees()
    assert find(project, on(SECTIONS)) == []


def test_browse_offers_one_shared_tree_with_paths(project):
    catalogue = project.api.utilities.element.discover_query_fields()
    entries = [entry.field for entry in catalogue.browse_fields() if entry.group_path == ("Database",)]
    assert [type(field) for field in entries] == [DatabaseInfo, DatabaseNameInfo, DatabaseReferenceIdInfo]
    assert [field.name for field in entries] == ["Database", "Database Name", "Database ID"]
    assert len({id(field.databases) for field in entries}) == 1

    schema = entries[0].test_schema()
    Draft202012Validator.check_schema(schema)
    choices = {choice["title"]: choice["const"] for choice in schema["properties"]["value"]["oneOf"]}
    assert list(choices) == [
        "Main Database (3D, Floor Plan)",
        "Sections",
        "Interior Elevations",
        "Interior Elevations / IE Kitchen",
        "Interior Elevations / IE Kitchen / IE Kitchen",
        "Worksheets",
        "Worksheets / W-1 Sheet A",
        "Worksheets / W-2 Sheet B",
        "Worksheets / X-1 Sheet C",
        "Layout Book",
        "Layout Book / Cover",
        "Layout Book / A Plans",
        "Layout Book / A Plans / A.01 Ground Floor",
        "Layout Book / A Plans / A.D Details",
        "Layout Book / A Plans / A.D Details / A.D.01 Stairs",
        "Layout Book / Masters",
        "Layout Book / Masters / A4",
    ]
    assert choices["Layout Book / A Plans"] == str(SUBSET)

    tree = entries[0].describe_test_inputs({}).fields[1]
    assert [root.label for root in tree.roots] == [title for title in choices if " / " not in title]
    plans = next(choice for choice in tree.roots[-1].children if choice.value == str(SUBSET))
    stairs = TreeChoice(str(DETAIL_PLAN), "A.D.01 Stairs")
    assert plans == TreeChoice(
        str(SUBSET),
        "A Plans",
        (TreeChoice(str(PLAN), "A.01 Ground Floor"), TreeChoice(str(NESTED), "A.D Details", (stairs,))),
    )

    described = {item["item_id"]: item for item in entries[0].describe()["items"]}
    assert described[str(SUBSET)]["children"] == [str(PLAN), str(NESTED)]
    assert described[str(SUBSET)]["database_id"] is None
    assert described[str(PLAN)]["parent_id"] == str(SUBSET)
    assert described[str(MAIN)] == {
        "item_id": str(MAIN),
        "reference_id": "",
        "name": "Main Database",
        "label": "Main Database (3D, Floor Plan)",
        "parent_id": None,
        "children": [],
        "database_id": str(MAIN),
    }


def test_scoped_refresh_reads_only_the_navigator(project):
    rows = [QueryRow(predicate={"kind": kind}) for kind in ("database", "database_name")]
    catalogue = project.api.utilities.element.discover_query_fields(rows)
    assert isinstance(catalogue.resolve({"kind": "database"}), DatabaseInfo)
    assert catalogue.resolve({"kind": "database_reference_id"}) is None
    project.api.tapir.property.get_all_properties.assert_not_called()
    project.api.tapir.attribute.get_attributes_by_type.assert_not_called()


def test_field_rejects_another_test_and_a_missing_item(project):
    catalogue = project.api.utilities.element.discover_query_fields([QueryRow(predicate={"kind": "database"})])
    field = catalogue.resolve({"kind": "database"})
    with pytest.raises(InvalidFieldTestError, match="requires DatabaseTest"):
        field.validate(TextTest(operator="is", value="Sheet A"))
    with pytest.raises(InvalidFieldTestError, match="is not present"):
        field.validate(DatabaseTest(operator="is", value=SECTION))


def test_editor_row_builds_and_round_trips(project):
    predicate = {"kind": "database", "test": {"kind": "database", "operator": "is directly in", "value": str(SUBSET)}}
    rows = QueryRows(rows=[QueryRow(predicate=predicate)])
    built = build_query(QueryRows.model_validate_json(rows.model_dump_json()))
    assert built.query is not None, built.issues
    assert Query.model_validate_json(built.query.model_dump_json()) == built.query
    assert find(project, built.query.where) == [DRAWING]
