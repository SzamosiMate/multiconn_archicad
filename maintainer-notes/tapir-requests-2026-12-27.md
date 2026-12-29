# Tapir changes the query work needs

Handoff to the Tapir project, 2026-12-27. Observed live in two INT projects: Archicad 27
with Tapir 3.1.1 and Archicad 28 with Tapir 3.1.0, same results in both. Source references
are to upstream `main` at `c82e4fa0f`. Searches of the issues found no report of items 1 to 5.

The multiconn_archicad query engine reads one property value per element and tests it. It
waits for item 1 before it adds exact list tests and property-state tests, so that it needs
one read command and not two.

**Status, 2026-12-27:** items 2, 3 and 4 are fixed on local branches in the Tapir repository, not
pushed: `fix/property-value-equal-to-default`, `fix/list-elements-of-unopened-sections` and
`fix/navigator-item-database-error`. That session reports their checks failing on `main` and passing
with the fixes in Archicad 30. Item 1 waits for a design decision. Item 5 is open.

## 1. One exact property read (blocks our work)

Neither command can serve every test:

| Need | `GetPropertyValuesOfElements` with `useSIUnits` | `GetTypedPropertyValuesOfElements` |
| --- | --- | --- |
| Exact numbers | Yes, 17 digits as text | No. 30 degrees came back as `0.523598776` radians |
| Angle unit | Degrees, as the write command expects | Radians |
| Separate list items | No. `["A; B", "C"]` and `["A", "B", "C"]` both give `A; B; C` | Yes |
| `[]` against `[""]` | Cannot tell apart (both are an empty text) | Yes |
| Undefined | The text `<Undefined>`, which a String could also hold | Yes, `userUndefined` |
| Default or own value | No | Yes, `isDefault` |
| Not available or not evaluated | The same error for both | Told apart |
| Localized option label | Yes | Not when the option has a `nonLocalizedValue` |
| GUID property | Yes | Error |

The number loss is not in Tapir's code: `AddTypedPropertyValue` passes the full double. An
existing check, `execute_commands_doors_windows_references.json`, notes that Archicad's JSON
answers carry about 10 significant digits. An exact number therefore has to travel as text.

**Suggestion:** an optional parameter on `GetPropertyValuesOfElements` that adds to each value:

- `status`: `normal`, `userUndefined`, `notAvailable` or `notEvaluated`
- `isDefault`
- for lists and multi-choice, the items as separate texts, formatted like single values

Without the parameter the answer stays as it is. Extending the typed command with exact text
instead would also do. The state table we need is in the
[query backlog](query-backlog.md#property-state-tests).

**Done when** one call gives everything in the table for String, Integer, Real, length, angle,
Boolean, GUID, list, single-choice and multi-choice properties. Whichever way is chosen, the
description of the typed command should say that its numbers are rounded.

## 2. Writing a value equal to the default loses it (bug)

`SetPropertyValuesOfElements` with a value equal to the property's default reports success but
leaves the element on the default. An own value it had before is removed. When the default
changes later, the element's value changes too. The official `API.SetPropertyValuesOfElements`
keeps the own value.

| Property type | After writing a value equal to the default |
| --- | --- |
| String, Integer, Real | `isDefault` true: own value lost |
| Boolean, Integer list | `isDefault` false: correct |

The two correct paths set `isDefault = false` themselves (`SetPropertyValueFromText` for
Booleans, `SetNumericListPropertyValueFromString`). The others rely on
`ACAPI_Property_SetPropertyValueFromString`. Setting `isDefault = false` after that call
succeeds is the likely fix; it has not been tried. Single-choice, multi-choice and String lists
were not tested here; the Tapir session
found that they, attributes and tool defaults are affected too. `SetPropertyValueFromText` is also used by the commands that write element
defaults, components and attributes, so check those too. Writing with `valueStatus` `Default`
must still return to the default.

**Done when** each type keeps an own value equal to the default, also after the default changes.

## 3. A never-opened section lists nothing (bug)

After `CreateSections`, `GetAllElements` and `GetElementsByType` for the new section's database
returned 0 elements, three times in a row, with an error in `executionResultForDatabases`. After one `GetSectionElements` call they returned 30.
`GetSectionElements` calls `OpenDatabasesIfNeverOpened` (#3472); the listing commands seem not to.
Not tested: elevations, interior elevations, and sections of a reopened project.

**Done when** the listing commands return the same elements before and after the section is
opened.

## 4. `GetDatabaseIdFromNavigatorItemId` answers outside its schema (bug)

For an item without a database (folder, list, drawing) the command returns an error item, but
its response schema is `#/Databases`, which allows only database ids. The generated Python
client then rejects the whole answer. `#/DatabaseIdsOrErrors` already exists. The error text also
contains a literal `{navigatorItem.itemType}`. The schema part is in the open pull request
[ENZYME-APD/tapir-archicad-automation#4514](https://github.com/ENZYME-APD/tapir-archicad-automation/pull/4514).

**Done when** the schema allows the error item and the message names the item type.

## 5. Reading built-in property values crashed Archicad (investigate)

On 2026-12-26 Archicad 27 (Tapir 3.1.1) and 28 (Tapir 3.1.0) closed during
`GetPropertyValuesOfElements` with all built-in properties, 150 per call, for 118 elements, with
`includeAvailability` and `useSIUnits`. On 28 the first 900 properties succeeded. The crash was in
number 900 to 1050 in `GetAllProperties` order: Geometry, Positioning, Construction, Floor Plan and
Section. The property is not known, nor whether Tapir or Archicad is at fault.

**Done when** the property is found, reading one at a time, and tried through the official API. This
closes Archicad, so it needs the user's agreement and an instance with nothing open that matters.

## 6. IFC class hierarchy (question, low priority)

`GetIFCTypeOfElements` returns the exact class. To test "is an IfcBuildingElement or a subclass",
a client needs the class tree. Can the Archicad API supply it, for the schema version it uses? The
Tapir session found nothing for this in the API headers, so multiconn_archicad needs its own table.
