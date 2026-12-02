"""Keep repository-relative Markdown links useful in the generated website."""

from __future__ import annotations

from pathlib import Path
import subprocess
from urllib.parse import quote, unquote, urlsplit, urlunsplit

from markdown.extensions import Extension
from markdown.treeprocessors import Treeprocessor


def repository_link(href: str, *, source: Path, docs: Path, root: Path, repo_url: str, revision: str) -> str:
    """Point links outside docs/ at the same revision on GitHub."""
    url = urlsplit(href)
    if url.scheme or url.netloc or not url.path or url.path.startswith("/"):
        return href
    target = (source.parent / unquote(url.path)).resolve()
    if target.is_relative_to(docs) or not target.is_relative_to(root) or not target.exists():
        return href
    kind = "tree" if target.is_dir() else "blob"
    path = quote(target.relative_to(root).as_posix(), safe="/")
    absolute = f"{repo_url.rstrip('/')}/{kind}/{quote(revision, safe='')}/{path}"
    return urlunsplit((*urlsplit(absolute)[:3], url.query, url.fragment))


class RepositoryLinks(Extension):
    def __init__(self, *, root: Path, docs: Path, repo_url: str, revision: str):
        super().__init__()
        self.root, self.docs = root, docs
        self.repo_url, self.revision = repo_url, revision
        self.source: Path | None = None

    def extendMarkdown(self, md):
        md.treeprocessors.register(_RepositoryLinks(md, self), "repository_links", 5)


class _RepositoryLinks(Treeprocessor):
    def __init__(self, md, extension: RepositoryLinks):
        super().__init__(md)
        self.extension = extension

    def run(self, tree):
        extension = self.extension
        if extension.source is None:
            return tree
        for element in tree.iter("a"):
            if href := element.get("href"):
                element.set(
                    "href",
                    repository_link(
                        href,
                        source=extension.source,
                        docs=extension.docs,
                        root=extension.root,
                        repo_url=extension.repo_url,
                        revision=extension.revision,
                    ),
                )
        return tree


_links: RepositoryLinks | None = None


def on_config(config):
    global _links
    root = Path(config.config_file_path).resolve().parent
    revision = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    _links = RepositoryLinks(
        root=root, docs=Path(config.docs_dir).resolve(), repo_url=config.repo_url, revision=revision
    )
    config.markdown_extensions.append(_links)
    return config


def on_page_markdown(markdown, *, page, config, files):
    if _links is not None:
        _links.source = Path(config.docs_dir) / page.file.src_uri
    return markdown
