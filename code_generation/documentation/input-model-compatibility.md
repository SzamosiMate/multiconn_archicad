# Pydantic record input compatibility

MultiConn validates a foreign Pydantic record by its stored field data when a
current `APIModel` is expected. Class identity alone is not a rejection reason.
The current receiving schema remains authoritative. This policy applies to both
providers and to direct model validation as well as generated request validation;
it is not a versioned response decoder or an inheritance policy for returned models.

## Runtime contract and ownership

`src/multiconn_archicad/models/base.py:APIModel._adapt_model_input` is an inherited
before-validator. A foreign, non-root `BaseModel` becomes one shallow dictionary:

- Read each stored declared field, keyed by `serialization_alias`, then `alias`,
  then its Python field name. A validation-only alias belongs to the source's
  construction interface, not its outgoing record. The destination's own aliases,
  validation rules and configuration still decide acceptance.
- Include stored defaults, default-factory results and `None`, even if unset in
  the source's `model_fields_set`. These are existing source values; no missing
  field is invented. A field absent even from `__dict__`, as can happen with
  `model_construct`, remains missing. A field absent from the source can use the
  destination's normal default. Source fields-set provenance is not transferred:
  adapted fields count as supplied at the destination.
- Retain `model_extra`, so open records and newly supported fields reach the
  destination. Destination `extra='ignore'`, `allow` and `forbid` retain their
  ordinary mapping semantics. Duplicate wire keys are rejected instead of
  overwriting data.
- Leave values in Python form. UUIDs, enums and nested current model instances
  pass to ordinary Pydantic validation. There is no general enum `.value`
  conversion, UUID stringification or output serializer call.

Pydantic traverses declared model fields, lists, unions and mapping values. Each
nested destination `APIModel` applies the same rule. There is no eager recursive
walk or global conversion of `Any`/opaque values, mapping keys, arbitrary objects,
dataclasses or `RootModel` wrappers. Pydantic detects recursive record cycles with
`recursion_loop`; conversion neither mutates the source nor expands the object
graph. Ordinary mappings continue down their existing validation path.

An instance of the receiving class (including its subclasses) stays on Pydantic's
normal instance path, preserving identity where its configuration permits it.
Existing instance revalidation configuration is unchanged: default Pydantic
instances are trusted, while `revalidate_instances='always'` still revalidates.
This policy does not certify mutated or `model_construct`-built native instances.
Union selection remains Pydantic's selection; no failed validation is suppressed
and no branch is selected by a compatibility registry.

`UnionModel._validate_required_alternatives` applies the same adapter before its
required-group check. Otherwise that outer wrap validator could reject a foreign
record whose Python names differ from its wire aliases before the inherited
before-validator runs. Its anyOf/oneOf rules, including rejection of incomplete
or multiply matched oneOf alternatives, remain intact.

Configured validation mixins still run, including strict types, extra-field
policies, context and whitespace handling. Source dump overrides such as
`OmitDefaultsMixin`, excluded fields and field/model serializers do not participate
in input adaptation. Destination request serialization remains the existing
`mode='json', by_alias=True, exclude_none=True, exclude_defaults=True` policy.
No output serializer, schema patch, model generator, generated signature or
shipped-signature snapshot changes are needed. New generated models inherit the
policy automatically; custom validators can further restrict accepted data.

## Alternatives evaluated

The experiments used actual historical generated models and small controlled
records, including aliased fields, open extras, serializers and nested consumers.
Pydantic's [model validation documentation](https://docs.pydantic.dev/latest/concepts/models/#arbitrary-class-instances)
describes the separate attribute-validation path.

| Approach | Observed behavior | Decision |
| --- | --- | --- |
| `validate_python(..., from_attributes=True)` | Accepts the old navigator wrapper. Fails when the source exposes `python_value` with wire alias `wireValue` while the destination expects `wireValue`. An open source record's extra `newField` disappears during attribute extraction even with an open destination. | Reject as the general policy: field access is tied to Python names and loses open data. |
| `model_dump(mode='python', by_alias=True)` before validation | Handles aliases and extras, but runs serializers, honors `Field(exclude=True)` and recursively replaces nested native instances. APIModel defaults omit `None`; serializer/mixin options can further alter the data. | Keep serialization separate from validation. Explicit dump conversion remains available to callers who want its semantics. |
| Retrying failed validation with a dumped mapping | Shares the serializer problems and adds two validation paths. A successful first pass would avoid adaptation, making behavior depend on incidental failures elsewhere. | No retry mechanism. |
| Shallow stored-field adapter on destination APIModel | Handles the old wrapper, aliases, open data and nested model consumers. Retains raw values and nested native instances; rejects invalid current data. Pydantic owns traversal and cycle detection. | Implemented shared policy. |

