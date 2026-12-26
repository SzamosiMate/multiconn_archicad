"""Receive Tapir's change messages and tell which Archicad they came from."""

from __future__ import annotations

import atexit
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import logging
from threading import Lock, Thread
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from packaging.version import Version

from multiconn_archicad.orchestration.basic_types import ProductInfo, TapirInfo

if TYPE_CHECKING:
    from multiconn_archicad.orchestration.conn_header import ConnHeader

log = logging.getLogger(__name__)

_HOST = "127.0.0.1"
_PATH = "/element_notification"
_MAX_BODY = 32 * 1024 * 1024
_REGISTER_TIMEOUT = 5.0
_UNREGISTER_TIMEOUT = 2.0
_MIN_TAPIR_VERSION = Version("3.1.1")  # the first one that sends back a clientId


class ChangeKind(StrEnum):
    PROPERTIES = "properties"
    CLASSIFICATIONS = "classifications"
    ATTRIBUTES = "attributes"
    PROJECT = "project"


@dataclass(frozen=True, slots=True)
class ProjectChange:
    """Something a catalogue may be built from has changed in one Archicad."""

    header: ConnHeader
    kinds: frozenset[ChangeKind]


_KIND_BY_MESSAGE = {
    "propertyGroupsChanged": ChangeKind.PROPERTIES,
    "propertyDefinitionsChanged": ChangeKind.PROPERTIES,
    "classificationSystemsChanged": ChangeKind.CLASSIFICATIONS,
    "classificationItemsChanged": ChangeKind.CLASSIFICATIONS,
    "attributesChanged": ChangeKind.ATTRIBUTES,
}
# Close, Quit and SendChanges leave nothing new to read.
_PROJECT_EVENTS = frozenset({"New", "NewAndReset", "Open", "ReceiveChanges"})


def _kinds(message: Mapping[str, Any]) -> frozenset[ChangeKind]:
    kinds = {kind for key, kind in _KIND_BY_MESSAGE.items() if key in message}
    if message.get("projectEvent") in _PROJECT_EVENTS:
        kinds.add(ChangeKind.PROJECT)
    return frozenset(kinds)


class _Handler(BaseHTTPRequestHandler):
    server: _Server
    timeout = 2

    def do_POST(self) -> None:
        length = self.headers.get("Content-Length")
        if self.path != _PATH or (length and int(length) > _MAX_BODY):
            self.send_error(404)
            return
        body = self.rfile.read(int(length)) if length else self.rfile.readline(_MAX_BODY)
        # Tapir waits only 0.1 seconds, so answer before running any callback.
        self.send_response(204)
        self.end_headers()
        self.server.on_message(json.loads(body))

    def log_message(self, format: str, *args: object) -> None:
        log.debug(format, *args)


class _Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, on_message: Callable[[Mapping[str, Any]], None]) -> None:
        super().__init__((_HOST, 0), _Handler)  # port 0: the system picks a free one
        self.on_message = on_message

    @property
    def port(self) -> int:
        return self.server_address[1]

    def handle_error(self, request: object, client_address: object) -> None:
        # Tapir can close the connection without reading the answer.
        log.debug("Notification request failed", exc_info=True)


@dataclass(frozen=True, slots=True)
class _Registration:
    header: ConnHeader
    fetch_token: object  # the metadata fetch it was made after; a newer one may mean a restarted Archicad


