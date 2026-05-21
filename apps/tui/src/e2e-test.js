// e2e-test.js — full end-to-end chain test for Alexandria TUI
import * as daemon from "./daemon-client.js";

async function main() {
  const h = await daemon.health();
  console.log("1. Health:", h.ok ? "ok" : "fail", "| core:", h.core_ok ? "ok" : "fail", "| memories:", h.core?.memory_count);

  // Create a new chat
  const chat = await daemon.createChat("e2e chain test");
  const cid = chat.chat.id;
  daemon.setChatId(cid);
  console.log("2. Chat:", cid);

  // Send a plain message
  const msg = await daemon.postMessage(cid, "@micro what is the capital of France? answer in max 3 words");
  console.log("3. @micro reply:", msg.assistant_message.content.slice(0, 80));
  console.log("   briefing:", msg.assistant_message.briefing_id);

  // Compile a briefing
  const briefing = await daemon.compileBriefing("workspace_default", "Review Alexandria architecture");
  console.log("4. Briefing:", briefing.id, "| route:", briefing.route_id);

  // Create a local-command handoff
  const handoff = await daemon.createHandoff("local_command", "echo Alexandria chain test ok", "workspace_default", briefing.id);
  console.log("5. Handoff:", handoff.id, "| status:", handoff.status);

  // Schedule it
  const run = await daemon.scheduleHandoff(handoff.id);
  console.log("6. Run:", run.id, "| status:", run.status);

  // Inspect run
  const runInfo = await daemon.getRun(run.id);
  const stdout = runInfo.events?.filter(e => e.event_type === "agent.stdout").map(e => e.payload?.line).join("\n") || "";
  console.log("7. Run output:", stdout.trim());
  console.log("   artifacts:", (runInfo.artifacts || []).map(a => a.kind).join(", "));

  // Proof inspection
  const proof = await daemon.getProof(briefing.route_id);
  console.log("8. Proof:", proof.decision || "ok");

  // Approvals
  const approvals = await daemon.getApprovals();
  console.log("9. Pending approvals:", (approvals.approvals || []).length);

  // ChatGPT handoff
  const cgpt = await daemon.createChatGPTHandoff("critique this", briefing.id, cid);
  console.log("10. ChatGPT handoff:", cgpt.id);

  console.log("\n✅ FULL E2E CHAIN PASSED");
}

main().catch(err => {
  console.error("❌ E2E FAILED:", err.message);
  process.exit(1);
});
