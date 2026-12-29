"""Deliver Tapir's change messages for the right Archicad, and only while someone listens."""

import json
import socket
from threading import Event

import pytest

from multiconn_archicad import MultiConn, Port
from multiconn_archicad.errors import StandardAPIError
from multiconn_archicad.orchestration import events as events_module
from multiconn_archicad.orchestration import project_changes
from multiconn_archicad.orchestration.basic_types import APIResponseError, ProductInfo, TapirInfo
from multiconn_archicad.orchestration.conn_header import ConnHeader, HeaderMetadata
from multiconn_archicad.orchestration.events import ConnectionEvents
from multiconn_archicad.orchestration.project_changes import ChangeKind

pytestmark = pytest.mark.unit

SET, REMOVE = "SetElementNotificationClient", "RemoveElementNotificationClient"
# Only a hang should reach this limit. CI runners can pause for a few seconds.
WAIT = 10


class FakeArchicad:
    """Record the notification commands of one header and send messages as Tapir does."""

    def __init__(self, port: int, monkeypatch, *, version: int = 29, tapir: str | None = "3.1.1") -> None:
        self.header = ConnHeader(Port(port), initialize=False)
        self.commands: list[tuple[str, dict]] = []
        self.error: Exception | None = None
        self.on_command = lambda: None
        self.version, self.tapir = version, tapir
        monkeypatch.setattr(self.header.core, "post_tapir_command", self._post)

    def _post(self, command, parameters=None, timeout=None):
        assert timeout is not None
        self.commands.append((command, parameters))
        self.on_command()
        if self.error is not None:
            raise self.error
        return {"success": True}

    def resolve(self) -> object:
        missing = APIResponseError(message="unavailable")
        token = self.header._state.begin_fetch()
        product = ProductInfo(version=self.version, buildNumber=1, languageCode="INT")
        tapir = TapirInfo(version=self.tapir) if self.tapir else TapirInfo.not_installed()
        self.header._state.complete(token, HeaderMetadata(product, missing, missing, tapir))
        return token

    @property
    def registration(self) -> dict:
        return [parameters for command, parameters in self.commands if command == SET][-1]

    def send(self, message: dict, *, client_id: str | None = None, path: str = "/element_notification") -> bytes:
        body = json.dumps(message | {"clientId": client_id or self.registration["clientId"]}).encode()
        request = (
            f"POST {path} HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n"
            f"Content-Type: application/json\r\nContent-Length: {len(body)}\r\n\r\n"
        )
        with socket.create_connection(("127.0.0.1", self.registration["port"]), timeout=WAIT) as connection:
            connection.sendall(request.encode() + body)
            return connection.recv(100)


class ImmediateExecutor:
    def submit(self, task, *args):
        task(*args)


@pytest.fixture(autouse=True)
def immediate_background_work(monkeypatch):
    monkeypatch.setattr(events_module, "EXECUTOR", ImmediateExecutor())


class Recorder:
    """Collect changes that arrive on the listener's threads."""

    def __init__(self) -> None:
        self.changes = []
        self._arrived = Event()

    def __call__(self, change) -> None:
        self.changes.append(change)
        self._arrived.set()

    def next(self):
        assert self._arrived.wait(WAIT), "no change arrived"
        self._arrived.clear()
        return self.changes[-1]


def events_for(*archicads: FakeArchicad) -> tuple[ConnectionEvents, dict]:
    """Manage these Archicads, all of them active."""
    headers = {item.header.port: item.header for item in archicads}
    for item in archicads:
        item.resolve()
    events = ConnectionEvents(
        get_primary=lambda: None, get_active=lambda: tuple(headers.values()), get_headers=lambda: headers
    )
    return events, headers


