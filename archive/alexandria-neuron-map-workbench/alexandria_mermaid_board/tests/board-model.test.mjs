import assert from "node:assert/strict";
import test from "node:test";
import {
  DEFAULT_DOCUMENT,
  applyOps,
  buildImportOpsFromMemories,
  documentToMermaid,
  normalizeViewMode,
  parseMermaidDocument,
  projectBoard,
  validateDocument,
} from "../board-model.js";

test("default document serializes to parseable Mermaid document", () => {
  const source = documentToMermaid(DEFAULT_DOCUMENT);
  assert.match(source, /flowchart LR/);
  assert.match(source, /alexandria:metadata/);
  assert.match(source, /classDef type_memory/);
  const parsed = parseMermaidDocument(source);
  assert.equal(parsed.schema, "alexandria-mermaid-board-v0");
  assert.equal(parsed.nodes.length, DEFAULT_DOCUMENT.nodes.length);
  assert.equal(parsed.nodes[0].label, DEFAULT_DOCUMENT.nodes[0].label);
  assert.equal(validateDocument(parsed).valid, true);
});

test("graph ops add and update nodes and edges", () => {
  const next = applyOps(DEFAULT_DOCUMENT, [
    { op: "add_node", node: { id: "review_gate", label: "Review gate", type: "decision", status: "proposed" } },
    { op: "add_edge", edge: { from: "mermaid_board", to: "review_gate", relation: "depends_on", label: "needs" } },
    { op: "update_node", id: "review_gate", patch: { status: "active", summary: "Self review fallback when subagents are unavailable." } },
  ], "test-agent");
  assert.equal(next.nodes.find((node) => node.id === "review_gate")?.status, "active");
  assert.equal(next.edges.find((edge) => edge.to === "review_gate")?.relation, "depends_on");
  assert.equal(next.events.at(-1).actor, "test-agent");
  assert.equal(validateDocument(next).valid, true);
});

test("graph ops update board settings", () => {
  const next = applyOps(DEFAULT_DOCUMENT, [{ op: "update_board", patch: { title: "Renamed board", direction: "TB" } }], "human");
  assert.equal(next.title, "Renamed board");
  assert.equal(next.direction, "TB");
  assert.equal(validateDocument(next).valid, true);
});

test("graph ops delete nodes and update/delete edges", () => {
  const doc = applyOps(DEFAULT_DOCUMENT, [
    { op: "add_node", node: { id: "tmp", label: "Temporary", type: "note" } },
    { op: "add_edge", edge: { id: "tmp_edge", from: "mermaid_board", to: "tmp", relation: "supports" } },
    { op: "update_edge", id: "tmp_edge", patch: { relation: "blocks", label: "blocks", status: "blocked" } },
  ], "human");
  assert.equal(doc.edges.find((edge) => edge.id === "tmp_edge")?.relation, "blocks");
  const withoutEdge = applyOps(doc, [{ op: "delete_edge", id: "tmp_edge" }], "human");
  assert.equal(withoutEdge.edges.some((edge) => edge.id === "tmp_edge"), false);
  const withoutNode = applyOps(doc, [{ op: "delete_node", id: "tmp" }], "human");
  assert.equal(withoutNode.nodes.some((node) => node.id === "tmp"), false);
  assert.equal(withoutNode.edges.some((edge) => edge.to === "tmp"), false);
});

test("manual Mermaid edge edits are reflected by parser", () => {
  const source = `flowchart TD\n  a["Alpha"]\n  b["Beta"]\n  a -->|supports| b\n`;
  const parsed = parseMermaidDocument(source);
  assert.equal(parsed.direction, "TD");
  assert.equal(parsed.nodes.length, 2);
  assert.equal(parsed.edges.length, 1);
  assert.equal(parsed.edges[0].relation, "supports");
});

test("board projections expose stable view modes", () => {
  const doc = applyOps(DEFAULT_DOCUMENT, [
    { op: "add_node", node: { id: "stale_note", label: "Stale note", type: "memory", status: "stale", staleness: "stale", tags: ["risk"] } },
    { op: "add_edge", edge: { from: "stale_note", to: "mermaid_board", relation: "blocks", label: "blocks" } },
    { op: "add_node", node: { id: "route_alpha", label: "Route alpha", type: "route_proof", status: "active", route_id: "route_alpha" } },
  ]);
  assert.equal(normalizeViewMode("raw"), "advanced");
  const simplified = projectBoard(doc, "simplified");
  assert.equal(simplified.metadata.projection.mode, "simplified");
  assert.ok(simplified.nodes.length < doc.nodes.length);
  assert.ok(simplified.nodes.some((node) => Array.isArray(node.metadata.member_ids)));
  assert.equal(validateDocument(simplified).valid, true);
  const packets = projectBoard(doc, "packets");
  assert.ok(packets.nodes.some((node) => node.id === "route_alpha"));
  const risks = projectBoard(doc, "stale_conflict");
  assert.ok(risks.nodes.some((node) => node.id === "stale_note"));
  const focus = projectBoard(doc, "selection", { seedIds: ["mermaid_board"] });
  assert.equal(focus.metadata.projection.mode, "focus");
  assert.ok(focus.nodes.some((node) => node.id === "mermaid_board"));
  assert.ok(focus.nodes.length < doc.nodes.length);
});

test("Alexandria memories become import ops", () => {
  const ops = buildImportOpsFromMemories([
    { id: "memory_one", aliases: ["Memory One"], text_preview: "Useful context", authority: "high", staleness: "current", tags: ["alexandria"] },
  ]);
  const doc = applyOps(DEFAULT_DOCUMENT, ops, "alexandria");
  const node = doc.nodes.find((item) => item.id === "memory_one");
  assert.ok(node);
  assert.equal(node.type, "memory");
  assert.equal(node.authority, "high");
});
