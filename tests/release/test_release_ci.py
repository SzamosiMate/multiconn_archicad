"""Check CI gating and recovery without changing release notes or issues."""

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from scripts import release_ci

NOW = datetime(2026, 12, 1, 13, tzinfo=UTC)
TAG = "v0.10.2"


@pytest.fixture
def github():
    release = {"tag_name": TAG, "draft": False, "assets": [], "published_at": "2026-12-01T12:00:00Z"}
    runs = []

    def pages(endpoint, key=None):
        if endpoint == "releases":
            return iter([release])
        assert endpoint.startswith("actions/workflows/test.yml/runs?")
        assert "head_sha=tagged-sha" in endpoint and "branch=main" in endpoint and "event=push" in endpoint
        assert key == "workflow_runs"
        return iter(runs)

    def api(endpoint):
        return next(run for run in runs if endpoint == f"actions/runs/{run['id']}")

    return SimpleNamespace(
        repo="owner/repo",
        release=lambda tag: release,
        commit=lambda tag: "tagged-sha",
        pages=pages,
        api=api,
        data=release,
        runs=runs,
    )


def ci_run(status="completed", conclusion="success", run_id=1):
    return {"id": run_id, "status": status, "conclusion": conclusion}


def event(**changes):
    run = {
        "event": "push",
        "head_branch": "main",
        "head_repository": {"full_name": "owner/repo"},
        "head_sha": "tagged-sha",
        "conclusion": "success",
    }
    return {"workflow_run": run | changes}


@pytest.mark.parametrize("status", ["queued", "in_progress", "waiting"])
def test_release_published_before_ci_waits_then_resumes(github, status):
    assert release_ci.plan(github, {}, "release", TAG) == [TAG]
    github.runs.append(ci_run(status, None))
    assert release_ci.ready_commit(github, github.data) == ""
    github.runs[0].update(status="completed", conclusion="success")
    assert release_ci.plan(github, event(), "workflow_run", "") == [TAG]
    assert release_ci.ready_commit(github, github.data) == "tagged-sha"


@pytest.mark.parametrize("conclusion", ["failure", "cancelled", "timed_out", "skipped", None])
def test_failed_or_missing_ci_cannot_publish(github, conclusion):
    if conclusion:
        github.runs.append(ci_run(conclusion=conclusion))
    assert release_ci.ready_commit(github, github.data) == ""
    assert release_ci.plan(github, {}, "schedule", "", now=NOW) == []


@pytest.mark.parametrize(
    "changes",
    [
        {"event": "pull_request"},
        {"head_branch": "feature"},
        {"head_repository": {"full_name": "fork/repo"}},
        {"head_sha": "other-sha"},
        {"conclusion": "failure"},
    ],
)
def test_unrelated_or_unsuccessful_completion_is_ignored(github, changes):
    github.runs.append(ci_run())
    assert release_ci.plan(github, event(**changes), "workflow_run", "") == []


def test_drafts_cannot_publish(github):
    github.data["draft"] = True
    github.runs.append(ci_run())
    assert release_ci.ready_commit(github, github.data) == ""
    assert release_ci.plan(github, {}, "schedule", "", now=NOW) == []
    with pytest.raises(ValueError, match="draft"):
        release_ci.plan(github, {}, "workflow_dispatch", TAG)


def test_latest_ci_is_rechecked_instead_of_trusting_completion_event(github):
    github.runs.extend([ci_run(), ci_run("in_progress", None, run_id=2)])
    assert release_ci.ready_commit(github, github.data) == ""
    assert release_ci.plan(github, event(), "workflow_run", "") == []
    github.runs[-1].update(status="completed", conclusion="success")
    assert release_ci.ready_commit(github, github.data) == "tagged-sha"
    github.api = lambda endpoint: ci_run("queued", None, run_id=2)
    assert release_ci.ready_commit(github, github.data) == ""


def test_schedule_recovers_recent_releases_but_does_not_revive_old_ones(github):
    github.runs.append(ci_run())
    assert release_ci.plan(github, {}, "schedule", "", now=NOW) == [TAG]
    github.data["published_at"] = "2026-11-29T12:00:00Z"
    assert release_ci.plan(github, {}, "schedule", "", now=NOW) == []
    assert release_ci.plan(github, event(), "workflow_run", "") == [TAG]
    assert release_ci.plan(github, {}, "workflow_dispatch", TAG) == [TAG]


