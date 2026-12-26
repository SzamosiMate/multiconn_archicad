# Archicad API code-generation brief

This document describes the implemented pipelines and the boundaries between upstream schemas, local patches, generated models and the unified client. Pipeline entry points and path modules are authoritative when implementation changes. Release-specific decisions belong in [reports](reports/); ongoing patch retirement belongs in [schema-patch-tracking.md](schema-patch-tracking.md).

## Entry points and execution

Run commands from the repository root with the project environment active. On Windows, `.venv/Scripts/python.exe` can replace `python`; formatting stages also need the environment's `ruff` executable on `PATH`. Development dependencies are declared in `pyproject.toml`.

| Operation | Command |
| --- | --- |
| Audit current Tapir outputs without generating | `python -m code_generation.tapir.generation_audit --strict` |
| Regenerate pinned Tapir release | `python -m code_generation.tapir.run_tapir_pipeline --check-reproducibility` |
| Update the Tapir pin and regenerate | `python -m code_generation.tapir.run_tapir_pipeline --tapir-version <version> --check-reproducibility` |
| Refresh Official inputs and regenerate the models | `python -m code_generation.official.run_official_pipeline` |
| Refresh Official downloaded inputs only | `python -m code_generation.official.model_generators.01_crawl_site` |
| Regenerate unified methods and method tests | `python -m code_generation.unified.api_generator.run_pipeline` |
| Refresh the shipped Unified API signatures after a release | `python -m code_generation.unified.api_generator.shipped_signatures <release-tag>` |
| Run the routine suite used by PR and main CI | `python -m pytest` |
| Validate generated schemas after unified generation | `python -m pytest --schema-tests=deep tests/generated tests/code_generation` |
| Run the same full deep scope in parallel | `python -m code_generation.run_deep_tests --workers 4` |
| Validate the same deep scope in parallel | `python -m code_generation.run_deep_tests --workers 4` |

The model pipelines generate tests; they do not execute pytest. Neither model pipeline automatically runs unified generation. Finish a Tapir update with unified generation and test execution after the model audit/repair loop is clean. Tapir fetching needs network access; mock HTTP integration tests need localhost socket access.

During diagnosis and repairs, omit `--check-reproducibility` for a single Tapir pass (which still runs formatting and strict audit). Batch related fixes, run focused regressions and finish semantic review first. Run the complete two-pass command above once the candidate is stable, then unified generation and final tests. Repeat checks only when later changes invalidate them.

The repository's `multiconn-codegen` skill governs explicitly requested Tapir/unified generation and review. The separate `multiconn-upstream-patches` skill investigates implementation-source changes when that workflow is requested; a model update does not automatically start upstream work.

## Tapir model pipeline

Stage order is declared in [`tapir/run_tapir_pipeline.py`](../tapir/run_tapir_pipeline.py). [`tapir/paths.py`](../tapir/paths.py) defines release URLs, intermediate files and consumed outputs.

