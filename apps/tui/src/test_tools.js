// Quick tool call verification
import * as daemon from "./daemon-client.js";

const cid = daemon.getChatId() || "chat_005";
console.log(`Testing tool calls on ${cid}...`);

let toolsSeen = 0, chunks = 0, totalText = "";
const stream = daemon.streamChatMessage(cid, "@micro search Alexandria for PolarKV and tell me in 10 words what it is", (event) => {
  if (event.type === "chunk") { chunks++; totalText += event.text; }
  if (event.type === "tool_call") { toolsSeen++; console.log(`  tool_call: ${event.name}`); }
  if (event.type === "tool_result") { console.log(`  tool_result: ${event.name}`); }
  if (event.type === "error" || event.error) {
    throw new Error(event.error || "stream failed");
  }
  if (event.type === "done") {
    console.log(`\nDone: ${event.elapsed_ms}ms  chunks=${chunks}  tools=${toolsSeen}`);
    console.log(`Reply: ${(event.content || totalText).slice(0, 200)}`);
    console.log(toolsSeen > 0 ? "TOOL CALLS WORKING" : "NO TOOL CALLS (model chose not to call)");
  }
});

await stream.done;
process.exit(0);