## Historical scope

Compared actual shipped type/command models and unified signatures from
`v0.9.4` through `v0.11.0`, alongside the generation records for Tapir 1.7.2,
1.7.3, 1.8.0, 2.0.0, 2.0.1 and 2.0.2. The current candidate is Tapir 2.2.0.
Tag mappings are: v0.9.4=1.7.1, v0.9.5=1.7.2, v0.9.6=1.7.3,
v0.9.7=1.8.0, v0.9.8/v0.10.0=2.0.0, v0.10.1=2.0.1,
v0.10.2/v0.11.0=2.0.2. There is no relevant signature change between
v0.10.2 and v0.11.0. Historical fixes below describe what this current policy
accepts, not retroactive changes to those releases.

### Model-instance compatibility repaired

| Transition | Method and before → after model contract | What the policy repairs; what remains |
| --- | --- | --- |
| v0.11.0 / Tapir 2.0.2 → candidate / 2.2.0 | `change_window`: `NavigatorItemIdArrayItem \| DatabaseIdAndWindowType` → `WindowByNavigatorItem \| DatabaseIdAndWindowType`. The navigator branch adds optional windowType/databaseId/storyIndex. | Existing navigator-only instances now validate as the expanded branch. New selector fields survive; current selector instances remain current instances. |
| v0.9.6 / 1.7.3 → v0.9.7 / 1.8.0 | `measure_texts`: each `TextMeasurementData` record → `TextMeasurementByFontIndex \| TextMeasurementByFontName`; text and height stay required, at least one font selector becomes enforced. Current releases use a constructible `TextMeasurementData` family. | An existing old record with a valid font selector validates in the current nested list. An old record with neither selector remains invalid. The adapter does not repair calling a union alias as a constructor in older releases; constructible families are a separate existing policy. |
| v0.9.6 / 1.7.3 → v0.9.7 / 1.8.0 | `set_library_part_scripts`: `LibraryPartScriptData(name, scripts)` → `LibraryPartScriptDataWithScripts \| LibraryPartScriptDataWithDeletions`; the latter requires deleteScripts. Current parent is `LibraryPartScriptsUpdate`. | Existing script-write records validate, including nested `LibraryPartScripts` with `2d`/`3d` aliases. It does not invent a required scripts/deleteScripts alternative or restore an older union constructor. |
| v0.9.7 / 1.8.0 → v0.9.8 / 2.0.0 | `set_property_values_of_elements`: `ElementPropertyValue(elementId, propertyId, propertyValue)` → `ElementPropertyValueWithValue \| ElementPropertyValueWithStatus`. Current releases use constructible parent `ElementPropertyValue`. | Old complete writes validate in the current nested list as the with-value branch. Current required IDs and property-value/status alternatives still apply. Constructor restoration in Tapir 2.0.1 generation is independent. |

Additional identity changes illustrate the same boundary. Tapir 1.7.3
(`v0.9.5` → `v0.9.6`) replaced callable `DatabaseIdAndWindowType(windowType,
databaseId=None, storyIndex=None)` with `DatabaseByWindowType | DatabaseById`.
The adapter removes the record-class obstacle when its field values validate,
but an actual old instance also carries a different plain `WindowType` Enum
class, which current Pydantic rejects. It therefore does **not** fully repair
that reported migration. Callable `DatabaseIdAndWindowType` was restored by the
existing conditional-family policy in v0.10.2; this adapter restores no imports
or constructors. Similarly, v0.10.2 changed `get_model_view_option_details`'s
list item annotation from concrete ById/ByName branches to their constructible
`ModelViewOptionDetailsSelector` parent. Foreign records with valid field data
can be consumed; the current concrete branches already satisfy that parent.

### Changes this policy does not repair

