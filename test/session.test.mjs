import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import plugin from "../opencode2/index.js";
import { sessionContext } from "../hooks/session-context.mjs";

test("Claude Code and Codex load my-session only at SessionStart", () => {
  const hooks = JSON.parse(readFileSync(new URL("../hooks/hooks.json", import.meta.url), "utf8")).hooks;
  assert.deepEqual(Object.keys(hooks), ["SessionStart"]);
  const script = fileURLToPath(new URL("../hooks/session-start.mjs", import.meta.url));
  const output = JSON.parse(execFileSync(process.execPath, [script], { encoding: "utf8" }));
  assert.equal(output.hookSpecificOutput.additionalContext, sessionContext());
  assert.match(output.hookSpecificOutput.additionalContext, /general_settings\.py"/);
});

test("OpenCode adds my-session once per request and registers no idle review", async () => {
  const hooks = {};
  await plugin.setup({
    skill: { transform: (callback) => callback({ get: () => undefined, add: () => {} }) },
    session: { hook: (name, callback) => { hooks[name] = callback; } },
  });
  assert.deepEqual(Object.keys(hooks), ["context"]);
  const event = { system: [] };
  hooks.context(event);
  hooks.context(event);
  assert.deepEqual(event.system, [{ type: "text", text: sessionContext() }]);
});
