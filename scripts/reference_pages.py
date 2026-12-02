"""Plan reference pages from codegen's public-symbol manifest, without discovery rules."""

import json
from pathlib import Path
import posixpath

from mkdocs.exceptions import PluginError


TYPE_TOC_THRESHOLD = 80


def load_manifest(root: Path) -> dict:
    path = root / "code_generation/unified/reference_manifest.json"
    if not path.is_file():
        raise PluginError(f"Reference manifest missing: {path}. Run the unified codegen pipeline first.")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest.get("format_version") != 1:
        raise PluginError("Unsupported reference manifest format. Update the documentation generator.")
    return manifest


def load_group_descriptions(root: Path, manifest: dict) -> dict:
    path = root / "code_generation/unified/group_descriptions.json"
    if not path.is_file():
        raise PluginError(f"Command group descriptions missing: {path}")
    descriptions = json.loads(path.read_text(encoding="utf-8"))
    expected = {(group["namespace"], group["name"]) for group in manifest["groups"]}
    provided = {(namespace, name) for namespace, groups in descriptions.items() for name in groups}
    missing = expected - provided
    missing.update(
        (namespace, name)
        for namespace, name in expected & provided
        if not isinstance(descriptions[namespace][name], str) or not descriptions[namespace][name].strip()
    )
    obsolete = provided - expected
    if missing or obsolete:

        def names(items):
            return ", ".join(f"{namespace}.{name}" for namespace, name in sorted(items)) or "none"

        raise PluginError(
            f"Update {path}: missing or empty group descriptions: {names(missing)}; obsolete groups: {names(obsolete)}."
        )
    return descriptions


def filter_controls(category: str) -> str:
    singular = "type" if category == "types" else "command"
    threshold = f' data-toc-threshold="{TYPE_TOC_THRESHOLD}"' if category == "types" else ""
    placeholder = f"Filter {category} by name"
    return f'''<section class="reference-controls" data-reference-filter="{category}"{threshold} hidden>
  <div class="reference-query-row">
    <input id="{singular}-query" type="search" aria-label="Filter {category} by name" placeholder="{placeholder}" autocomplete="off" />
    <button type="button" data-clear>Clear</button>
  </div>
  <p data-filter-status role="status" aria-live="polite"></p>
</section>
<p data-filter-empty hidden>No {category} match. Try another name or clear the filter.</p>
'''


def relative_link(source: str, target: str) -> str:
    return posixpath.relpath(target, posixpath.dirname(source))


def reference_pages(manifest: dict, descriptions: dict) -> tuple[dict[str, str], list[dict], list[dict]]:
    """Return virtual Markdown, nav sections and catalogue entries from one index."""
    pages, nav, catalogue = {}, [], []
    type_locations = {}
    type_nav = []
    for namespace in ("official", "tapir"):
        records = sorted(
            [record for record in manifest["types"] if record["namespace"] == namespace],
            key=lambda record: (record["name"].casefold(), record["id"]),
        )
        path = f"reference/models/{namespace}/index.md"
        type_nav.append({f"{namespace.title()} types": path})
        grouped = len(records) > TYPE_TOC_THRESHOLD
        content = f"# {namespace.title()} types\n\n"
        if grouped:
            content = "---\nreference_type_toc: letters\n---\n\n" + content
        content += filter_controls("types") + "\n"
        prefix = f"multiconn_archicad.models.{namespace}."
        index = {"prefix": prefix, "symbols": [record["id"].removeprefix(prefix) for record in records]}
        content += (
            '<script type="application/json" data-type-index>'
            + json.dumps(index, separators=(",", ":"))
            + "</script>\n\n"
        )
        letter = None
        for number, record in enumerate(records):
            initial = record["name"][0].upper()
            if grouped and initial != letter:
                content += f"## {initial}\n\n"
                letter = initial
            type_locations[record["id"]] = f"{path}#{record['id']}"
            content += f'<div class="reference-type" id="reference-type-{number}" markdown="1">\n\n'
            content += f"Import from `{record['module']}`.\n\n"
            content += f"::: {record['id']}\n    options:\n      heading_level: {3 if grouped else 2}\n      show_root_toc_entry: {str(not grouped).lower()}\n      show_if_no_docstring: true\n      show_attribute_values: true\n\n"
            content += "</div>\n\n"
        pages[path] = content
    for record in manifest["reexports"]:
        type_locations[record["id"]] = type_locations[record["target"]]

    for namespace in ("tapir", "official"):
        commands_nav = []
        for group in manifest["groups"]:
            if group["namespace"] != namespace:
                continue
            path = f"reference/commands/{namespace}/{group['name'].replace('_', '-')}.md"
            title = group["title"].removesuffix(" Commands")
            commands_nav.append({title: path})
            content = f"# {title}\n\n{descriptions[namespace][group['name']].strip()}\n"
            content += f"\n\nAccess this group through `api.{namespace}.{group['name']}`.\n\n## Commands\n\n"
            content += filter_controls("commands") + "\n"
            errors = relative_link(path, "using-the-api/errors.md")
            content += f"For exceptions shared by Unified API commands, see [error handling]({errors}).\n\n"
            content += f"::: {group['module']}.{group['class']}\n    options:\n      show_root_heading: false\n      show_root_toc_entry: false\n      heading_level: 3\n      show_docstring_raises: false\n      members:\n"
            for command in group["commands"]:
                content += f"        - {command['name']}\n"
                catalogue.append(
                    {
                        "id": command["id"],
                        "name": command["name"],
                        "namespace": namespace.title(),
                        "group": group["name"],
                        "call": command["call"],
                        "summary": " ".join(command["description"].split())[:240],
                        "src_uri": path,
                        "destination": "Reference",
                    }
                )
            models = sorted({model for command in group["commands"] for model in command["models"]})
            content += "\n## Related types\n\nThese include the parameter and result models used inside the client. The command signatures above show what to pass and what is returned.\n\n"
            for model in models:
                target, anchor = type_locations[model].split("#", 1)
                content += f"- [`{model.rsplit('.', 1)[-1]}`]({relative_link(path, target)}#{anchor})\n"
            pages[path] = content
        nav.append({f"{namespace.title()} commands": commands_nav})
    nav.extend(type_nav)
    return pages, nav, sorted(catalogue, key=lambda record: (record["name"].casefold(), record["id"]))
