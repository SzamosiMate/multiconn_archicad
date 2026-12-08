"""Official commands are reported to the recorder of the Tapir palette while it records, without HTTP."""

import pytest

from multiconn_archicad.clients.core import recorder_report
from multiconn_archicad.clients.core.core_commands import CoreCommands
from multiconn_archicad.errors import APIConnectionError, StandardAPIError

pytestmark = pytest.mark.unit


class FakeArchicad:
    """Answers like Archicad with a Tapir that has the recorder, or without one."""

    def __init__(self, recorder=True, recording=False):
        self.recorder = recorder
        self.recording = recording
        self.sent = []
        self.reported = []

    def post(self, payload, timeout):
        self.sent.append(payload)
        command = payload["command"]
        if command != "API.ExecuteAddOnCommand":
            if command == "API.Fails":
                return {"succeeded": False, "error": {"code": 4001, "message": "Bad input"}}
            if command == "API.Offline":
                raise APIConnectionError("Archicad is gone")
            return {"succeeded": True, "result": {"answerOf": command}}
        name = payload["parameters"]["addOnCommandId"]["commandName"]
        if not self.recorder:
            return {"succeeded": False, "error": {"code": 4010, "message": "The add-on command is not available."}}
        if name == "RecordArchicadCommand":
            self.reported += payload["parameters"]["addOnCommandParameters"]["commands"]
        status = {
            "isRecording": self.recording,
            "commandCount": len(self.reported),
            "recordedBytes": 0,
            "truncated": False,
        }
        if name in ("GetRecordingStatus", "RecordArchicadCommand"):
            return {"succeeded": True, "result": {"addOnCommandResponse": status}}
        return {"succeeded": True, "result": {"addOnCommandResponse": {"elements": []}}}

    def official_sent(self):
        return [p["command"] for p in self.sent]

    def tapir_sent(self):
        return [
            p["parameters"]["addOnCommandId"]["commandName"]
            for p in self.sent
            if p["command"] == "API.ExecuteAddOnCommand"
        ]


@pytest.fixture
def clock(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(recorder_report.time, "monotonic", lambda: now[0])
    return now


def make_core(archicad):
    core = CoreCommands.__new__(CoreCommands)
    core._post_command = archicad.post
    return core


def test_official_commands_are_reported_with_their_answers_while_tapir_records(clock):
    archicad = FakeArchicad(recording=True)
    core = make_core(archicad)

    assert core.post_command("API.GetAllElements", {}) == {"answerOf": "API.GetAllElements"}
    with pytest.raises(StandardAPIError):
        core.post_command("API.Fails", {"x": 1})

    assert archicad.reported == [
        {
            "command": "API.GetAllElements",
            "parameters": {},
            "succeeded": True,
            "result": {"answerOf": "API.GetAllElements"},
        },
        {
            "command": "API.Fails",
            "parameters": {"x": 1},
            "succeeded": False,
            "error": {"code": 4001, "message": "Bad input"},
        },
    ]
    # One status question, then one report per command: each report's answer says Tapir still records.
    assert archicad.tapir_sent() == ["GetRecordingStatus", "RecordArchicadCommand", "RecordArchicadCommand"]


def test_tapir_commands_are_never_reported(clock):
    archicad = FakeArchicad(recording=True)
    make_core(archicad).post_tapir_command("GetAllElements")

    assert archicad.reported == []
    assert archicad.tapir_sent() == ["GetAllElements"]


def test_while_tapir_does_not_record_it_is_asked_at_most_every_two_seconds(clock):
    archicad = FakeArchicad(recording=False)
    core = make_core(archicad)

    for _ in range(5):
        core.post_command("API.IsAlive")
    clock[0] += recorder_report.CHECK_SECONDS
    core.post_command("API.IsAlive")

    assert archicad.tapir_sent() == ["GetRecordingStatus", "GetRecordingStatus"]
    assert archicad.reported == []


def test_a_recording_started_later_is_found_at_the_next_check(clock):
    archicad = FakeArchicad(recording=False)
    core = make_core(archicad)
    core.post_command("API.IsAlive")
    archicad.recording = True
    clock[0] += recorder_report.CHECK_SECONDS

    core.post_command("API.GetProductInfo")

    assert [r["command"] for r in archicad.reported] == ["API.GetProductInfo"]


def test_an_archicad_without_the_recorder_is_asked_again_only_after_a_minute(clock):
    archicad = FakeArchicad(recorder=False)
    core = make_core(archicad)

    for _ in range(3):
        core.post_command("API.IsAlive")
        clock[0] += recorder_report.CHECK_SECONDS
    assert archicad.tapir_sent() == ["GetRecordingStatus"]

    clock[0] += recorder_report.ABSENT_CHECK_SECONDS
    core.post_command("API.IsAlive")
    assert archicad.tapir_sent() == ["GetRecordingStatus", "GetRecordingStatus"]


def test_an_answer_too_large_for_tapir_is_not_sent_back(clock, monkeypatch):
    monkeypatch.setattr(recorder_report, "MAX_ANSWER_CHARACTERS", 10)
    archicad = FakeArchicad(recording=True)
    make_core(archicad).post_command("API.GetAllElements")

    assert archicad.reported == [
        {"command": "API.GetAllElements", "parameters": {}, "succeeded": True, "resultOmitted": True}
    ]


def test_reporting_can_be_turned_off(clock):
    archicad = FakeArchicad(recording=True)
    core = make_core(archicad)
    core.report_to_recorder = False

    core.post_command("API.IsAlive")

    assert archicad.official_sent() == ["API.IsAlive"]


def test_a_failed_report_changes_nothing_the_command_returns(clock):
    archicad = FakeArchicad(recording=True)
    core = make_core(archicad)

    def broken(payload, timeout):
        if payload["command"] == "API.ExecuteAddOnCommand":
            raise APIConnectionError("no answer")
        return archicad.post(payload, timeout)

    core._post_command = broken
    assert core.post_command("API.GetAllElements") == {"answerOf": "API.GetAllElements"}


def test_a_command_archicad_never_answered_is_not_reported(clock):
    archicad = FakeArchicad(recording=True)
    core = make_core(archicad)

    with pytest.raises(APIConnectionError):
        core.post_command("API.Offline")
    assert archicad.reported == []


def test_each_archicad_has_its_own_recorder_state(clock):
    recording, other = FakeArchicad(recording=True), FakeArchicad(recording=False)
    make_core(recording).post_command("API.IsAlive")
    make_core(other).post_command("API.IsAlive")

    assert len(recording.reported) == 1
    assert other.reported == []
