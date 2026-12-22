# Tapir 3.1.0 generation record

Updated Tapir 3.0.0 at MultiConn v0.11.2 (`6616fcf`) from the tagged 3.1.0 documentation. Two new commands read and set element renovation status. No commands were removed. Following references, 44 existing wire contracts changed. Pydantic adds 20 types and six command models without removals. Of the 67 existing types and 44 command models affected, 46 and five respectively change directly.

[Schema patches](../../../shared/schema_patching.py) add one Permanent modification item and twelve ordinary Temporary operations to distinguish camera filters and partial edits and share equivalent enums and GDL identifiers. The release supplies the junction placement enum and references, retiring one Temporary operation. The other 131 Permanent, 40 ordinary Temporary, two gated and seven source-review operations retain their assignments. See [active tracking](../../schema-patch-tracking.md) for adoption conditions and pending reviews.

The [signature snapshot](../../../unified/api_generator/shipped_signatures.json) now uses v0.11.2. Both grid reads require endpoint coordinates. Grid defaults also require the element ID and allow omitted GDL parameters. The old result name aliases `GridElementDetails`. Element details now accept MEP types alongside existing element types.
