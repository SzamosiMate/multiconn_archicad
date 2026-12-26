"""Print when the property list of an open project changes, and what is new in it.

Needs a Tapir whose SetElementNotificationClient command accepts clientId (3.1.1 does not).
"""

import queue

from multiconn_archicad import MultiConn
from multiconn_archicad.orchestration.project_changes import ProjectChange

if __name__ == "__main__":
    # A GUI passes its own dispatcher, such as loop.call_soon_threadsafe.
    # Here the main thread runs the callbacks from a queue.
    tasks: queue.Queue = queue.Queue()
    conn = MultiConn(dispatcher=tasks.put)
    header = conn.primary
    if header is None:
        raise SystemExit("Open a project in Archicad first.")
    discover = header.unified.utilities.element.discover_query_fields
    catalogue = discover()
    outdated = False

    def on_change(change: ProjectChange) -> None:
        global outdated
        if change.header is header and catalogue.is_affected_by(change.kinds):
            outdated = True

    stop = conn.events.subscribe_project_changed(on_change)
    print(f"Watching {header.archicad_id}. Add or delete a property, or press Ctrl+C to stop.")
    try:
        while True:
            try:
                tasks.get(timeout=0.5)()
                continue
            except queue.Empty:
                pass
            # One change sends several messages, so read once after they stop.
            if outdated:
                outdated = False
                before = {entry.field.qualified_name for entry in catalogue.browse_fields()}
                catalogue = discover()
                after = {entry.field.qualified_name for entry in catalogue.browse_fields()}
                print("Added:", sorted(after - before), "Removed:", sorted(before - after))
    except KeyboardInterrupt:
        stop()
