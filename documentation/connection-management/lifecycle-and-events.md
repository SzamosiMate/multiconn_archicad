# Refresh connections and react to changes

`MultiConn` separates port discovery from metadata loading. In a normal script,
metadata access can wait. In a GUI, use `ui_mode=True` and react to events as data
arrives.

## What a refresh does

`conn.refresh.all_ports()` probes ports in parallel. The calling thread
waits for the probes, then applies additions, removals, and refreshed connections.
HTTP metadata fetching continues in background threads.

A refresh preserves an existing primary where possible. If there is no primary,
it chooses the lowest known open port. If no connections remain, primary becomes
`None`. Other refresh actions target `open_ports()`, `closed_ports()`, specific
ports with `from_ports(...)`, or specific headers with `from_headers(...)`.

This means UI mode does not make every method non-blocking. Call connection
management methods on the application thread; allow for the short probe wait.

## Deliver callbacks on the UI thread

Without a dispatcher, callbacks execute on the thread that publishes them.
For a GUI using an asyncio event loop, this helper creates a manager with a
thread-safe callback bridge:

```python
import asyncio
from multiconn_archicad import MultiConn


def create_connections() -> MultiConn:
    loop = asyncio.get_running_loop()
    return MultiConn(ui_mode=True, dispatcher=loop.call_soon_threadsafe)
```

Call this after the GUI event loop has started. Other frameworks need their own
equivalent of posting a callback onto the UI thread. The relevant programming
concepts are an **event loop** and **thread dispatching**.

## Subscribe to selection and metadata

This small state holder shows the callbacks without depending on a GUI framework:

```python
from multiconn_archicad import MultiConn


class ProjectState:
    def __init__(self, conn: MultiConn):
        self.selected = None
        self.cache = {}
        self._stop_primary = conn.events.subscribe_primary_changed(self.on_primary)
        self._stop_metadata = conn.events.subscribe_metadata_resolved(self.on_metadata)

    def on_primary(self, previous, current):
        self.selected = current
        self.cache.clear()

    def on_metadata(self, header):
        if header is self.selected:
            print(f"Metadata resolved for port {header.port}; check readiness before enabling work.")

    def close(self):
        self._stop_primary()
        self._stop_metadata()
```

For work on several projects, `conn.events.subscribe_active_changed(callback)` reports the
active connections. The callback gets two tuples of headers in port order, `previous` and
`current`. They change through `conn.connect` and `conn.disconnect`, and when an active
connection closes or is replaced.

Subscriptions replay the current selection and completed metadata for managed
headers. Each returns an idempotent unsubscribe function. Register subscriptions
on the application thread and dispose of them when the owning view closes.

In a real shell, update the project label and run-button state in these callbacks.
Do not assume metadata resolution means success: check
[readiness](metadata-and-readiness.md). Clear project-specific caches on selection
changes and refresh. If background work finishes after the user changes projects,
discard that old result rather than displaying it for the new selection.

## React to changes in a project

`subscribe_project_changed()` tells when something in an open project has changed that
a property list, a classification tree or a layer list may be built from:

```python
from multiconn_archicad import MultiConn
from multiconn_archicad.orchestration.project_changes import ProjectChange


def keep_catalogue_current(conn: MultiConn, catalogue, mark_outdated):
    def on_change(change: ProjectChange):
        if change.header is conn.primary and catalogue.is_affected_by(change.kinds):
            mark_outdated()

    return conn.events.subscribe_project_changed(on_change)
```

`change.header` is the connection that changed, and `change.kinds` contains one or more
`ChangeKind` values: `PROPERTIES`, `CLASSIFICATIONS`, `ATTRIBUTES` or `PROJECT` (another
project was opened, or Teamwork changes were received). The event says *that* something
changed, not what: read the data again.

Only the primary and the active connections report changes. The registrations follow when
you select another primary connection or use `connect` and `disconnect`, so an application
does not burden the other open Archicads. The first subscription starts one local HTTP
listener. Call the returned function to unsubscribe; the last one stops the listener.

Know these limits:

- **Tapir version.** Needs Tapir 3.1.1 or newer. An older one sends no events. That is not
  an error; it is only logged.
- **Archicad 25** reports only `PROJECT` changes.
- **Selection changes.** Nothing is reported from an Archicad while it is not selected, or
  in the moment before its registration finishes. Discard what you read from it earlier and
  read again after `subscribe_primary_changed()` or `subscribe_active_changed()` reports a change.
- **Several events for one change.** A new property also changes its group. Wait a moment,
  then read once, away from the UI thread.
- **Lost messages.** Tapir does not send a message again. Keep a manual refresh.
- **Killed processes.** Registrations are removed when Python exits, but not when the
  process is killed. Archicad then keeps trying to reach it, in the background, until it is
  restarted. Let the application close normally.

[Watch property changes](../../examples/watch_property_changes.py) is a complete script.

See [GUI application patterns](../building-applications/gui-applications.md) for
the relationship between connection events and long-running script work.
