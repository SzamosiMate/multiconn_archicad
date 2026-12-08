from __future__ import annotations
import json
from typing import Any, TYPE_CHECKING
import httpx
import logging
import asyncio

from multiconn_archicad.clients.core.recorder_report import RecorderReporter
from multiconn_archicad.constants import DEFAULT_HOST
from multiconn_archicad.errors import (
    CommandTimeoutError,
    APIConnectionError,
    InvalidResponseFormatError,
    RequestError,
    StandardAPIError,
    StandardCommandUnavailable,
    TapirCommandError,
    AddOnCommandUnavailable,
)
from multiconn_archicad.orchestration.basic_types import Port
from multiconn_archicad.orchestration.system.cli_parser import get_cli_args_once
from multiconn_archicad.orchestration.system.network_utils import find_first_listening_port

if TYPE_CHECKING:
    from multiconn_archicad.clients.core.literal_commands import AddonCommandType, TapirCommandType


log = logging.getLogger(__name__)


class CoreCommands:
    """Raw commands for one endpoint, discovered by listening port when omitted."""

    # While the Tapir palette records, report each official command to it, so a script saved from
    # the recording sends it too (see recorder_report). Set to False to report nothing.
    report_to_recorder: bool = True

    def __init__(self, port: int | None = None, host: str | None = None):
        port, host = self.resolve_connection_params(port, host)
        self.port: Port = port
        self.url: str = f"{host}:{port}"
        self._recorder = RecorderReporter()

    def __repr__(self) -> str:
        attrs = ", ".join(f"{k}={v!r}" for k, v in vars(self).items() if not k.startswith("_"))
        return f"{self.__class__.__name__}({attrs})"

    def __str__(self) -> str:
        return self.__repr__()

    @staticmethod
    def resolve_connection_params(port: int | None, host: str | None) -> tuple[Port, str]:
        cli_args = get_cli_args_once()
        resolved_host = host if host is not None else cli_args.host or DEFAULT_HOST
        resolved_port = port if port is not None else cli_args.port
        if resolved_port is None:
            resolved_port = find_first_listening_port(resolved_host)
            if resolved_port is None:
                raise APIConnectionError(
                    f"No listening Archicad API port found on {resolved_host} in range 19723–19743."
                )
        return Port(resolved_port), resolved_host

    def post_command(
        self, command: AddonCommandType, parameters: dict | None = None, timeout: float | None = None
    ) -> dict[str, Any]:
        """Posts a standard Archicad JSON command"""
        payload = {"command": command, "parameters": parameters}
        log.debug(f"command: {command} parameters:\n {json.dumps(parameters, indent=4)}")

        response = self._post_command(payload, timeout)
        self._report_to_recorder(command, parameters, response)

        if response.get("succeeded"):
            response = response.get("result", {})
            log.debug(f"response: {json.dumps(response, indent=4)}")
        else:
            log.warning(f"response: {response}")
            message = response.get("error", {}).get("message", "no message")
            code = response.get("error", {}).get("code", None)
            code = int(code) if isinstance(code, (str, int)) else None
            if code == 2002:
                raise StandardCommandUnavailable(message=message)
            elif code == 4010:
                raise AddOnCommandUnavailable(message=message)
            else:
                raise StandardAPIError(code=code, message=message)
        return response

    def post_tapir_command(
        self, command: TapirCommandType, parameters: dict | None = None, timeout: float | None = None
    ) -> dict[str, Any]:
        """Posts a Tapir Add-On command"""
        response = self.post_command(
            command="API.ExecuteAddOnCommand",
            parameters={
                "addOnCommandId": {
                    "commandNamespace": "TapirCommand",
                    "commandName": command,
                },
                "addOnCommandParameters": parameters,
            },
            timeout=timeout,
        )

        response = response.get("addOnCommandResponse", {})
        if response.get("error"):
            log.warning(f"response: {response}")
            raise TapirCommandError(
                message=response.get("error", {}).get("message", "no message"),
                code=response.get("error", {}).get("code", None),
            )
        return response

    async def post_command_async(
        self, command: AddonCommandType, parameters: dict | None = None, timeout: float | None = None
    ) -> dict[str, Any]:
        """Asynchronous wrapper for post_command."""
        return await asyncio.to_thread(self.post_command, command, parameters, timeout)

    async def post_tapir_command_async(
        self, command: TapirCommandType, parameters: dict | None = None, timeout: float | None = None
    ) -> dict[str, Any]:
        """Asynchronous wrapper for post_tapir_command."""
        return await asyncio.to_thread(self.post_tapir_command, command, parameters, timeout)

    def _report_to_recorder(self, command: str, parameters: dict | None, response: dict[str, Any]) -> None:
        if not self.report_to_recorder or command == "API.ExecuteAddOnCommand":
            return
        recorder = self.__dict__.get("_recorder")
        if recorder is None:
            recorder = self.__dict__.setdefault("_recorder", RecorderReporter())
        recorder.report(self._post_command, command, parameters, response)

    def _post_command(self, payload: dict, timeout: float | int | None) -> dict[str, Any]:
        command_name = payload.get("command")
        try:
            with httpx.Client(timeout=timeout) as client:
                response = client.post(self.url, json=payload, timeout=timeout)
                response.raise_for_status()
                result = response.json()
        except httpx.TimeoutException as e:
            message = f"Command '{command_name}' to {self.url} timed out after {timeout} seconds."
            log.info(message)
            raise CommandTimeoutError(message) from e
        except httpx.RequestError as e:
            message = f"HTTP error for command '{command_name}' to {self.url}: {e}"
            log.error(message)
            raise APIConnectionError(message) from e
        except json.JSONDecodeError as e:
            message = "Failed to decode JSON response."
            log.error(message)
            raise InvalidResponseFormatError(message) from e
        except Exception as e:
            message = f"Unexpected error during post_command '{command_name}': {type(e).__name__} - {e}"
            log.exception(message)
            raise RequestError(message) from e
        return result
