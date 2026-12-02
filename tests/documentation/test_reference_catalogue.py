"""Check catalogue discovery without importing or executing generated modules."""

import json
from types import SimpleNamespace

from scripts import reference_catalogue


def test_catalogue_derives_public_groups_and_does_not_execute_modules(tmp_path):
    api_root = tmp_path / "src" / "multiconn_archicad" / "clients" / "unified_api"
    api_root.mkdir(parents=True)
    api_source = []
    for namespace in ("official", "tapir"):
        directory = api_root / namespace
        directory.mkdir()
        (directory / "element.py").write_text(
            'raise RuntimeError("Do not import")\n'
            "class ElementCommands:\n"
            '    def get_elements(self):\n        """Find elements."""\n'
            "    def _private_helper(self):\n        pass\n",
            encoding="utf-8",
        )
        api_source.append(
            f"from .{namespace}.element import ElementCommands as {namespace}Commands\n"
            f"class {namespace.title()}Api:\n"
            f"    def __init__(self, core):\n        self.element_listing = {namespace}Commands(core)\n"
        )
    (api_root / "api.py").write_text("\n".join(api_source), encoding="utf-8")
    entries = reference_catalogue.discover_commands(tmp_path, "https://github.com/example/repo", "abc123")
    assert len(entries) == 2
    assert len({entry["id"] for entry in entries}) == 2
    official = next(entry for entry in entries if entry["namespace"] == "Official")
    assert official["call"] == "api.official.element_listing.get_elements"
    assert official["group"] == "element_listing"
    assert official["summary"] == "Find elements."
    assert official["url"].endswith("/blob/abc123/src/multiconn_archicad/clients/unified_api/official/element.py#L3")


def test_rendered_reference_is_preferred_without_a_mapping_table(tmp_path, monkeypatch):
    identifier = "multiconn_archicad.clients.unified_api.official.element.ElementCommands.get_elements"
    monkeypatch.setattr(
        reference_catalogue,
        "_entries",
        [
            {"id": identifier, "url": "source-url", "destination": "Source"},
            {"id": "undocumented", "url": "other-source", "destination": "Source"},
        ],
    )
    monkeypatch.setattr(reference_catalogue, "_rendered", {})
    page = SimpleNamespace(url="reference/commands/official/element-listing/")
    reference_catalogue.on_page_content(f'<h3 id="{identifier}">get_elements</h3>', page=page, config=None, files=None)
    reference_catalogue.on_post_build(SimpleNamespace(site_dir=str(tmp_path)))
    entries = json.loads((tmp_path / "assets/command-catalogue.json").read_text(encoding="utf-8"))
    assert entries[0]["destination"] == "Reference"
    assert entries[0]["url"] == f"{page.url}#{identifier}"
    assert entries[1]["destination"] == "Source"
    assert entries[1]["url"] == "other-source"
