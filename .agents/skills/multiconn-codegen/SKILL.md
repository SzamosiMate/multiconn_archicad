---
name: multiconn-codegen
description: "Explicit-use only. Audit, regenerate, update, and review the generated Tapir models and unified API in multiconn_archicad. Use only when the user directly invokes or names multiconn-codegen; do not select it implicitly for adjacent generator work or ordinary hand-written model edits."
---

# MultiConn Tapir code generation

Regenerate the Tapir API from its upstream schema, resolve generation problems at their source, and produce a detailed temporary review plus a condensed repository record. Keep the workflow and audit lightweight: a small number of reliable checks is more valuable than broad heuristic linting.

## Invocation policy

Treat this skill as explicit-only in every harness. Follow it only when the user directly invokes or names `multiconn-codegen`; do not activate it merely because a request resembles one of its operations. Harness-specific metadata may enforce this mechanically, but this instruction remains authoritative when that metadata is unsupported.

## Choose the operation

Interpret the text following the skill invocation as one of four operations:

- **`audit`:** inspect the currently generated Tapir schema and models, run the generation audit, scan the existing generated diff when present, and report findings. Keep this operation read-only unless the user also asks for repairs.
- **`regenerate tapir`:** regenerate the currently pinned Tapir version, run the audit and reproducibility check, repair generation failures at their source, regenerate the unified API, run tests, and report the result. Do not change the Tapir version.
- **`regenerate unified`:** regenerate only the unified API from the current Official and Tapir models, handle a stale generated import when necessary, run relevant tests, and report the result. Do not rerun either model pipeline.
- **`update tapir to <version>`:** change to the requested Tapir version and perform the complete update loop: preflight, fetch, regenerate, audit, repair, repeat until clean, scan the entire diff for new problem classes, improve safeguards where appropriate, regenerate the unified API, test, report, and prepare a pull-request title and body.

Examples are `$multiconn-codegen audit`, `$multiconn-codegen regenerate tapir`, `$multiconn-codegen regenerate unified`, and `$multiconn-codegen update tapir to 1.5.9`.

## Prepare

- For an update, determine the target Tapir version from the request. Ask for it only when it cannot be inferred. For regeneration, retain the pinned version.
- Before changing behavior, inspect the relevant parts of `code_generation/tapir/run_tapir_pipeline.py`, `code_generation/shared/schema_patching.py`, `code_generation/tapir/model_generators/03_model_cleaner.py`, `code_generation/tapir/model_generators/06_typed_dict_cleaner.py`, `code_generation/tapir/generation_audit.py`, and `code_generation/unified/api_generator/run_pipeline.py`.
- Record the pre-generation Tapir version and the public definitions in `src/multiconn_archicad/models/tapir/types.py`. Use the checked-in revision as the comparison baseline, not line positions in the working file.
- Distinguish the checked-in diff baseline, initial working outputs, and the previously used client API. Compare patched public models when assessing migrations; a raw upstream-schema difference alone does not establish a new client break. Record discrepancies explicitly, including user-provided corrections to the prior API.
- Before write-mode unified generation, identify the current shipped MultiConn tag and compare `code_generation/unified/api_generator/shipped_signatures.json` release/revision and method coverage with signatures extracted from that tag. Compare by provider, wire command and Python method, including companion methods, parameter kinds, return annotations and the extracted `return_field`. When adopting a newer shipped baseline, adding projection metadata or finding missing published methods, refresh with `python -m code_generation.unified.api_generator.shipped_signatures <release-tag>` before generating unified output. Use the actual shipped tag, never the updated candidate API, as the snapshot source. Audit-only work records discrepancies without refreshing. If the shipped tag cannot be verified, report that limitation rather than replacing the snapshot from unshipped code.
- Preserve unrelated working-tree changes. Do not commit, push, or open a pull request unless requested.
- Read the [pipeline brief](../../../code_generation/documentation/archicad_api_codegen_brief.md) when architecture or output routing needs context. Current patch code and `code_generation/documentation/schema-patch-tracking.md` govern active decisions. Consult a condensed release record in `code_generation/documentation/reports/codegen/` only for a specific baseline, provenance or decision question; do not routinely load the archive. Relevant upstream run records live separately in `code_generation/documentation/reports/upstream-patches/`. Retirement requires the correction in the target release's fetched documentation schema, not merely a merged source PR or a release tag. Keep patches whose source fixes are merged but absent from the released input.

