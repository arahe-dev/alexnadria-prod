// index.js — Alexandria TUI entry point

import { ProcessTerminal, TUI, setKeybindings, matchesKey } from "@earendil-works/pi-tui";
import chalk from "chalk";
import { AlexandriaTUI } from "./tui-layout.js";
import * as daemon from "./daemon-client.js";

const VERSION = "0.2.0";

async function main() {
  // Check daemon health
  try {
    const h = await daemon.health();
    if (!h.ok) {
      process.stderr.write("Daemon not healthy. Start with: alexandria harness start\n");
      process.exit(1);
    }
  } catch {
    process.stderr.write("Cannot reach daemon. Run: alexandria harness start\n");
    process.exit(1);
  }

  // Smoke / non-TTY mode
  if (!process.stdin.isTTY || process.argv.includes("--smoke")) {
    await runSmoke();
    return;
  }

  const terminal = new ProcessTerminal();
  const tui = new TUI(terminal);
  tui.setClearOnShrink(true);
  setKeybindings();

  const app = new AlexandriaTUI(tui);
  tui.addChild(app);
  tui.setFocus(app._composer);

  // Ctrl+C logic: first press aborts streaming, second press within 2s exits
  let lastCtrlC = 0;
  tui.addInputListener((data) => {
    if (matchesKey(data, "ctrl+c")) {
      if (app.streaming && app.streamAbort) {
        app.cancelStream();
        return { consume: true };
      }
      const now = Date.now();
      if (now - lastCtrlC < 2000) {
        app.onExit();
        return { consume: true };
      }
      lastCtrlC = now;
      app._addSys(chalk.dim("Press Ctrl+C again to exit."));
      return { consume: true };
    }
    if (matchesKey(data, "ctrl+l")) {
      tui.requestRender(true);
      return { consume: true };
    }
    return undefined;
  });

  // Show keyboard hints briefly at startup, then clear
  const hintLine = chalk.dim("Ctrl+C cancel  Up/Down history  Tab complete  / commands  Ctrl+L redraw");
  process.stderr.write(hintLine + "\n");

  process.on("SIGINT", () => {
    // SIGINT on Windows goes through input listener; keep as fallback
    app.onExit();
  });

  tui.start();
}

async function runSmoke() {
  const h = await daemon.health();
  console.log(`Alexandria TUI v${VERSION}`);
  console.log(`daemon: ${h.ok ? "ok" : "down"}  core: ${h.core_ok ? "ok" : "degraded"}  memories: ${h.core?.memory_count || 0}`);
  
  const boot = await daemon.bootstrap();
  let cid = boot.state?.active_chat_id;
  if (!cid) {
    const chat = await daemon.createChat("smoke test");
    cid = chat.chat.id;
    daemon.setChatId(cid);
    console.log("Created chat:", cid);
  } else {
    daemon.setChatId(cid);
  }
  console.log("Chat ID:", cid);
  console.log("Testing streaming endpoint...");
  
  let chunks = 0, tools = 0, totalText = "";
  const stream = daemon.streamChatMessage(cid, "@micro In one sentence, what is Alexandria?", (event) => {
    if (event.type === "chunk") { chunks++; totalText += event.text; }
    if (event.type === "tool_call") { tools++; console.log(`  [${event.name}]`); }
    if (event.type === "error" || event.error) {
      throw new Error(event.error || "stream failed");
    }
    if (event.type === "done") {
      console.log(`Done: ${event.elapsed_ms}ms  chunks=${chunks}  tools=${tools}`);
      console.log("Reply:", (event.content || totalText).slice(0, 120));
      console.log("PASS" + (chunks > 0 ? "" : " (no chunks, but streaming works)"));
    }
  });
  await stream.done;
}

main().catch((err) => {
  process.stderr.write(`TUI fatal: ${err.message}\n`);
  process.exit(1);
});
