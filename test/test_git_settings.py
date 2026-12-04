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

    def linked_worktree(self):
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "commit", "--allow-empty", "-qm", "Initial")
        linked = self.root / "linked"
        self.git("worktree", "add", "-qb", "linked", str(linked))
        return linked

    def test_only_missing_pull_request_answers_extend_existing_settings(self):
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
                self.assertEqual(before["missing"], ["createPullRequest", "mergePullRequest"])
                self.assertFalse(before["effective"]["createPullRequest"])
                self.assertFalse(before["effective"]["mergePullRequest"])
                self.assertEqual(before["effective"]["pushDefaultBranch"], direct_push)

                self.cli("save", "--snapshot", before["snapshot"],
                         "--create-pull-request", answer, "--merge-pull-request", answer)

                after = self.read()
                self.assertEqual(after["missing"], [])
                self.assertEqual(after["effective"], {
                    **before["effective"],
                    "createPullRequest": answer == "yes", "mergePullRequest": answer == "yes",
                })
                legacy["git"]["createPullRequest"] = answer == "yes"
                legacy["git"]["mergePullRequest"] = answer == "yes"
                self.assertEqual(json.loads(self.settings.read_text(encoding="utf-8")), legacy)

    def test_initial_save_requires_all_answers(self):
        before = self.read()
        self.assertEqual(before["missing"], [
            "commit", "push", "pushDefaultBranch", "createPullRequest", "mergePullRequest",
        ])
        legacy_answers = ("--commit", "yes", "--push", "yes", "--push-default-branch", "yes")
        save = ("save", "--snapshot", before["snapshot"], *legacy_answers)
        result = self.cli(*save, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.settings.exists())
        self.assertNotEqual(self.cli(*save, "--merge-pull-request", "no", check=False).returncode, 0)
        self.assertFalse(self.settings.exists())
        self.cli(*save, "--create-pull-request", "no", "--merge-pull-request", "no")
        self.assertTrue(self.read()["effective"]["pushDefaultBranch"])
        self.assertFalse(self.read()["effective"]["createPullRequest"])
        self.assertFalse(self.read()["effective"]["mergePullRequest"])

    def test_snapshot_cannot_be_reused_after_change_or_in_another_worktree(self):
        original = {"git": {"commit": True, "push": False, "pushDefaultBranch": False}}
        self.write(original)
        linked = self.linked_worktree()
        linked_settings = linked / ".my-skills/settings.json"
        linked_settings.parent.mkdir()
        linked_settings.write_bytes(self.settings.read_bytes())
        before = self.read()
        save = ("save", "--snapshot", before["snapshot"],
                "--create-pull-request", "yes", "--merge-pull-request", "yes")
        self.assertFalse(self.read(cwd=linked)["effective"]["mergePullRequest"])
        self.assertNotEqual(self.cli(*save, cwd=linked, check=False).returncode, 0)
        self.assertEqual(linked_settings.read_bytes(), self.settings.read_bytes())
        self.write({**original, "extra": True})
        self.assertNotEqual(self.cli(*save, check=False).returncode, 0)
        self.assertEqual(self.read()["missing"], ["createPullRequest", "mergePullRequest"])

    def test_existing_shared_settings_only_ask_for_pull_request_creation(self):
        before = json.loads(self.cli("read", "--shared").stdout)
        self.cli("save", "--shared", "--snapshot", before["snapshot"], "--commit", "yes",
                 "--push", "yes", "--push-default-branch", "no", "--create-pull-request", "no",
                 "--merge-pull-request", "no")
        shared = self.root / ".git/my-skills-git-permissions.json"
        data = json.loads(shared.read_text(encoding="utf-8"))
        del data["git"]["createPullRequest"]
        shared.write_text(json.dumps(data), encoding="utf-8")
        before = self.read()
        self.assertEqual(before["missing"], ["createPullRequest"])
        self.assertFalse(before["effective"]["createPullRequest"])
        self.cli("save", "--shared", "--snapshot", before["snapshot"],
                 "--create-pull-request", "yes")
        after = self.read()
        self.assertEqual(after["missing"], [])
        self.assertTrue(after["effective"]["createPullRequest"])
        self.assertTrue(after["effective"]["push"])

    def test_tracked_merge_permission_is_rejected(self):
        self.write({"git": {"mergePullRequest": True}})
        self.git("add", "-f", "--", ".my-skills/settings.json")
        self.assertNotEqual(self.cli("read", check=False).returncode, 0)
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "commit", "-qm", "Track settings")
        self.git("rm", "--cached", "-q", "--", ".my-skills/settings.json")
        self.assertNotEqual(self.cli("read", check=False).returncode, 0)

    def test_sharing_requires_explicit_answers_and_preserves_legacy_file(self):
        self.write({"git": {"commit": True, "push": True, "pushDefaultBranch": True},
                    "other": {"keep": True}})
        original = self.settings.read_bytes()
        linked = self.linked_worktree()
        self.assertTrue(self.read()["effective"]["commit"])
        self.assertFalse(self.read(linked)["effective"]["commit"])
        shared = self.root / ".git/my-skills-git-permissions.json"
        before = json.loads(self.cli("read", "--shared").stdout)
        self.assertEqual(len(before["missing"]), 5)
        self.assertFalse(shared.exists())
        save = ("save", "--shared", "--snapshot", before["snapshot"], "--commit", "yes",
                "--push", "yes", "--push-default-branch", "yes", "--create-pull-request", "yes",
                "--merge-pull-request", "yes")
        self.assertNotEqual(self.cli(*save, cwd=linked, check=False).returncode, 0)
        self.cli(*save)
        self.assertEqual(self.settings.read_bytes(), original)
        self.assertTrue(all(self.read(linked)["effective"].values()))
        self.assertEqual(self.read(linked)["root"], str(linked))
        self.assertFalse((linked / ".my-skills").exists())

        clone = self.root / "other-clone"
        self.git("clone", "-q", ".", str(clone))
        self.assertEqual(len(self.read(clone)["missing"]), 5)
        self.assertFalse(any(self.read(clone)["effective"].values()))
        (linked / ".my-skills").mkdir()
        (linked / ".my-skills/settings.json").write_text("{}")
        self.git("-C", str(linked), "add", "-f", ".my-skills/settings.json")
        self.assertNotEqual(self.cli("read", cwd=linked, check=False).returncode, 0)

    def test_legacy_conflicts_and_invalid_values_block_sharing(self):
        linked = self.linked_worktree()
        legacy = linked / ".my-skills/settings.json"
        legacy.parent.mkdir()
        before = self.read()
        save = ("save", "--snapshot", before["snapshot"], "--commit", "yes", "--push", "yes",
                "--push-default-branch", "yes", "--create-pull-request", "yes",
                "--merge-pull-request", "yes")
        for git_values in ({"commit": False}, {"commit": 1}, None):
            with self.subTest(git_values=git_values):
                legacy.write_text(json.dumps({"git": git_values}))
                self.assertNotEqual(self.cli(*save, check=False).returncode, 0)
                self.assertFalse((self.root / ".git/my-skills-git-permissions.json").exists())

    def test_concurrent_saves_in_linked_worktrees_only_apply_one_snapshot(self):
        linked = self.linked_worktree()
        processes = []
        for root in (self.root, linked):
            args = ("save", "--snapshot", self.read(root)["snapshot"], "--commit", "yes",
                    "--push", "no", "--push-default-branch", "no", "--create-pull-request", "no",
                    "--merge-pull-request", "no")
            processes.append((root, args))
        running = [
            subprocess.Popen(
                [sys.executable, str(CLI), *args], cwd=root,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            for root, args in processes
        ]
        for process in running:
            process.communicate(timeout=10)
        self.assertEqual(sorted(p.returncode for p in running), [0, 1])
        self.assertEqual(self.read(linked)["missing"], [])
        self.assertTrue(self.read(linked)["effective"]["commit"])
        self.assertFalse(self.read(linked)["effective"]["push"])


if __name__ == "__main__":
    unittest.main()