class Selection:
    """Manage these Archicads, and select some of them."""

    def __init__(self, *archicads: FakeArchicad, primary: FakeArchicad | None = None) -> None:
        self.primary, self.active = primary, []
        headers = {item.header.port: item.header for item in archicads}
        for item in archicads:
            item.resolve()
        self.events = ConnectionEvents(
            get_primary=lambda: self.primary and self.primary.header,
            get_active=lambda: tuple(item.header for item in self.active),
            get_headers=lambda: headers,
        )

    def switch(self, primary: FakeArchicad) -> None:
        previous, self.primary = self.primary, primary
        self.events._primary_changed(previous and previous.header, primary.header)


@pytest.fixture
def two(monkeypatch):
    return FakeArchicad(19723, monkeypatch), FakeArchicad(19724, monkeypatch)


def test_change_names_the_archicad_that_sent_it(two):
    first, second = two
    events, _ = events_for(first, second)
    recorder = Recorder()
    stop = events.subscribe_project_changed(recorder)

    assert second.send({"propertyDefinitionsChanged": {"event": "Created"}}).startswith(b"HTTP/1.0 204")
    change = recorder.next()
    assert change.header is second.header
    assert change.kinds == {ChangeKind.PROPERTIES}
    first.send({"projectEvent": "Open"})
    change = recorder.next()
    assert change.header is first.header
    assert change.kinds == {ChangeKind.PROJECT}
    assert first.registration["port"] == second.registration["port"]
    stop()


@pytest.mark.parametrize(
    ("message", "kind"),
    [
        ({"propertyGroupsChanged": {}}, ChangeKind.PROPERTIES),
        ({"classificationSystemsChanged": {}}, ChangeKind.CLASSIFICATIONS),
        ({"classificationItemsChanged": {}}, ChangeKind.CLASSIFICATIONS),
        ({"attributesChanged": {}}, ChangeKind.ATTRIBUTES),
        ({"projectEvent": "ReceiveChanges"}, ChangeKind.PROJECT),
    ],
)
def test_message_is_translated_to_its_kind(two, message, kind):
    events, _ = events_for(two[0])
    recorder = Recorder()
    stop = events.subscribe_project_changed(recorder)
    two[0].send(message)
    assert recorder.next().kinds == {kind}
    stop()


def test_irrelevant_unknown_and_malformed_messages_are_ignored(two):
    archicad, _ = two
    events, headers = events_for(archicad)
    recorder = Recorder()
    stop = events.subscribe_project_changed(recorder)

    archicad.send({"projectEvent": "Close"})
    archicad.send({"newElement": {}})
    archicad.send({"attributesChanged": {}}, client_id="someone else")
    assert b" 404 " in archicad.send({"attributesChanged": {}}, path="/other")
    with socket.create_connection(("127.0.0.1", archicad.registration["port"]), timeout=WAIT) as connection:
        connection.sendall(b"POST /element_notification HTTP/1.1\r\nContent-Length: 3\r\n\r\n{{{")
        connection.recv(100)

    # The listener still works, and nothing arrived before this message.
    archicad.send({"attributesChanged": {}})
    recorder.next()
    assert len(recorder.changes) == 1
    stop()


def test_removed_connection_sends_no_changes(two):
    first, second = two
    events, headers = events_for(first, second)
    recorder = Recorder()
    stop = events.subscribe_project_changed(recorder)
    del headers[first.header.port]
    first.send({"attributesChanged": {}})
    events._listener.forget(first.header)
    first.send({"attributesChanged": {}})
    second.send({"attributesChanged": {}})
    assert recorder.next().header is second.header
    assert len(recorder.changes) == 1
    stop()


def test_only_the_wanted_notifications_are_requested(monkeypatch):
    old, new = FakeArchicad(19723, monkeypatch, version=25), FakeArchicad(19724, monkeypatch)
    events, _ = events_for(old, new)
    stop = events.subscribe_project_changed(Recorder())
    for option in ("NewElement", "ModificationOfAnElement", "ReservationChanges"):
        assert new.registration[f"notifyOn{option}"] is False
    for option in ("PropertyDefinitionChanges", "ClassificationChanges", "AttributeChanges"):
        assert new.registration[f"notifyOn{option}"] is True
        assert old.registration[f"notifyOn{option}"] is False
    assert old.registration["notifyOnProjectEvents"] is True
    stop()


