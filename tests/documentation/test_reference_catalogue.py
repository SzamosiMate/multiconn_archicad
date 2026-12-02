"""Manifest-driven pages, navigation and catalogue stay in sync without code imports."""

import json
import re
from types import SimpleNamespace

from mkdocs.exceptions import PluginError
from mkdocs.structure.files import Files
from mkdocs.structure.toc import AnchorLink, TableOfContents
import pytest

from scripts import reference_catalogue
from scripts.reference_pages import load_group_descriptions, load_manifest, reference_pages


@pytest.fixture
def project(tmp_path):
    prefix = "multiconn_archicad.models.official.types."
    method = "multiconn_archicad.clients.unified_api.official.element.ElementCommands.get_elements"
    manifest = {
        "format_version": 1,
        "groups": [
            {
                "namespace": "official",
                "name": "element_listing",
                "title": "Element Listing Commands",
                "module": "multiconn_archicad.clients.unified_api.official.element",
                "class": "ElementCommands",
                "commands": [
                    {
                        "id": method,
                        "name": "get_elements",
                        "call": "api.official.element_listing.get_elements",
                        "description": "Find elements.",
                        "models": ["multiconn_archicad.models.official.commands.Input"],
                    }
                ],
            }
        ],
        "types": [
            {
                "id": prefix + name,
                "name": name,
                "namespace": "official",
                "module": "multiconn_archicad.models.official.types",
                "kind": kind,
            }
            for name, kind in [("Element", "model"), ("Elements", "alias"), ("ElementType", "enum")]
        ],
        "reexports": [{"id": "multiconn_archicad.models.official.commands.Input", "target": prefix + "Element"}],
    }
    path = tmp_path / "code_generation/unified/reference_manifest.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(manifest), encoding="utf-8")
    docs = tmp_path / "documentation"
    docs.mkdir()
    descriptions = {"official": {"element_listing": "Find elements and read the current selection."}, "tapir": {}}
    (path.parent / "group_descriptions.json").write_text(json.dumps(descriptions), encoding="utf-8")
    config = SimpleNamespace(
        config_file_path=str(tmp_path / "mkdocs.yml"),
        docs_dir=str(docs),
        site_dir=str(tmp_path / "site"),
        use_directory_urls=True,
        plugins=SimpleNamespace(_current_plugin=None),
        nav=[{"Reference": [{"Command catalogue": "reference/commands/index.md"}]}],
    )
    return tmp_path, manifest, config


def test_manifest_controls_paths_types_and_group_descriptions(project, monkeypatch):
    root, manifest, config = project
    monkeypatch.setattr("scripts.reference_pages.TYPE_TOC_THRESHOLD", 2)
    pages, nav, entries = reference_pages(load_manifest(root), load_group_descriptions(root, manifest))
    command_page = pages["reference/commands/official/element-listing.md"]
    assert "Find elements and read the current selection." in command_page
    assert "```python" not in command_page
    assert "api.official.element_listing" in command_page
    assert "::: multiconn_archicad.clients.unified_api.official.element.ElementCommands" in command_page
    assert "show_docstring_raises: false" in command_page
    assert "../../models/official/index.md#multiconn_archicad.models.official.types.Element" in command_page
    assert sum("/models/" in path for path in pages) == 2
    types_page = pages["reference/models/official/index.md"]
    assert "## E\n" in types_page
    assert 'data-toc-threshold="2"' in types_page
    assert "show_root_toc_entry: false" in types_page
    assert {"Official types": "reference/models/official/index.md"} in nav
    assert list(nav[0]) == ["Tapir commands"]
    assert list(nav[1]) == ["Official commands"]
    index = json.loads(re.search(r"<script[^>]+data-type-index>(.*?)</script>", types_page).group(1))
    assert [index["prefix"] + symbol for symbol in index["symbols"]] == sorted(
        [record["id"] for record in manifest["types"]], key=lambda identifier: identifier.rsplit(".", 1)[-1].casefold()
    )
    assert all(f'id="reference-type-{number}"' in types_page for number in range(len(index["symbols"])))
    for record in manifest["types"]:
        assert sum(content.count("::: " + record["id"] + "\n") for content in pages.values()) == 1
    assert not any(
        "::: " + record["id"] + "\n" in content for record in manifest["reexports"] for content in pages.values()
    )
    assert len(entries) == 1
    assert entries[0]["summary"] == "Find elements."
    assert entries[0]["group"] == "element_listing"