### Inspect large artifacts efficiently

- Treat generated schemas, generated Python files, and large diffs as search targets rather than documents to read front to back.
- Start with diff statistics, changed paths, definition-name comparisons, and targeted searches for audit findings, added or removed names, references, and suspicious suffixes.
- Read only the changed hunk or the smallest surrounding range needed to understand a definition and its dependencies. Follow references with further targeted searches.
- Never load an entire generated schema or generated model file into context. Use parsers or short one-off scripts for structural comparisons and counts.
- Inspect the full diff conceptually by enumerating and classifying all changed definitions and hunks; this does not require printing the complete diff at once.
- Small hand-written generator modules may be read in full when their overall control flow matters.
- Keep one structural inventory per candidate and update affected entries after repairs. Save full diagnostics in scratch logs; print failure names and bounded excerpts, especially when tracebacks embed entire serialized schemas. Finalize reports after the candidate is stable rather than repeatedly rebuilding them during diagnosis.

## Generate and repair

1. Start with the requested operation using the project environment's Python. Use a single generation pass during diagnosis and repair:

   ```text
   audit:              python -m code_generation.tapir.generation_audit --strict
   regenerate tapir:   python -m code_generation.tapir.run_tapir_pipeline
   regenerate unified: python -m code_generation.unified.api_generator.run_pipeline
   update tapir:       python -m code_generation.tapir.run_tapir_pipeline --tapir-version <version>
   ```

2. For audit-only work, run the audit against the current outputs without regenerating them. For Tapir regeneration or update, let the complete Tapir pipeline and audit report all findings. Do not stop after resolving only the first audit finding.
3. Diagnose every finding from the unpatched schema, patched schema, generator code, and generated diff. Never edit generated Python files directly except for the narrowly scoped unified-generation bootstrap described below.
4. Batch related findings into source fixes for the whole demonstrated problem class. Run focused generator regressions first, then regenerate the affected outputs with one Tapir pass, including its formatter and strict audit. Complete semantic review before paying for acceptance checks. Do not rerun the full deep suite or two-pass generation after each individual edit.
5. Once the Tapir candidate is stable, run `python -m code_generation.tapir.run_tapir_pipeline --check-reproducibility` against the now-pinned version, then regenerate unified output and run acceptance tests as described below. The single-pass repair loop does not replace this final complete-pipeline check.
6. If acceptance exposes a late failure, reproduce it by node ID, fix the class and verify related consumers before another full run. Repeat only checks invalidated by the repair: a test-helper-only change does not require model regeneration; a schema/generator change does. If a failure requires a product or public-API decision that cannot be inferred safely, finish all independent findings and report the remaining decision instead of guessing.

Keep release input stable across reproducibility passes. When a download stalls or needs repair, prefer a bounded network timeout and a version/URL-keyed cache in the fetch layer over a temporary pipeline wrapper; cache successful responses only and surface fetch failures. Do not repeatedly restart generation around an unresolved download or reuse a different release's input.

### Classify schema patches

Preserve existing category assignments first. The working tree, including user edits, is authoritative. Do not move an existing patch between categories during audit, regeneration, release updates, repairs, or documentation reconciliation unless the user explicitly asks to reclassify those existing patches. This applies even when the patch would receive a different category under the rules for new work, has been materially modified, or an older report describes another category. Flag discrepancies or recommend a reclassification separately; do not implement it without that scope. A general request to update Tapir or apply new-patch rules does not authorize reclassifying existing patches.

For newly introduced schema patches, use exactly one category:

