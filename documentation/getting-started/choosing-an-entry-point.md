# Choose how to start

Start with `UnifiedApi()` when you want to run commands in one Archicad instance.
Add connection management when your tool needs to choose projects or coordinate
work across several instances.

| Your task | Start with | Guide |
| --- | --- | --- |
| Run a script against one open project | `UnifiedApi()` | [Quick start](quickstart.md) |
| Let colleagues launch a script inside Archicad | Tapir palette and `UnifiedApi()` | [Tapir palette](tapir-palette.md) |
| Build an application with a project selector | Create `MultiConn` at startup | [Application architecture](../building-applications/architecture.md) |
| Process several projects or files | A runner that owns `MultiConn` | [Headless automation](../building-applications/headless-automation.md) |
| Write a script for an existing application shell | Receive a `ConnHeader` | [Application architecture](../building-applications/architecture.md) |
| Send an exact JSON payload | `CoreCommands` | [Clients and namespaces](../using-the-api/clients-and-namespaces.md) |

These are different ways to reach the same API. A function that receives a
`UnifiedApi` can be reused in each setting. A `ConnHeader` adds project metadata
and access to clients; `MultiConn` manages discovery and project workflows.

Keep the [Tapir Add-On](https://github.com/ENZYME-APD/tapir-archicad-automation/releases)
installed as part of your setup. It provides most of the command coverage and
the palette for running scripts.
