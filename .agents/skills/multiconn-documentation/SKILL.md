---
name: multiconn-documentation
description: Maintain MultiConn Archicad guides and examples for architects who code, or review documentation against code changes before a release. Uses a local commit checkpoint to identify changes since the last completed review.
---

# Maintain MultiConn documentation

Run from the repository root. Read
[the writing guide](references/documentation-style.md). For diagrams, also read
[the Mermaid guide and template](references/mermaid.md).

## Review the changes

Run `python .agents/skills/multiconn-documentation/scripts/review_state.py status`.
It reports the current HEAD, last reviewed commit, committed changed paths, and
working-tree changes, including staged edits and untracked paths.

- When the checkpoint is valid and an ancestor of HEAD, inspect
  `git diff LAST_REVIEWED HEAD` plus relevant staged, unstaged, and untracked work.
  The cached commit never replaces working-tree inspection.
- With no checkpoint, an unreadable checkpoint, or a checkpoint outside this
  history, perform a full review of the current documentation against the public
  source. Do not silently use HEAD or a release tag as an already-reviewed baseline.
- For a narrow user-requested edit, finish that edit without claiming a full
  review. Leave the checkpoint unchanged unless the complete pending range was reviewed.

Use the diff to identify user-visible changes: command signatures, model fields,
validation/serialization, utility behavior, connection lifecycle, and compatibility.
Check the relevant source/tests before updating claims. Changes confined to
internal tests or refactors may need no guide edits; record that conclusion in
the chat rather than inventing documentation changes.

## Update and verify

Keep `documentation/` for the maintained guides and references, with a short root
README. Research, historical plans, and files awaiting a keep/delete decision
belong outside it. Code-generation evidence remains beside its pipeline.

Prefer direct `UnifiedApi()` usage, enums, `conn` for `MultiConn`, and `header`
for `ConnHeader`. Keep inline script metadata on the Tapir palette page only.
Use source-based, anonymized excerpts for larger GUI/headless workflows. Never
include private repository names, paths, or links. Check only a task's actual
Tapir requirements; do not impose the library's supported version on every example.

Repair links affected by moves. Parse Python snippets and check current guide
links/anchors. Execute changed examples with mocked transport and application
dependencies as appropriate. For model-changing examples, mock all transport.
If MkDocs is configured, build it and inspect affected diagrams/pages too.
State which checks used mocks and which used live Archicad.

Do not hand-edit generated API files. Update schema/generator descriptions and
regenerate only when that work is in the authorized scope. Stage or commit only
as authorized by the user or release workflow; preserve unrelated staged work.

## Save the completed review

Only after the pending scope was reviewed, required documentation edits were
made, and checks passed, run:

```bash
python .agents/skills/multiconn-documentation/scripts/review_state.py checkpoint --reviewed-commit FULL_HEAD_SHA
```

Use the HEAD captured by `status`. The command refuses to advance if HEAD changed
in the meantime. Add `--full-review` only when the full review required by a
missing/invalid/divergent baseline was actually completed. Never advance on an
interrupted, partial, or failed review.

The ignored `.documentation-cache/last-review.json` stores the reviewed commit.
It is local to this checkout and is not release state. Uncommitted work remains
visible on every run; committing it later also puts it in the next commit diff.
The first successful review creates the cache. Do not seed a fictitious review.

## Release integration

The release skill invokes this workflow before assembling the release commit.
Include necessary guide updates with the release's reviewed changes. If source
changes or a new commit arrive afterward, inspect the new range and validate it
before advancing again. Respect existing commit/push/publication authorization;
this skill does not publish a release or create a release-state cache.