- **Permanent:** keep stable names for required-only union alternatives. Use `name_required_variants` in `apply_permanent_variant_patches` after Temporary producers. Tapir keeps the shared properties in one definition to avoid duplication. Preserve the union kind, fields, constraints and requiredness.
- **Temporary:** the default for non-breaking schema refinements. Name creation and modification items, including analogous connection payloads, in `apply_temporary_patches` before dependent field patches. Track these items for upstream adoption using the original array paths. Use `apply_temporary_patches` for contextual naming, generator collision/singularization fixes, and naming genuinely distinct inline union branches. Shared-schema and enum extractions and reference replacements also belong here, with their producers before their consumers. Required-only variant naming belongs to the Permanent policy above. Record the released definition/reference changes that allow retirement, preserving existing public fields, requiredness, constraints and union behavior. A valid anonymous schema is not inherently defective, but a local naming workaround need not remain Permanent merely because its immediate trigger is a generator limitation.
- **Breaking permanent:** confirmed intentional client differences in requiredness, constraints, accepted values, payload structure, or existing public definitions. Use `apply_breaking_permanent_patches` only for an established client design choice; explain its reason and compatibility consequences. A difference from upstream alone is insufficient. Do not use this category to override the preservation of existing assignments or to justify a new naming-only patch.
- **Breaking — source review / potential error:** shape-changing patches whose justification remains uncertain and may involve a schema or local patch error. Use `apply_breaking_source_review_patches`. This flags unresolved follow-up; it does not assert an upstream defect or endorse a breaking upstream proposal.

General cleaner, formatter, audit and patch-helper repairs are generator implementation changes, not schema-patch category decisions. Keep reusable fixes in their owning layer rather than creating Permanent schema extractions to work around them. Compatibility aliases are a separate public-API preservation mechanism: retain them when retiring a Temporary patch if upstream adopts a different name.

Run the stages in this order: breaking permanent → breaking source review → temporary → permanent required-only variant naming. The final stage consumes records produced or renamed by Temporary patches; shared-field replacements should happen before it clones the variants. Document dependencies and verify that the completed schema resolves references; execution position does not determine category.

Judge new patches against the unpatched upstream schema, separately from changes already supplied by the release. Renaming/removing existing public definitions or changing accepted payloads requires a breaking classification; naming a newly introduced shape without changing acceptance is normally Temporary, subject to the required-only-variant exception. If a necessary repair would require an unauthorized reclassification of an existing patch, finish independent work and report that decision instead of silently moving it.

Permanent required-only variant naming is not an upstream extraction backlog or a routine release-retirement candidate. Keep its strict missing-target/existing-definition guards: Permanent does not guarantee that upstream will never change. If a release changes a target or supplies named alternatives, review the contracts and public-name compatibility before adapting the patch.

Removing a redundant Temporary patch after verified adoption in released documentation is normal retirement, not category migration. If upstream uses a different name, verify the contract and consumers, adopt the released definition, and retain required Python compatibility names through `code_generation/shared/model_aliases.py`. Do not silently skip, overwrite, or rename stale targets.

Investigation of Tapir implementation source is outside this skill's scope. For a breaking source-review patch, record the exact schema path, affected consumers, observed transformation, and unresolved question for a separate follow-up. Do not fetch or inspect Tapir implementation source as part of this workflow. Preserve existing behavior while classification remains pending unless a local repair is independently justified by in-scope schema/generator evidence. Pending follow-up does not by itself block an otherwise completed version update.

Use existing helpers where possible. Patch helpers must validate their targets and fail loudly when the upstream schema changes; do not add conditional skips for stale patches.

When released input contains a tracked correction, inspect the unpatched definition and affected consumers before removing redundant operations. Trace renamed/moved paths and earlier naming dependencies; a guard failure alone does not prove equivalence. Retain necessary compatibility aliases in `code_generation/shared/model_aliases.py`, confirm both generated representations and unified behavior, and record the confirmed release in existing tracking. Do not fetch C++ implementation source for retirement checks; unresolved source questions belong to the upstream follow-up.

Keep each patch call on one physical line. Use a formatter-skip marker on that statement only when required to preserve the one-line declaration. Group patches with the same reason together. Add a short comment when introducing a new reason for patching, and reuse that heading for later patches with the same reason; do not narrate every individual call.

### Extend the audit sparingly

Always inspect the generated diff for novel mistakes, even when the audit passes. Add an audit rule only when the issue is inexpensive to detect, deterministic, broadly useful, and unlikely to produce false positives. Prefer checking schema names, references, Python syntax, and unmistakable generator artifacts over judging whether a valid name is semantically ideal.

Do not encode a subjective judgment as a narrow deterministic special case. Resolve it in the semantic review when the schema context supports a clear answer; otherwise leave a specific question for human review.

### Run an agentic semantic review

After the deterministic audit passes, inspect every added or structurally changed public model in schema context. Trace its consumers, compare it with existing public types, and repair clear semantic problems at the schema-patching or generator source. This review is required even when the audit reports no errors.