1. **Schema generation (`01_schema_generator`).** Fetch `common_schema_definitions.js` and `command_definitions.js` from the pinned Tapir tag; parse `gSchemaDefinitions` and `gCommands`; normalize upstream `double` to `number`; rewrite local references to `#/$defs/`. Combine common definitions with command parameters/results. Save `tapir_unpatched_schema.json` before local patches, apply the four patch stages, then save `tapir_master_schema.json`.
2. **Code generation (`02_generate_dicts_and_models`).** Run `datamodel-code-generator` twice: Pydantic V2 models using `APIModel`, and TypedDicts. Pydantic generation uses ordinary `field: Type = Field(...)` declarations (`use_annotated=False`), retains explicit descriptions and constraints in `Field`, collapses root models and generally emits multi-value enums as enum classes; TypedDict generation retains root aliases and uses literals for enums. Raw files go to `tapir/temp_models/`.
3. **Pydantic cleanup (`03_model_cleaner`).** Convert remaining root wrappers to aliases, preserving root-field constraints in nested `Annotated` aliases; restore named reference-only unions collapsed into consumers (including description/title metadata and redundant object typing when all branches are objects); strip incompatible UUID pattern constraints; remove redundant model configuration; assemble headers. UUID cleanup uses AST positions to edit only the matching `Field` keyword in assignment or `Annotated` syntax, including nullable UUIDs. String-field patterns such as classification dates remain intact.
4. **Pydantic split (`04_split_models`).** Write public `types.py` in generator dependency order; write `commands.py` in alphabetical definition-name order, importing its common dependencies. Append validated compatibility aliases from the shared registry.
5. **TypedDict cleanup (`06_typed_dict_cleaner`).** Reorder recognized forward-referencing list aliases after their item definitions and remove those aliases' string forward references. Quote the two recursive `GraphicOverrideCriterion` self-references, then resolve its annotations once with `get_type_hints(..., include_extras=True)`, preserving raw optional-key metadata and nested Typeguard checks; assemble the cleaned file.
6. **TypedDict split (`07_split_typed_dicts`).** Apply the same ordering policy to the corresponding public modules and append the same compatibility aliases.
7. **Model-test generation (`08_generate_model_tests`).** Generate Hypothesis tests for command models and their schema dependencies. Check payloads with Typeguard and Pydantic, using `TypeAdapter` for aliases/unions.
8. **Formatting (`09_run_formatter`).** Normalize docstring spacing, run Ruff formatting on the four final model/dictionary files and perform the final spacing pass. Formatting success does not establish lint success.
9. **Strict generation audit.** Check schema identifiers, local reference resolution, generated Python syntax and naming artifacts such as numeric suffixes or `Datum`, including functional TypedDict definitions. JSON keyword properties are valid: Pydantic aliases and functional TypedDict wire keys preserve them. This is not semantic review or test execution.

Command membership comes from actual input/output schemas, not a static inventory of every extracted model. Patched definitions whose names are not command parameter/result names become common types. The schema stage also writes name lists, command metadata and command literals at the path imported by the client.

Both code-generator calls retain `keep_model_order=False`. Alphabetizing commands happens after splitting, when their common types are explicit imports, so shared-type extraction or enum refactoring no longer changes command placement. Common models retain dependency order for aliases and forward references. This stabilizes the final Tapir command modules; intermediate combined files and common-type files can still move when dependencies change.

### Constructible conditional objects

[`shared/conditional_models.py`](../shared/conditional_models.py) discovers records whose alternatives differ only in required fields, independently of schema patching. All 17 current families have constructible generic Pydantic classes. The registry preserves 36 published helper names and their historical required-field groups; it supplies compatibility names rather than determining eligibility or validation. Nested records receive stable parent names, including `ModelViewOptionDetailsSelector`.

Generation derives current properties, common required fields, required groups and the `anyOf` or `oneOf` operator from the effective schema. It accepts inline required-only alternatives or references to objects differing only in required fields. A transient projection supplies a common object and its variants to datamodel-codegen. The cleaner emits a [`UnionModel`](../../src/multiconn_archicad/models/union.py) parent, concrete subclasses overriding required fields, and `bind_variants` with the derived contract. `anyOf` permits multiple complete groups without losing fields; `oneOf` requires exactly one. Family checks apply to direct helper construction, existing helper instances, nested fields and JSON validation. Both JSON Schema modes preserve the operator, and exclusive helpers carry inline required-group conditions. TypedDicts retain their alternative required-key unions; they do not express every runtime exclusivity constraint.

The projection does not edit either saved wire-schema snapshot or call schema-patching helpers. Renaming or reordering upstream branches does not remove compatibility constructors. Missing helpers are regenerated from matching current alternatives. New groups receive deterministic `ParentWithFieldAndField` names. Incompatible registered contracts, unsupported shared object constraints, naming collisions and lost historical alternatives fail for review. Nested conditional families inside another conditional record require explicit shared definitions. Heterogeneous unions retain their existing representation. Schema comparison ignores annotation keywords only at schema locations, preserving actual properties named `description` or `title` and literal data inside `enum` or `const`.

