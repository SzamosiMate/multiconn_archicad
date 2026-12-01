# MultiConn Archicad documentation

Start with a client for one project. Add connection management when your tool
needs project discovery, selection, or work across several instances.
Install the Tapir Add-On as part of your setup.

## Getting started

- [Count walls in an open project](getting-started/quickstart.md)
- [Run and share scripts with the Tapir palette](getting-started/tapir-palette.md)
- [Choose how to start](getting-started/choosing-an-entry-point.md)

## Using the API

- [Clients and command groups](using-the-api/clients-and-namespaces.md)
- [Core client and TypedDicts](using-the-api/core-and-typeddicts.md)
- [Commands and Python data models](using-the-api/commands-and-models.md)
- [Model configuration](using-the-api/model-configuration.md)
- [Error handling](using-the-api/errors.md)
- [Element queries](utilities/element_queries.md)
- [Classification utilities](utilities/classifications.md)
- [Batch results and partial failures](utilities/batch_results.md)
- [Batch pipeline cookbook](utilities/usage_patterns.md)

## Building applications

- [Architecture and multi-file example](building-applications/architecture.md)
- [GUI application patterns](building-applications/gui-applications.md)
- [Headless automation](building-applications/headless-automation.md)
- [MultiPalette example application](../examples/multi-palette/README.md)

## Connection management

- [Discovery and project selection](connection-management/discovery-and-selection.md)
- [Metadata and readiness](connection-management/metadata-and-readiness.md)
- [Lifecycle and events](connection-management/lifecycle-and-events.md)
- [Opening and switching projects](connection-management/opening-and-switching-projects.md)
- [Saved project identity](connection-management/saved-projects.md)
- [Windows dialog handling](connection-management/windows-dialog-handling.md)
- [Memory monitoring](connection-management/memory-monitoring.md)

## Reference

- [Reference overview](reference/README.md)
- [Element query contracts](utilities/element_query_reference.md)
- [Query editor integration](utilities/element_query_editing.md)
- [Compatibility](reference/compatibility.md)

Query discovery and execution require Tapir 2.0.0 or newer. Individual commands
and utilities can have different requirements; check the relevant guide.

## Contributing

- [Development setup and checks](contributing/development.md)
- [Utility design conventions](contributing/utilities-design.md)
- [Documentation maintenance skill](../.agents/skills/multiconn-documentation/SKILL.md)
- [Code generation](contributing/code-generation.md)
- [Preview and build the documentation site](contributing/documentation-site.md)

These guides and references describe supported behavior. Historical plans and
research are kept separately from the maintained documentation.
