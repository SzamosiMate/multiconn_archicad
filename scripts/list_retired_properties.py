"""List retired built-in properties that utilities/queries/retired_properties.py does not have yet.

Run it once for each new Archicad version, with an INT Archicad and Tapir running:

    uv run python scripts/list_retired_properties.py --port 19723

It only reads property metadata. Add the printed lines to _RETIRED_SINCE.
"""

from __future__ import annotations

import argparse
from collections.abc import Iterable
import re

from multiconn_archicad.clients.core.core_commands import CoreCommands
from multiconn_archicad.clients.unified_api.api import UnifiedApi
from multiconn_archicad.models.tapir.types import PropertyDetails, PropertyType
from multiconn_archicad.utilities.queries.retired_properties import retired_property_ids

# Archicad itself writes "(Archicad 21)", "(ARHICAD 21)", "(ACHICAD 21)", "Archicad 21" and "(Archicad 23 Beta)".
_VERSION_SUFFIX = re.compile(r"\bA(?:R?CH|RH)ICAD (\d+)(?: Beta)?\)?\s*$", re.IGNORECASE)


def retired_since(name: str) -> int | None:
    """Return the Archicad version at the end of a property name."""
    match = _VERSION_SUFFIX.search(name)
    return int(match[1]) if match else None


def missing_entries(properties: Iterable[PropertyDetails]) -> dict[int, list[str]]:
    """Group source lines for retired built-ins that are not listed yet by their version."""
    known = retired_property_ids(archicad_major=1000)
    entries: dict[int, list[str]] = {}
    for prop in properties:
        version = retired_since(prop.propertyName)
        guid = prop.propertyId.guid
        if version is None or prop.propertyType is PropertyType.CUSTOM or guid in known:
            continue
        entries.setdefault(version, []).append(
            f'"{str(guid).upper()}",  # {prop.propertyGroupName} / {prop.propertyName}'
        )
    return {version: sorted(lines) for version, lines in sorted(entries.items())}


def main() -> None:
    parser = argparse.ArgumentParser(description="List retired properties that are not in the library yet.")
    parser.add_argument("--port", type=int, default=19723)
    api = UnifiedApi(CoreCommands(parser.parse_args().port))
    properties = api.tapir.property.get_all_properties().properties
    entries = missing_entries(properties)
    print(f"Archicad {api.official.basic.get_product_info().version}: {len(properties)} properties")
    if not entries:
        print("Nothing to add.")
    for version, lines in entries.items():
        print(f"\n{version}:", *lines, sep="\n    ")


if __name__ == "__main__":
    main()