Published variants inherit from their generic parent and retain stronger required-field annotations. Each complete family is bound before consumers capture its core schema. Command parameter families live together in `types.py` and are re-exported from `commands.py`; unified methods retain their existing `parameters` argument. Conditional models inherit `APIModel`'s extra-ignore policy for compatibility with newer user-installed add-ons, including when the source schema is closed. `None` remains an omission convenience and does not satisfy a required-field group. Explicit JSON nulls have no separate conditional-model support; serialization and optional-field JSON Schema follow the common model policy. The common class carries optional field annotations; use concrete subclasses for statically required fields. Static interfaces for [`APIModel`](../../src/multiconn_archicad/models/base.pyi) and [`UnionModel`](../../src/multiconn_archicad/models/union.pyi) preserve constructor inference. The inherited APIModel wrap serializer intentionally has no return annotation, preserving serialization-mode field schemas.

Generic parents also expose constructor overloads inside `if TYPE_CHECKING`, one per current branch. The cleaner reuses each generated helper's field annotations and defaults rather than interpreting field schemas again. These overloads require a complete group and retain common required fields. Singleton `oneOf` selectors restrict competing selectors to omitted/None values; `anyOf` accepts multiple complete groups. Every overload accepts unknown extra keywords, matching the library's compatibility policy. Runtime constructors, signatures and validation are unchanged. Overload return types remain the generic parent; use helpers for stronger attribute types. Future multi-field `oneOf` groups receive required-group typing while exclusivity remains a runtime check, avoiding combinatorial signature expansion.

An explicit version argument updates `SUPPORTED_TAPIR_VERSION` in `src/multiconn_archicad/constants.py`; the runner also synchronizes the README badge. Without that argument, the version remains pinned. The unpatched schema is consolidated and normalized released documentation, not Tapir implementation source or upstream `main`.

With `--check-reproducibility`, the complete Tapir stage sequence runs a second time and compares bytes of the outputs enumerated by `TapirApiPaths.generated_outputs()`: schemas, metadata, intermediate/final models, literals and model tests. It does not include unified outputs or prove cross-process reproducibility under different hash seeds.

## Patch ownership and naming

[`shared/schema_patching.py`](../shared/schema_patching.py) applies stages in this order:

| Stage | Purpose |
| --- | --- |
| Permanent | Established creation/modification item-naming lists, preserving the upstream contract |
| Breaking permanent | Confirmed intentional client contract differences |
| Breaking source review | Shape-changing differences whose justification remains unresolved |
| Temporary | Other schema-specific named extractions, shared schemas/enums and corrections, with release-retirement conditions |
| Reference-validation gated | Client refinements of originally inline input `oneOf`/`anyOf` alternatives; withheld upstream until Tapir PR #2520 merges |
| Permanent conditional naming | Required-only variant names; runs after Temporary and reference-validation-gated producers |

