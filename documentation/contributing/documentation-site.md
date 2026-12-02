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

## Generated command reference

The Element listing sample uses mkdocstrings to read command signatures and
docstrings from `src/`. Its linked model page uses the Griffe Pydantic extension
to extract field descriptions. Both are rebuilt by `mkdocs serve` and
`mkdocs build`; no separate API-generation command is needed.

[`reference_extension.py`](../../scripts/reference_extension.py) adapts the
library's dynamic Pydantic base for static analysis and normalizes parameter
entries that have a type but no description. It changes documentation metadata
only. Source inspection is static: the build does not import MultiConn Archicad
or connect to Archicad.

Maintain descriptions in the schemas and code generator. The Markdown pages
select which objects to display and add short examples; they do not copy the
command signatures or model fields.

### Reference layout

Use `docstring_section_style` in `mkdocs.yml` to choose lists or tables for
parameters and returns. The command page disables repeated `Raises` sections
with `show_docstring_raises: false` and links to the shared error guide.

Custom templates under
[`scripts/reference_templates/`](../../scripts/reference_templates/) show each
model's fields in one code block and each enum's values in one code block.
Field descriptions become comments; type links remain clickable. Keep this
content generated from the source rather than maintaining a second list of
fields or enum values. The reference stylesheet adjusts spacing within generated
objects without changing the guide layout.

### Reference filters

[`reference_catalogue.py`](../../scripts/reference_catalogue.py) builds
`site/assets/command-catalogue.json` from public methods of the command groups
exposed by `OfficialApi` and `TapirApi`. Group names and calling paths come from
those containers rather than a maintained mapping. Rendered object anchors are
detected during the build, so commands link to reference blocks as those become
available. Other entries link to their source at the checked-out commit.

The [command catalogue](../reference/commands/index.md) searches command names
across groups and shows 50 results per page. Exact name matches come first.
Choosing a namespace limits the group dropdown to its groups. A selected group
is retained when available in the new namespace, otherwise it resets to all groups.
Filters are saved in the URL so a filtered list can be shared or reloaded.
Command-group pages and type pages filter their definitions directly, by name,
and hide unmatched table-of-contents entries. Type sections with no matching
definitions are hidden too. Without JavaScript, the references remain readable.

The controls live in `documentation/javascripts/reference.js`. Check namespace
and group filters, pagination, no-match messages, clear buttons, keyboard focus,
and links to reference blocks when changing them. Serve the built site over HTTP
for this check; opening the HTML directly from disk does not support fetching
the catalogue index reliably.

## Links to files outside the site

Keep links between guides relative. Links to source files, tests, examples,
skills, and generation reports can also stay repository-relative in Markdown.
A build hook converts those outside-site links to GitHub URLs for the checked-out
commit. Files and folders remain browsable on GitHub; they are not copied into
the public documentation site.

This keeps the source Markdown useful in a checkout and pins a release site's
source links to that release's code. Missing links remain visible to the build's
validation rather than being silently replaced.

## Publish with a GitHub release

The [documentation workflow](../../.github/workflows/docs.yml) runs when a GitHub
release is published. It checks out that release's tag, installs the locked
documentation dependencies, builds with `--strict`, and deploys to GitHub Pages.
Pull requests and branch pushes do not publish the site.

Before the first release using this workflow:

1. In the repository's **Settings → Pages**, set **Source** to **GitHub Actions**.
2. If the `github-pages` environment restricts deployment branches or tags,
   allow your release tags in **Settings → Environments → github-pages**.
3. Include the site configuration, lockfile, and workflow in the release tag.

The site will be available at
[szamosimate.github.io/multiconn_archicad](https://szamosimate.github.io/multiconn_archicad/).
Each published release, including a prerelease, replaces the current site;
there is no separate site for each version.

If publishing fails, open the **Publish documentation** run in GitHub Actions,
fix the cause, and rerun the failed jobs. A rerun still builds the original
release tag. Changes to the documentation need a new release to reach the site.
