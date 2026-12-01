# Documentation style guide

Use this guide when writing or reviewing MultiConn Archicad documentation.
The [quick-start page](../../../../documentation/getting-started/quickstart.md) is a short worked example.
Use [batch results](../../../../documentation/utilities/batch_results.md) and
[application architecture](../../../../documentation/building-applications/architecture.md) as examples
of technical pages that add detail after the main explanation.

## Write for architects who code

Readers know architecture and Archicad. Their programming experience varies:
some are self-taught, and some use AI to write scripts.

Respect their domain knowledge. Use plain language without assuming knowledge
of software architecture or programming best practices. Keep the main path
brief. Put necessary detail after the working example or link to a reference.

Do not turn task guides into programming lessons. When a concept helps readers
understand a design, give its searchable name beside a practical explanation:
"Pass the client into the function so it can also run from another script.
This is called dependency injection."

## Start with the task

- Use a concrete title: "Count walls in an open project" or "Switch projects."
- Open with what the reader will achieve and any relevant effect on the model.
- List prerequisites before code: project state, dependencies, permissions,
  or version requirements that actually apply to the task.
- Show the shortest useful working example before explaining alternatives.
- Explain the result, including what an empty result means when relevant.
- Add likely problems and one or two useful next steps.

Aim for a first example readers can understand in a minute. Split pages by task
when they become difficult to scan; do not create a page for every small detail.
Reference pages can be longer when readers need the complete contract.

## Use these terms consistently

| Term | Meaning and preferred use |
| --- | --- |
| Archicad | Product name in prose. Preserve different spelling inside code identifiers. |
| MultiConn Archicad | The Python package in prose; `multiconn_archicad` in commands and imports. |
| Archicad instance | One running Archicad process. An instance can open a different project. |
| Project | The Archicad project being worked on. Do not use it as a synonym for instance or port. |
| Client | A Python object used to send commands, such as `UnifiedApi` or `CoreCommands`. |
| Command | An API operation sent to Archicad. Use its exact Python method name in examples. |
| Utility | A helper under `api.utilities` that combines or simplifies API work. |
| Connection manager | `MultiConn`: discovers and manages connections and project workflows. |
| Connection header | `ConnHeader`: connection/project context, metadata, and access to clients. Use "header" after introducing it. |
| Metadata | Information about the connection, project, Archicad version, or Tapir version. Name the specific information when possible. |
| Application shell | The part of an application that handles project discovery, selection, switching, and running scripts. |
| Orchestration | Choosing targets and coordinating work. Introduce the plain explanation before using this term. |
| Headless automation | Automation without this application's own GUI; Archicad can still have windows and dialogs. |
| Tapir palette | Tapir's script launcher in Archicad. Distinguish it from the MultiPalette example application. |
| Inline script metadata | The `# /// script` comment block declaring a script's Python version and dependencies for uv. Also known as PEP 723 metadata. |
| Batch result | Values and states from one operation, kept in input order. |
| Slot / cell | One outcome in a result. In a property grid, a cell belongs to one element and one property. |
| Population | The ordered list of elements or other items tracked through a workflow. Explain this meaning on first use. |
| Batch report | A snapshot of per-item outcomes across recorded steps. Completion and success are separate facts. |
| Model | Say "Archicad model" for the building and "Python data model" for a typed record when the meaning could be unclear. |
| Element identifier | A reference to an element, not its geometry or properties. Use "GUID" when discussing the GUID itself. |
| Property / attribute / classification | Preserve their distinct Archicad meanings. Do not use them interchangeably. |

Use `api` for a `UnifiedApi`, `header` for a `ConnHeader`, and `conn` for a
`MultiConn`. Use names such as `walls`, `property_values`, and `target_header`
when they explain the task. Reserve `conn` for `MultiConn`; use `header` for
project context and `core` for the core client.

## Keep the architectural story consistent

Teach direct client use first: `api = UnifiedApi()` for a standalone task.
Introduce connection management when readers need discovery, project context,
project switching, or work across several instances.

Treat the Tapir Add-On as required setup. Most of the library's command coverage
comes from Tapir. A particular official command can work independently; that
detail should not make Tapir look optional in the getting-started path.

Prefer uv. The quick start needs only `uv add multiconn_archicad` and a link to
uv's documentation. Use `uv run filename.py` for ordinary project examples.
Do not teach environment management or add inline script metadata to general
examples. Introduce inline metadata and `uv run --script` only on the Tapir
palette page, where self-contained distribution is the task.

Introduce the Tapir palette early as a way to run and share scripts. Explain
that it passes `--port`, which `UnifiedApi()` reads automatically. Hard-coded
connection arguments override launch arguments; do not put them in the default
palette example.

For applications, explain this flow:

1. The entry point creates `MultiConn` and passes it to the application shell.
2. The shell selects projects and passes a `ConnHeader` to a script entry point.
3. The script checks relevant metadata, readiness, and version requirements.
4. The script passes the needed client or clients to functions that do the work.

