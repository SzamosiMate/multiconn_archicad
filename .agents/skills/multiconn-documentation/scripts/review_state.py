"""Read and advance a local documentation-review commit checkpoint."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)
    return result.stdout.decode("utf-8", errors="surrogateescape")


def cache_path(repo: Path) -> Path:
    path = repo / ".documentation-cache" / "last-review.json"
    if not path.resolve().is_relative_to(repo):
        raise ValueError("Documentation cache must stay inside the checkout.")
    return path


def working_changes(repo: Path) -> list[dict[str, str]]:
    entries = iter(git(repo, "status", "--porcelain=v1", "-z", "--untracked-files=normal").split("\0"))
    changes = []
    for entry in entries:
        if not entry:
            continue
        status, path = entry[:2], entry[3:]
        if path.startswith(".documentation-cache/"):
            continue
        change = {"status": status, "path": path}
        if "R" in status or "C" in status:
            change["original_path"] = next(entries)
        changes.append(change)
    return changes


def review_status(repo: Path) -> dict:
    repo = Path(git(repo, "rev-parse", "--show-toplevel").strip()).resolve()
    head = git(repo, "rev-parse", "HEAD").strip()
    baseline = None
    reason = "No completed documentation review has been cached."
    path = cache_path(repo)
    if path.exists():
        try:
            state = json.loads(path.read_text(encoding="utf-8"))
            candidate = state["last_reviewed_commit"]
            if (
                state.get("version") != 1
                or not isinstance(candidate, str)
                or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", candidate)
            ):
                raise ValueError("Invalid checkpoint format.")
            git(repo, "cat-file", "-e", f"{candidate}^{{commit}}")
            git(repo, "merge-base", "--is-ancestor", candidate, head)
            baseline, reason = candidate, None
        except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError):
            reason = "Cached commit is invalid, unavailable, or not an ancestor of HEAD."
    committed = []
    if baseline is not None:
        committed = [item for item in git(repo, "diff", "--name-only", "-z", baseline, head, "--").split("\0") if item]
    return {
        "repository": str(repo),
        "head": head,
        "last_reviewed_commit": baseline,
        "full_review_required": baseline is None,
        "reason": reason,
        "committed_paths": committed,
        "working_tree_changes": working_changes(repo),
        "cache_path": str(path),
    }


def checkpoint(repo: Path, reviewed_commit: str, *, full_review: bool = False) -> dict:
    status = review_status(repo)
    if reviewed_commit != status["head"]:
        raise ValueError("HEAD changed or is not the reviewed commit; review the new range first.")
    if status["full_review_required"] and not full_review:
        raise ValueError("A full review is required; use --full-review only after completing it.")
    path = Path(status["cache_path"])
    path.parent.mkdir(parents=True, exist_ok=True)
    state = {
        "version": 1,
        "last_reviewed_commit": reviewed_commit,
        "reviewed_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        json.dump(state, handle, indent=2)
        handle.write("\n")
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
    return state


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("status")
    mark = sub.add_parser("checkpoint")
    mark.add_argument("--reviewed-commit", required=True)
    mark.add_argument("--full-review", action="store_true")
    args = parser.parse_args()
    try:
        value = (
            review_status(args.repo)
            if args.action == "status"
            else checkpoint(args.repo, args.reviewed_commit, full_review=args.full_review)
        )
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(value, indent=2))


if __name__ == "__main__":
    main()
