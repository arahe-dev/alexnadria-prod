// render-test.js -- verify composer never exceeds terminal width
import { visibleWidth } from "@earendil-works/pi-tui";
import { AlexandriaTUI } from "./tui-layout.js";

// Replicate the composer's render logic
function composerRender(width, value) {
  const prefixW = 2; // visibleWidth of "> "
  const inputW = Math.max(5, width - (prefixW - 2));
  
  // Simulate Input.render(inputWidth):
  // Input internally uses "> " (2 chars) prompt
  // It renders: "> " + visibleText + padding to inputWidth
  const promptW = 2;
  const contentW = inputW - promptW;
  const displayText = value.slice(0, contentW);
  const rawLine = "> " + displayText + " ".repeat(Math.max(0, contentW - displayText.length));
  
  // Now our wrapper:
  let line = rawLine;
  if (line.startsWith("> ")) line = line.slice(2);
  const maxContent = width - prefixW;
  const lineW = Math.min(line.length, maxContent);
  line = line.slice(0, lineW);
  const pad = " ".repeat(Math.max(0, maxContent - lineW));
  const result = "> " + line + pad;
  
  const actualW = visibleWidth(result);
  return { result, visibleW: actualW, width, ok: actualW <= width };
}

function stripAnsi(value) {
  return String(value).replace(/\x1b\[[0-9;]*m/g, "");
}

function check(name, condition, detail = "") {
  if (!condition) {
    console.log(`FAIL ${name}${detail ? " " + detail : ""}`);
    allOk = false;
    return;
  }
  console.log(`OK   ${name}`);
}

function busyHarness(overrides = {}) {
  return {
    _busyStartedAt: 10_000,
    _busyMessage: null,
    _nextBusyMessageAt: 0,
    _lastBusyMessage: null,
    _spinnerFrame: 0,
    _gleamFrame: 0,
    _gleam: AlexandriaTUI.prototype._gleam,
    _setBusyMessage: AlexandriaTUI.prototype._setBusyMessage,
    _pickBusyMessage: AlexandriaTUI.prototype._pickBusyMessage,
    ...overrides,
  };
}

function busyTextAt(now, state = busyHarness()) {
  Date.now = () => now;
  return AlexandriaTUI.prototype._busyText.call(state);
}

// Test at various widths
const tests = [
  [40, ""],
  [40, "hello"],
  [40, "a very long message that should be truncated"],
  [80, "/handoff chatgpt review this"],
  [100, "/brief analyze the architecture of the system"],
  [252, "/"],
  [252, "hello world"],
  [120, ""],
];

let allOk = true;
for (const [width, value] of tests) {
  const r = composerRender(width, value);
  if (!r.ok) {
    console.log(`FAIL width=${width} value="${value}" visibleW=${r.visibleW} > ${width}`);
    allOk = false;
  } else {
    console.log(`OK   width=${width} visibleW=${r.visibleW} value="${value.slice(0, 30)}"`);
  }
}

const realNow = Date.now;
const realRandom = Math.random;
try {
  Math.random = () => 0.99;
  const busy = busyHarness();
  check(
    "busy text picks a random message immediately",
    stripAnsi(busyTextAt(10_000, busy)) === "sorting evidence",
  );

  check(
    "busy text keeps selected message for first 4s",
    stripAnsi(busyTextAt(13_999, busy)) === "sorting evidence",
  );

  Math.random = () => 0.0;
  check(
    "busy text rotates to another random message every 4s",
    stripAnsi(busyTextAt(14_000, busy)) === "scribbling",
  );

  Math.random = () => 0.0;
  const repeatGuard = busyHarness({ _busyMessage: "scribbling", _nextBusyMessageAt: 1, _lastBusyMessage: "scribbling" });
  check(
    "busy text does not repeat the previous phrase",
    stripAnsi(busyTextAt(14_000, repeatGuard)) === "doodling",
  );
} finally {
  Date.now = realNow;
  Math.random = realRandom;
}

console.log(allOk ? "\nALL RENDER TESTS PASSED" : "\nSOME TESTS FAILED");
process.exit(allOk ? 0 : 1);