For headless automation, a batch runner handles the shell's orchestration role.
Reusable operations receive clients in either setting. A runnable example can
create its client at the top level; a reusable operation normally receives it.

Distinguish connecting to a running instance, selecting a managed connection,
and opening a project. State how a target is selected; do not imply that the
frontmost Archicad window is automatically the target.

## Make examples easy to run and adapt

- Include imports and setup in the first example. Label later snippets as
  replacements or continuations so readers know whether they stand alone.
- Use public imports and actual method names. Check them against the code.
- Explain generated Pydantic objects through visible benefits: signatures,
  editor completion and warnings, nested dot access, and runtime validation.
  For dictionary workflows, show TypedDict annotations and distinguish editor
  checking from runtime validation. Neither approach guarantees BIM correctness.
- Use enums where the API provides them, such as `ElementType.WALL` instead of
  `"Wall"`. Import enums from the matching official or Tapir model namespace.
  Strings are appropriate for JSON examples, Literal discriminators, names,
  paths, and other values that do not have an enum.
- For application examples, put startup, shell, script entry point, and model
  operations in separate files. Show the folder layout and how the files connect.
- For larger GUI and headless workflows, use adapted excerpts from established
  applications, with explanations between blocks. Label omitted application-owned
  UI/database helpers; do not present an excerpt as a complete runnable app.
  Keep private repository names, paths, and links out of the documentation.
- Check readiness and only the capabilities a task needs. Do not use the default
  supported-version Tapir guard as a blanket requirement in examples. For Tapir
  work, check installation; specify a minimum only when the chosen task needs it.
- Use ordinary Python and readable steps. Add type hints to reusable-function
  examples when they show what the function receives or returns.
- Explain required edits beside the code: a path, port, GUID, or property name.
  Never make a fake identifier look like a working project-specific value.
- Keep `...` and undefined helper functions out of runnable examples. Label
  sketches explicitly when a complete application would obscure the point.
- Show a short expected result. Label project-dependent output as an example.
- Use familiar Grasshopper ideas where they help explain ordered data, branches,
  filtering, and result alignment. State the analogy's limits. Do not assume
  readers know railway-oriented programming or functional programming vocabulary.
- Prefer read-only tasks for first examples. Before code that changes a model,
  closes a project, or saves a file, state its concrete effect on the target.
- Comment on intent or a surprising detail. Explain longer ideas outside code.
- Show error handling where recovery is part of the task. Avoid wrapping every
  introductory command in a long exception hierarchy.

## Be brief and precise

Use short paragraphs, active verbs, sentence-case headings, and direct language.
Say "Pass the client to the function" instead of "Inject the dependency."
Use "must" for requirements, "can" for options, and explain recommendations.
Avoid "simply," "obviously," "just," and unsupported performance claims.

State details that can change the outcome:

- **Scope:** current plan, selected elements, supplied IDs, or another supported
  scope. Do not turn "current plan" into "every element in the project."
- **Units:** name units and tolerances where values are supplied or compared.
- **Requirements:** distinguish official commands, Tapir commands, and utilities;
  give verified minimum versions where needed.
- **Failures:** distinguish a failed request, an empty result, and partial
  success. Do not describe a returned batch as successful without checking it.
- **Lifecycle:** for UI and background-work examples, explain when metadata is
  ready and what happens when the selected project changes.

Put these details beside the affected step. Use a short note for a condition
that changes the reader's decision; reserve warnings for concrete consequences.
Expand unfamiliar abbreviations on first use, such as "application programming
interface (API)," when the expansion helps explain the term.

## Use diagrams to explain relationships

Use Mermaid for object flow and workflows. Read the [diagram conventions and
template](mermaid.md), and explain each diagram in text too.

## Keep pages trustworthy and easy to find

- Use descriptive Markdown filenames, headings, and relative links. Link text
  should name the destination rather than say "click here."
- Keep essential instructions in text, including anything shown in a screenshot.
  Use screenshots for UI steps and diagrams when they clarify a relationship.
- Keep the main explanation readable as plain Markdown. Use Material features
  sparingly; code tabs or collapsed sections must not hide required setup.
- Link to the authoritative guide or reference instead of copying its contract.
  A short reminder is useful when it prevents a likely mistake.
- Separate current behavior from plans and research. Mark historical evidence
  and unfinished proposals so readers and AI tools do not mistake them for APIs.
- Write features shipping with the documentation as available, including
  `UnifiedApi()`. Avoid "install a version that supports this" qualifications.
  Give exact minimum versions only when a compatibility distinction matters;
  verify the version rather than guessing it.
- Generated API reference comes from code and schemas. Correct its source or
  generator, then regenerate; do not hand-edit generated output.

## Review before publishing

Check that a reader can identify the task, prerequisites, target, required edits,
and expected result without opening the implementation. Verify imports, method
names, links, version claims, and model-changing effects. Check runnable examples
against the code; distinguish offline checks from a run against live Archicad.
