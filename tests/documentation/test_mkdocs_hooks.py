"""Check website links without changing the Markdown used in a checkout."""

from markdown import Markdown
from types import SimpleNamespace

from scripts.mkdocs_hooks import RepositoryLinks, repository_link
from scripts import mkdocs_hooks


def test_repository_links_preserve_revision_and_encoded_paths(tmp_path):
    docs = tmp_path / "documentation"
    docs.mkdir()
    source = docs / "guide.md"
    source.write_text("# Guide\n")
    target = tmp_path / "source files" / "types.py"
    target.parent.mkdir()
    target.write_text("# Types\n")
    link = repository_link(
        "../source%20files/types.py#L12",
        source=source,
        docs=docs,
        root=tmp_path,
        repo_url="https://github.com/example/project",
        revision="abc123",
    )
    assert link == "https://github.com/example/project/blob/abc123/source%20files/types.py#L12"


def test_internal_external_and_missing_links_are_not_hidden(tmp_path):
    docs = tmp_path / "documentation"
    docs.mkdir()
    source = docs / "guide.md"
    (docs / "other.md").write_text("# Other\n")
    for href in ["other.md#other", "#guide", "https://example.com", "../missing.py"]:
        assert (
            repository_link(
                href,
                source=source,
                docs=docs,
                root=tmp_path,
                repo_url="https://github.com/example/project",
                revision="abc123",
            )
            == href
        )


def test_markdown_links_change_but_code_examples_do_not(tmp_path):
    docs = tmp_path / "documentation"
    docs.mkdir()
    (tmp_path / "src").mkdir()
    extension = RepositoryLinks(
        root=tmp_path, docs=docs, repo_url="https://github.com/example/project", revision="abc123"
    )
    extension.source = docs / "guide.md"
    rendered = Markdown(extensions=[extension, "fenced_code"]).convert(
        "[Source](../src/)\n\n```text\n[Example](../src/)\n```"
    )
    assert 'href="https://github.com/example/project/tree/abc123/src"' in rendered
    assert "[Example](../src/)" in rendered


def test_virtual_page_links_use_their_documentation_path(tmp_path, monkeypatch):
    extension = RepositoryLinks(root=tmp_path, docs=tmp_path / "documentation", repo_url="", revision="")
    monkeypatch.setattr(mkdocs_hooks, "_links", extension)
    page = SimpleNamespace(file=SimpleNamespace(abs_src_path=None, src_uri="reference/generated.md"))
    mkdocs_hooks.on_page_markdown(
        "# Generated", page=page, config=SimpleNamespace(docs_dir=str(extension.docs)), files=None
    )
    assert extension.source == extension.docs / "reference/generated.md"
