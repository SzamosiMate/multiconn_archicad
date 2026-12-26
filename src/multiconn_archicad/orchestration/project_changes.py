"""Receive Tapir's change messages and tell which Archicad they came from."""

from __future__ import annotations

import atexit
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import logging
from threading import Lock, Thread
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from multiconn_archicad.errors import ArchicadAPIError
from multiconn_archicad.orchestration.basic_types import ProductInfo, TapirInfo

if TYPE_CHECKING:
    from multiconn_archicad.orchestration.conn_header import ConnHeader

log = logging.getLogger(__name__)

_HOST = "127.0.0.1"
_PATH = "/element_notification"
_MAX_BODY = 32 * 1024 * 1024
_REGISTER_TIMEOUT = 5.0
_UNREGISTER_TIMEOUT = 2.0
_INVALID_PARAMETERS = 4002  # what an older Tapir answers to the unknown clientId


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


class ProjectChangeListener:
    """One HTTP listener for every connected Archicad.

    register() and the function returned by stop() call Archicad: keep them off the UI thread.
    """

    def __init__(self, publish: Callable[[ProjectChange], None]) -> None:
        self._publish = publish
        self._lock = Lock()
        self._server: _Server | None = None
        self._headers: dict[str, ConnHeader] = {}  # client id -> connection
        self._refused: list[ConnHeader] = []

    def start(self) -> None:
        with self._lock:
            if self._server is None:
                self._server = _Server(self._receive)
                Thread(target=self._server.serve_forever, name="ProjectChangeListener", daemon=True).start()
                # Archicad keeps a listener that is gone and waits for it at every change.
                atexit.register(self._stop_at_exit)

    def register(self, header: ConnHeader) -> None:
        """Ask one Archicad for change messages, unless its Tapir is known to lack client ids."""
        product, tapir = header.product_info, header.tapir_info
        if not isinstance(product, ProductInfo) or not isinstance(tapir, TapirInfo) or not tapir.is_installed:
            return
        with self._lock:
            server = self._server
            if server is None or any(item is header for item in self._refused):
                return
            # A refresh keeps the id, so messages sent meanwhile are still recognized.
            client_id = next((key for key, item in self._headers.items() if item is header), None) or uuid4().hex
            self._headers[client_id] = header
        # Archicad 25 has no events for definitions and attributes.
        has_definition_events = product.version >= 26
        try:
            # A raw command, because the supported Tapir version does not have clientId yet.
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
        except ArchicadAPIError as error:
            if error.code != _INVALID_PARAMETERS:
                raise
            log.info("Port %s: Tapir %s sends no change events: %s", header.port, tapir.version, error.message)
            with self._lock:
                self._forget(header)
                self._refused.append(header)
            return
        with self._lock:
            stopped_meanwhile = self._server is not server
        if stopped_meanwhile:
            self._unregister(header, server.port)

    def forget(self, header: ConnHeader) -> None:
        """Ignore further messages of a connection that was removed."""
        with self._lock:
            self._forget(header)

    def _forget(self, header: ConnHeader) -> None:
        self._headers = {key: item for key, item in self._headers.items() if item is not header}
        self._refused = [item for item in self._refused if item is not header]

    def _receive(self, message: Mapping[str, Any]) -> None:
        with self._lock:
            header = self._headers.get(message.get("clientId", ""))
        kinds = _kinds(message)
        if header is not None and kinds:
            self._publish(ProjectChange(header, kinds))

    def stop(self) -> Callable[[], None]:
        """Ignore messages from now on, and return the slow rest of the work."""
        with self._lock:
            server, self._server = self._server, None
            headers, self._headers = list(self._headers.values()), {}

        atexit.unregister(self._stop_at_exit)

        def finish() -> None:
            if server is None:
                return
            for header in headers:
                self._unregister(header, server.port)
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
