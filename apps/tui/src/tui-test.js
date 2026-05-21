// tui-test.js — minimal pi-tui test: does ProcessTerminal + Input + TUI work?

import { ProcessTerminal, TUI, Input, Text, Container, matchesKey } from "@earendil-works/pi-tui";
import chalk from "chalk";

if (!process.stdin.isTTY) {
  console.log("This test requires a real terminal (TTY). Run it from PowerShell or cmd.");
  console.log("stdin.isTTY:", process.stdin.isTTY);
  process.exit(1);
}

const terminal = new ProcessTerminal();
const tui = new TUI(terminal);

// Simple container with a text label and an input
const container = new Container();
container.addChild(new Text(chalk.cyan.bold("=== pi-tui input test ==="), 0, 0));
container.addChild(new Text("Type something and press Enter. Ctrl+C to exit.", 0, 0));
container.addChild(new Text("", 0, 0));

const input = new Input();
input.onSubmit = (value) => {
  // Add the submitted text to the container
  container.addChild(new Text(chalk.green("you> ") + value, 0, 0));
  input.setValue("");
  tui.requestRender(true);
};

container.addChild(input);
tui.addChild(container);
tui.setFocus(input);  // Focus the input directly, NOT the container

process.on("SIGINT", () => {
  tui.stop();
  process.exit(0);
});

console.error("Starting pi-tui interactive test...");
tui.start();
