"""Connection notifications, independent of connection discovery and HTTP work."""

from __future__ import annotations

from collections import deque
from collections.abc import Mapping
from itertools import chain
import logging
from threading import Lock
from typing import Callable, TYPE_CHECKING, cast

from multiconn_archicad.orchestration.project_changes import ProjectChange, ProjectChangeListener
from multiconn_archicad.orchestration.system.thread_utils import EXECUTOR

if TYPE_CHECKING:
    from multiconn_archicad.orchestration.basic_types import Port
    from multiconn_archicad.orchestration.conn_header import ConnHeader

log = logging.getLogger(__name__)

type Dispatcher = Callable[[Callable[[], None]], object]
type MetadataCallback = Callable[["ConnHeader"], None]
type ProjectChangeCallback = Callable[[ProjectChange], None]
type PrimaryCallback = Callable[["ConnHeader | None", "ConnHeader | None"], None]
type ActiveCallback = Callable[[tuple["ConnHeader", ...], tuple["ConnHeader", ...]], None]


def _direct(task: Callable[[], None]) -> None:
    task()


def _run_in_background(task: Callable[[], None]) -> None:
    try:
        EXECUTOR.submit(task)
    except RuntimeError:  # Python is exiting and the pool takes no more work.
        task()


class _Subscription:
    def __init__(self, owner: ConnectionEvents, callback: Callable[..., None]) -> None:
        self.owner: ConnectionEvents = owner
        self.callback: Callable[..., None] = callback
        self.queue: deque[tuple[str, tuple[object, ...]]] = deque()
        self.scheduled: bool = False
        self.active: bool = True
        self.queued_tokens: dict[Port, object] = {}

    def enqueue(self, kind: str, *args: object) -> bool:
        self.queue.append((kind, args))
        if self.scheduled:
            return False
        self.scheduled = True
        return True

    def enqueue_metadata(self, header: ConnHeader, token: object) -> bool:
        """Accept each fetch once, including while its callback is still queued."""
        port = header.port
        if port is None or self.queued_tokens.get(port) is token:
            return False
        self.queued_tokens[port] = token
        return self.enqueue("metadata", header, token)

    def schedule(self) -> None:
        try:
            self.owner._dispatcher(self.drain)
        except Exception:
            log.exception("Connection event dispatcher failed")
            with self.owner._lock:
                self.queue.clear()
                self.queued_tokens.clear()
                self.scheduled = False

    def drain(self) -> None:
        while True:
            with self.owner._lock:
                if not self.active or not self.queue:
                    self.scheduled = False
                    return
                kind, args = self.queue.popleft()
                if kind == "metadata":
                    header, token = args
                    if not self.owner._is_current_completion(cast("ConnHeader", header), token):
                        continue
            try:
                if kind == "metadata":
                    self.callback(args[0])
                else:
                    self.callback(*args)
            except Exception:
                log.exception("Connection event callback failed")

    def unsubscribe(self) -> None:
        with self.owner._lock:
            self.active = False
            self.queue.clear()
            self.queued_tokens.clear()
            if self in self.owner._metadata_subscribers:
                self.owner._metadata_subscribers.remove(self)
            if self in self.owner._primary_subscribers:
                self.owner._primary_subscribers.remove(self)
            if self in self.owner._active_subscribers:
                self.owner._active_subscribers.remove(self)
            finish = None
            if self in self.owner._change_subscribers:
                self.owner._change_subscribers.remove(self)
                if not self.owner._change_subscribers:
                    finish = self.owner._listener.stop()
            self.callback = lambda *args: None
        if finish is not None:
            _run_in_background(finish)