For a suspected rename, duplicate, or retired extraction, run `python -m code_generation.shared.schema_match <schema.json> <definition> --path /properties/<field> --against <candidate-schema.json>`. Omit `--path` for a named definition and `--against` to search the same snapshot. Use `--candidate <name>` to inspect structural differences against a specific definition. The report separates annotations from structural differences and lists reference sites. Check the command and field context before reusing a name or retiring a patch. Equal schemas can represent different concepts, such as `ElementId` and `AttributeId`.

Batch related comparisons against the same snapshots; the Python `match_definitions` API can reuse loaded definitions. Prefer a known candidate over an exhaustive search when available. Retain the useful decisions and differences without repeatedly matching unaffected definitions or dumping every successful comparison into context.

Known semantic error types are:

- context-free or overly broad names that should include their domain or role;
- mechanically derived names that describe an inline path rather than the represented concept;
- duplicate types or enums that represent the same concept and should share one public definition;
- inconsistent naming among related request, response, creation, modification, and details models;
- inappropriate model sharing that hides meaningful required/optional or request/response differences;
- a named public abstraction lost because the generator inlined or collapsed its wrapper;
- a generated representation that weakens or obscures an important schema constraint such as `oneOf`, `anyOf`, or conditional required fields;
- inconsistent Pydantic and TypedDict public surfaces.

Use the smallest naming correction that resolves the demonstrated problem. Do not add role suffixes such as `Update` solely because they sound better when singularization alone fixes the name and no collision remains. When a necessary naming or reuse decision is clear from the schema and consumers, implement it and report the resolution; otherwise preserve a valid generated name. When multiple materially different choices remain plausible, preserve the best safe generated result and ask a focused human-review question.

If the run exposes a deterministic failure class not covered by the audit, or a semantic failure class not covered by the list above, record it under `New patterns noticed`. State whether it should become a deterministic audit rule or a maintained semantic-review error type. A new instance of a known error type is not a new pattern.

### Regenerate the unified API and test

