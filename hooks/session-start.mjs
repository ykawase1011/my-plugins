import { readFileSync } from "node:fs";
import { isAbsolute } from "node:path";
import { sessionContext } from "./session-context.mjs";

const input = readFileSync(0, "utf8");
const { cwd } = input.trim() ? JSON.parse(input) : {};

process.stdout.write(JSON.stringify({
  hookSpecificOutput: {
    hookEventName: "SessionStart",
    additionalContext: sessionContext(typeof cwd === "string" && isAbsolute(cwd) ? cwd : process.cwd()),
  },
}));
