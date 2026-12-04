import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { execFileSync, spawnSync } from "node:child_process";
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { test } from "node:test";
import { registerWritingSkill } from "../opencode2/writing-skill.js";

const root = fileURLToPath(new URL("../", import.meta.url));
const writing = join(root, "skills/my-writing");

test("vendored distribution matches the pinned checksums", () => {
  const vendor = join(writing, "vendor/yomiyasu");
  for (const line of readFileSync(join(vendor, "SHA256SUMS"), "utf8").trim().split("\n")) {
    const [hash, path] = line.split("  ");
    assert.equal(createHash("sha256").update(readFileSync(join(vendor, path))).digest("hex"), hash, path);
  }
});

test("OpenCode registers an installed skill and preserves an existing choice on replay", async () => {
  let transform;
  await registerWritingSkill({ skill: { transform: (callback) => { transform = callback; } } });
  const entries = new Map();
  const editor = { get: (id) => entries.get(id), add: (skill) => entries.set(skill.id, skill) };
  transform(editor);
  assert.equal(entries.size, 1);
  const skill = entries.get("my-writing");
  assert.equal(readFileSync(skill.path, "utf8").includes(skill.content), true);
  assert.ok(readFileSync(join(dirname(skill.path), "vendor/yomiyasu/scripts/yomiyasu_check.py")));
  const custom = { id: "my-writing", content: "user choice" };
  entries.set(custom.id, custom);
  transform(editor);
  assert.equal(entries.get(custom.id), custom);
});

test("a standalone relocated my-writing runs compose, revision and final hash verification", () => {
  const temp = mkdtempSync(join(tmpdir(), "my-writing-test-"));
  try {
    cpSync(writing, join(temp, "installed skill"), { recursive: true });
    const check = join(temp, "installed skill/vendor/yomiyasu/scripts/yomiyasu_check.py");
    const source = "会議は12月8日15時に始まります。参加は任意です。\n";
    writeFileSync(join(temp, "source.md"), source);
    writeFileSync(join(temp, "material.md"), "会議の案内を作成。日時: 12月8日15時。参加: 任意。\n");
    writeFileSync(join(temp, "final.md"), source);
    const run = (...args) => execFileSync("python3", [check, ...args], { cwd: temp, encoding: "utf8" });
    for (const mode of ["material", "source"]) {
      const output = run("run", `--${mode}`, mode === "source" ? "source.md" : "material.md", "--final", "final.md", "--fact-gaps", "--doc-type", "mail", "--state-dir", mode);
      assert.match(output, new RegExp(`mode=${mode === "source" ? "rewrite" : "compose"}`));
      assert.match(run("verify", "--final", "final.md", "--state-dir", mode), /ハッシュが記録と合いました/);
    }
    writeFileSync(join(temp, "final.md"), source.replace("任意", "必須"));
    const changed = spawnSync("python3", [check, "verify", "--final", "final.md", "--state-dir", "source"], { cwd: temp, encoding: "utf8" });
    assert.doesNotMatch(changed.stdout, /ハッシュが記録と合いました/);
  } finally {
    rmSync(temp, { recursive: true, force: true });
  }
});
