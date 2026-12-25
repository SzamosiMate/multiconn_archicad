import json
import sys
import socket
import threading
import importlib
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from typing import Dict, Any, Callable
import pytest
from hypothesis import HealthCheck, is_hypothesis_test, settings
from pydantic import BaseModel

import multiconn_archicad.orchestration.multi_conn as multi_conn
import multiconn_archicad.orchestration.system.cli_parser as cli_parser
from multiconn_archicad.orchestration.basic_types import Port
from multiconn_archicad.orchestration.system.thread_utils import PrestartedThreadPoolExecutor
from multiconn_archicad.models import config
from multiconn_archicad.models.mixins import _MODEL_KEYS_CACHE

FIXTURES_DIR = Path(__file__).parent / "fixtures"

# Pair representative command tests with their request and response model tests.
SCHEMA_SMOKE_TESTS = {
    "test_generated_official_methods.py": {
        "test_get_classifications_of_elements_logic",
        "test_get_elements_by_type_logic",
        "test_get_navigator_item_tree_logic",
        "test_get_property_values_of_elements_logic",
    },
    "test_generated_official_models.py": {
        "test_instantiate_GetClassificationsOfElementsParameters",
        "test_instantiate_GetClassificationsOfElementsResult",
        "test_instantiate_GetElementsByTypeParameters",
        "test_instantiate_GetElementsByTypeResult",
        "test_instantiate_GetNavigatorItemTreeParameters",
        "test_instantiate_GetNavigatorItemTreeResult",
        "test_instantiate_GetPropertyValuesOfElementsParameters",
        "test_instantiate_GetPropertyValuesOfElementsResult",
    },
    "test_generated_tapir_methods.py": {
        "test_create_columns_logic",
        "test_get_classifications_of_elements_logic",
        "test_get_element_user_data_logic",
        "test_get_favorite_folders_logic",
        "test_get_mep_preference_table_rows_logic",
        "test_measure_texts_logic",
    },
    "test_generated_tapir_models.py": {
        "test_runtime_validation_CreateColumnsParameters",
        "test_runtime_validation_CreateColumnsResult",
        "test_runtime_validation_GetClassificationsOfElementsParameters",
        "test_runtime_validation_GetClassificationsOfElementsResult",
        "test_runtime_validation_GetElementUserDataParameters",
        "test_runtime_validation_GetElementUserDataResult",
        "test_runtime_validation_GetFavoriteFoldersResult",
        "test_runtime_validation_GetMEPPreferenceTableRowsParameters",
        "test_runtime_validation_GetMEPPreferenceTableRowsResult",
        "test_runtime_validation_MeasureTextsParameters",
        "test_runtime_validation_MeasureTextsResult",
    },
}


def pytest_addoption(parser):
    parser.addoption(
        "--schema-tests",
        choices=("routine", "deep"),
        default="routine",
        help="Run a sample of generated property tests (routine) or all selected generated property tests (deep).",
    )


class QuietThreadingHTTPServer(ThreadingHTTPServer):
    """A custom server that suppresses ONLY expected socket teardown errors."""

    # Keep concurrent mock requests from being delayed by the Python 3.12/3.13
    # default listen backlog of five.
    request_queue_size = 128

    def handle_error(self, request, client_address):
        # socketserver leaves the exception in sys.exc_info()
        exc_type, exc_value, exc_traceback = sys.exc_info()
        # These are the exact errors raised when a socket is killed during teardown
        expected_teardown_errors = (ConnectionAbortedError, ConnectionResetError, BrokenPipeError)

        if exc_type and issubclass(exc_type, expected_teardown_errors):
            # It's an expected shutdown interruption. Suppress it cleanly.
            return

        super().handle_error(request, client_address)

class ServerController:
    """A controller to manage the state of the fake Archicad server for tests."""

    def __init__(self):
        self.server_host = "127.0.0.1"
        self.server_port = None  # Will be assigned dynamically
        self._default_responses = {
            "API.GetProductInfo": "get_product_info_AC27_INT.json",
            "GetArchicadLocation": "get_archicad_location_win.json",
            "API.IsAlive": "is_alive_true.json",
        }
        self.responses: Dict[str, str] = {}
        self.command_handlers: Dict[str, Callable[[dict], dict]] = {}
        self.reset()

    def reset(self):
        self.responses = self._default_responses.copy()
        self.command_handlers = {}

    def set_response(self, command: str, response_filename: str):
        self.responses[command] = response_filename

    def set_handler(self, command: str, handler: Callable[[dict], dict]):
        """Set a custom function to handle a specific command.
        The handler takes the JSON payload (dict) and returns a JSON response (dict).
        """
        self.command_handlers[command] = handler

    def get_response_data(self, command: str) -> Dict[str, Any] | None:
        filename = self.responses.get(command)
        if filename:
            filepath = FIXTURES_DIR / filename
            if filepath.exists():
                return json.loads(filepath.read_text())
        return None


def create_handler_class(controller: ServerController):
    """Factory to create a RequestHandler bound to our controller."""

    class ArchicadAPIHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass  # Suppress HTTP server logging to keep test output clean

        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"Server is alive")

        def do_POST(self):
            # Parse the incoming JSON
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length)
            payload = json.loads(body)

            command = payload.get("command")
            command_name = command
            # Unwrap Tapir AddOn commands
            if command == "API.ExecuteAddOnCommand":
                command_name = payload.get("parameters", {}).get("addOnCommandId", {}).get("commandName")

            # Route to a custom handler if defined, otherwise load from fixtures
            if handler := controller.command_handlers.get(command_name):
                response_dict = handler(payload)
            else:
                response_dict = controller.get_response_data(command_name)
                if not response_dict:
                    # Generic fallback success
                    response_dict = {"succeeded": True, "result": {}}

            # Send the response back
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(response_dict).encode('utf-8'))

    return ArchicadAPIHandler


