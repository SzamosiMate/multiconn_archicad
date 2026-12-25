"""Preparation must preserve version consistency and generated contribution credits."""

import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location(
    "release_helper", Path(__file__).resolve().parents[2] / "scripts/release.py"
)
release = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(release)


class ReleasePreparationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.root_patch = patch.object(release, "ROOT", self.root)
        self.root_patch.start()
        self.addCleanup(self.root_patch.stop)
        (self.root / "pyproject.toml").write_text(
            '[project]\nversion="1.2.3"\n[project.urls]\nHomepage="https://github.com/owner/repo"\n', encoding="utf-8"
        )
        (self.root / "uv.lock").write_text("original lock", encoding="utf-8")

    def test_failed_lock_restores_package_and_lock(self):
        original = {p: p.read_bytes() for p in self.root.iterdir()}

        def failed_bump(*args, **kwargs):
            if args[:2] == ("uv", "version"):
                path = self.root / "pyproject.toml"
                path.write_text(path.read_text().replace("1.2.3", "1.2.4"), encoding="utf-8")
            elif args[:2] == ("uv", "lock"):
                self.assertEqual(release.project()["version"], "1.2.4")
                (self.root / "uv.lock").write_text("partial lock", encoding="utf-8")
                raise subprocess.CalledProcessError(1, args)

        with patch.object(release, "run", side_effect=failed_bump), self.assertRaises(subprocess.CalledProcessError):
            release.bump("1.2.4")
        self.assertEqual({p: p.read_bytes() for p in self.root.iterdir()}, original)

    def test_wrong_release_tag_stops_before_commands(self):
        with patch.object(release, "run") as commands:
            with self.assertRaises(ValueError):
                release.check("v1.2.2")
        commands.assert_not_called()

    def git(self, *args):
        return release.run("git", "-c", "user.name=Test", "-c", "user.email=test@example.com", *args, capture=True)

    def commit(self, contents):
        (self.root / "module.py").write_text(contents, encoding="utf-8")
        self.git("add", "module.py", "pyproject.toml", "uv.lock")
        self.git("-c", "commit.gpgsign=false", "commit", "--quiet", "-m", contents)
        return self.git("rev-parse", "HEAD")

    def start_history(self):
        """Create main with the previous release tagged on it."""
        self.git("init", "--quiet", "--initial-branch=main")
        self.commit("old")
        previous = self.commit("previous")
        self.git("tag", "v1.2.2")
        return previous

    def draft(self):
        """Draft against real Git history, with the local main standing in for GitHub's."""
        summary = self.root / "summary.md"
        summary.write_text("A descriptive summary.", encoding="utf-8")
        created = []
        real_run = release.run

        def fake_run(*args, **kwargs):
            if args[:2] == ("git", "fetch"):
                self.assertEqual(args[-2:], ("https://github.com/owner/repo.git", "refs/heads/main"))
                return real_run("git", "fetch", "--quiet", ".", "refs/heads/main")
            if args[0] == "git":
                return real_run(*args, **kwargs)
            if "matching-refs" in " ".join(map(str, args)):
                return "[]"
            if args[:3] == ("gh", "release", "create"):
                created.append(args)
                body = Path(args[args.index("--notes-file") + 1]).read_text(encoding="utf-8")
                self.assertEqual(body, "A descriptive summary.")
            return ""

        with patch.object(release, "run", side_effect=fake_run):
            try:
                release.draft("v1.2.2", summary)
            except ValueError:
                self.assertEqual(created, [])
                raise
        self.assertEqual(len(created), 1)
        return created[0]

    def test_draft_uses_generated_credits_and_targets_reviewed_commit(self):
        self.start_history()
        head = self.commit("release")
        created = self.draft()
        self.assertIn("--draft", created)
        self.assertIn("--generate-notes", created)
        self.assertEqual(created[created.index("--notes-start-tag") + 1], "v1.2.2")
        self.assertEqual(created[created.index("--target") + 1], head)

    def test_previous_tag_on_a_release_branch_matches_main_by_contents(self):
        self.start_history()
        self.git("switch", "--quiet", "-c", "release", "HEAD~1")
        self.commit("previous on the release branch")
        self.commit("previous")
        self.git("tag", "--force", "v1.2.2")
        self.git("switch", "--quiet", "main")
        head = self.commit("release")
        created = self.draft()
        self.assertEqual(created[created.index("--notes-start-tag") + 1], "v1.2.2")
        self.assertEqual(created[created.index("--target") + 1], head)

    def test_head_with_identical_contents_targets_the_commit_on_main(self):
        previous = self.start_history()
        on_main = self.commit("release")
        self.git("switch", "--quiet", "-c", "release", previous)
        self.commit("unreviewed step")
        head = self.commit("release")
        self.assertNotEqual(head, on_main)
        created = self.draft()
        self.assertEqual(created[created.index("--target") + 1], on_main)

    def test_head_with_other_contents_than_main_is_refused(self):
        self.start_history()
        self.git("switch", "--quiet", "-c", "release")
        self.commit("not on main")
        with self.assertRaisesRegex(ValueError, "Push the reviewed release commit to main"):
            self.draft()

    def test_previous_tag_with_contents_missing_from_main_is_refused(self):
        self.start_history()
        self.git("switch", "--quiet", "-c", "release")
        self.commit("never merged")
        self.git("tag", "--force", "v1.2.2")
        self.git("switch", "--quiet", "main")
        self.commit("release")
        with self.assertRaisesRegex(ValueError, "Neither v1.2.2 nor a commit with identical contents"):
            self.draft()


if __name__ == "__main__":
    unittest.main()