class ProjectChangeListener:
    """One HTTP listener for the selected Archicads.

    update() and the function returned by stop() call Archicad: keep them off the UI thread.
    """

    def __init__(
        self,
        publish: Callable[[ProjectChange], None],
        get_selected: Callable[[], Sequence[ConnHeader]],
    ) -> None:
        self._publish: Callable[[ProjectChange], None] = publish
        self._get_selected: Callable[[], Sequence[ConnHeader]] = get_selected
        self._lock: Lock = Lock()
        self._server: _Server | None = None
        self._registrations: dict[str, _Registration] = {}  # by client id
        self._update_wanted: bool = False
        self._updating: bool = False

    def start(self) -> None:
        with self._lock:
            if self._server is None:
                self._server = _Server(self._receive)
                Thread(target=self._server.serve_forever, name="ProjectChangeListener", daemon=True).start()
                # Archicad keeps trying to reach a listener that is gone.
                atexit.register(self._stop_at_exit)

    def update(self) -> None:
        """Register with the selected Archicads and leave the others.

        Only one thread does this at a time, so quick selection changes cannot overtake each
        other. A call during an update makes that one run again.
        """
        with self._lock:
            self._update_wanted = True
            if self._updating:
                return
            self._updating = True
        while True:
            with self._lock:
                if not self._update_wanted:
                    self._updating = False
                    return
                self._update_wanted = False
            try:
                self._update_once()
            except Exception:
                log.exception("Could not update the registrations for change events")

    def _update_once(self) -> None:
        with self._lock:
            server = self._server
        if server is None:
            return
        selected = self._get_selected()
        for header in selected:
            # No token: its metadata is still being read, and the end of that updates again.
            token = header._resolved_fetch_token()
            if token is None:
                continue
            try:
                self._register(header, token, server)
            except Exception:
                log.warning("Port %s: could not register for change events", header.port, exc_info=True)
        with self._lock:
            if self._server is not server:
                return
            dropped = {
                client_id: item
                for client_id, item in self._registrations.items()
                if not any(item.header is header for header in selected)
            }
            for client_id in dropped:
                del self._registrations[client_id]
        for item in dropped.values():
            self._unregister(item.header, server.port)

    def _register(self, header: ConnHeader, token: object, server: _Server) -> None:
        """Ask one Archicad for change messages, if its Tapir can say which Archicad sent them."""
        product, tapir = header.product_info, header.tapir_info
        if not isinstance(product, ProductInfo) or not isinstance(tapir, TapirInfo) or tapir.version is None:
            return
        if Version(tapir.version) < _MIN_TAPIR_VERSION:
            log.info("Port %s: change events need Tapir %s, not %s", header.port, _MIN_TAPIR_VERSION, tapir.version)
            return
        with self._lock:
            if self._server is not server:
                return
            client_id = next((key for key, item in self._registrations.items() if item.header is header), None)
            if client_id is None:
                client_id = uuid4().hex
            elif self._registrations[client_id].fetch_token is token:
                return
            # A refresh keeps the id, so messages sent meanwhile are still recognized.
            self._registrations[client_id] = _Registration(header, token)
        # Archicad 25 has no events for definitions and attributes.
        has_definition_events = product.version >= 26
        # A raw command, because the generated models do not have clientId yet.
        header.core.post_tapir_command(
            "SetElementNotificationClient",
            {
                "host": _HOST,
                "port": server.port,
                "clientId": client_id,
                # These three are on by default. The second one observes every element.
                "notifyOnNewElement": False,
                "notifyOnModificationOfAnElement": False,
                "notifyOnReservationChanges": False,
                "notifyOnProjectEvents": True,
                "notifyOnPropertyDefinitionChanges": has_definition_events,
                "notifyOnClassificationChanges": has_definition_events,
                "notifyOnAttributeChanges": has_definition_events,
            },
            timeout=_REGISTER_TIMEOUT,
        )
        with self._lock:
            stopped_meanwhile = self._server is not server
        if stopped_meanwhile:
            self._unregister(header, server.port)

    def forget(self, header: ConnHeader) -> None:
        """Ignore further messages of a connection that was removed."""
        with self._lock:
            self._registrations = {key: item for key, item in self._registrations.items() if item.header is not header}

    def _receive(self, message: Mapping[str, Any]) -> None:
        with self._lock:
            registration = self._registrations.get(message.get("clientId", ""))
        kinds = _kinds(message)
        if registration is not None and kinds:
            self._publish(ProjectChange(registration.header, kinds))

    def stop(self) -> Callable[[], None]:
        """Ignore messages from now on, and return the slow rest of the work."""
        with self._lock:
            server, self._server = self._server, None
            registrations, self._registrations = list(self._registrations.values()), {}

        atexit.unregister(self._stop_at_exit)

        def finish() -> None:
            if server is None:
                return
            for item in registrations:
                self._unregister(item.header, server.port)
            server.shutdown()
            server.server_close()

        return finish

    def _stop_at_exit(self) -> None:
        self.stop()()

    @staticmethod
    def _unregister(header: ConnHeader, port: int) -> None:
        try:
            header.core.post_tapir_command(
                "RemoveElementNotificationClient", {"host": _HOST, "port": port}, timeout=_UNREGISTER_TIMEOUT
            )
        except Exception:
            log.debug("Port %s did not unregister", header.port, exc_info=True)
