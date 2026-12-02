"""Generate MkDocs reference pages and catalogue from the codegen manifest."""

from html.parser import HTMLParser
from collections import Counter
import json
from pathlib import Path

from mkdocs.exceptions import PluginError
from mkdocs.structure.files import File

from scripts.reference_pages import load_group_descriptions, load_manifest, reference_pages


class _Anchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = Counter()

    def handle_starttag(self, tag, attrs):
        if identifier := dict(attrs).get("id"):
            self.ids[identifier] += 1


_entries = []
_rendered = {}
_expected = set()


def on_pre_build(config):
    global _rendered
    _rendered = {}


def on_files(files, *, config):
    global _entries, _expected
    root = Path(config.config_file_path).resolve().parent
    manifest = load_manifest(root)
    pages, sections, _entries = reference_pages(manifest, load_group_descriptions(root, manifest))
    _expected = {record["id"] for record in manifest["types"]}
    _expected.update(command["id"] for group in manifest["groups"] for command in group["commands"])
    for path, content in pages.items():
        if existing := files.get_file_from_path(path):
            files.remove(existing)
        files.append(File.generated(config, path, content=content))
    for entry in _entries:
        entry["url"] = f"{files.get_file_from_path(entry.pop('src_uri')).url}#{entry['id']}"
    reference = next(item["Reference"] for item in config.nav if "Reference" in item)
    labels = {next(iter(section)) for section in sections}
    # mkdocs serve can reuse config; replace generated navigation on every build.
    reference[:] = [item for item in reference if not labels.intersection(item)]
    position = next(i for i, item in enumerate(reference) if "Command catalogue" in item) + 1
    reference[position:position] = sections
    return files


def on_page_content(html, *, page, config, files):
    if getattr(page, "meta", {}).get("reference_type_toc") == "letters":

        def compact_toc(items):
            kept = [item for item in items if not item.id.startswith("multiconn_archicad.models.")]
            for item in kept:
                item.children = compact_toc(item.children)
            return kept

        page.toc.items = compact_toc(page.toc.items)
    parser = _Anchors()
    parser.feed(html)
    for identifier, count in parser.ids.items():
        if identifier in _expected:
            if count > 1 or identifier in _rendered:
                raise PluginError(f"Duplicate reference definition: {identifier}")
            _rendered[identifier] = f"{page.url}#{identifier}"
    return html


def on_post_build(config):
    missing = _expected - _rendered.keys()
    if missing:
        raise PluginError(f"Reference definitions missing ({len(missing)}): {', '.join(sorted(missing)[:10])}")
    output = Path(config.site_dir) / "assets" / "command-catalogue.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(_entries, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
