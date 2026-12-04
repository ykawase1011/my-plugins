import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import plugin from "../opencode2/index.js";

const question = "作業を進めるには対象の指定が必要です。どちらですか？\n\n<!-- my-session: waiting-for-user -->";
const replies = ["完了しました。", "確認が必要ならお知らせください。追加で確認しますか？", "了解です。", "4です。"];

function stop(text, active = false) {
  const hook = fileURLToPath(new URL("../hooks/stop.mjs", import.meta.url));
  const input = JSON.stringify({
    hook_event_name: "Stop",
    stop_hook_active: active,
    last_assistant_message: text,
  });
  return JSON.parse(execFileSync(process.execPath, [hook], { input, encoding: "utf8" }));
}

test("Stop defers a marked question and reviews a subsequent ordinary reply once", () => {
  assert.deepEqual(stop(question), {});
  for (const reply of [...replies, null, undefined]) {
    assert.equal(stop(reply).decision, "block");
    assert.deepEqual(stop(reply, true), {});
  }
});

test("OpenCode idle preserves background handling and reviews once per eligible prompt", async () => {
  const hooks = {};
  const synthetic = [];
  const sessionID = "test";
  let reply = question;
  await plugin.setup({
    skill: { transform: (callback) => callback({ get: () => undefined, add: () => {} }) },
    session: {
      hook: (name, callback) => { hooks[name] = callback; },
      context: async () => {
        if (reply === undefined) throw new Error("Context unavailable");
        return [{ type: "assistant", content: [{ type: "text", text: reply }] }];
      },
      synthetic: async (input) => { synthetic.push(input); },
    },
  });
  const prompt = () => hooks.prompt({ sessionID });
  const idle = (background = []) => hooks["experimental.idle"]({ sessionID, background });
  await prompt();
  await idle();
  await idle();
  assert.equal(synthetic.length, 0);

  for (const [index, answer] of [...replies, undefined].entries()) {
    reply = answer;
    await prompt();
    await idle([{ sessionID }]);
    assert.equal(synthetic.length, index);
    await Promise.all([idle(), idle()]);
    await idle();
    assert.equal(synthetic.length, index + 1);
  }
});