@pytest.fixture
def isolate_executor(monkeypatch):
    """
    Gives every test a completely blank, isolated ThreadPool.
    Prevents zombie threads from previous tests from exhausting the worker pool.
    """
    executor = PrestartedThreadPoolExecutor(max_workers=25, thread_name_prefix="MultiConnWorker")
    monkeypatch.setattr("multiconn_archicad.orchestration.multi_conn.EXECUTOR", executor)
    monkeypatch.setattr("multiconn_archicad.orchestration.conn_header.EXECUTOR", executor)
    yield
    executor.shutdown(wait=False, cancel_futures=True)


def pytest_collection_modifyitems(config, items):
    deep = config.getoption("--schema-tests") == "deep"
    budget = {"max_examples": 10 if deep else 1, "suppress_health_check": [HealthCheck.too_slow]}
    generated_settings = {
        "generated": settings(deadline=1000, **budget),
        "generated_methods": settings(deadline=None, **budget),
    }
    selected, deselected = [], []
    for item in items:
        if isinstance(item, pytest.Function) and is_hypothesis_test(item.obj):
            schema_settings = next(
                (value for marker, value in generated_settings.items() if item.get_closest_marker(marker)), None
            )
            if schema_settings is not None:
                if not deep and item.name not in SCHEMA_SMOKE_TESTS.get(item.path.name, ()):
                    deselected.append(item)
                    continue
                schema_settings(item.obj)
        if item.get_closest_marker("integration") and "isolate_executor" not in item.fixturenames:
            item.fixturenames.append("isolate_executor")
        selected.append(item)

    if deselected:
        config.hook.pytest_deselected(items=deselected)
        items[:] = selected


@pytest.fixture
def archicad_api(monkeypatch):
    """
    Starts the synchronous mock server on a background thread within the Archicad port range,
    and patches the library configuration.
    """
    assert_no_running_archicad()
    controller = ServerController()

    valid_ports = range(19723, 19745)
    server = None
    assigned_port = None

    HandlerClass = create_handler_class(controller)
    for port in valid_ports:
        try:
            server = QuietThreadingHTTPServer((controller.server_host, port), HandlerClass)
            assigned_port = port
            break
        except OSError:
            continue

    if server is None:
        raise RuntimeError(f"Could not find an open port in the Archicad range {valid_ports} for the mock server.")

    controller.server_port = assigned_port
    controller.http_server = server

    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()

    # Patch library configuration to connect to our mock server
    class MockArgs:
        host = f"http://{controller.server_host}"
        port = controller.server_port

    monkeypatch.setattr(multi_conn.MultiConn, "_port_range", [Port(assigned_port)])
    monkeypatch.setattr(Port, "__new__", lambda cls, value: int.__new__(cls, value))
    monkeypatch.setattr("multiconn_archicad.orchestration.system.cli_parser.get_cli_args_once", lambda: MockArgs())

    yield controller

    # Teardown: Safely shut down the server and thread
    server.shutdown()
    server.server_close()
    server_thread.join(timeout=1.0)
    cli_parser._parsed_cli_args_cache = None


@pytest.fixture
def fuzz_threads():
    """Aggressively alters CPython thread scheduling to expose race conditions."""
    original_interval = sys.getswitchinterval()
    sys.setswitchinterval(0.000001)  # 1-microsecond timeslices
    try:
        yield
    finally:
        sys.setswitchinterval(original_interval)


def assert_no_running_archicad():
    """
    Pre-flight guard to ensure no real Archicad instances or lingering processes
    are listening on the standard port range (19723-19743) that can interfere with the tests.
    """
    lingering_ports = []

    for port in range(19723, 19744):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.05)
            # Attempt a quick TCP connection to check for active listeners
            if s.connect_ex(("127.0.0.1", port)) == 0:
                lingering_ports.append(port)

    if lingering_ports:
        print("\n" + "=" * 80)
        print(f" [CRITICAL] Active listeners detected on Archicad ports: {lingering_ports}")
        print(" Please close any running Archicad instances or lingering processes on these ports")
        print(" before executing the test suite to prevent socket-routing test interference.")
        print("=" * 80 + "\n")
        sys.exit(1)


@pytest.fixture
def clean_models():
    """
    Isolate model-configuration tests and restore the normal model imports
    before the next test runs.
    """

    def _rebuild_loaded_models():
        """Complete generated models before their modules are temporarily removed."""
        model_modules = [
            module
            for name, module in sys.modules.items()
            if name.startswith("multiconn_archicad.models") and not name.endswith(".config")
        ]
        for _ in range(3):
            for module in model_modules:
                namespace = vars(module)
                for model in tuple(namespace.values()):
                    if (
                        isinstance(model, type)
                        and issubclass(model, BaseModel)
                        and model is not BaseModel
                        and not getattr(model, "__pydantic_complete__", True)
                    ):
                        model.model_rebuild(force=True, _types_namespace=namespace)

    def _unload():
        config._Registry.locked = False
        config._Registry.mixins = ()
        _MODEL_KEYS_CACHE.clear()

        # Pop all multiconn_archicad model modules EXCEPT config
        to_delete = [
            name for name in sys.modules
            if name.startswith("multiconn_archicad.models") and not name.endswith(".config")
        ]
        for mod in to_delete:
            del sys.modules[mod]

    def _restore_normal_models():
        _unload()
        importlib.import_module("multiconn_archicad.models.tapir.commands")
        importlib.import_module("multiconn_archicad.models.official.commands")

    _rebuild_loaded_models()
    _unload()
    yield
    _restore_normal_models()
