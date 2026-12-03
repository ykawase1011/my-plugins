import { kaizenContext } from "./kaizen-context.mjs";
import { waitingForUser } from "./waiting-for-user.mjs";

let input = "";
process.stdin.setEncoding("utf8");
for await (const chunk of process.stdin) input += chunk;

const event = JSON.parse(input);
const review = event.hook_event_name === "Stop" && event.stop_hook_active === false
  && !waitingForUser(event.last_assistant_message);
process.stdout.write(JSON.stringify(review ? { decision: "block", reason: kaizenContext() } : {}));
