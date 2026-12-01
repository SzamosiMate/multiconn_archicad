import socket
from urllib.parse import urlparse
from multiconn_archicad.constants import DEFAULT_PORT_RANGE
from multiconn_archicad.orchestration.system.thread_utils import EXECUTOR


def find_first_listening_port(address: str) -> int | None:
    """ Probe the API port range in parallel and return the lowest listening port. """
    results = list(EXECUTOR.map(lambda port: is_port_listening(address, port), DEFAULT_PORT_RANGE))
    return next((port for port, listening in zip(DEFAULT_PORT_RANGE, results) if listening), None)


def is_port_listening(address: str, port: int, timeout: float = 0.1) -> bool:
    host = urlparse(address).hostname if "://" in address else address

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(timeout)
        try:
            s.connect((host, port))
            return True
        except (socket.timeout, ConnectionRefusedError, OSError):
            return False
