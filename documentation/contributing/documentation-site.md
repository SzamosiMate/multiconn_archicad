# Preview and build the documentation

The site uses Material for MkDocs and the Markdown in `documentation/`.
Run these commands from the repository root:

```bash
uv sync --locked --group docs
uv run --locked --group docs mkdocs serve
```

Open the address printed by MkDocs. Changes to a page or the configuration
reload the preview. Check navigation, code blocks, search, and the architecture
diagram in both light and dark mode.

To check the complete static build:

```bash
uv run --locked --group docs mkdocs build --strict
```

The output goes to the ignored `site/` folder. Fix warnings instead of disabling
strict mode. The full navigation, theme, Markdown extensions, and Mermaid
configuration are in [`mkdocs.yml`](../../mkdocs.yml).

## Links to files outside the site

Keep links between guides relative. Links to source files, tests, examples,
skills, and generation reports can also stay repository-relative in Markdown.
A build hook converts those outside-site links to GitHub URLs for the checked-out
commit. Files and folders remain browsable on GitHub; they are not copied into
the public documentation site.

This keeps the source Markdown useful in a checkout and pins a release site's
source links to that release's code. Missing links remain visible to the build's
validation rather than being silently replaced.
