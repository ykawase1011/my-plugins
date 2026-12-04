import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { registerWritingSkill } from "../opencode2/writing-skill.js";

test("OpenCode registers an installed skill and preserves an existing choice on replay", async () => {
  let transform;
  await registerWritingSkill({ skill: { transform: (callback) => { transform = callback; } } });
  const entries = new Map();
  const editor = { get: (id) => entries.get(id), add: (skill) => entries.set(skill.id, skill) };
  transform(editor);
  assert.equal(entries.size, 1);
  const skill = entries.get("my-writing");
  assert.equal(readFileSync(skill.path, "utf8").includes(skill.content), true);
  const custom = { id: "my-writing", content: "user choice" };
  entries.set(custom.id, custom);
  transform(editor);
  assert.equal(entries.get(custom.id), custom);
});
