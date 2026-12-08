"""Report official commands to the recorder of the Tapir palette while it records.

The Record button of the Tapir palette records every Tapir command itself, but Archicad tells
an add-on nothing of the official commands (``API.*``) other programs send it. So, while Tapir
records, each official command this library sends is reported to Tapir with its parameters and
Archicad's answer, through the Tapir command ``RecordArchicadCommand``. A script saved from the
recording then sends those commands too.

What it costs:

- While Tapir does not record, whether it does is asked at most every ``CHECK_SECONDS``.
  An Archicad without a Tapir that has the recorder is asked again only after
  ``ABSENT_CHECK_SECONDS``.
- While Tapir records, each official command makes one more request: the report.
  The answer to each report says whether Tapir still records.

Reporting never changes what a command returns or raises. A report that fails is ignored.
Set ``CoreCommands.report_to_recorder = False`` (or the attribute of one instance) to report
nothing.
"""

from __future__ import annotations

import json
import logging
import threading
import time
from typing import Any, Callable

log = logging.getLogger(__name__)

CHECK_SECONDS = 2.0
ABSENT_CHECK_SECONDS = 60.0
# Tapir does not keep an answer larger than 4 MB, which it holds as UTF-16 text: 2 Mi characters
# of compact JSON. Such an answer is not sent back to it; the report says resultOmitted instead.
MAX_ANSWER_CHARACTERS = 2 * 1024 * 1024
REQUEST_TIMEOUT_SECONDS = 10.0

# post(payload, timeout) -> the raw JSON answer of Archicad; it raises when there is none.
PostFunction = Callable[[dict, float], dict[str, Any]]


class RecorderReporter:
    """The recorder state of one Archicad, and the reports sent to it."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._recording = False
        self._next_check = 0.0

    def report(self, post: PostFunction, command: str, parameters: Any, answer: Any) -> None:
        """Reports one official command and Archicad's answer while Tapir records. Never raises."""
        try:
            if command == "API.ExecuteAddOnCommand" or not isinstance(answer, dict):
                return
            with self._lock:
                if not self._tapir_records(post):
                    return
                status = _tapir_command(
                    post, "RecordArchicadCommand", {"commands": [_recorded(command, parameters, answer)]}
                )
                # No answer: ask again at the next check whether Tapir still records.
                self._recording = bool(status and status.get("isRecording"))
                self._next_check = time.monotonic() + CHECK_SECONDS
        except Exception:
            log.debug("Reporting %s to the Tapir recorder failed.", command, exc_info=True)

    def _tapir_records(self, post: PostFunction) -> bool:
        if self._recording or time.monotonic() < self._next_check:
            return self._recording
        try:
            status = _tapir_command(post, "GetRecordingStatus", {})
        except Exception:
            # Archicad did not answer: it may be busy. Ask again soon.
            self._next_check = time.monotonic() + CHECK_SECONDS
            return False
        if status is None:
            # Archicad answered, but has no Tapir with the recorder: there is nothing to report to.
            self._next_check = time.monotonic() + ABSENT_CHECK_SECONDS
            return False
        self._recording = bool(status.get("isRecording"))
        self._next_check = time.monotonic() + CHECK_SECONDS
        return self._recording


def _recorded(command: str, parameters: Any, answer: dict) -> dict[str, Any]:
    recorded: dict[str, Any] = {
        "command": command,
        "parameters": parameters if isinstance(parameters, dict) else {},
        "succeeded": bool(answer.get("succeeded")),
    }
    if recorded["succeeded"]:
        result = answer.get("result")
        result = result if isinstance(result, dict) else {}
        if len(json.dumps(result, separators=(",", ":"), ensure_ascii=False)) > MAX_ANSWER_CHARACTERS:
            recorded["resultOmitted"] = True
        else:
            recorded["result"] = result
    elif isinstance(answer.get("error"), dict):
        recorded["error"] = answer["error"]
    return recorded


def _tapir_command(post: PostFunction, command: str, parameters: dict) -> dict[str, Any] | None:
    """The answer of a Tapir command; None when Archicad or Tapir answered with an error.
    Raises when Archicad did not answer."""
    payload = {
        "command": "API.ExecuteAddOnCommand",
        "parameters": {
            "addOnCommandId": {"commandNamespace": "TapirCommand", "commandName": command},
            "addOnCommandParameters": parameters,
        },
    }
    answer = post(payload, REQUEST_TIMEOUT_SECONDS)
    if not isinstance(answer, dict) or not answer.get("succeeded"):
        return None
    response = (answer.get("result") or {}).get("addOnCommandResponse")
    if not isinstance(response, dict) or "error" in response:
        return None
    return response
