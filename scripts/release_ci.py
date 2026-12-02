"""Publish tagged releases, with an explicit manual override for the CI gate."""

import argparse
import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode

from scripts.github_actions import GitHub, output


def published(release):
    prefix = f"multiconn_archicad-{release['tag_name'].removeprefix('v')}"
    names = {asset["name"] for asset in release["assets"] if asset["state"] == "uploaded"}
    return prefix + ".tar.gz" in names and any(
        name.startswith(prefix + "-") and name.endswith(".whl") for name in names
    )


def ready_commit(github, release, *, require_ci=True):
    if release["draft"] or published(release):
        return ""
    sha = github.commit(release["tag_name"])
    if not require_ci:
        return sha
    query = urlencode({"head_sha": sha, "branch": "main", "event": "push"})
    runs = github.pages(f"actions/workflows/test.yml/runs?{query}", "workflow_runs")
    latest = max(runs, key=lambda run: run["id"], default=None)
    if latest:
        latest = github.api(f"actions/runs/{latest['id']}")
        if latest["status"] == "completed" and latest["conclusion"] == "success":
            return sha
    return ""


def plan(github, event, event_name, tag, now=None):
    if event_name not in {"workflow_run", "schedule"}:
        release = github.release(tag)
        if release["draft"]:
            raise ValueError("A draft release cannot be published.")
        return [] if published(release) else [tag]
    run = event.get("workflow_run")
    if run and (
        run["event"] != "push"
        or run["head_branch"] != "main"
        or run["head_repository"]["full_name"] != github.repo
        or run["conclusion"] != "success"
    ):
        return []
    cutoff = (now or datetime.now(UTC)) - timedelta(days=1)
    return [
        release["tag_name"]
        for release in github.pages("releases")
        if not release["draft"]
        and not published(release)
        and (
            github.commit(release["tag_name"]) == run["head_sha"]
            if run
            else datetime.fromisoformat(release["published_at"].replace("Z", "+00:00")) >= cutoff
        )
        and ready_commit(github, release)
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["plan", "prepare"])
    args = parser.parse_args()
    github = GitHub()
    tag = os.environ.get("RELEASE_TAG", "")
    if args.command == "plan":
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
        tags = plan(github, event, os.environ["GITHUB_EVENT_NAME"], tag)
        output("matrix", json.dumps({"include": [{"tag": tag} for tag in tags]}))
        output("has_releases", "true" if tags else "false")
    else:
        # Only an explicit manual publisher run bypasses CI. Recheck all other
        # events under the per-tag job lock, including any newer CI rerun.
        require_ci = os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch"
        sha = ready_commit(github, github.release(tag), require_ci=require_ci)
        output("commit", sha)
        output("state", "ready" if sha else "waiting")
        if sha:
            reason = "CI passed" if require_ci else "manual publish; CI requirement bypassed"
            print(f"{tag}: {reason}; publishing {sha}")
        else:
            print(f"{tag}: draft, already published, or waiting for successful CI")


if __name__ == "__main__":
    main()