| Release and methods | Concrete contract change | Reason |
| --- | --- | --- |
| v0.9.5 / Tapir 1.7.2: `clone_project_map_item_to_view_map`, `create_views_in_view_map` | `ViewCloneData` / `ViewData` add required `parentNavigatorItemId`. | Missing destination parents must be supplied. |
| v0.9.5 / 1.7.2: `set_view_settings`, `get_view_settings` | `ViewSettings.renovationFilterGuid`: bare UUID/string → `GuidId` record. | Field shape changes; the adapter cannot invent a wrapper. Response access still changes. |
| v0.9.5 / 1.7.2: `get_mep_preference_tables`, `export_favorites` | list of tables → `GetMEPPreferenceTablesResult` with required referenceSet; `None` → execution result. | Return shape changes. Later referenceSet optionality does not restore the old return. |
| v0.9.5 / 1.7.2: `get_auto_text_name`, `highlight_elements` | Keys require length ≥1; each color requires four RGBA integers. | Restored bounds still reject invalid values. |
| v0.9.6 / 1.7.3: `get_design_option_sets` | list → `GetDesignOptionSetsResult` after optional teamworkId is added. | Input adaptation does not change unwrapping. |
| v0.9.6 / 1.7.3: `get_details_of_elements`, `get_property_values_of_elements` | Detail list gains ErrorItem and stricter readback fields; nested property errors become PropertyValueErrorItem instead of ErrorItem. | Response classes, dispatch and requiredness remain current. |
| v0.9.7 / 1.8.0: `get_current_window_type`, `get_mep_distribution_systems`, `get_revision_issues` | Single-field returns gain databaseId, ports or customScheme and become result wrappers. | Input adaptation does not restore extraction paths. |
| v0.9.7 / 1.8.0: `get_revision_changes_of_elements`, `get_current_revision_changes_of_layouts` | Single revision/error record → aligned list of revision/error records. | A list is not a model identity replacement. Plural revisionChanges inputs and newly required readback fields also remain required. |
| v0.9.7 / 1.8.0: `import_favorites` and electrical updates | New options inserted before old positional arguments. | Binding errors occur before model adaptation. Existing shipped-signature policy handles current ordering separately. |
| v0.9.8 / 2.0.0: enum/model name adoptions | Examples: ConflictPolicy → FavoriteImportConflictPolicy; FavoriteSource → FavoriteSettingsSource. | Existing aliases preserve imports independently. The adapter adds no aliases, enum equality, inheritance or exact-class guarantees. Ordinary destination enum coercion is unchanged. |
| v0.10.1 / 2.0.1: `set_3d_cut_planes`, `publish_publisher_set`, `set_stories` | cutPlanes becomes an explicit required list; publishing returns PublishPublisherSetResult; stories gains a separate dry-run companion. | No argument is fabricated and no return contract is changed. Existing dry-run generation preserves the ordinary execution result independently. |
| v0.10.1 / 2.0.1: `get_model_view_option_details`, view-option consumers; profile consumers | Nested `dict[str, Any]` becomes ModelViewOptions / RailingModelViewOptions; ProfileEdge loses buildingMaterialId and gains surface controls. | Valid mapping inputs already validate. Result dictionary access changes and removed field semantics cannot be restored by model adaptation. Unknown keys follow current extra policy, not legacy semantics. |
| v0.10.2 / 2.0.2: `modify_beams`, `modify_columns`, `get_fields_of_element_defaults` | SuccessfulExecutionResult → SuccessfulExecutionResultWithWarnings; ElementFieldValues → ToolDefaultFieldValues inside returned lists. | The three previously proposed response-class compatibility cases remain unresolved by this input policy. Returned objects acquire no new inheritance relationship. |
| v0.10.2 / 2.0.2: `import_favorites`, `get_library_part_pictures`, `get_details_of_elements` | Optional conflict name → ImportFavoritesResult; gdlPictures becomes optional with error information; dimension readbacks add required fields. | Return unwrapping, partial results and required response data remain faithful to the current schema. |
| v0.10.2 / 2.0.2: 23 name/pen consumers | Eleven name checks become nonempty; twelve foreground-pen checks enforce 1–255. | Invalid inputs remain invalid. See the [release record](reports/codegen/tapir-2.0.2.md). |
| Candidate / 2.2.0: `change_hotlink_nodes`, `update_hotlinks` | Success items become HotlinkNodeChanged with required hotlinkNodeId. | Returned classes and required identifiers are unchanged by this policy. |
| Candidate / 2.2.0: `get_last_valid_embedded_library_part_name`, `find_model_view_option`, `get_model_view_option_details` | A nonempty keyword-only name becomes required; modelViewOptionId becomes optional in the two readbacks. | Required arguments remain required and missing identifiers remain missing. |
| Candidate / 2.2.0: `create_lines`, `create_building_materials`, `create_fills`; 33 RGB consumers | String fields become LineTypeKind / CutFillOrientation / FillSubType; ColorRGB channels require 0–1. | Only documented current values validate. No enum widening, color rescaling or response repair is added. See the [release record](reports/codegen/tapir-2.2.0.md). |

The policy fixes record-instance acceptance for the four demonstrated methods in
the first table. It must not be reported as repairing all earlier “model changes,”
especially the three Tapir 2.0.2 returned-class replacements. Source JSON
acceptance, static annotations, enum identity and output serialization remain
separate compatibility questions. Historical generation records retain their
original baselines and classifications.
