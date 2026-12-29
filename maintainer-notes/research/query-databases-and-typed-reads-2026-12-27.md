# Database membership, typed reads and navigator links

Live observations, 2026-12-27. Two disposable INT projects: Archicad 27 with Tapir
3.1.1 and Archicad 28 with Tapir 3.1.0. Both gave the same results unless noted.
They support the [query backlog](../query-backlog.md); they are not a supported API.

## Which database an element belongs to

A section through the model and a worksheet with three lines were created, then one
line was drawn in the section.

| Listing | Elements | `GetContainingDatabases` |
| --- | --- | --- |
| Worksheet | 3 lines | Worksheet: 3 |
| Section | 30 model elements and 1 line | Floor plan: 30, section: 1 |
| 3D window database | 119 (AC 27), 132 (AC 28) | Floor plan: all |

- An element belongs to one database. Listing a section also returns the model
  elements it shows, but those belong to the floor plan. So a listing does not prove
  membership; `GetContainingDatabases` does.
- Typed and untyped section listings returned the same sets, with all four
  combinations of `IsIndependent` and `IncludeSubElemObjects`. Tapir 2.0.0 lacks the
  owner handling in typed listing; 2.0.1 has it (source).
- A new, never-opened section listed 0 elements three times in a row, with an error only
  in `executionResultForDatabases`. After
  one `GetSectionElements` call it listed 30.
- All databases except the floor plan can be listed in one call. These projects have
  only 10 and 11, so this says nothing about time in a project with 558.

## Selection

`ChangeSelectionOfElements` selected only elements shown in the front window; the others
got an error each. Each window kept its own selection.

## Typed property reads

`GetTypedPropertyValuesOfElements`, Tapir 2.0.1 or newer:

- String lists keep their items: `["A; B", "C"]`, `["A", "B", "C"]` and `[""]` are
  distinct. The text read gives `A; B; C` for the first two and an empty string for the last.
- The same holds for a custom multi-choice property with an option named `A; B`.
- Status and `isDefault`:

| Element | `status` | `isDefault` |
| --- | --- | --- |
| Uses a defined default, or an expression | `normal` | true |
| Uses an undefined default | `userUndefined` | true |
| Own value, also instead of an expression | `normal` | false |
| Own value equal to the default, written by the official API | `normal` | false |
| Explicitly undefined | `userUndefined` | false |
| Property not available | `notAvailable` | absent |

- **Numbers lose precision.** 30 degrees came back as `0.523598776` radians, which is
  30.000000023 degrees and fails the `1e-10` tolerance. The SI text read gave
  `29.999999999999996`. Archicad's JSON answers carry about 10 significant digits, so Tapir
  cannot avoid this with a JSON number.
- GUID properties return an error.
- An option is named by `nonLocalizedValue` when it has one. That applied only to 15
  (AC 27) and 7 (AC 28) single-choice built-ins, such as Structural Function:
  `Load-Bearing Element` / `LoadBearingElement`. No multi-choice property had one.
- Archicad refused to create a custom Boolean list property.

**Tapir write problem:** `SetPropertyValuesOfElements` with a value equal to the default left
the element on the default, even when it had an own value before. After the default was
changed, that element changed too. The official setter kept the own value. String, Integer
and Real were affected; Boolean (`true`/`false`) and Integer list were not.

These points are in the [requests to Tapir](../tapir-requests-2026-12-27.md).

## Navigator items

- Story items and story views resolve to the floor-plan database, for every story.
  3D items resolve to the 3D window database. Folders, subsets, lists and drawings have none.
- `GetDatabaseIdFromNavigatorItemId` through the generated client raises
  `ValidationError` for the whole call when one item has no database, because Tapir's response
  schema does not allow the error it returns.
- The Project Map groups, such as Sections and Elevations, had the same GUIDs in both projects.
- Story, detail, subset, layout and master layout items kept their GUIDs, and so did the
  databases, after a copy was opened in another Archicad 28. Item GUIDs were the same in 30.
- An interior elevation with several segments is an `UndefinedItem` group of
  `InteriorElevationItem`s with the same name and ID. The Project Map lists the top story first.
- Without having been opened, the elevations and layouts of the Archicad 28 template listed
  without errors. A new section and new interior elevation segments did not.
- Two View Map folders can have the same name.
- A Drawing's `details.sourceNavigatorItemId` was found in the View Map for all nine
  placed drawings, so its folders are known, subfolders included.
- `GetViewSettings` returns a view's layer combination or its own layer states.

## Other fields

- Home Story, Renovation Status, Design Option, Hotlink Source and IFC ID properties are
  already offered by `browse_fields()`. Hotlink Source is a GUID.
- `GetIFCTypeOfElements` returns the class and the type object's class, such as `IfcWall`
  and `IfcWallType`. Both are empty for some elements. No command gives the class hierarchy.