- For `regenerate tapir` and `update tapir`, run unified generation once after the Tapir audit/repair loop is clean. Do not regenerate it after every intermediate Tapir repair.
- For `regenerate unified`, run the unified pipeline directly against the current generated models.
- Run `python -m code_generation.unified.api_generator.run_pipeline` with the project environment's Python.
- Compare regenerated signatures with both the shipped API and the checked-in pre-generation baseline: existing positional arguments retain their order and positional/keyword-only kinds, existing keyword-only arguments remain keyword-only, and new arguments on shipped methods are keyword-only. Review genuine requiredness/model/return changes separately from ordering regressions. Add a focused positional-call or signature regression for an affected method when this comparison exposes a failure.
- Preserve the shipped return projection. Extract `return_field` from the tagged method body, including ordinary batch adapters. A null value means no direct field projection. Keep published whole responses intact. Only new standard methods infer unwrapping from one completed response field. Keep dedicated parsers, dry-run companions and cancellation handling separate.
- When a previously returned field gains siblings, validate the full response, return the original field and generate a `_result` companion for the complete model. This applies to scalars, optional values and collections, including new required siblings. Keep already shipped companions and their parameter order. Check that each method sends one request to the same wire command. Verify generated tests and the reference manifest for both names. Do not infer a replacement by position or type when the original field disappears. Resolve missing paths and method name collisions explicitly. Review changed field annotations, nested models, nullability and union members even when the projection is unchanged.
- After successful unified generation, reconcile the manifest's groups with [`group_descriptions.json`](../../../code_generation/unified/group_descriptions.json). Write one or two plain sentences for each new group, based on its generated commands, for architects who code. Keep descriptions short and factual; do not add per-group examples. Preserve existing descriptions unless the group's scope changed, and update or remove entries for renamed or removed groups. These introductions are maintained text, not inferred automatically by the pipeline. When group descriptions change, run `uv run --locked --group docs mkdocs build --strict`; the build rejects missing, empty and obsolete entries. Command reference pages are generated from this file, so do not create individual Markdown headers.
- If the pipeline fails because an existing file under `src/multiconn_archicad/clients/unified_api` imports a Tapir model that the finalized Tapir pipeline renamed or removed, confirm the stale name from the traceback and generated Tapir definitions. Remove only that stale import as a temporary bootstrap edit, then immediately rerun the unified pipeline so generated output replaces the manual edit.
- Do not remove imports speculatively. If the traceback does not prove this known stale-import case, or the retry fails for another reason, diagnose it normally.
- When output routing changes, verify that command literals target `src/multiconn_archicad/clients/core/literal_commands.py` and unified output targets `src/multiconn_archicad/clients/unified_api`, matching the modules imported by the client. A successful pipeline alone does not establish that the consumed package was updated.
- After successful unified generation, automatically stage newly created generated Python files under `src/multiconn_archicad/clients/unified_api/`. Identify untracked or newly added paths in that directory, verify their generated-file header and pipeline ownership, and use `git add -- <exact paths>` for those files only. Do not stage unrelated files or modifications to previously tracked unified API files. Preserve existing staged changes. This applies to Tapir updates and either regeneration operation; audit-only work stays read-only.
- After unified generation succeeds, first reproduce known failures and exercise changed contracts with focused deep node IDs, including consumers of changed shared types. Then run routine `python -m pytest` and the required full deep scope once the candidate is stable. For Tapir regeneration or update, include generated Tapir models and methods, model integrity and generator regressions; include Official tests when shared generation logic changes. For standalone unified regeneration, select generated method tests and relevant generator regressions. Respect requests for narrower scope.
- Use `python -m code_generation.run_deep_tests --workers 4` for parallel deep validation of all generated tests and generator regressions. Pass narrower paths and pytest options after `--`, starting with a path; scope examples are in the [code generation guide](../../../code_generation/documentation/archicad_api_codegen_brief.md). Choose workers for available memory and CPU; each process imports the models and collects the selected suite. The runner keeps logs/manifests in a fresh temporary directory (or an empty `--log-dir`), reports failures promptly, and rejects collection drift, missing/duplicate execution and incomplete workers. Read `summary.json` and relevant failure logs; skipped cases are not passes. A failed/interrupted or fail-fast run is diagnostic evidence, not full acceptance.
- Keep the ten-example deep budget and the shared synthetic-size/recursion bounds. A low example count does not bound generation or shrinking time. Diagnose oversized or recursive strategies at their shared source and verify all referencing roots; do not add command-by-command limits or suppress additional health checks to obtain a green run. Preserve runtime schema constraints and distinguish bounded synthetic coverage from exhaustive payload coverage.
- When changing type factories or test discovery, compare the manifest's per-test collection counts with the baseline and independently check that expected Pydantic and TypedDict definitions are collected. A partition coverage check proves execution of the collected nodes, not that discovery found every model. Investigate unexplained count drops before accepting a green suite. Use the recorded pytest durations to identify actual slow cases; deterministic integrity checks need not be repeated throughout the repair loop.

### Check reproducibility proportionally

Keep one final complete-pipeline reproducibility check for a stable candidate; repeat it when a later schema/generator repair invalidates it. When changing test-schema dependency traversal or investigating ordering noise, add a focused check in separate processes with different `PYTHONHASHSEED` values. A same-process rerun can miss randomized set iteration. Compare contents and ordering at the affected collector; do not claim whole-pipeline cross-process reproducibility from a focused check. Avoid routine repeated full-suite runs or unrelated generator/lint cleanup.

## Review the result

The detail below belongs in the temporary human review. Keep only its lasting conclusions in the condensed repository record; future runs must not depend on temporary files.

Compare public definitions structurally so ordering-only changes do not look semantic. Review added, removed, renamed, and changed definitions, and investigate unexplained generated-file movement or other diff noise.

Start with a release-level API summary: counts and names of added, removed, and structurally changed commands and type models. Keep aggregate facts here, separate from individual change entries. Separate new/changed/removed patch counts from unchanged inventory, state whether they count declarations or expanded loop operations, and distinguish classification-only changes from generated behavior changes.

Organize patch decisions under headings describing the **reason to patch**, rather than the API domain or lifecycle category. Reasons include preserving existing public names, naming conditional variants without losing requiredness, preventing collisions between distinct contracts, replacing generic or path-derived names, sharing equivalent contracts, and retiring released refinements while retaining compatibility. Choose reasons demonstrated by the current run; do not force a fixed inventory of headings. The same domain may appear under several reasons, and different domains may share a reason when the justification is the same. A shared helper or domain alone is insufficient justification for grouping.

