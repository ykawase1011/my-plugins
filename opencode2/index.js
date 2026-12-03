import { sessionContext } from "../hooks/session-context.mjs";

export default {
  id: "my-session",
  async setup(ctx) {
    const text = sessionContext();
    await ctx.session.hook("context", (event) => {
      if (!event.system.some((part) => part.type === "text" && part.text === text)) {
        event.system.push({ type: "text", text });
      }
    });
  },
};