def test_later_and_refreshed_connections_are_registered(two):
    first, second = two
    events, headers = events_for(first)
    events._resolved(first.header, first.resolve())
    assert first.commands == []  # Nobody listens yet.
    stop = events.subscribe_project_changed(Recorder())
    client_id = first.registration["clientId"]

    events._resolved(first.header, first.resolve())
    assert len(first.commands) == 2
    assert first.registration["clientId"] == client_id

    headers[second.header.port] = second.header
    events._resolved(second.header, second.resolve())
    assert second.registration["clientId"] != client_id
    stop()


def test_old_tapir_is_not_asked_and_errors_are_retried(monkeypatch, caplog):
    old, busy = FakeArchicad(19723, monkeypatch, tapir="3.1.0"), FakeArchicad(19724, monkeypatch)
    busy.error = StandardAPIError(code=1, message="busy")
    events, _ = events_for(old, busy)
    stop = events.subscribe_project_changed(Recorder())
    for archicad in (old, busy):
        events._resolved(archicad.header, archicad.resolve())
    assert old.commands == []
    assert len(busy.commands) == 2
    assert "Port 19724: could not register" in caplog.text
    assert "Port 19723: could not register" not in caplog.text
    stop()


def test_archicad_without_tapir_is_not_asked(monkeypatch):
    archicad = FakeArchicad(19723, monkeypatch, tapir=None)
    events, _ = events_for(archicad)
    events.subscribe_project_changed(Recorder())()
    assert archicad.commands == []


def test_last_unsubscribe_stops_the_listener_and_a_new_subscription_restarts_it(two):
    archicad, _ = two
    events, _ = events_for(archicad)
    assert events._listener._server is None
    stop_first = events.subscribe_project_changed(Recorder())
    recorder = Recorder()
    stop_second = events.subscribe_project_changed(recorder)
    port = archicad.registration["port"]
    stop_first()
    stop_first()
    archicad.send({"attributesChanged": {}})
    recorder.next()

    stop_second()
    assert archicad.commands[-1] == (REMOVE, {"host": "127.0.0.1", "port": port})
    with pytest.raises(OSError):
        socket.create_connection(("127.0.0.1", port), timeout=0.5).close()

    stop = events.subscribe_project_changed(recorder)
    archicad.send({"attributesChanged": {}})
    recorder.next()
    stop()


def test_registration_that_finishes_after_the_last_unsubscribe_is_removed(two):
    archicad, _ = two
    events, headers = events_for()
    stop = events.subscribe_project_changed(Recorder())
    archicad.resolve()
    archicad.on_command = lambda: (setattr(archicad, "on_command", lambda: None), stop())
    headers[archicad.header.port] = archicad.header
    events._selection_changed()
    assert archicad.commands[-1][0] == REMOVE
    events._listener.update()  # A queued update does not restart anything.
    assert archicad.commands[-1][0] == REMOVE
    assert events._listener._server is None


def test_exit_without_unsubscribe_removes_the_registration(two, monkeypatch):
    archicad, _ = two
    at_exit = []
    monkeypatch.setattr(project_changes.atexit, "register", at_exit.append)
    monkeypatch.setattr(project_changes.atexit, "unregister", at_exit.remove)
    events, _ = events_for(archicad)
    events.subscribe_project_changed(Recorder())
    at_exit[0]()
    assert archicad.commands[-1][0] == REMOVE
    assert at_exit == []