Label each reason group with its Permanent, Temporary, Breaking permanent, Breaking source review, or retired classification and operation count/unit; when classifications differ within one reason, label the individual entries. This is report organization only: preserve existing patch assignments and pipeline execution order. Identify the source, affected consumers, observed problem and resolution for each decision. Give its exact schema definition/property path once, either as a JSON pointer or through a patch call whose parent and path identify it unambiguously.

Place each explanation immediately beside its actual patch calls, model excerpt or diff, normally explanation followed by code. Keep the code for a reason with that reason; do not collect all explanations first and move their code into a separate section or appendix. Apply this pairing to item extractions, retired patches and compatibility aliases, generator/audit repairs, and handwritten runtime adaptations as well. Use short paragraphs and focused code blocks. Historical repository records are condensed decision references, not templates for this detailed review; derive facts and counts from the current run.

Explain requiredness, unions, naming decisions, tradeoffs, temporary retirement conditions, intentional breaking behavior, and unresolved source-review questions alongside their entries. Explain each issue once; do not repeat it in separate detailed notes, semantic-review tables, or patch summaries. Keep unchanged permanent patches out of new upstream recommendations.

When upstream follow-up remains, add a short `Upstream follow-up` section linking the relevant reason entries and existing tracking. Identify new or materially changed temporary candidates and unresolved source-review questions; distinguish them from submitted fixes and merged fixes awaiting release. Include original paths when earlier naming patches obscure them. This hands work to a separately requested `$multiconn-upstream-patches` run; do not invoke that workflow automatically or duplicate its investigation here.

Classify **Unified API breaking changes** separately from schema patch categories. Compare signatures and generated return/unwrapping behavior against the baseline, including referenced model changes even when annotations stay the same. Include removed/renamed methods, changed required arguments, incompatible parameter models/types, and changed return shapes. A lost return projection is a Unified API break. Report preserved projections and new `_result` methods as additive. Recommend using the companion instead of the ordinary method when extra response fields are needed, since either call executes the command. Appended optional arguments and new methods are normally additive.

Distinguish wire-schema acceptance from Python compatibility: widening an enum does not narrow JSON acceptance, but replacing its Python enum class can change equality and validation of enum instances. Do not present an enum-to-enum change as a new string-to-enum migration.

Use a dedicated `Caller migrations` section in both the detailed review and the PR body. Group actions by what readers need to change, using these headings in order and omitting empty subsections.

- **Application code** covers changes to calls or logic that consumes live responses, including newly optional values that callers may assume are present. State which callers are affected and distinguish required edits from conditional checks. Do not infer that a live command omits a field just because the schema permits omission.
- **Fixtures and saved responses** covers changes mainly affecting mocks, cached payloads, replayed responses and manually constructed models, such as newly required response fields supplied by the target API. Flag any known risk to live responses from older supported versions. Do not label a change fixture-only without evidence.

Put a short impact summary immediately after the opening summary in both artifacts, before inventories or command tables. Say whether application code needs changes and which fixtures or saved responses need updating. When both apply to one method, list the distinct actions under their respective headings and count the method once in the review's total of affected methods. Keep additive features separate from migrations.

Give the previous behavior, new behavior and concrete action for each affected method. In the review, identify the schema source and cause or link to the relevant reason entry. Keep patch decisions in the reason entries and migrations here. Count Unified API breaks separately from schema patch categories.

When handwritten generator, cleaner, formatter, or audit behavior changes, explain its trigger, input-to-output transformation, owning layer, affected models, settings considered, and deliberate limitations. Omit this section when none changed.

For the untouched new-type inventory, use `src/multiconn_archicad/models/tapir/types.py`. Include only names added relative to the checked-in baseline and untouched by patches or generator/cleaner changes made during the run. Exclude command models and repeated TypedDict names. Check representation consistency and report mismatches. List names only, without rationale.

## Deliver the review and reference record

For each release update, maintain two artifacts and revise each in place during the same logical run:

- **Detailed temporary review:** write one Markdown file in a temporary directory outside the repository and link it for the user. Apply the decision-by-reason guidance above: source/consumer evidence, patch classifications and excerpts, retirement conditions, Unified API migrations, generator changes and pending decisions. Include no verification/testing section or routine success logs. Future runs must not depend on this disposable file.
- **Condensed repository record:** maintain `code_generation/documentation/reports/codegen/tapir-<version>.md`, normally a few short paragraphs or bullets. Keep the exact baseline/input versions, aggregate API and patch counts, lasting patch/alias/generator decisions, essential compatibility consequences and unresolved handoffs. Link to active tracking and source instead of copying full patch calls, model/command inventories, caller examples or the detailed review. Include no verification/testing section.

