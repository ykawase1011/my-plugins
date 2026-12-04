import { sessionContext } from "../hooks/session-context.mjs";
import { kaizenContext } from "../hooks/kaizen-context.mjs";
import { waitingForUser } from "../hooks/waiting-for-user.mjs";
import { registerWritingSkill } from "./writing-skill.js";

export default {
  id: "my-session",
  async setup(ctx) {
    await registerWritingSkill(ctx);
    const text = sessionContext();
    const review = kaizenContext();
    const pending = new Map();
    await ctx.session.hook("prompt", ({ sessionID }) => {
      pending.set(sessionID, Symbol());
    });
    await ctx.session.hook("experimental.idle", async ({ sessionID, background }) => {
      if (background.some((job) => job.sessionID === sessionID) || !pending.has(sessionID)) return;
      const prompt = pending.get(sessionID);
      const lastReply = await latestReply(ctx, sessionID);
      if (pending.get(sessionID) !== prompt) return;
      pending.delete(sessionID);
      if (waitingForUser(lastReply)) return;
      await ctx.session.synthetic({ sessionID, text: review, description: "my-kaizen の確認" });
    });
    await ctx.session.hook("context", (event) => {
      if (!event.system.some((part) => part.type === "text" && part.text === text)) {
        event.system.push({ type: "text", text });
      }
    });
  },
};

async function latestReply(ctx, sessionID) {
  try {
    const messages = await ctx.session.context({ sessionID });
    const last = messages.findLast((message) => message.type === "assistant" || message.type === "user");
    if (last?.type === "assistant") {
      return last.content.filter((part) => part.type === "text").map((part) => part.text).join("\n");
    }
  } catch {
    // Keep the usual review when the host cannot supply the last reply.
  }
}
