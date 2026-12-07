<img src="https://github.com/user-attachments/assets/370ad589-117c-44cb-9a4a-80bfcb734445" width="400px" alt="MultiConn Archicad" />

Python tools for Archicad automation: typed Tapir and official API commands,
element queries, property workflows, and connection management for larger applications.

[![Latest release](https://img.shields.io/github/v/release/SzamosiMate/multiconn_archicad)](https://github.com/SzamosiMate/multiconn_archicad/releases/latest)
[![Supported Tapir version](https://img.shields.io/badge/Tapir_Add--On-2.2.0-blue)](https://github.com/ENZYME-APD/tapir-archicad-automation/releases)
[![CI status](https://github.com/SzamosiMate/multiconn_archicad/actions/workflows/test.yml/badge.svg)](https://github.com/SzamosiMate/multiconn_archicad/actions/workflows/test.yml)
![License](https://img.shields.io/github/license/SzamosiMate/multiconn_archicad)

## Start with one project

Install the [Tapir Add-On](https://github.com/ENZYME-APD/tapir-archicad-automation/releases)
in Archicad. **Tapir is required setup**: it supplies most commands and the script
palette. Use Python 3.12–3.14 and add the library to your Python project:

```bash
uv add multiconn_archicad
```

See the [uv documentation](https://docs.astral.sh/uv/guides/projects/) for Python
project setup. With one Archicad project open:

```python
from multiconn_archicad import UnifiedApi
from multiconn_archicad.models.official.types import ElementType

api = UnifiedApi()
walls = api.official.element_listing.get_elements_by_type(ElementType.WALL)
print(f"Walls found: {len(walls)}")
```

Start with the [quick start](https://szamosimate.github.io/multiconn_archicad/getting-started/quickstart/), or
[run and share a script through the Tapir palette](https://szamosimate.github.io/multiconn_archicad/getting-started/tapir-palette/).
The palette targets the Archicad instance that launches the script.

## What you can build

- Scripts using `api.tapir`, `api.official`, and `api.utilities`, with generated
  Pydantic objects for signatures, editor completion, validation, and dot access.
- Element queries combining types, properties, classifications, and layers.
- Property workflows that keep values and per-element errors aligned.
- Applications that discover instances, select projects, and react to metadata changes.
- Batch runners that open or switch projects and collect results.

For applications, create `MultiConn` at startup and give it to the shell or
runner. A script entry point receives a `ConnHeader` for project metadata;
functions doing the work receive the API clients they need.
See the [multi-file architecture example](https://szamosimate.github.io/multiconn_archicad/building-applications/architecture/).

## Documentation

| I want to… | Read |
| --- | --- |
| Find the right entry point | [Choose how to start](https://szamosimate.github.io/multiconn_archicad/getting-started/choosing-an-entry-point/) |
| Understand clients and models | [Using the API](https://szamosimate.github.io/multiconn_archicad/using-the-api/clients-and-namespaces/) |
| Work directly with dictionaries | [Core client and TypedDicts](https://szamosimate.github.io/multiconn_archicad/using-the-api/core-and-typeddicts/) |
| Find or filter elements | [Element queries](https://szamosimate.github.io/multiconn_archicad/utilities/element_queries/) |
| Handle property values and partial failures | [Batch results](https://szamosimate.github.io/multiconn_archicad/utilities/batch_results/) |
| Manage project discovery and selection | [Connection management](https://szamosimate.github.io/multiconn_archicad/connection-management/discovery-and-selection/) |
| Check precise contracts and compatibility | [Reference](https://szamosimate.github.io/multiconn_archicad/reference/) |
| Browse all guides | [Documentation index](https://szamosimate.github.io/multiconn_archicad/guides/) |

## Contributing

See [development](https://szamosimate.github.io/multiconn_archicad/contributing/development/),
[code generation](https://szamosimate.github.io/multiconn_archicad/contributing/code-generation/), and the
[documentation skill](.agents/skills/multiconn-documentation/SKILL.md).
Report problems in [GitHub issues](https://github.com/SzamosiMate/multiconn_archicad/issues).

## License

[MIT](LICENSE).
