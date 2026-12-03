import { sessionContext } from "./session-context.mjs";

process.stdout.write(JSON.stringify({
  hookSpecificOutput: {
    hookEventName: "SessionStart",
    additionalContext: sessionContext(),
  },
}));
