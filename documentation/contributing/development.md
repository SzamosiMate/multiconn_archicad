# Work on the library

Install the repository's development environment from its root:

```bash
uv sync --all-groups --extra dialog-handlers
```

Use the public API at the boundary between connection management and operations.
Keep Archicad domain logic independent of UI frameworks. Check the current
[utility contracts](../utilities/element_query_reference.md) before extending them.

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

## Find the right documentation

- [Documentation skill](../../.agents/skills/multiconn-documentation/SKILL.md):
  audience, terminology, examples, diagrams, and review of changes since the last
  completed checkpoint. The release skill invokes it before release preparation.
- [Code generation](code-generation.md): how to change generated APIs.

Tool-specific instructions stay beside their tools, including the
[stress-test runner](../../scripts/stress_test_archicad_server/readme.md) and
[request-compatibility smoke suite](../../tests/clients/smoke/README.md).
Treat dated results in those documents as historical evidence, not current test totals.