class ConnectionEvents:
    """Notify subscribers of available metadata, selection changes and project changes."""

    def __init__(
        self,
        dispatcher: Dispatcher | None = None,
        *,
        get_primary: Callable[[], ConnHeader | None],
        get_active: Callable[[], tuple[ConnHeader, ...]],
        get_headers: Callable[[], Mapping[Port, ConnHeader]],
    ) -> None:
        self._dispatcher = dispatcher or _direct
        self._lock = Lock()
        self._get_primary = get_primary
        self._get_active = get_active
        self._get_headers = get_headers
        self._metadata_subscribers: list[_Subscription] = []
        self._primary_subscribers: list[_Subscription] = []
        self._active_subscribers: list[_Subscription] = []
        self._published_active: tuple[ConnHeader, ...] = ()
        self._change_subscribers: list[_Subscription] = []
        self._listener = ProjectChangeListener(self._project_changed, self._get_selected)

    def subscribe_metadata_resolved(self, callback: MetadataCallback) -> Callable[[], None]:
        """Subscribe to current fetch completions and replay managed completed headers.

        Registration does not discover ports. The header is live; inspect its current
        status before rendering. The returned unsubscribe function is idempotent and
        suppresses queued callbacks that have not started.
        """
        subscriber = _Subscription(self, callback)
        with self._lock:
            self._metadata_subscribers.append(subscriber)
            should_schedule = False
            for header in self._get_headers().values():
                token = header._resolved_fetch_token()
                if token is not None:
                    should_schedule = subscriber.enqueue_metadata(header, token) or should_schedule
        if should_schedule:
            subscriber.schedule()
        return subscriber.unsubscribe

    def subscribe_primary_changed(self, callback: PrimaryCallback) -> Callable[[], None]:
        """Subscribe to selection changes, starting with (None, current selection).

        Registration does not discover ports. A dispatcher may defer delivery; the
        header arguments are live objects. Unsubscribe suppresses queued callbacks.
        """
        subscriber = _Subscription(self, callback)
        with self._lock:
            self._primary_subscribers.append(subscriber)
            should_schedule = subscriber.enqueue("primary", None, self._get_primary())
        if should_schedule:
            subscriber.schedule()
        return subscriber.unsubscribe

    def subscribe_active_changed(self, callback: ActiveCallback) -> Callable[[], None]:
        """Subscribe to changes of the active connections, starting with ((), current ones).

        The callback gets all active headers before and after the change, in port order.
        ``connect`` and ``disconnect`` change them, and a connection that closes or is replaced.
        Registration, delivery and unsubscribing work as for the primary selection.
        """
        subscriber = _Subscription(self, callback)
        with self._lock:
            self._active_subscribers.append(subscriber)
            should_schedule = subscriber.enqueue("active", (), self._published_active)
        if should_schedule:
            subscriber.schedule()
        return subscriber.unsubscribe

    def subscribe_project_changed(self, callback: ProjectChangeCallback) -> Callable[[], None]:
        """Subscribe to changes of properties, classifications, attributes or the open project.

        Only the primary and the active connections report changes, and only while they are
        selected. Read again after a selection change, because earlier changes were not reported.

        The first subscription starts one local HTTP listener, and the selected Archicads are
        asked for messages in the background. This needs Tapir 3.1.1; an older one sends no
        events. Messages can be lost, so keep a way to refresh by hand. The last unsubscribe
        stops the listener.
        """
        subscriber = _Subscription(self, callback)
        with self._lock:
            self._listener.start()
            self._change_subscribers.append(subscriber)
        self._selection_changed()
        return subscriber.unsubscribe

    def _get_selected(self) -> list[ConnHeader]:
        """The connections that report changes, each once and the primary one first."""
        selected: list[ConnHeader] = []
        for header in chain((self._get_primary(),), self._get_active()):
            if header is not None and not any(header is item for item in selected):
                selected.append(header)
        return selected

    def _selection_changed(self) -> None:
        """Let the listener follow the primary and active connections, if anyone listens."""
        with self._lock:
            wants_changes = bool(self._change_subscribers)
        if wants_changes:
            _run_in_background(self._listener.update)

    def _project_changed(self, change: ProjectChange) -> None:
        """Deliver a message of a connection that is still managed."""
        port = change.header.port
        to_schedule: list[_Subscription] = []
        with self._lock:
            if port is None or self._get_headers().get(port) is not change.header:
                return
            for subscriber in self._change_subscribers:
                if subscriber.enqueue("change", change):
                    to_schedule.append(subscriber)
        for subscriber in to_schedule:
            subscriber.schedule()

    def _is_current_completion(self, header: ConnHeader, token: object) -> bool:
        port = header.port
        return (
            port is not None
            and self._get_headers().get(port) is header
            and header._resolved_fetch_token() is token
        )

    def _resolved(self, header: ConnHeader, token: object) -> None:
        to_schedule: list[_Subscription] = []
        with self._lock:
            if not self._is_current_completion(header, token):
                return
            for subscriber in self._metadata_subscribers:
                if subscriber.enqueue_metadata(header, token):
                    to_schedule.append(subscriber)
        # Newly read metadata can mean a restarted Archicad, which has to be asked again.
        self._selection_changed()
        for subscriber in to_schedule:
            subscriber.schedule()

    def _primary_changed(self, previous: ConnHeader | None, current: ConnHeader | None) -> None:
        to_schedule: list[_Subscription] = []
        with self._lock:
            if previous is current:
                return
            for subscriber in self._primary_subscribers:
                if subscriber.enqueue("primary", previous, current):
                    to_schedule.append(subscriber)
        self._selection_changed()
        for subscriber in to_schedule:
            subscriber.schedule()

    def _active_changed(self) -> None:
        """Compare the active connections with the published ones, and publish a difference."""
        to_schedule: list[_Subscription] = []
        with self._lock:
            previous, current = self._published_active, self._get_active()
            # By identity: a replaced header can be equal to the old one.
            if [id(header) for header in previous] == [id(header) for header in current]:
                return
            self._published_active = current
            for subscriber in self._active_subscribers:
                if subscriber.enqueue("active", previous, current):
                    to_schedule.append(subscriber)
        self._selection_changed()
        for subscriber in to_schedule:
            subscriber.schedule()