Continue performing all required audits, reproducibility checks and tests. Keep results in untracked scratch storage; surface a material failure, skipped required check or limitation to the user even though report verification sections are omitted.

Current patch code and `code_generation/documentation/schema-patch-tracking.md` own active policy and retirement conditions. Preserve historical condensed records at their stated baselines; use Git history for superseded inventories. Upstream-patches records remain in the sibling `reports/upstream-patches/` folder. Preserve referenced anchors and links when condensing records. Audit-only work stays read-only; regeneration needs a durable record only when requested or justified by a material decision.

Automatically stage the condensed update record with `git add -- code_generation/documentation/reports/codegen/tapir-<version>.md` and restage it after final revisions. Together with newly generated unified API files, stage only that record; preserve other staged work and leave tracked source edits unstaged unless authorized. Never stage temporary reviews, PR drafts, snapshots or test logs. Do not commit unless requested.

Only when the workflow itself needs improvement, append a short copyable skill-update prompt to the temporary review, stating the demonstrated problem and proposed correction. Keep model-specific fixes in schema patching and deterministic checks in the audit; do not copy the prompt into the repository record.

## Prepare a pull-request message

For a completed Tapir version update, prepare a title and copyable Markdown body
alongside the condensed record and temporary review. For other operations, prepare them when requested.
Keep the draft in untracked scratch storage and return its path and title. Preparing
the message does not authorize staging beyond the condensed record and new generated
unified API files described above,
committing, pushing, or opening a PR.

Use `Update to Tapir <version>` unless the user supplies a title or the final scope
calls for a different one. Base the body on the full proposed diff against the
intended PR base, including earlier commits on the branch and relevant uncommitted
or new files. Reconcile report claims with the current working tree; do not copy
stale counts, category assignments, or abandoned approaches. Rewrite the title and
body when scope changes.

Follow the descriptive style in the release skill's
[release-note guidance](../prepare-github-release/references/release-notes.md).
Recent update PRs [#83](https://github.com/SzamosiMate/multiconn_archicad/pull/83),
[#78](https://github.com/SzamosiMate/multiconn_archicad/pull/78), and
[#76](https://github.com/SzamosiMate/multiconn_archicad/pull/76) show the established
summary, command-table, changed-behavior, and caller-migration structure. When
available, inspect the latest comparable PRs in the actual origin repository;
resolve repository redirects before concluding that history is unavailable.
References guide style; the current diff establishes the facts.

- Start with the previous/target Tapir versions and the main capabilities added.
- List new commands in `Command | Description` tables, grouped by domain when
  useful. Use exact names, one-sentence descriptions, and material Archicad version
  restrictions. Distinguish similarly named APIs such as `Graphic` and `Graphical`.
- Describe meaningful existing-command changes separately. Put incompatible
  parameter, model, enum, and return-shape changes in `Caller migrations`. Follow
  the impact summary and audience headings from `Review the result`. Include restored
  validation constraints affecting existing callers and short examples where helpful.
- Summarize meaningful generator, audit, and patch-retirement changes for review;
  link the repository-relative condensed generation record for lasting decisions.
  Keep detailed inventories in the temporary review; include separately retained
  generator work when it is in the PR.
- Keep validation results in scratch logs and surface material limitations to the
  user. Include no validation, testing, or verification section in either report
  or the PR message.
- Omit empty sections, repeated feature lists, redundant body titles, local
  absolute paths, and speculative compatibility claims. Do not run release helpers
  or add release-only autogenerated attribution/changelog sections to a PR body.

Return the finished title and body, or a directly usable Markdown file link. When
copyable Markdown in chat is requested, use one fenced `markdown` block for the
body. Present the completed contents and title/body for user review before opening
a PR, including a draft. “Do a PR” or “prepare a PR” means prepare that proposal;
submit only after the user approves the presented proposal and asks to open/submit
it. Technical self-review is not this user-review checkpoint. When submission is
authorized, pass a prepared file to `gh` with `--body-file` rather than interpolating
multiline Markdown into a shell command.
