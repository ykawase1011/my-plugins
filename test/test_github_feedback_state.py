import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/my-kaizen/scripts/github_feedback_state.py"
GUIDE = SCRIPT.parents[1] / "references/github-feedback.md"
ME, OTHER = "target-user", "someone-else"


def comment(ident, login, body, updated="2026-01-02T00:00:00Z"):
    return {"id": ident, "user": {"login": login}, "body": body, "updated_at": updated,
            "html_url": f"https://example.invalid/pull/7#c{ident}"}


def review(ident, login, body, state, submitted="2026-01-02T00:00:00Z"):
    return {"id": ident, "user": {"login": login}, "body": body, "state": state, "submitted_at": submitted,
            "html_url": f"https://example.invalid/pull/7#r{ident}"}


class GithubFeedbackStateTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.state = self.folder / "state.json"

    def run_script(self, *args, expect=0):
        result = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)
        self.assertEqual(result.returncode, expect, result.stderr)
        return [json.loads(line) for line in result.stdout.splitlines()]

    def write(self, name, text):
        (self.folder / name).write_text(text, encoding="utf-8")
        return f"{name.split('.')[0]}={self.folder / name}"

    def items_args(self, *specs):
        args = ["--state", str(self.state), "--author", ME]
        for spec in specs:
            args += ["--items", spec]
        return args

    def init(self):
        self.run_script("init", "--state", str(self.state), "--boundary", "2026-01-01T00:00:00Z")

    def test_collects_the_authors_feedback_on_pull_requests_opened_by_others(self):
        self.init()
        # Both comments sit on a pull request opened by someone else; pages arrive as back-to-back arrays.
        pages = json.dumps([comment(1, ME, "please add a test")]) + json.dumps([comment(2, OTHER, "done")])
        rows = self.run_script("candidates", *self.items_args(self.write("issue-comment.json", pages)))
        self.assertEqual([(row["key"], row["status"]) for row in rows], [("issue-comment:1", "new")])
        self.assertEqual(rows[0]["url"], "https://example.invalid/pull/7#c1")

    def test_matches_the_author_login_whatever_its_letter_case(self):
        self.init()
        # GitHub treats logins case-insensitively: the API returns the registered spelling, people type another.
        entries = [comment(1, "Target-User", "please add a test"), comment(2, OTHER, "done"),
                   comment(3, "TARGET-USER", "and a note"), comment(4, "target-user-2", "another account")]
        spec = self.write("issue-comment.json", json.dumps(entries))
        mine = ["issue-comment:1", "issue-comment:3"]
        for typed in ("target-user", "Target-User", "TARGET-USER", "@Target-User"):
            args = ["--state", str(self.state), "--author", typed, "--items", spec]
            self.assertEqual([row["key"] for row in self.run_script("candidates", *args)], mine, typed)

        # A judgement recorded under one spelling holds under another, and the boundary moves only then.
        typed = ["--state", str(self.state), "--author", "TARGET-USER", "--items", spec]
        left = self.run_script("advance", *typed, "--started-at", "2026-01-08T00:00:00Z", expect=1)
        self.assertEqual([row["key"] for row in left], mine)
        self.run_script("confirm", *self.items_args(spec), "--keys", *mine)
        self.run_script("confirm", *typed, "--keys", "issue-comment:2", expect=2)
        self.assertEqual(self.run_script("candidates", *typed), [])
        self.assertEqual(self.run_script("advance", *typed, "--started-at", "2026-01-08T00:00:00Z"),
                         [{"boundary": "2026-01-08T00:00:00Z"}])
        self.run_script("candidates", "--state", str(self.state), "--author", " @ ", "--items", spec, expect=2)

    def test_listing_never_writes_and_unjudged_items_stay_for_the_retry(self):
        self.init()
        spec = self.write("review-comment.json", json.dumps([comment(1, ME, "a"), comment(2, ME, "b")]))
        before = self.state.read_bytes()
        self.assertEqual(len(self.run_script("candidates", *self.items_args(spec))), 2)
        self.assertEqual(self.state.read_bytes(), before)

        self.run_script("confirm", *self.items_args(spec), "--keys", "review-comment:1")
        left = self.run_script("advance", *self.items_args(spec), "--started-at", "2026-01-08T00:00:00Z", expect=1)
        self.assertEqual([row["key"] for row in left], ["review-comment:2"])
        self.assertEqual(json.loads(self.state.read_text())["boundary"], "2026-01-01T00:00:00Z")

        # The retry fetches from the same boundary and shows only what is still unjudged.
        retry = self.run_script("candidates", *self.items_args(spec))
        self.assertEqual([row["key"] for row in retry], ["review-comment:2"])
        self.run_script("confirm", *self.items_args(spec), "--keys", "review-comment:2")
        done = self.run_script("advance", *self.items_args(spec), "--started-at", "2026-01-08T00:00:00Z")
        self.assertEqual(done, [{"boundary": "2026-01-08T00:00:00Z"}])
        self.run_script("confirm", *self.items_args(spec), "--keys", "review-comment:9", expect=2)

    def test_a_page_that_fails_midway_leaves_no_output_and_keeps_the_boundary(self):
        self.init()
        out = self.folder / "issue-comment.json"
        first_page = json.dumps([comment(1, ME, "a")])
        fail = f"import sys; sys.stdout.write({first_page!r}); sys.exit(1)"
        self.run_script("fetch", "--out", str(out), "--", sys.executable, "-c", fail, expect=2)
        self.assertFalse(out.exists())
        cut = f"import sys; sys.stdout.write({first_page[:-5]!r})"
        self.run_script("fetch", "--out", str(out), "--", sys.executable, "-c", cut, expect=2)
        self.assertFalse(out.exists())

        before = self.state.read_bytes()
        spec = self.write("issue-comment.json", first_page + '[{"id": 2, "us')
        for name in ("candidates", "advance"):
            extra = ["--started-at", "2026-01-08T00:00:00Z"] if name == "advance" else []
            self.run_script(name, *self.items_args(spec), *extra, expect=2)
        self.assertEqual(self.state.read_bytes(), before)

        ok = f"import sys; sys.stdout.write({first_page!r})"
        self.run_script("fetch", "--out", str(out), "--", sys.executable, "-c", ok)
        self.assertEqual(json.loads(out.read_text()), [comment(1, ME, "a")])

    def test_next_week_old_reviews_stay_quiet_until_their_body_or_state_changes(self):
        self.init()
        week1 = [review(1, ME, "old", "COMMENTED"), review(2, ME, "fix this", "CHANGES_REQUESTED"),
                 review(3, ME, "ok?", "COMMENTED")]
        spec = self.write("review.json", json.dumps(week1))
        self.run_script("confirm", *self.items_args(spec), "--keys", "review:1", "review:2", "review:3")
        self.run_script("advance", *self.items_args(spec), "--started-at", "2026-01-08T00:00:00Z")

        # Reviews have no since filter: the same three come back, one edited and one dismissed.
        week2 = [review(1, ME, "old", "COMMENTED"), review(2, ME, "fix this", "DISMISSED"),
                 review(3, ME, "ok? (edited)", "COMMENTED")]
        spec = self.write("review.json", json.dumps(week2))
        rows = self.run_script("candidates", *self.items_args(spec))
        self.assertEqual([(row["key"], row["status"]) for row in rows],
                         [("review:2", "changed"), ("review:3", "changed")])

    def test_reads_the_state_written_by_the_first_version(self):
        self.state.write_text(json.dumps({"boundary": "2026-01-08T00:00:00Z",
                                          "seen": {"issue-comment:1": "2026-01-09T00:00:00Z"}}))
        self.assertEqual(self.run_script("init", "--state", str(self.state)),
                         [{"boundary": "2026-01-08T00:00:00Z", "created": False}])
        same, edited = comment(1, ME, "a", "2026-01-09T00:00:00Z"), comment(1, ME, "a2", "2026-01-10T00:00:00Z")
        spec = self.write("issue-comment.json", json.dumps([same]))
        self.assertEqual(self.run_script("candidates", *self.items_args(spec)), [])
        spec = self.write("issue-comment.json", json.dumps([edited]))
        rows = self.run_script("candidates", *self.items_args(spec))
        self.assertEqual([(row["key"], row["status"]) for row in rows], [("issue-comment:1", "changed")])
        self.run_script("confirm", *self.items_args(spec), "--keys", "issue-comment:1")
        self.assertEqual(self.run_script("candidates", *self.items_args(spec)), [])

    def test_the_guide_keeps_every_step_and_names_every_command(self):
        guide = GUIDE.read_text(encoding="utf-8")
        steps = [line.split(".")[0] for line in guide.splitlines() if line.startswith("## ") and line[3].isdigit()]
        self.assertEqual(steps, ["## 1", "## 2", "## 3", "## 4", "## 5", "## 6"])
        judging = guide[guide.index("## 3."):guide.index("## 4.")]
        for name in ("candidates", "confirm", "advance"):
            self.assertIn(f"python3 state.py {name} --state", judging)
        for name in ("init", "fetch"):
            self.assertIn(f"python3 state.py {name} --", guide[:guide.index("## 3.")])

    def test_first_run_without_a_boundary_writes_nothing(self):
        self.run_script("init", "--state", str(self.state), expect=2)
        self.assertFalse(self.state.exists())


if __name__ == "__main__":
    unittest.main()
