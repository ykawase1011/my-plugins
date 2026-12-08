import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { test } from "node:test";

test("my-kaizen links its optional GitHub feedback procedure to an existing file", () => {
  const skill = readFileSync(new URL("../skills/my-kaizen/SKILL.md", import.meta.url), "utf8");
  const links = [...skill.matchAll(/\]\((references\/[^)]+)\)/g)].map((match) => match[1]);
  assert.deepEqual(links, ["references/github-feedback.md"]);
  for (const link of links) {
    assert.ok(existsSync(new URL(`../skills/my-kaizen/${link}`, import.meta.url)), link);
  }
});
