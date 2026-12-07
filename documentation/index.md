<img src="https://github.com/user-attachments/assets/370ad589-117c-44cb-9a4a-80bfcb734445" width="400" alt="MultiConn Archicad" />

Python tools for architects who code: automate Archicad with typed Tapir and
official API commands, element queries, property workflows, and connection
management.

[![Latest release](https://img.shields.io/github/v/release/SzamosiMate/multiconn_archicad)](https://github.com/SzamosiMate/multiconn_archicad/releases/latest)
[![Supported Tapir version](https://img.shields.io/badge/Tapir_Add--On-2.2.0-blue)](https://github.com/ENZYME-APD/tapir-archicad-automation/releases)
[![CI status](https://github.com/SzamosiMate/multiconn_archicad/actions/workflows/test.yml/badge.svg)](https://github.com/SzamosiMate/multiconn_archicad/actions/workflows/test.yml)
![License](https://img.shields.io/github/license/SzamosiMate/multiconn_archicad)

## Start with one project

Install the [Tapir Add-On](https://github.com/ENZYME-APD/tapir-archicad-automation/releases)
in Archicad. **Tapir is required setup**: it supplies most commands and the script
palette. Add MultiConn Archicad to your Python project with
[uv](https://docs.astral.sh/uv/guides/projects/):

```bash
uv add multiconn_archicad
```

- [Count walls in an open project](getting-started/quickstart.md) — start with `UnifiedApi()` and a short Python script.
- [Run and share scripts with the Tapir palette](getting-started/tapir-palette.md) — launch a script from its target Archicad instance.
- [Choose how to start](getting-started/choosing-an-entry-point.md) — find the right setup for your workflow.

## From scripts to applications

Generated Pydantic objects give you editor completion, readable function
signatures, validation, and dot access to returned data. Utilities help you
find elements and keep property values aligned with per-element errors.

When your tool needs several projects, add connection management for discovery,
selection, and switching. Keep the functions doing model work reusable by
passing them the clients they need.

Explore [the API](using-the-api/clients-and-namespaces.md),
[connection management](connection-management/discovery-and-selection.md), or
[application architecture](building-applications/architecture.md).
The [guide index](guides.md) lists all documentation pages.