def test_completed_assets_skip_duplicate_publishing_but_partial_uploads_retry(github):
    github.runs.append(ci_run())
    github.data["assets"] = [{"name": "multiconn_archicad-0.10.2.tar.gz", "state": "uploaded"}]
    assert release_ci.ready_commit(github, github.data) == "tagged-sha"
    wheel = {"name": "multiconn_archicad-0.10.2-py3-none-any.whl", "state": "new"}
    github.data["assets"].append(wheel)
    assert not release_ci.published(github.data)
    wheel["state"] = "uploaded"
    assert release_ci.ready_commit(github, github.data) == ""
    for event_name in ["release", "workflow_dispatch", "schedule", "workflow_run"]:
        assert release_ci.plan(github, event(), event_name, TAG, now=NOW) == []


def test_prepare_outputs_exact_commit_or_waiting(github, monkeypatch, tmp_path):
    outputs = tmp_path / "outputs"
    monkeypatch.setenv("GITHUB_OUTPUT", str(outputs))
    monkeypatch.setenv("RELEASE_TAG", TAG)
    monkeypatch.setenv("GITHUB_EVENT_NAME", "release")
    monkeypatch.setattr("sys.argv", ["release_ci", "prepare"])
    monkeypatch.setattr(release_ci, "GitHub", lambda: github)
    release_ci.main()
    assert outputs.read_text() == "commit=\nstate=waiting\n"
    github.runs.append(ci_run())
    outputs.write_text("")
    release_ci.main()
    assert outputs.read_text() == "commit=tagged-sha\nstate=ready\n"


def test_api_pagination_includes_later_pages(monkeypatch):
    monkeypatch.setenv("GITHUB_REPOSITORY", "owner/repo")
    client = release_ci.GitHub()
    monkeypatch.setattr(client, "api", lambda endpoint: [1] * 100 if endpoint.endswith("&page=1") else [2])
    assert list(client.pages("releases")) == [1] * 100 + [2]


@pytest.mark.parametrize("status,conclusion", [("queued", None), ("completed", "failure"), (None, None)])
def test_manual_publish_bypasses_ci_but_resolves_the_release_tag(github, status, conclusion):
    if status:
        github.runs.append(ci_run(status, conclusion))
    requested_tags = []
    github.commit = lambda tag: requested_tags.append(tag) or "tagged-sha"
    github.pages = lambda *args: pytest.fail("Manual publishing must not query CI runs")
    assert release_ci.ready_commit(github, github.data, require_ci=False) == "tagged-sha"
    assert requested_tags == [TAG]


@pytest.mark.parametrize("guard", ["draft", "published"])
def test_manual_publish_keeps_release_guards(github, guard):
    if guard == "draft":
        github.data["draft"] = True
    else:
        github.data["assets"] = [
            {"name": "multiconn_archicad-0.10.2.tar.gz", "state": "uploaded"},
            {"name": "multiconn_archicad-0.10.2-py3-none-any.whl", "state": "uploaded"},
        ]
    assert release_ci.ready_commit(github, github.data, require_ci=False) == ""


@pytest.mark.parametrize("event_name", ["workflow_dispatch", "release", "workflow_run", "schedule"])
def test_only_manual_publisher_event_bypasses_ci(github, monkeypatch, tmp_path, capsys, event_name):
    outputs = tmp_path / "outputs"
    monkeypatch.setenv("GITHUB_OUTPUT", str(outputs))
    monkeypatch.setenv("RELEASE_TAG", TAG)
    monkeypatch.setenv("GITHUB_EVENT_NAME", event_name)
    monkeypatch.setattr("sys.argv", ["release_ci", "prepare"])
    monkeypatch.setattr(release_ci, "GitHub", lambda: github)
    github.runs.append(ci_run("queued", None))
    release_ci.main()
    if event_name == "workflow_dispatch":
        assert outputs.read_text() == "commit=tagged-sha\nstate=ready\n"
        assert "CI requirement bypassed" in capsys.readouterr().out
    else:
        assert outputs.read_text() == "commit=\nstate=waiting\n"
