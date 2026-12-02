# Work on the library

### Contributions

Ideas, bug fixes, and small, focused improvements are welcome. For larger features, architectural changes, or major rewrites, please [open an issue](https://github.com/SzamosiMate/multiconn_archicad/issues) to discuss the approach before investing in a pull request. I may prefer to work through those changes myself as part of understanding and shaping the design.

AI-assisted contributions are welcome. Please keep pull request descriptions short and in plain language: explain the problem, your solution, and how you checked it. For larger changes in particular, understand the proposed implementation and be ready to discuss the design and trade-offs.

## Set up the environment

Install the repository's development environment from its root:

```bash
uv sync --all-groups --extra dialog-handlers
```

Use the public API at the boundary between connection management and operations.
Keep Archicad domain logic independent of UI frameworks. Check the current
[utility contracts](../utilities/element_query_reference.md) before extending them.
Follow the [utility design conventions](utilities-design.md) when adding helpers
or result containers.

## Check a change

Run the relevant existing tests for the changed behavior. The routine CI command
is shown in the [test workflow](../../.github/workflows/test.yml):

```bash
uv run pytest --cov=src/multiconn_archicad --cov-report=xml
```

Use focused test paths during development. Generated/code-generation suites can
need separate attention; see the [code-generation brief](../../code_generation/documentation/archicad_api_codegen_brief.md)
for the current checks. A mocked test pass is not evidence that a command works
against every Archicad version.

## Recover a stalled package release

If an outage leaves CI stuck, manually run **Publish release** from `main`,
with the existing published release tag. A manual run bypasses the CI requirement:

```bash
gh workflow run release.yml --ref main -f tag=v0.11.0 --repo SzamosiMate/multiconn_archicad
```

Use the tag of the release being recovered. The publisher builds that release's
exact commit, checks the package version and distributions, tests installation,
publishes to PyPI and attaches the files to the GitHub release. Draft releases
are rejected; releases with both package files already attached are skipped.
The recovery support must already be on `main`.

Automatic publishing still requires successful CI from `test.yml` for a push to
`main` at the exact tagged commit. A newer run that is still running or failed
keeps automatic publishing blocked.

## Skills and workflows

The repository's agent workflows live in `.agents/skills/`. Each `SKILL.md`
explains its scope and steps; they are not a checklist for every contribution.

| Skill | Use it for |
| --- | --- |
| [multiconn-documentation](../../.agents/skills/multiconn-documentation/SKILL.md) | Maintaining guides, examples, writing/diagram conventions, and reviewing changes since the last documentation checkpoint. |
| [multiconn-codegen](../../.agents/skills/multiconn-codegen/SKILL.md) | Auditing generated output, regenerating clients, or updating the pinned Tapir version. Invoke it explicitly. |
| [multiconn-upstream-patches](../../.agents/skills/multiconn-upstream-patches/SKILL.md) | Reviewing local schema fixes against Tapir source and preparing upstream refinements. |
| [prepare-github-release](../../.agents/skills/prepare-github-release/SKILL.md) | Preparing a version bump, release notes, and a GitHub draft. It invokes the documentation review first. |

See [code generation](code-generation.md) for the generation overview and source
reports. Generated-file edits belong in the schema or generator, followed by regeneration.

Tool-specific instructions stay beside their tools, including the
[stress-test runner](../../scripts/stress_test_archicad_server/readme.md) and
[request-compatibility smoke suite](../../tests/clients/smoke/README.md).
Treat dated results in those documents as historical evidence, not current test totals.
