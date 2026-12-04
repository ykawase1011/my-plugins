import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "skills/my-settings/scripts"


class GeneralSettingsTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.folder_a = self.root / "A"
        self.folder_b = self.root / "B"
        home = self.root / "home"
        for directory in (self.folder_a, self.folder_b, home):
            directory.mkdir()
        self.env = {**os.environ, "HOME": str(home), "XDG_CONFIG_HOME": str(home / ".config"),
                    "GIT_CONFIG_NOSYSTEM": "1"}
        self.user = home / ".config/my-plugins/settings.json"
        self.local = self.folder_a / ".my-plugins/settings.json"

    def run_cli(self, *args, cwd=None, script="general_settings.py", check=True):
        return subprocess.run([sys.executable, str(SCRIPTS / script), *args],
                              cwd=cwd or self.folder_a, env=self.env, check=check,
                              capture_output=True, text=True)

    def effective(self, cwd=None):
        return json.loads(self.run_cli("read", cwd=cwd).stdout)["effective"]

    def test_non_git_precedence_isolation_and_updates(self):
        self.assertEqual(self.effective(), {})
        self.assertFalse(self.user.parent.exists())
        self.assertFalse(self.local.parent.exists())
        self.run_cli("set", "outputFormat", "plain-text", "--scope", "user")
        self.assertEqual(self.effective(), {"outputFormat": "plain-text"})
        self.local.parent.mkdir()
        self.local.write_text('{"unrelated": {"keep": true}}', encoding="utf-8")
        self.run_cli("set", "outputFormat", "bullets")
        self.assertEqual(self.effective(), {"outputFormat": "bullets"})
        self.run_cli("set", "outputFormat", "markdown")
        self.assertEqual(self.effective(), {"outputFormat": "markdown"})
        self.assertEqual(self.effective(self.folder_b), {"outputFormat": "plain-text"})
        subfolder = self.folder_a / "subfolder"
        subfolder.mkdir()
        self.assertEqual(self.effective(subfolder), {"outputFormat": "plain-text"})
        self.assertEqual(json.loads(self.local.read_text(encoding="utf-8")),
                         {"unrelated": {"keep": True}, "outputFormat": "markdown"})
        self.assertEqual(json.loads(self.user.read_text(encoding="utf-8")),
                         {"outputFormat": "plain-text"})
        self.assertFalse((self.folder_b / ".my-plugins").exists())
        self.assertFalse(list(self.root.rglob(".git")))

    def test_git_permissions_are_independent_in_both_worktrees(self):
        def git(*args):
            subprocess.run(["git", *args], cwd=self.folder_a, env=self.env,
                           check=True, capture_output=True)

        def permissions(*args, cwd=None):
            return json.loads(self.run_cli(*args, script="git_settings.py", cwd=cwd).stdout)

        git("init", "-q")
        git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
            "commit", "--allow-empty", "-qm", "Initial")
        git("worktree", "add", "-qb", "linked", str(self.folder_b))
        snapshot = permissions("read", "--shared")["snapshot"]
        permissions("save", "--shared", "--snapshot", snapshot, "--commit", "yes",
                    "--push", "no", "--push-default-branch", "no",
                    "--create-pull-request", "no", "--merge-pull-request", "yes")
        before = permissions("read")
        self.local.parent.mkdir()
        self.local.write_text('{"git": {"createPullRequest": true, "push": true}, '
                              '"commit": false, "mergePullRequest": false}', encoding="utf-8")
        git("add", ".my-plugins/settings.json")
        self.assertEqual(self.effective(), {})
        self.run_cli("set", "outputFormat", "bullets")
        self.assertEqual(self.effective(), {"outputFormat": "bullets"})
        self.assertEqual(self.effective(self.folder_b), {})
        self.assertEqual(permissions("read"), before)
        self.assertEqual(permissions("read", cwd=self.folder_b)["effective"], before["effective"])
        self.assertEqual(before["effective"], {
            "commit": True, "push": False, "pushDefaultBranch": False,
            "createPullRequest": False, "mergePullRequest": True,
        })

    def test_invalid_json_is_preserved_and_unsupported_values_are_refused(self):
        self.local.parent.mkdir()
        self.local.write_text("{invalid", encoding="utf-8")
        self.assertNotEqual(self.run_cli("read", check=False).returncode, 0)
        self.assertNotEqual(self.run_cli("set", "outputFormat", "markdown",
                                        check=False).returncode, 0)
        self.assertEqual(self.local.read_text(encoding="utf-8"), "{invalid")
        self.assertNotEqual(self.run_cli("set", "outputFormat", "ignore user",
                                        check=False).returncode, 0)
