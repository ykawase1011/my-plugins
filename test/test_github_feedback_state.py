import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/my-kaizen/scripts/github_feedback_state.py"


def item(key, stamp):
    return {"key": key, "stamp": stamp}


class GithubFeedbackStateTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.state = Path(self.folder.name) / "state.json"

    def run_script(self, items, *args, expect=0):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--state", str(self.state), *args],
            input="".join(json.dumps(entry) + "\n" for entry in items),
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, expect, result.stderr)
        return json.loads(result.stdout) if expect == 0 else None

    def test_partial_failure_keeps_the_boundary_and_resumes_without_loss_or_repeat(self):
        first = [item("comment:1", "2026-01-02T00:00:00Z")]
        out = self.run_script(first, "--initial-boundary", "2026-01-01T00:00:00Z",
                              "--started-at", "2026-01-08T00:00:00Z", "--failed")
        self.assertEqual(out, {"new": ["comment:1"], "advanced": False, "boundary": "2026-01-01T00:00:00Z"})

        # The retry fetches from the same boundary: the page that failed now arrives.
        retry = first + [item("review:2", "2026-01-03T00:00:00Z")]
        out = self.run_script(retry, "--started-at", "2026-01-08T01:00:00Z")
        self.assertEqual(out, {"new": ["review:2"], "advanced": True, "boundary": "2026-01-08T01:00:00Z"})

    def test_refetch_around_the_boundary_neither_drops_nor_repeats(self):
        at_start = item("comment:1", "2026-01-08T00:00:00Z")
        during_fetch = item("comment:2", "2026-01-08T00:00:05Z")
        out = self.run_script([at_start, during_fetch], "--initial-boundary", "2026-01-01T00:00:00Z",
                              "--started-at", "2026-01-08T00:00:00Z")
        self.assertEqual(out["new"], ["comment:1", "comment:2"])

        # since is inclusive, so both come back; one written during the last fetch but missed then arrives too.
        missed = item("comment:3", "2026-01-08T00:00:03Z")
        edited = item("comment:2", "2026-01-09T00:00:00Z")
        out = self.run_script([at_start, missed, edited], "--started-at", "2026-01-15T00:00:00Z")
        self.assertEqual(out, {"new": ["comment:3", "comment:2"], "advanced": True, "boundary": "2026-01-15T00:00:00Z"})
        self.assertEqual(json.loads(self.state.read_text())["seen"], {})

    def test_first_run_requires_a_boundary_and_writes_nothing(self):
        self.run_script([], "--started-at", "2026-01-08T00:00:00Z", expect=2)
        self.assertFalse(self.state.exists())


if __name__ == "__main__":
    unittest.main()
