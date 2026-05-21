// index.js — Alexandria TUI main entry point

import { ProcessTerminal, TUI, setKeybindings, matchesKey } from "@earendil-works/pi-tui";
import { AlexandriaTUI } from "./tui-layout.js";

const VERSION = "0.1.0";

async function main() {
  // Check daemon health
  const { health } = await import("./daemon-client.js");
  try {
    const h = await health();
    if (!h.ok) {
      process.stderr.write("Daemon not healthy. Start with: alexandria harness start\n");
      process.exit(1);
    }
    process.stderr.write(`Alexandria TUI v${VERSION} — daemon ok, core ${h.core_ok ? "ok" : "degraded"}\n`);
  } catch (err) {
    process.stderr.write("Cannot reach daemon. Run: alexandria harness start\n");
    process.exit(1);
  }

  // Smoke test mode — send a message and show response
  if (process.argv.includes("--smoke")) {
    const boot = await import("./daemon-client.js");
    const bs = await boot.bootstrap();
    let cid = bs.state?.active_chat_id;
    if (!cid) {
      console.log("No active chat. Creating one...");
      const chat = await boot.createChat("smoke test");
      cid = chat.chat.id;
      boot.setChatId(cid);
      console.log("Created chat:", cid);
    } else {
      boot.setChatId(cid);
    }
    console.log("Chat ID:", cid);
    console.log("Asking @micro: status check...");
    try {
      const res = await boot.postMessage(cid, "@micro In one sentence, what is Alexandria?");
      console.log("Reply:", res.assistant_message.content);
      console.log("Briefing:", res.assistant_message.briefing_id || "none");
      console.log("\nSMOKE TEST PASSED ✅");
    } catch (err) {
      console.error("SMOKE FAILED:", err.message);
    }
    process.exit(0);
  }

  // If stdin is not a TTY, run a quick status check and exit
  if (!process.stdin.isTTY) {
    const h = await health();
    const boot = await import("./daemon-client.js");
    const bs = await boot.bootstrap();
    console.log("Alexandria TUI — daemon status check");
    console.log(`daemon: ${h.ok ? "ok" : "down"}`);
    console.log(`core: ${h.core_ok ? "ok" : "degraded"} (${h.core?.memory_count || 0} memories)`);
    console.log(`workspaces: ${bs.workspaces?.length || 0}`);
    console.log(`integrations: ${bs.integrations?.length || 0}`);
    console.log(`active chat: ${bs.state?.active_chat_id || "none"}`);
    console.log(`pending approvals: ${bs.pending_approvals?.length || 0}`);
    console.log("Ready for interactive use.");
    process.exit(0);
  }

  const terminal = new ProcessTerminal();
  const tui = new TUI(terminal);
  tui.setClearOnShrink(true);

  // Use standard TUI keybindings from pi-tui
  setKeybindings();

  const app = new AlexandriaTUI(tui);
  tui.addChild(app);

  // Focus the composer directly (not the container — Container has no handleInput)
  tui.setFocus(app._composer);

  // Global shortcuts via input listener
  tui.addInputListener((data) => {
    if (matchesKey(data, "ctrl+c")) {
      app.onExit();
      return { consume: true };
    }
    if (matchesKey(data, "ctrl+l")) {
      tui.requestRender(true);
      return { consume: true };
    }
    // Tab: if focus is on composer, let it handle; if somehow lost, refocus
    return undefined;
  });

  // Handle SIGINT (Ctrl+C) gracefully
  let stopping = false;
  process.on("SIGINT", () => {
    if (stopping) {
      tui.stop();
      process.exit(0);
    }
    stopping = true;
    app.onExit();
  });

  // Headless test mode — exit after boot
  if (process.argv.includes("--headless")) {
    setTimeout(() => {
      if (!stopping) {
        app.onExit();
      }
    }, 3000);
  }

  tui.start();
}

main().catch((err) => {
  process.stderr.write(`TUI fatal: ${err.message}\n`);
  process.exit(1);
});