def test_short_type_list_has_individual_toc_entries(project):
    root, manifest, config = project
    pages, nav, entries = reference_pages(manifest, load_group_descriptions(root, manifest))
    types_page = pages["reference/models/official/index.md"]
    assert "## E\n" not in types_page
    assert "show_root_toc_entry: true" in types_page
    assert "heading_level: 2" in types_page


def test_large_type_toc_keeps_letters_and_definition_anchors():
    letter = AnchorLink("E", "e", 2)
    letter.children = [AnchorLink("Element", "multiconn_archicad.models.official.types.Element", 3)]
    page = SimpleNamespace(meta={"reference_type_toc": "letters"}, toc=TableOfContents([letter]))
    assert reference_catalogue.on_page_content("<h2 id='e'>E</h2>", page=page, config=None, files=None)
    assert page.toc.items == [letter]
    assert not letter.children


@pytest.mark.parametrize("directory_urls", [True, False])
def test_virtual_pages_rebuild_navigation_and_catalogue_links(project, monkeypatch, directory_urls):
    root, manifest, config = project
    config.use_directory_urls = directory_urls
    monkeypatch.setattr(reference_catalogue, "_entries", [])
    monkeypatch.setattr(reference_catalogue, "_expected", set())
    monkeypatch.setattr(reference_catalogue, "_rendered", {})
    files = Files([])
    reference_catalogue.on_pre_build(config)
    reference_catalogue.on_files(files, config=config)
    first_nav = json.dumps(config.nav)
    reference_catalogue.on_files(files, config=config)
    assert json.dumps(config.nav) == first_nav
    assert len({file.src_uri for file in files}) == len(files)
    for file in files:
        assert file.abs_src_path is None
    method = manifest["groups"][0]["commands"][0]["id"]
    command_file = files.get_file_from_path("reference/commands/official/element-listing.md")
    ids = {method} | {record["id"] for record in manifest["types"]}
    for identifier in ids:
        reference_catalogue.on_page_content(
            f'<h2 id="{identifier}">Title</h2>', page=SimpleNamespace(url=command_file.url), config=config, files=files
        )
    reference_catalogue.on_post_build(config)
    entries = json.loads((root / "site/assets/command-catalogue.json").read_text(encoding="utf-8"))
    assert entries[0]["url"] == f"{command_file.url}#{method}"
    assert entries[0]["destination"] == "Reference"
    with pytest.raises(PluginError, match="Duplicate reference"):
        reference_catalogue.on_page_content(
            f'<h2 id="{method}">Duplicate</h2>', page=SimpleNamespace(url="other/"), config=config, files=files
        )
    reference_catalogue.on_pre_build(config)
    with pytest.raises(PluginError, match="Reference definitions missing"):
        reference_catalogue.on_post_build(config)


def test_missing_or_newer_manifest_fails_with_actionable_message(tmp_path):
    with pytest.raises(PluginError, match="Run the unified codegen"):
        load_manifest(tmp_path)
    path = tmp_path / "code_generation/unified/reference_manifest.json"
    path.parent.mkdir(parents=True)
    path.write_text('{"format_version": 2}', encoding="utf-8")
    with pytest.raises(PluginError, match="Unsupported reference manifest"):
        load_manifest(tmp_path)


@pytest.mark.parametrize("change", ["missing", "empty", "obsolete"])
def test_group_descriptions_must_match_the_manifest(project, change):
    root, manifest, config = project
    path = root / "code_generation/unified/group_descriptions.json"
    descriptions = json.loads(path.read_text(encoding="utf-8"))
    if change == "missing":
        del descriptions["official"]["element_listing"]
    elif change == "empty":
        descriptions["official"]["element_listing"] = " "
    else:
        descriptions["official"]["retired_group"] = "Old description."
    path.write_text(json.dumps(descriptions), encoding="utf-8")
    with pytest.raises(PluginError, match="Update .*group_descriptions.json"):
        load_group_descriptions(root, manifest)
