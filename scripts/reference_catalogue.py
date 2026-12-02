"""Build a command catalogue from the public Unified API without importing it."""

import ast
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
from urllib.parse import quote


def discover_commands(root: Path, repo_url: str, revision: str) -> list[dict[str, str]]:
    """Derive group names from the API containers, then index public methods."""
    entries = []
    api_root = root / "src" / "multiconn_archicad" / "clients" / "unified_api"
    api = ast.parse((api_root / "api.py").read_text(encoding="utf-8"))
    imports = {
        alias.asname or alias.name: (node.module, alias.name)
        for node in api.body
        if isinstance(node, ast.ImportFrom) and node.level == 1 and node.module
        for alias in node.names
    }
    for container in api.body:
        if not isinstance(container, ast.ClassDef) or container.name not in {"OfficialApi", "TapirApi"}:
            continue
        namespace = container.name.removesuffix("Api").lower()
        for assignment in ast.walk(container):
            if (
                not isinstance(assignment, ast.Assign)
                or not isinstance(assignment.value, ast.Call)
                or not isinstance(assignment.value.func, ast.Name)
            ):
                continue
            module_class = imports.get(assignment.value.func.id)
            if not module_class:
                continue
            for target in assignment.targets:
                if (
                    not isinstance(target, ast.Attribute)
                    or not isinstance(target.value, ast.Name)
                    or target.value.id != "self"
                    or target.attr.startswith("_")
                ):
                    continue
                module, class_name = module_class
                path = api_root.joinpath(*module.split(".")).with_suffix(".py")
                tree = ast.parse(path.read_text(encoding="utf-8"))
                command_class = next(
                    node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == class_name
                )
                for method in command_class.body:
                    if not isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)) or method.name.startswith("_"):
                        continue
                    summary = (ast.get_docstring(method) or "").split("\n\n", 1)[0]
                    source_path = quote(path.relative_to(root).as_posix(), safe="/")
                    entries.append(
                        {
                            "id": f"multiconn_archicad.clients.unified_api.{module}.{class_name}.{method.name}",
                            "name": method.name,
                            "namespace": namespace.title(),
                            "group": target.attr,
                            "call": f"api.{namespace}.{target.attr}.{method.name}",
                            "summary": " ".join(summary.split())[:240],
                            "url": f"{repo_url.rstrip('/')}/blob/{quote(revision, safe='')}/{source_path}#L{method.lineno}",
                            "destination": "Source",
                        }
                    )
    return sorted(entries, key=lambda entry: (entry["name"].casefold(), entry["id"]))


class _Anchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        if identifier := dict(attrs).get("id"):
            self.ids.add(identifier)


_entries = []
_rendered = {}


def on_pre_build(config):
    global _entries, _rendered
    root = Path(config.config_file_path).resolve().parent
    revision = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    _entries = discover_commands(root, config.repo_url, revision)
    _rendered = {}


def on_page_content(html, *, page, config, files):
    parser = _Anchors()
    parser.feed(html)
    for identifier in parser.ids:
        if identifier.startswith("multiconn_archicad.clients.unified_api."):
            _rendered.setdefault(identifier, f"{page.url}#{quote(identifier, safe='.')}")
    return html


def on_post_build(config):
    for entry in _entries:
        if url := _rendered.get(entry["id"]):
            entry.update(url=url, destination="Reference")
    output = Path(config.site_dir) / "assets" / "command-catalogue.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(_entries, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
