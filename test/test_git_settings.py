import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).resolve().parents[1] / "skills/my-settings/scripts/git_settings.py"


class GitSettingsTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.git("init", "-q")
        self.settings = self.root / ".my-skills/settings.json"

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

    def cli(self, *args, cwd=None, check=True):
        return subprocess.run(
            [sys.executable, str(CLI), *args],
            cwd=cwd or self.root, check=check, capture_output=True, text=True,
        )

    def read(self, cwd=None):
        return json.loads(self.cli("read", cwd=cwd).stdout)

    def write(self, data):
        self.settings.parent.mkdir(exist_ok=True)
        self.settings.write_text(json.dumps(data), encoding="utf-8")

    def test_only_missing_merge_answer_extends_existing_settings(self):
        for answer, direct_push in (("yes", False), ("no", True)):
            with self.subTest(answer=answer):
                legacy = {
                    "git": {
                        "commit": None, "push": direct_push, "pushDefaultBranch": True,
                    },
                    "other": {"keep": True},
                }
                self.write(legacy)
                subdirectory = self.root / "src"
                subdirectory.mkdir(exist_ok=True)
                before = self.read(cwd=subdirectory)
                self.assertEqual(before["root"], str(self.root))
                self.assertEqual(before["missing"], ["mergePullRequest"])
                self.assertFalse(before["effective"]["mergePullRequest"])
                self.assertEqual(before["effective"]["pushDefaultBranch"], direct_push)

                self.cli("save", "--snapshot", before["snapshot"], "--merge-pull-request", answer)

                after = self.read()
                self.assertEqual(after["missing"], [])
                self.assertEqual(after["effective"], {
                    **before["effective"], "mergePullRequest": answer == "yes",
                })
                legacy["git"]["mergePullRequest"] = answer == "yes"
                self.assertEqual(json.loads(self.settings.read_text(encoding="utf-8")), legacy)

    def test_initial_save_requires_all_four_answers(self):
        before = self.read()
        self.assertEqual(before["missing"], [
            "commit", "push", "pushDefaultBranch", "mergePullRequest",
        ])
        legacy_answers = ("--commit", "yes", "--push", "yes", "--push-default-branch", "yes")
        save = ("save", "--snapshot", before["snapshot"], *legacy_answers)
        result = self.cli(*save, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.settings.exists())
        self.cli(*save, "--merge-pull-request", "no")
        self.assertTrue(self.read()["effective"]["pushDefaultBranch"])
        self.assertFalse(self.read()["effective"]["mergePullRequest"])

    def test_snapshot_cannot_be_reused_after_change_or_in_another_worktree(self):
        original = {"git": {"commit": True, "push": False, "pushDefaultBranch": False}}
        self.write(original)
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "commit", "--allow-empty", "-qm", "Initial")
        linked = self.root / "linked"
        self.git("worktree", "add", "-qb", "linked", str(linked))
        linked_settings = linked / ".my-skills/settings.json"
        linked_settings.parent.mkdir()
        linked_settings.write_bytes(self.settings.read_bytes())
        before = self.read()
        save = ("save", "--snapshot", before["snapshot"], "--merge-pull-request", "yes")
        self.assertFalse(self.read(cwd=linked)["effective"]["mergePullRequest"])
        self.assertNotEqual(self.cli(*save, cwd=linked, check=False).returncode, 0)
        self.assertEqual(linked_settings.read_bytes(), self.settings.read_bytes())
        self.write({**original, "extra": True})
        self.assertNotEqual(self.cli(*save, check=False).returncode, 0)
        self.assertEqual(self.read()["missing"], ["mergePullRequest"])

    def test_tracked_merge_permission_is_rejected(self):
        self.write({"git": {"mergePullRequest": True}})
        self.git("add", "-f", "--", ".my-skills/settings.json")
        self.assertNotEqual(self.cli("read", check=False).returncode, 0)
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "commit", "-qm", "Track settings")
        self.git("rm", "--cached", "-q", "--", ".my-skills/settings.json")
        self.assertNotEqual(self.cli("read", check=False).returncode, 0)


if __name__ == "__main__":
    unittest.main()