def test_callbacks_use_the_dispatcher_and_unsubscribe_drops_queued_changes(two):
    archicad, _ = two
    archicad.resolve()
    tasks, scheduled, recorder = [], Event(), Recorder()

    def dispatch(task):
        tasks.append(task)
        scheduled.set()

    events = ConnectionEvents(
        dispatch,
        get_primary=lambda: archicad.header,
        get_active=tuple,
        get_headers=lambda: {archicad.header.port: archicad.header},
    )
    stop = events.subscribe_project_changed(recorder)
    archicad.send({"attributesChanged": {}})
    assert scheduled.wait(WAIT)
    assert recorder.changes == []
    stop()
    tasks.pop()()
    assert recorder.changes == []


def test_multiconn_forgets_a_closed_connection(monkeypatch, two):
    monkeypatch.setattr(MultiConn, "_ensure_fleet_scanned", lambda self: None)
    conn = MultiConn(ui_mode=True)
    forgotten = []
    monkeypatch.setattr(conn.events._listener, "forget", forgotten.append)
    conn._open_port_headers[two[0].header.port] = two[0].header
    conn.close_if_open(two[0].header.port)
    assert forgotten == [two[0].header]


def test_only_primary_and_active_archicads_are_registered(monkeypatch):
    primary, active, other = (FakeArchicad(port, monkeypatch) for port in (19723, 19724, 19725))
    selection = Selection(primary, active, other, primary=primary)
    selection.active = [active, primary]
    stop = selection.events.subscribe_project_changed(Recorder())
    selection.events._resolved(other.header, other.resolve())
    assert [len(item.commands) for item in (primary, active, other)] == [1, 1, 0]
    stop()
    assert other.commands == []


def test_switching_registers_the_new_primary_before_it_leaves_the_old_one(two):
    first, second = two
    selection = Selection(first, second, primary=first)
    recorder, order = Recorder(), []
    stop = selection.events.subscribe_project_changed(recorder)
    first_id = first.registration["clientId"]
    first.on_command = lambda: order.append(("first", first.commands[-1][0]))
    second.on_command = lambda: order.append(("second", second.commands[-1][0]))

    selection.switch(second)
    assert order == [("second", SET), ("first", REMOVE)]
    first.send({"attributesChanged": {}})
    second.send({"attributesChanged": {}})
    assert recorder.next().header is second.header
    assert len(recorder.changes) == 1

    selection.switch(first)
    assert first.registration["clientId"] != first_id
    first.send({"attributesChanged": {}})
    assert recorder.next().header is first.header
    stop()


def test_switching_back_during_a_registration_ends_with_the_last_selection(two):
    first, second = two
    selection = Selection(first, second, primary=first)
    stop = selection.events.subscribe_project_changed(Recorder())

    def switch_back() -> None:
        second.on_command = lambda: None
        selection.switch(first)

    second.on_command = switch_back
    selection.switch(second)
    assert first.commands[-1][0] == SET
    assert second.commands[-1][0] == REMOVE
    stop()


def test_primary_stays_registered_while_its_metadata_is_read_again(two):
    first, second = two
    selection = Selection(first, second, primary=first)
    stop = selection.events.subscribe_project_changed(Recorder())
    first.header._state.begin_fetch()
    selection.active = [second]
    selection.events._selection_changed()
    assert [command for command, _ in first.commands] == [SET]
    assert [command for command, _ in second.commands] == [SET]
    stop()


def test_multiconn_selection_decides_which_archicads_are_registered(monkeypatch, two):
    monkeypatch.setattr(MultiConn, "_ensure_fleet_scanned", lambda self: None)
    first, second = two
    conn = MultiConn(ui_mode=True)
    for archicad in two:
        archicad.resolve()
        conn._open_port_headers[archicad.header.port] = archicad.header
    stop = conn.events.subscribe_project_changed(Recorder())
    assert first.commands == second.commands == []  # Nothing is selected yet.

    conn.primary = first.header.port
    conn.connect.from_headers(second.header)
    assert [command for command, _ in first.commands] == [SET]
    assert [command for command, _ in second.commands] == [SET]
    conn.disconnect.from_headers(second.header)
    assert second.commands[-1][0] == REMOVE
    assert len(first.commands) == 1
    stop()
