import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import plugin from "../opencode2/index.js";
import { sessionContext } from "../hooks/session-context.mjs";

test("Claude Code and Codex read the event folder's preferences at SessionStart", (t) => {
  const hooks = JSON.parse(readFileSync(new URL("../hooks/hooks.json", import.meta.url), "utf8")).hooks;
  assert.deepEqual(Object.keys(hooks), ["SessionStart"]);
  const script = fileURLToPath(new URL("../hooks/session-start.mjs", import.meta.url));
  const home = mkdtempSync(join(tmpdir(), "my-plugins-session-"));
  t.after(() => rmSync(home, { recursive: true, force: true }));
  const folder = join(home, "A");
  const other = join(home, "B");
  mkdirSync(join(folder, ".my-plugins"), { recursive: true });
  mkdirSync(other);
  writeFileSync(join(folder, ".my-plugins", "settings.json"), '{"outputFormat":"bullets","git":{"push":true}}');
  const load = (eventFolder) => JSON.parse(execFileSync(process.execPath, [script], {
    cwd: other, input: JSON.stringify({ cwd: eventFolder }), encoding: "utf8",
    env: { ...process.env, HOME: home },
  })).hookSpecificOutput.additionalContext;
  assert.match(load(folder), /通常の返答は 箇条書き を既定/);
  assert.doesNotMatch(load(folder), /"push"/);
  assert.equal(load(other), sessionContext());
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