`apply_ref_validation_gated_patches` remains active in local generation: MultiConn's
`#/$defs/…` references resolve within its consolidated schema. Its upstream gate
targets the pattern reverted by [Tapir #3211](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/3211):
replacing alternatives of a union written inline in a command input schema with
bare references. Trace through local enclosing-record extractions to the original
input location, and keep dependent operations with their gated producer. Ordinary
definition extractions and unions inside existing shared definitions remain
eligible; this is not a gate on every input-reachable reference.

The two active operations name `MarkerParameterUpdateByName` and
`MarkerParameterUpdateByIndex`, originally at
`SetMarkerParametersOfElementsParameters/elementsWithMarkerParameters/items/markerParameters/items/oneOf`.
Only reconsider their upstream publication after
[#2520](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/2520) has merged,
with the corrected native reference handling and relevant union regression cases
verified. A source merge does not retire the client patches: release adoption must
still confirm equivalent definitions and all consumer references.

The reviewed policy defaults to Temporary, with established creation/modification naming and required-only conditional branch naming as Permanent client policies. Genuinely distinct union-branch extractions remain ordinary Temporary unless the inline-input-union gate applies, as do generator-name fixes and shared-schema/enum producers and consumers. Generic cleaner, audit and helper repairs remain generator implementation changes. Valid inline schemas are not inherently defective. When upstream adopts an equivalent definition with a different name, review the contract, retire the Temporary patch and retain necessary public-name compatibility aliases. Correct only the necessary part of a name.

Keep creation, modification and response types separate when fields, requiredness or constraints differ. Reuse definitions only when concept and contract match. Put model-specific repairs in schema patches and general generator repairs in cleaners. Document dependencies when a reference points to a definition extracted in a later stage.

Helpers reject missing or already referenced targets. Extractions reject existing destination names; enum extraction raises if its enum disappeared; union helpers validate target shapes. Redundant patches must raise rather than skip or overwrite upstream definitions. Keep patch calls on one physical line, with a statement-level formatter skip when required.

Retire a patch only after confirming its correction and consumers in the target release's fetched schemas. A merged source PR or release tag alone is insufficient. Retain necessary public-name aliases in [`shared/model_aliases.py`](../shared/model_aliases.py); both Tapir splitters reject alias collisions and missing targets.

## Official model pipeline

[`official/run_official_pipeline.py`](../official/run_official_pipeline.py) starts by crawling Graphisoft's documentation site into `official/base_schema/`, so a normal run can bring in upstream changes. Review the `base_schema` diff for changes to existing commands before accepting the generated output. If the site or a file cannot be fetched, the crawler prints a warning and the run continues with the files already stored.

Master-schema assembly also applies local fixes. One keeps `elementTypes` optional in `GetElementsRelatedToZones`, which Graphisoft made required in Archicad 29, so that existing callers do not break.

Enabled stages assemble `official_api_master_schema.json`, build command metadata, generate Pydantic/TypedDict files, clean and split both representations, generate Official model tests, and run the shared formatter. Paths are defined in [`official/paths.py`](../official/paths.py).

Official cleaners have their own repairs, including readable `RenameNavigatorItem` variants, wrapper names, numeric enum-member names and Pydantic UUID-pattern handling. Its TypedDict cleaner decorates `AddOnCommandParameters` and `AddOnCommandResponse` with `@extra_items(Any)` for arbitrary add-on payload properties. These are not Tapir cleaner features.

The Official runner does not currently include the Tapir strict-audit or complete-pipeline reproducibility steps. Successful Official generation does not establish those guarantees.

## Unified API pipeline

[`unified/api_generator/run_pipeline.py`](../unified/api_generator/run_pipeline.py) consumes current models and command metadata from both providers. Its five subprocess stages stop on failure:

1. **Organize commands.** Merge provider metadata, omit Developer Commands, and separate element creation/modification groups. Write `unified/temp_files/01_organized_commands.json`.
2. **Generate method code.** Inspect Pydantic models to derive required/optional arguments, annotations, payload construction, result handling, docstrings and dependencies. Write `02_commands_with_code.json`. Official `RenameNavigatorItem` has an explicit union handler; unsupported parameter-root unions raise.
3. **Assemble modules and reference manifest.** Write grouped provider modules and `api.py` to `src/multiconn_archicad/clients/unified_api/`, and write `code_generation/unified/reference_manifest.json` from the same assembly records.
4. **Format outputs.** Run Ruff formatting on the generated unified package.
5. **Generate method tests.** Generate Official/Tapir tests using schema-derived input/response data and mocked core command methods.

The reference manifest is a checked-in, deterministic index for documentation builds. `format_version` versions its structure. `groups` records final module/class names and methods, including dry-run variants, their Python calls, original wire commands, descriptions, Tapir introduction versions and model dependencies. The dependency list covers models used to generate the method, including internal parameter/result wrappers; it is not a second signature or a transitive type graph. Official commands have a null `tapir_version`.

`types` inventories definitions in the four generated Pydantic `types.py`/`commands.py` modules, with kinds `model`, `enum` and `alias`. Direct aliases to another indexed type have a `target`. `reexports` maps imported public model paths to their definition paths, so documentation can link imports without duplicating definitions. TypedDicts are outside this manifest's scope. Model inventory reads the final Python AST without importing the client; it includes compatibility aliases and generated conditional helper classes absent from the upstream name lists.

Regenerate the manifest through the unified pipeline rather than editing it. The assembler reuses the group/class naming decisions made for the Python files and reads each emitted method's name instead of repeating name-conversion rules. Entries and dependencies are sorted, with no timestamp or local paths. Missing model dependencies and duplicate method IDs fail generation. Documentation should use the index for discovery and grouping, and read signatures, fields and detailed type documentation from Python. The manifest itself does not generate MkDocs pages.

Parameters serialize in JSON mode with wire aliases, omitted `None` values, and default-valued fields excluded. Signatures and models retain their documented defaults. Direct defaulted Literal fields are preserved by the shared serializer, under a schema/model audit run for both providers before unified generation and after model generation. See the [serialization plan](optional-default-serialization-plan.md).

This policy is value-based: even an explicitly supplied default is omitted. Use the raw core interface when an exact payload is needed. Server defaults can differ from client defaults, and omission in a modification can mean “leave unchanged” instead of assigning a default or clearing a collection. Review changed defaults on regeneration. Default factories retain Pydantic semantics; there is no automatic server capability negotiation.

The method generator reads a checked-in snapshot keyed by provider, wire command, and Python method name. Existing positional arguments keep their published order, and shipped keyword-only arguments retain that kind. New fields on an existing method are keyword-only. Commands absent from the snapshot use the normal required-first order. Model changes that replace the call shape, such as a new top-level parameter union, still require compatibility review. Refresh the snapshot from a shipped MultiConn tag when adopting a new baseline. [Shipped signatures](../unified/api_generator/shipped_signatures.json)

When a Tapir command adds dry-run input and response fields to a shipped execution-result method, the generator preserves its ordinary call and execution-result return shape. A companion `_dry_run` method sends `dryRun=True` to the same wire command and returns its full preview response. The snapshot records both Python methods when they share the command.

Unified return annotations and validation describe responses after `CoreCommands` handles command errors. Tapir's root `ErrorItem` and `FailedExecutionResult` union branches are excluded because the core raises `TapirCommandError` for those responses. This also narrows legacy scalar execution-result methods to `SuccessfulExecutionResult`. Nested item errors and failed batch execution results remain valid data. Narrowing a root union preserves its successful wrapper models, including one-field wrappers, rather than introducing additional unwrapping.

Wire schemas, Pydantic models and TypedDicts retain the full response contract. Generated method tests use copied response schemas restricted to values the core can return; optional root error fields can only be absent or null. Parameter and model tests continue to exercise the wire schemas.

Return shape is part of the Python API: a one-field response model is unwrapped, a multi-field model is returned as a model, an empty response model yields `None`, and alias/union results are validated directly. An optional second response field can therefore change a unified return shape even when upstream acceptance changes additively. Review behavior as well as annotations.

If stale unified imports prevent generation after a finalized Tapir rename, confirm the missing name from the traceback. Remove only that stale import as a bootstrap, then immediately regenerate to replace the temporary edit. Do not routinely edit generated methods or remove imports speculatively.

## Runtime and verification limits

Generated Pydantic classes inherit [`APIModel`](../../src/multiconn_archicad/models/base.py). Its defaults include ignored extra keys, wire-alias serialization and rejected non-finite numbers; registered mixins can change configuration. `model_dump()` omits `None` by default. TypedDicts do not validate themselves; generated tests use Typeguard.

Tapir field descriptions remain explicit runtime metadata for consumers such as MCP tool schemas. They do not depend on attribute-docstring extraction or source inspection. Read them through `Model.model_fields` or `model_json_schema()`; raw type annotations no longer carry the outer `Field` metadata. `Annotated` remains supported for cases that need metadata on nested types, rather than an entire field. Official generation retains its separate settings.

Representations intentionally differ in some mechanics: UUID objects versus wire strings, enum classes versus literals, optional fields versus `NotRequired`, and singleton-literal defaults. Compare wire names, fields, requiredness and accepted values with these settings in mind. A Python union is not a complete JSON Schema `oneOf` validator, particularly with ignored extra properties.

Hypothesis generation uses copied test schemas with targeted recursion bounds or representative branches. Some Tapir tree tests bound children to empty arrays, and `GetDetailsOfElementsResult` tests select wall details rather than the full type union. The existing test-schema patch hooks use a small helper in `shared/utils.py` to give graphic override criteria a test-only leaf definition, allowing one nonrecursive operator level in copied schemas. These accommodations do not change the runtime schema or prove coverage of every recursive/polymorphic payload. Inspect the relevant test generator when changing them.

After audit passes, review added/changed public models, consumers, alias preservation, requiredness, enum identity and return unwrapping. Distinguish the checked-in diff baseline, initial working changes and the actual previous client API. An upstream difference already corrected by a local patch is not a new client migration. Widening wire enum values can still replace a Python enum class and affect member equality or validation.

Plain `pytest` runs the handwritten, integrity, and deterministic generated tests plus the fixed sample of generated property tests in `tests/conftest.py`. The generated sample uses one example per test. After unified generation, run the deep command above for every generated property test in the selected paths with a ten-example budget. For a Tapir-only update, select `tests/generated/test_generated_tapir_models.py`, `tests/generated/test_generated_tapir_methods.py`, `tests/generated/test_model_integrity.py`, and `tests/code_generation`. Include both APIs when shared generator logic changes. Use the deep option with a test ID to reproduce a case outside the routine sample.

The parallel runner uses separate Python processes without an additional pytest plugin dependency. It defaults to at most four workers and the full `tests/generated tests/code_generation` scope. Run from the repository root; arguments after `--` replace that scope and must start with a test path:

```text
python -m code_generation.run_deep_tests --workers 4 -- tests/generated/test_generated_tapir_models.py tests/generated/test_generated_tapir_methods.py tests/generated/test_model_integrity.py tests/code_generation
python -m code_generation.run_deep_tests --workers 2 -- tests/generated/test_generated_tapir_models.py -k GraphicOverride
```

Each worker collects the same requested scope and executes a disjoint partition. Full per-worker logs include the slowest test durations; failed node IDs and phases are printed as they arrive. Logs and JSON manifests are retained in a new temporary directory, or an empty directory supplied with `--log-dir`. `summary.json` is written only after matching collections and complete, unique partition execution are verified. It records passed/failed/skipped totals and per-test collection counts; an interrupted, fail-fast or mismatched run cannot establish full coverage. Expected empty partitions are allowed. Compare discovery counts with the baseline when changing type factories or collectors: consistent partitions alone cannot detect a definition omitted by every worker. Use serial pytest for collection-only inspection. More workers use more memory and do not reduce the selected tests or the deep example budget.

Distinguish generated/mocked checks from live Archicad validation, formatting from lint, and same-process reproducibility from cross-process checks. Documentation-only changes do not require rerunning generation.

## Output and record locations

```text
code_generation/
  documentation/
    archicad_api_codegen_brief.md
    schema-patch-tracking.md
    reports/tapir-<version>.md
  shared/                       # Patches, aliases, formatting
  tapir/{schema,temp_models}/    # Schemas/metadata and intermediate models
  official/
    base_schema/                # Downloaded Official inputs
    schema/
    temp_models/
  unified/
    api_generator/
    temp_files/                 # Organized commands and method metadata
src/multiconn_archicad/
  models/{tapir,official}/{types,commands}.py
  dicts/{tapir,official}/{types,commands}.py
  clients/core/literal_commands.py
  clients/unified_api/
    api.py
    {tapir,official}/
tests/generated/
  test_generated_{tapir,official}_{models,methods}.py
```

Keep the brief, patch tracking and final reviewed release reports in source control alongside the changes they explain. Maintain one final report per release and link to tracking rather than copying inventories. Preserve historical reports' stated baselines/results; revise the current report during the same release review. Intermediate reports, logs, snapshots and raw test output belong in untracked scratch storage. This convention does not reclassify existing tracked pipeline intermediates as disposable.
