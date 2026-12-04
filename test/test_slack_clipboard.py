import importlib.util
import json
from pathlib import Path
import sys
import unittest


sys.dont_write_bytecode = True  # 配布するskills/my-writingに__pycache__を残さない
SCRIPT = Path(__file__).resolve().parents[1] / "skills/my-writing/scripts/copy_to_slack_clipboard.py"
spec = importlib.util.spec_from_file_location("copy_to_slack_clipboard", SCRIPT)
slack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(slack)


DRAFT = """相談させてください :red_circle:

- **【Q1】削除の整理**
  - 仕様書: [資料](https://example.com/spec)
> 10:00:00に確認
"""


class SlackClipboardTest(unittest.TestCase):
    def test_draft_round_trips_through_slack_texty(self):
        texty, plain = slack.build(DRAFT)
        self.assertEqual(slack.to_draft(texty), DRAFT)
        self.assertIn("・【Q1】削除の整理", plain)
        self.assertIn("  ・仕様書: 資料（https://example.com/spec）", plain)

    def test_emoji_codes_become_slack_emoji_but_times_do_not(self):
        texty, _ = slack.build(DRAFT)
        inserts = [op["insert"] for op in json.loads(texty)["ops"]]
        self.assertIn({"slackemoji": {"text": ":red_circle:"}}, inserts)
        self.assertIn("10:00:00に確認", inserts)

    def test_pickle_written_for_clipboard_reads_back(self):
        texty, plain = slack.build(DRAFT)
        entries = slack.read_pickle(slack.to_pickle(plain, texty))
        self.assertEqual(entries, {"public.utf8-plain-text": plain, "slack/texty": texty})


if __name__ == "__main__":
    unittest.main()
