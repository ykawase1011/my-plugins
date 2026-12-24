import { sessionContext } from "../hooks/session-context.mjs";
import { registerWritingSkill } from "./writing-skill.js";
import { createKnowledgeReadback } from "./knowledge-readback.js";

export default {
  id: "my-plugins",
  async setup(ctx) {
    await registerWritingSkill(ctx);
    const text = sessionContext();
    const readback = createKnowledgeReadback(ctx.location);
    if (readback) await ctx.session.hook("prompt", readback.prompt);
    await ctx.session.hook("context", (event) => {
      if (!event.system.some((part) => part.type === "text" && part.text === text)) {
        event.system.push({ type: "text", text });
      }
      readback?.context(event);
    });
  },
};
