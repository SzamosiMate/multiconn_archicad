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
