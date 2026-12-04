import { sessionContext } from "../hooks/session-context.mjs";
import { registerWritingSkill } from "./writing-skill.js";

export default {
  id: "my-plugins",
  async setup(ctx) {
    await registerWritingSkill(ctx);
    const text = sessionContext();
    await ctx.session.hook("context", (event) => {
      if (!event.system.some((part) => part.type === "text" && part.text === text)) {
        event.system.push({ type: "text", text });
      }
    });
  },
};
