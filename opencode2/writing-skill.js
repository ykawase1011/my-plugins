import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

// Resolve beside the installed package, including npm's Git package cache.
const path = fileURLToPath(new URL("../skills/my-writing/SKILL.md", import.meta.url));
const source = readFileSync(path, "utf8");
const [, frontmatter, content] = source.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n([\s\S]*)$/);
const description = frontmatter.match(/^description: (.+)$/m)[1];

export async function registerWritingSkill(ctx) {
  await ctx.skill.transform((editor) => {
    // A separately installed or project-specific skill remains the user's choice.
    if (!editor.get("my-writing")) {
      editor.add({ id: "my-writing", name: "my-writing", description, path, content });
    }
  });
}
