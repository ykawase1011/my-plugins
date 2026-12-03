import { sessionContext } from "../hooks/session-context.mjs";
import { kaizenContext } from "../hooks/kaizen-context.mjs";

export default {
  id: "my-session",
  async setup(ctx) {
    const text = sessionContext();
    const review = kaizenContext();
    const pending = new Set();
    await ctx.session.hook("prompt", ({ sessionID }) => {
      pending.add(sessionID);
    });
    await ctx.session.hook("experimental.idle", async ({ sessionID, background }) => {
      if (background.some((job) => job.sessionID === sessionID) || !pending.delete(sessionID)) return;
      await ctx.session.synthetic({ sessionID, text: review, description: "my-kaizen の確認" });
    });
    await ctx.session.hook("context", (event) => {
      if (!event.system.some((part) => part.type === "text" && part.text === text)) {
        event.system.push({ type: "text", text });
      }
    });
  },
};
