// render-test.js — verify composer never exceeds terminal width
import { visibleWidth } from "@earendil-works/pi-tui";

// Replicate the composer's render logic
function composerRender(width, value) {
  const prefixW = 5; // visibleWidth of "you> "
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
  const result = "you> " + line + pad;
  
  const actualW = visibleWidth(result);
  return { result, visibleW: actualW, width, ok: actualW <= width };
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
console.log(allOk ? "\nALL RENDER TESTS PASSED" : "\nSOME TESTS FAILED");
process.exit(allOk ? 0 : 1);
