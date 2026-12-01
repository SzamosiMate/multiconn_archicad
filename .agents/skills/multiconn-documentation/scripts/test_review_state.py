"""Exercise checkpoint history and working-tree behavior in temporary repositories."""

import json
import tempfile
import unittest
from pathlib import Path

import review_state as review


class ReviewStateTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="multiconn-doc-review-")
        self.repo = Path(self.temporary.name).resolve()
        self.assertTrue(self.repo.is_relative_to(Path(tempfile.gettempdir()).resolve()))
        self.assertTrue(self.repo.name.startswith("multiconn-doc-review-"))
        review.git(self.repo, "init", "-q", "-b", "main")
        (self.repo / ".gitignore").write_text("/.documentation-cache/\n", encoding="utf-8")
        (self.repo / "api.py").write_text("value = 1\n", encoding="utf-8")
        self.commit("initial")

    def tearDown(self):
        # This is the verified, freshly created test directory, never the real checkout.
        self.temporary.cleanup()

    def commit(self, message):
        review.git(self.repo, "add", ".")
        review.git(
            self.repo,
            "-c",
            "user.name=Documentation Tests",
            "-c",
            "user.email=docs@example.invalid",
            "commit",
            "-qm",
            message,
        )
        return review.git(self.repo, "rev-parse", "HEAD").strip()

    def test_initial_review_requires_explicit_full_review(self):
        status = review.review_status(self.repo)
        self.assertTrue(status["full_review_required"])
        self.assertFalse(review.cache_path(self.repo).exists())
        with self.assertRaises(ValueError):
            review.checkpoint(self.repo, status["head"])
        review.checkpoint(self.repo, status["head"], full_review=True)
        self.assertFalse(review.review_status(self.repo)["full_review_required"])

    def test_commit_diff_and_dirty_edits_remain_visible(self):
        head = review.review_status(self.repo)["head"]
        review.checkpoint(self.repo, head, full_review=True)
        (self.repo / "api.py").write_text("value = 2\n", encoding="utf-8")
        next_head = self.commit("change API")
        (self.repo / "api.py").write_text("value = 3\n", encoding="utf-8")
        review.git(self.repo, "add", "api.py")
        (self.repo / "new guide.md").write_text("A new guide\n", encoding="utf-8")
        status = review.review_status(self.repo)
        self.assertEqual(status["committed_paths"], ["api.py"])
        self.assertEqual({entry["path"] for entry in status["working_tree_changes"]}, {"api.py", "new guide.md"})
        review.checkpoint(self.repo, next_head)
        status = review.review_status(self.repo)
        self.assertEqual(status["committed_paths"], [])
        self.assertEqual(len(status["working_tree_changes"]), 2)

    def test_changed_head_does_not_advance_the_cache(self):
        old = review.review_status(self.repo)["head"]
        review.checkpoint(self.repo, old, full_review=True)
        (self.repo / "api.py").write_text("value = 4\n", encoding="utf-8")
        self.commit("later edit")
        with self.assertRaises(ValueError):
            review.checkpoint(self.repo, old)
        cached = json.loads(review.cache_path(self.repo).read_text(encoding="utf-8"))
        self.assertEqual(cached["last_reviewed_commit"], old)

    def test_bad_cache_or_unrelated_history_requires_full_review(self):
        path = review.cache_path(self.repo)
        path.parent.mkdir()
        path.write_text("not JSON", encoding="utf-8")
        self.assertTrue(review.review_status(self.repo)["full_review_required"])
        head = review.review_status(self.repo)["head"]
        review.checkpoint(self.repo, head, full_review=True)
        review.git(self.repo, "checkout", "-q", "--orphan", "unrelated")
        self.commit("unrelated root")
        self.assertTrue(review.review_status(self.repo)["full_review_required"])

    def test_rename_keeps_both_paths(self):
        review.git(self.repo, "mv", "api.py", "renamed api.py")
        change = review.review_status(self.repo)["working_tree_changes"][0]
        self.assertEqual(change["path"], "renamed api.py")
        self.assertEqual(change["original_path"], "api.py")


if __name__ == "__main__":
    unittest.main()
