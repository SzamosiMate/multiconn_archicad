# Tapir 2.2.0 upstream refinements

Reviewed on 2026-12-13 against [Tapir main](https://github.com/ENZYME-APD/tapir-archicad-automation/commit/f55b443870f6a99c702f7ae5683e1ef4cca1a8b2) at `f55b443870f6a99c702f7ae5683e1ef4cca1a8b2`. MultiConn `9e6f74dd6` uses the [2.2.0 release](../codegen/tapir-2.2.0.md) and patch revision `0f0436a`. See [active tracking](../../schema-patch-tracking.md) for original paths, deferrals and retirement criteria.

| Draft | Upstream branch | Verified head | Definitions / operations |
| --- | --- | --- | --- |
| [#4076](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4076) | `schema/refinements-2.2.0-elements` | `ffceb003a2bb49a3808cb8106afaa367f8c3abcb` | 8 / 9 |
| [#4077](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4077) | `schema/refinements-2.2.0-reporting` | `3c935f1c332e2b06e3b94f7f81b90b62395d114d` | 21 / 23 |

## Decisions

Of 295 Temporary operations, 237 paths already lead to references on main. Open #4042 and #4044 cover 12 more at the reviewed heads. Of the 46 remaining, 32 are proposed here and 14 deferred. These are source observations only. Keep the release pin and local patches until released contracts and aliases are verified.

- Keep both curtain wall readbacks complete and independent of the partial contour update in #4044. Preserve current railing fields including baluster and inner-post symbolId. The polygon success record keeps its error alternative and optional edge ID.
- Use current main's batch enum. Keep download statistics for the last download separate from the two comparison measurements. Preserve the different timing meanings on the shared fields. Replace the schema-only counter fragments and enable common definitions for GetAddOnStartupStatistics. Execution helpers stay unchanged.
- No new bare reference alternative appears in an inline input union. #4042 and #4044 were excluded, along with both enclosing curtain wall class updates. The two comparison measurements retain caller-specific descriptions on their references only.

## Validation

The skill's merge check generated and compared 846 commands and 1,701 existing definitions at each head and together. All three checks reported zero structural differences and passed reference and unique-key checks. Both orders (#4076 then #4077 and the reverse) produced tree `ba29d5930692089623b6ec545c082eec6b1952f2`. The combined JSON matched the union of disjoint definition changes. All 29 additions were referenced. The combined C++ files retained both sets of edits exactly. Checked common-schema access, whitespace and the actual renderer's handling of both download and schema-loading comparisons, including isolation of caller text. No local SDK build or live Archicad test.

### Retained paired descriptions

Both references target `/definitions/Elements` with the full description “A list of elements.”

| Reference | Full reference description |
| --- | --- |
| `/definitions/PropertyValueBlankSummary/properties/sampleElements` | A few of them, when samples were asked for. |
| `/definitions/PropertyValueCount/properties/sampleElements` | A few elements with this value, when samples were asked for. |

## Claude review

Both drafts passed GitHub's `schema_compare` and received clean Claude verdicts on #4076 at ffceb003a and #4077 at 2ff493a8b. Neither had inline findings.

- [#4076 review](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/49164338292) confirmed the fuller frame contour description and preserved contracts.
- [#4077 review](https://github.com/ENZYME-APD/tapir-archicad-automation/actions/runs/49164340834) confirmed the helper had no other caller and common definitions were enabled. The review raised two optional maintenance suggestions. Keep the nine shared counters aligned in `ScriptDownloadMeasurement` and `ScriptDownloadStatistics`. Both records are closed and have different extra fields, so a shared closed `allOf` base would reject valid records. Avoid adding implementation notes to public schema descriptions. Follow-up 3c935f1c3 updated only the ordering comment on `BatchableCommand` to identify `BatchCommandName` and its file. Repeated the individual and combined structural checks, both merge orders and the definition and source preservation checks. No second Claude review was requested for this comment.

Both PRs remain drafts for human review. No merge workflow was dispatched.
