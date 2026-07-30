export const BOARD_SCHEMA = "alexandria-mermaid-board-v0";

export const NODE_TYPES = [
  "memory",
  "briefing",
  "route_proof",
  "task",
  "agent_run",
  "checkpoint",
  "repo",
  "decision",
  "note",
  "source",
];

export const NODE_STATUSES = ["proposed", "active", "blocked", "running", "done", "stale", "rejected"];

export const EDGE_RELATIONS = [
  "related_to",
  "supports",
  "blocks",
  "depends_on",
  "grounds",
  "produces",
  "proves",
  "supersedes",
  "contains",
  "next",
];

export const VIEW_MODES = Object.freeze([
  { id: "advanced", label: "Advanced / raw", description: "Canonical board with every node and edge." },
  { id: "simplified", label: "Simplified clusters", description: "Board-side clusters derived from tags, groups, types, and source families." },
  { id: "packets", label: "Packets", description: "Briefings, route proofs, admitted memories, and nearby support edges." },
  { id: "agent_runs", label: "Agent runs", description: "Agent/task/checkpoint slice for execution steering." },
  { id: "stale_conflict", label: "Stale + conflict", description: "Blocked, stale, rejected, superseded, and risk-linked items." },
  { id: "focus", label: "Focus selection", description: "Selected node/edge plus one-hop neighborhood for steering." },
]);

export const VIEW_MODE_ALIASES = Object.freeze({
  raw: "advanced",
  canonical: "advanced",
  full: "advanced",
  clustered: "simplified",
  simplified_clustered: "simplified",
  packet: "packets",
  agent: "agent_runs",
  agents: "agent_runs",
  runs: "agent_runs",
  stale: "stale_conflict",
  conflict: "stale_conflict",
  risks: "stale_conflict",
  selection: "focus",
  selected: "focus",
  neighborhood: "focus",
});

export const DEFAULT_DOCUMENT = Object.freeze({
  schema: BOARD_SCHEMA,
  id: "alexandria-control",
  title: "Alexandria Mermaid Control Board",
  direction: "LR",
  layout: {
    renderer: "elk",
    curve: "basis",
    htmlLabels: true,
  },
  permissions: {
    agent_can: ["add_node", "add_edge", "update_node", "update_status", "propose_ops"],
    human_required: ["delete_node", "delete_edge", "mark_memory_stale", "start_executor"],
  },
  groups: [
    { id: "context", label: "Context", node_ids: ["recall_direction", "alexandria_engine"] },
    { id: "work", label: "Work", node_ids: ["briefing_primitive", "mermaid_board", "executor_worker"] },
  ],
  nodes: [
    {
      id: "recall_direction",
      label: "Recall direction",
      type: "memory",
      status: "active",
      summary: "Local-first, fast, AI-readable board context without screenshots.",
      authority: "medium",
      staleness: "current",
      tags: ["recall", "local-first", "board"],
    },
    {
      id: "alexandria_engine",
      label: "Alexandria context admission",
      type: "memory",
      status: "active",
      summary: "D-ACCA/helper-lazy admits current authoritative evidence into compact packets.",
      authority: "high",
      staleness: "current",
      tags: ["alexandria", "d-acca", "context"],
    },
    {
      id: "briefing_primitive",
      label: "alexandria_briefing",
      type: "briefing",
      status: "proposed",
      summary: "One primitive for admitted evidence, support, rejected/stale risks, proof summary, and next action.",
      tags: ["briefing", "packet"],
    },
    {
      id: "mermaid_board",
      label: "Mermaid control board",
      type: "task",
      status: "running",
      summary: "Mermaid is the editable language; graph ops are the agent/human control API.",
      tags: ["mermaid", "control-board"],
    },
    {
      id: "executor_worker",
      label: "Separate local executor worker",
      type: "agent_run",
      status: "proposed",
      summary: "Future backend worker stages and runs agents outside the frontend with allowlists and logs.",
      tags: ["agent", "executor"],
    },
  ],
  edges: [
    { id: "recall_to_board", from: "recall_direction", to: "mermaid_board", relation: "supports", label: "informs" },
    { id: "engine_to_briefing", from: "alexandria_engine", to: "briefing_primitive", relation: "grounds", label: "grounds" },
    { id: "briefing_to_board", from: "briefing_primitive", to: "mermaid_board", relation: "supports", label: "feeds" },
    { id: "board_to_executor", from: "mermaid_board", to: "executor_worker", relation: "produces", label: "stages" },
  ],
  events: [],
});

const TYPE_CLASS = new Map([
  ["memory", "type_memory"],
  ["briefing", "type_briefing"],
  ["route_proof", "type_route"],
  ["task", "type_task"],
  ["agent_run", "type_agent"],
  ["checkpoint", "type_checkpoint"],
  ["repo", "type_repo"],
  ["decision", "type_decision"],
  ["note", "type_note"],
  ["source", "type_source"],
]);

const STATUS_CLASS = new Map([
  ["proposed", "status_proposed"],
  ["active", "status_active"],
  ["blocked", "status_blocked"],
  ["running", "status_running"],
  ["done", "status_done"],
  ["stale", "status_stale"],
  ["rejected", "status_rejected"],
]);

export function cloneDocument(doc = DEFAULT_DOCUMENT) {
  return JSON.parse(JSON.stringify(doc));
}

export function normalizeId(value, fallback = "node") {
  const text = String(value || "")
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9_]+/g, "_")
    .replace(/^_+|_+$/g, "")
    .slice(0, 72);
  return text || fallback;
}

export function uniqueId(base, existingIds, fallback = "node") {
  const normalized = normalizeId(base, fallback);
  let id = normalized;
  let suffix = 2;
  while (existingIds.has(id)) {
    id = `${normalized}_${suffix}`;
    suffix += 1;
  }
  existingIds.add(id);
  return id;
}

export function nowIso() {
  return new Date().toISOString().replace(/\.\d{3}Z$/, "Z");
}

export function stableHash(text) {
  let hash = 2166136261;
  for (let index = 0; index < String(text).length; index += 1) {
    hash ^= String(text).charCodeAt(index);
    hash = Math.imul(hash, 16777619);
  }
  return (hash >>> 0).toString(16).padStart(8, "0");
}

function asArray(value) {
  return Array.isArray(value) ? value : [];
}

function cleanString(value, fallback = "") {
  const text = String(value ?? "").replace(/\s+/g, " ").trim();
  return text || fallback;
}

function normalizeNode(raw, existingIds) {
  const label = cleanString(raw?.label, raw?.id || "Untitled");
  const id = existingIds ? uniqueId(raw?.id || label, existingIds, "node") : normalizeId(raw?.id || label, "node");
  const type = NODE_TYPES.includes(raw?.type) ? raw.type : "note";
  const status = NODE_STATUSES.includes(raw?.status) ? raw.status : "active";
  return {
    id,
    label,
    type,
    status,
    ...(raw?.summary ? { summary: String(raw.summary).trim() } : {}),
    ...(raw?.source_id ? { source_id: String(raw.source_id).trim() } : {}),
    ...(raw?.route_id ? { route_id: String(raw.route_id).trim() } : {}),
    ...(raw?.authority ? { authority: String(raw.authority).trim() } : {}),
    ...(raw?.staleness ? { staleness: String(raw.staleness).trim() } : {}),
    ...(raw?.group ? { group: normalizeId(raw.group, "group") } : {}),
    tags: asArray(raw?.tags).map((tag) => cleanString(tag)).filter(Boolean).slice(0, 24),
    metadata: raw?.metadata && typeof raw.metadata === "object" && !Array.isArray(raw.metadata) ? raw.metadata : {},
  };
}

function normalizeEdge(raw, existingIds) {
  const from = normalizeId(raw?.from, "from");
  const to = normalizeId(raw?.to, "to");
  const relation = EDGE_RELATIONS.includes(raw?.relation) ? raw.relation : "related_to";
  const idBase = raw?.id || `${from}_${relation}_${to}`;
  const id = existingIds ? uniqueId(idBase, existingIds, "edge") : normalizeId(idBase, "edge");
  return {
    id,
    from,
    to,
    relation,
    ...(raw?.label ? { label: cleanString(raw.label) } : {}),
    ...(raw?.status ? { status: cleanString(raw.status) } : {}),
    metadata: raw?.metadata && typeof raw.metadata === "object" && !Array.isArray(raw.metadata) ? raw.metadata : {},
  };
}

export function normalizeDocument(raw) {
  const fallback = cloneDocument(DEFAULT_DOCUMENT);
  const obj = raw && typeof raw === "object" ? raw : fallback;
  const nodeIds = new Set();
  const edgeIds = new Set();
  const nodes = asArray(obj.nodes).map((node) => normalizeNode(node, nodeIds));
  const knownNodeIds = new Set(nodes.map((node) => node.id));
  const edges = asArray(obj.edges)
    .map((edge) => normalizeEdge(edge, edgeIds))
    .filter((edge) => knownNodeIds.has(edge.from) && knownNodeIds.has(edge.to));
  const groups = asArray(obj.groups)
    .filter((group) => group && typeof group === "object")
    .map((group) => ({
      id: normalizeId(group.id || group.label, "group"),
      label: cleanString(group.label, group.id || "Group"),
      node_ids: asArray(group.node_ids).map((id) => normalizeId(id)).filter((id) => knownNodeIds.has(id)),
    }))
    .filter((group) => group.node_ids.length > 0);
  return {
    schema: BOARD_SCHEMA,
    id: normalizeId(obj.id || fallback.id, "board"),
    title: cleanString(obj.title, fallback.title),
    direction: ["LR", "RL", "TB", "BT", "TD"].includes(obj.direction) ? obj.direction : "LR",
    layout: obj.layout && typeof obj.layout === "object" ? { ...fallback.layout, ...obj.layout } : fallback.layout,
    permissions: obj.permissions && typeof obj.permissions === "object" ? obj.permissions : fallback.permissions,
    groups,
    nodes,
    edges,
    events: asArray(obj.events).slice(-200),
    metadata: obj.metadata && typeof obj.metadata === "object" && !Array.isArray(obj.metadata) ? obj.metadata : {},
  };
}

export function normalizeViewMode(mode) {
  const id = normalizeId(mode || "advanced", "advanced");
  const canonical = VIEW_MODE_ALIASES[id] || id;
  return VIEW_MODES.some((item) => item.id === canonical) ? canonical : "advanced";
}

export function projectBoard(rawDoc, mode = "advanced", options = {}) {
  const doc = normalizeDocument(rawDoc);
  const viewMode = normalizeViewMode(mode);
  if (viewMode === "advanced") return annotateProjection(doc, viewMode, doc.nodes.map((node) => node.id), doc.edges.map((edge) => edge.id));
  if (viewMode === "simplified") return simplifiedProjection(doc);
  if (viewMode === "packets") return subsetProjection(doc, viewMode, packetKeepIds(doc, options), {
    label: "Packet / route proof view",
    description: "Briefings, route proofs, admitted memories, and directly connected support.",
    adjacent: true,
    includeEdges: (edge) => ["grounds", "proves", "supports", "produces", "contains", "related_to"].includes(edge.relation),
  });
  if (viewMode === "agent_runs") return subsetProjection(doc, viewMode, agentKeepIds(doc, options), {
    label: "Agent run / task view",
    description: "Agent runs, checkpoints, tasks, decisions, repos, and direct execution context.",
    adjacent: true,
    includeEdges: (edge) => ["depends_on", "produces", "next", "supports", "blocks", "contains", "related_to"].includes(edge.relation),
  });
  if (viewMode === "focus") return subsetProjection(doc, viewMode, focusKeepIds(doc, options), {
    label: "Focused neighborhood",
    description: "Selected node/edge and directly connected neighbors.",
    adjacent: true,
    includeEdges: () => true,
  });
  return subsetProjection(doc, viewMode, riskKeepIds(doc, options), {
    label: "Stale / conflict view",
    description: "Stale, rejected, blocked, superseded, or conflict-bearing nodes and their context.",
    adjacent: true,
    includeEdges: (edge) => ["blocks", "supersedes", "depends_on", "related_to", "supports"].includes(edge.relation),
  });
}

function annotateProjection(doc, mode, sourceNodeIds, sourceEdgeIds) {
  return normalizeDocument({
    ...doc,
    metadata: {
      ...(doc.metadata || {}),
      projection: {
        mode,
        generated_at: nowIso(),
        source_board_id: doc.id,
        source_node_count: doc.nodes.length,
        source_edge_count: doc.edges.length,
        source_node_ids: sourceNodeIds,
        source_edge_ids: sourceEdgeIds,
      },
    },
  });
}

function simplifiedProjection(doc) {
  const groupLabelById = new Map(doc.groups.map((group) => [group.id, group.label]));
  const groupByNode = new Map();
  for (const group of doc.groups) {
    for (const nodeId of group.node_ids) groupByNode.set(nodeId, group.id);
  }
  const buckets = new Map();
  for (const node of doc.nodes) {
    const bucket = simplifiedBucket(node, groupByNode.get(node.id), groupLabelById);
    if (!buckets.has(bucket.key)) buckets.set(bucket.key, { ...bucket, members: [] });
    buckets.get(bucket.key).members.push(node);
  }
  const nodeToCluster = new Map();
  const nodes = [];
  const clusterIds = new Set();
  for (const bucket of buckets.values()) {
    const id = uniqueId(`cluster_${bucket.key}`, clusterIds, "cluster");
    const typeCounts = countBy(bucket.members, (node) => node.type || "note");
    const statusCounts = countBy(bucket.members, (node) => node.status || "active");
    const topTypes = Object.entries(typeCounts).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([key, count]) => `${key}:${count}`);
    const status = summarizedStatus(bucket.members);
    const tags = [...new Set(bucket.members.flatMap((node) => node.tags || []))].slice(0, 8);
    for (const member of bucket.members) nodeToCluster.set(member.id, id);
    nodes.push({
      id,
      label: bucket.label,
      type: bucket.type,
      status,
      summary: `${bucket.members.length} item(s). ${topTypes.join(", ")}`.slice(0, 220),
      tags: ["projection", "cluster", ...tags].slice(0, 12),
      metadata: {
        projection: "simplified",
        member_ids: bucket.members.map((node) => node.id),
        type_counts: typeCounts,
        status_counts: statusCounts,
      },
    });
  }
  const edgeBuckets = new Map();
  for (const edge of doc.edges) {
    const from = nodeToCluster.get(edge.from);
    const to = nodeToCluster.get(edge.to);
    if (!from || !to || from === to) continue;
    const key = `${from}|${to}|${edge.relation || "related_to"}`;
    const bucket = edgeBuckets.get(key) || { from, to, relation: edge.relation || "related_to", edges: [] };
    bucket.edges.push(edge);
    edgeBuckets.set(key, bucket);
  }
  const edges = [];
  const edgeIds = new Set();
  for (const bucket of edgeBuckets.values()) {
    const relation = relationPriority(bucket.edges);
    edges.push({
      id: uniqueId(`${bucket.from}_${relation}_${bucket.to}`, edgeIds, "edge"),
      from: bucket.from,
      to: bucket.to,
      relation,
      label: bucket.edges.length > 1 ? `${titleCase(relation)} (${bucket.edges.length})` : (bucket.edges[0].label || titleCase(relation)),
      metadata: { projection: "simplified", source_edge_ids: bucket.edges.map((edge) => edge.id) },
    });
  }
  return annotateProjection({
    ...doc,
    title: `${doc.title} · Simplified clusters`,
    nodes,
    edges,
    groups: [{ id: "projection_clusters", label: "Simplified Clusters", node_ids: nodes.map((node) => node.id) }],
  }, "simplified", doc.nodes.map((node) => node.id), doc.edges.map((edge) => edge.id));
}

function simplifiedBucket(node, groupId, groupLabelById) {
  if (groupId) {
    return { key: `group_${groupId}`, label: groupLabelById.get(groupId) || titleCase(groupId), type: representativeClusterType(node.type) };
  }
  if (["briefing", "route_proof"].includes(node.type)) return { key: "packets_and_proofs", label: "Packets + route proofs", type: "briefing" };
  if (["agent_run", "checkpoint"].includes(node.type)) return { key: "agent_runs", label: "Agent runs + checkpoints", type: "agent_run" };
  if (["task", "decision", "repo"].includes(node.type)) return { key: "work_and_decisions", label: "Work + decisions", type: "task" };
  if (isRiskNode(node)) return { key: "stale_conflict_risks", label: "Stale / conflict risks", type: "note" };
  const family = normalizeId(node.metadata?.source_family || "", "");
  if (family) return { key: `source_${family}`, label: `${titleCase(family)} memories`, type: "memory" };
  const tag = firstUsefulTag(node.tags || []);
  if (tag) return { key: `tag_${normalizeId(tag)}`, label: `${titleCase(tag)} cluster`, type: node.type || "note" };
  return { key: `type_${node.type || "note"}`, label: `${titleCase(node.type || "note")} items`, type: node.type || "note" };
}

function representativeClusterType(type) {
  return NODE_TYPES.includes(type) ? type : "note";
}

function firstUsefulTag(tags) {
  const ignored = new Set(["alexandria", "agent", "doc_memory", "conversation", "memory", "project", "control-board", "route-proof"]);
  return asArray(tags).find((tag) => tag && !ignored.has(String(tag).toLowerCase())) || asArray(tags)[0] || "";
}

function summarizedStatus(nodes) {
  const statuses = new Set(nodes.map((node) => node.status));
  if (statuses.has("blocked")) return "blocked";
  if (statuses.has("rejected")) return "rejected";
  if (nodes.some((node) => node.staleness === "stale") || statuses.has("stale")) return "stale";
  if (statuses.has("running")) return "running";
  if (statuses.has("proposed")) return "proposed";
  if ([...statuses].length === 1 && statuses.has("done")) return "done";
  return "active";
}

function relationPriority(edges) {
  for (const relation of ["blocks", "supersedes", "proves", "grounds", "depends_on", "supports", "produces", "contains", "next", "related_to"]) {
    if (edges.some((edge) => edge.relation === relation)) return relation;
  }
  return "related_to";
}

function countBy(items, keyFn) {
  const counts = {};
  for (const item of items) {
    const key = keyFn(item);
    counts[key] = (counts[key] || 0) + 1;
  }
  return counts;
}

function subsetProjection(doc, mode, initialKeepIds, { label, description, adjacent = true, includeEdges = () => true } = {}) {
  const keep = new Set([...initialKeepIds].filter(Boolean));
  if (adjacent) {
    for (const edge of doc.edges) {
      if (!includeEdges(edge)) continue;
      if (keep.has(edge.from) || keep.has(edge.to)) {
        keep.add(edge.from);
        keep.add(edge.to);
      }
    }
  }
  let nodes = doc.nodes.filter((node) => keep.has(node.id));
  let edges = doc.edges.filter((edge) => keep.has(edge.from) && keep.has(edge.to) && includeEdges(edge));
  if (!nodes.length) {
    nodes = [{
      id: `${mode}_empty`,
      label,
      type: "note",
      status: "proposed",
      summary: `No board items matched this projection yet. ${description || ""}`.trim(),
      tags: ["projection", mode],
      metadata: { projection: mode, empty: true },
    }];
    edges = [];
  }
  const nodeIds = new Set(nodes.map((node) => node.id));
  const groups = doc.groups
    .map((group) => ({ ...group, node_ids: group.node_ids.filter((nodeId) => nodeIds.has(nodeId)) }))
    .filter((group) => group.node_ids.length);
  groups.unshift({ id: `projection_${mode}`, label, node_ids: nodes.map((node) => node.id) });
  return annotateProjection({
    ...doc,
    title: `${doc.title} · ${label}`,
    nodes,
    edges,
    groups,
  }, mode, nodes.map((node) => node.id), edges.map((edge) => edge.id));
}

function packetKeepIds(doc, options = {}) {
  const keep = new Set(asArray(options.seedIds));
  for (const node of doc.nodes) {
    if (["briefing", "route_proof"].includes(node.type) || node.route_id || node.tags?.some((tag) => /brief|packet|route|proof/i.test(tag))) keep.add(node.id);
  }
  return keep;
}

function agentKeepIds(doc, options = {}) {
  const keep = new Set(asArray(options.seedIds));
  for (const node of doc.nodes) {
    if (["agent_run", "checkpoint", "task", "decision", "repo"].includes(node.type) || node.tags?.some((tag) => /agent|task|checkpoint|executor|worker|run/i.test(tag))) keep.add(node.id);
  }
  return keep;
}

function focusKeepIds(doc, options = {}) {
  const keep = new Set(asArray(options.seedIds).filter((id) => doc.nodes.some((node) => node.id === id)));
  const edge = doc.edges.find((item) => asArray(options.seedIds).includes(item.id));
  if (edge) {
    keep.add(edge.from);
    keep.add(edge.to);
  }
  if (!keep.size) {
    const fallback = doc.nodes.find((node) => ["running", "blocked", "proposed"].includes(node.status)) || doc.nodes[0];
    if (fallback) keep.add(fallback.id);
  }
  return keep;
}

function riskKeepIds(doc, options = {}) {
  const keep = new Set(asArray(options.seedIds));
  for (const node of doc.nodes) if (isRiskNode(node)) keep.add(node.id);
  for (const edge of doc.edges) {
    if (["blocks", "supersedes"].includes(edge.relation) || /stale|conflict|risk|reject|block/i.test(`${edge.label || ""} ${edge.status || ""}`)) {
      keep.add(edge.from);
      keep.add(edge.to);
    }
  }
  return keep;
}

function isRiskNode(node) {
  return ["blocked", "stale", "rejected"].includes(node.status)
    || node.staleness === "stale"
    || node.tags?.some((tag) => /stale|conflict|risk|reject|blocked/i.test(tag));
}

export function validateDocument(doc) {
  const errors = [];
  if (!doc || typeof doc !== "object") errors.push("document must be an object");
  if (doc?.schema !== BOARD_SCHEMA) errors.push(`schema must be ${BOARD_SCHEMA}`);
  const nodeIds = new Set();
  for (const node of asArray(doc?.nodes)) {
    if (!node.id) errors.push("node missing id");
    if (nodeIds.has(node.id)) errors.push(`duplicate node id ${node.id}`);
    nodeIds.add(node.id);
    if (!node.label) errors.push(`node ${node.id} missing label`);
  }
  const edgeIds = new Set();
  for (const edge of asArray(doc?.edges)) {
    if (!edge.id) errors.push("edge missing id");
    if (edgeIds.has(edge.id)) errors.push(`duplicate edge id ${edge.id}`);
    edgeIds.add(edge.id);
    if (!nodeIds.has(edge.from)) errors.push(`edge ${edge.id} from unknown node ${edge.from}`);
    if (!nodeIds.has(edge.to)) errors.push(`edge ${edge.id} to unknown node ${edge.to}`);
  }
  return { valid: errors.length === 0, errors };
}

function escapeMermaidLabel(value) {
  return String(value || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/\r?\n/g, "<br/>");
}

function escapeMermaidEdgeLabel(value) {
  return String(value || "")
    .replace(/\|/g, "/")
    .replace(/[\r\n]+/g, " ")
    .replace(/"/g, "'")
    .trim();
}

function metadataForSource(doc) {
  // Mermaid itself is the language, but Mermaid's parser has text-size
  // limits. Keep the embedded comment metadata as a compact semantic index;
  // the Rust harness persists the richer BoardDocument JSON beside it.
  const copy = cloneDocument(doc);
  copy.nodes = asArray(copy.nodes).map((node) => ({
    id: node.id,
    label: node.label,
    type: node.type,
    status: node.status,
    ...(node.summary ? { summary: String(node.summary).slice(0, 160) } : {}),
    ...(node.source_id ? { source_id: node.source_id } : {}),
    ...(node.route_id ? { route_id: node.route_id } : {}),
    ...(node.authority ? { authority: node.authority } : {}),
    ...(node.staleness ? { staleness: node.staleness } : {}),
    ...(node.group ? { group: node.group } : {}),
    ...(node.tags?.length ? { tags: node.tags.slice(0, 8) } : {}),
  }));
  copy.edges = asArray(copy.edges).map((edge) => ({
    id: edge.id,
    from: edge.from,
    to: edge.to,
    relation: edge.relation,
    ...(edge.label ? { label: edge.label } : {}),
  }));
  copy.events = asArray(copy.events).slice(-10);
  return copy;
}

export function documentToMermaid(rawDoc) {
  const doc = normalizeDocument(rawDoc);
  const groupsByNode = new Map();
  for (const group of doc.groups) {
    for (const nodeId of group.node_ids) groupsByNode.set(nodeId, group.id);
  }
  const groupedNodeIds = new Set(groupsByNode.keys());
  const groupById = new Map(doc.groups.map((group) => [group.id, group]));
  const lines = [];
  lines.push(`%%{init: ${JSON.stringify({
    theme: "base",
    securityLevel: "loose",
    maxTextSize: 2000000,
    flowchart: {
      curve: doc.layout?.curve || "basis",
      htmlLabels: doc.layout?.htmlLabels !== false,
      defaultRenderer: doc.layout?.renderer || "elk",
      nodeSpacing: 46,
      rankSpacing: 74,
    },
    themeVariables: {
      fontFamily: "Inter, ui-sans-serif, system-ui, sans-serif",
      primaryColor: "#f8fafc",
      primaryTextColor: "#172033",
      primaryBorderColor: "#7b8aa8",
      lineColor: "#68758f",
      clusterBkg: "#f7f4ea",
      clusterBorder: "#ddc878",
    },
  })} }%%`);
  lines.push("%% alexandria:metadata");
  const metadata = JSON.stringify(metadataForSource(doc), null, 2).split("\n");
  for (const line of metadata) lines.push(`%% ${line}`);
  lines.push("%% /alexandria:metadata");
  lines.push(`flowchart ${doc.direction === "TD" ? "TD" : doc.direction}`);
  lines.push(`  %% title: ${doc.title}`);

  for (const group of doc.groups) {
    lines.push(`  subgraph ${group.id}["${escapeMermaidLabel(group.label)}"]`);
    for (const nodeId of group.node_ids) {
      const node = doc.nodes.find((item) => item.id === nodeId);
      if (node) lines.push(`    ${node.id}["${nodeLabel(node)}"]`);
    }
    lines.push("  end");
  }
  for (const node of doc.nodes) {
    if (!groupedNodeIds.has(node.id) || !groupById.has(groupsByNode.get(node.id))) {
      lines.push(`  ${node.id}["${nodeLabel(node)}"]`);
    }
  }
  lines.push("");
  for (const edge of doc.edges) {
    const label = edge.label || edge.relation;
    const arrow = edge.relation === "blocks" ? " -.-> " : edge.relation === "supersedes" ? " ==> " : " --> ";
    lines.push(`  ${edge.from}${arrow}|${escapeMermaidEdgeLabel(label)}| ${edge.to}`);
  }
  lines.push("");
  lines.push(...classDefinitionLines());
  for (const node of doc.nodes) {
    const classes = [];
    classes.push(TYPE_CLASS.get(node.type) || "type_note");
    classes.push(STATUS_CLASS.get(node.status) || "status_active");
    if (node.staleness === "stale") classes.push("status_stale");
    if (node.authority === "high") classes.push("authority_high");
    for (const className of classes) lines.push(`  class ${node.id} ${className}`);
    lines.push(`  click ${node.id} call __ambSelectNode("${node.id}") "Select ${escapeMermaidEdgeLabel(node.label)}"`);
  }
  return `${lines.join("\n")}\n`;
}

function nodeLabel(node) {
  const badge = [node.type, node.status].filter(Boolean).join(" · ");
  const summary = node.summary ? `<br/><small>${escapeMermaidLabel(node.summary).slice(0, 120)}</small>` : "";
  return `<b>${escapeMermaidLabel(node.label)}</b><br/><small>${escapeMermaidLabel(badge)}</small>${summary}`;
}

function classDefinitionLines() {
  return [
    "  classDef type_memory fill:#e8f4ff,stroke:#337ab7,stroke-width:2px,color:#14324a",
    "  classDef type_briefing fill:#e9fbf3,stroke:#168a61,stroke-width:2px,color:#123b2c",
    "  classDef type_route fill:#fff9db,stroke:#b08d00,stroke-width:2px,color:#4b3a00",
    "  classDef type_task fill:#f4edff,stroke:#7b48b6,stroke-width:2px,color:#311953",
    "  classDef type_agent fill:#f1f5ff,stroke:#556dc8,stroke-width:2px,color:#1d2a66",
    "  classDef type_checkpoint fill:#edf7ed,stroke:#4d8f4d,stroke-width:2px,color:#193a19",
    "  classDef type_repo fill:#eef8f0,stroke:#2c7a3f,stroke-width:2px,color:#173d20",
    "  classDef type_decision fill:#fff0e8,stroke:#c76c32,stroke-width:2px,color:#55240a",
    "  classDef type_note fill:#f8fafc,stroke:#738096,stroke-width:2px,color:#1d2939",
    "  classDef type_source fill:#eff8ff,stroke:#0086c9,stroke-width:2px,color:#08344d",
    "  classDef status_proposed stroke-dasharray:5 4",
    "  classDef status_active stroke-width:3px",
    "  classDef status_running stroke:#7b48b6,stroke-width:4px",
    "  classDef status_blocked fill:#fff1f3,stroke:#d92d20,stroke-width:3px",
    "  classDef status_done fill:#ecfdf3,stroke:#039855,stroke-width:3px",
    "  classDef status_stale fill:#f2f4f7,stroke:#98a2b3,color:#667085,stroke-dasharray:2 4",
    "  classDef status_rejected fill:#fef3f2,stroke:#b42318,color:#7a271a",
    "  classDef authority_high stroke:#101828,stroke-width:4px",
  ];
}

export function parseMermaidDocument(source) {
  const text = String(source || "");
  const metadata = extractMetadata(text);
  const parsed = parseFlowchartSubset(text);
  const base = metadata
    ? normalizeDocument(metadata)
    : normalizeDocument({
      schema: BOARD_SCHEMA,
      id: "mermaid-import",
      title: "Mermaid Import",
      direction: parsed.direction || "LR",
      layout: DEFAULT_DOCUMENT.layout,
      permissions: DEFAULT_DOCUMENT.permissions,
      groups: [],
      nodes: [],
      edges: [],
      events: [],
    });
  const merged = mergeParsedFlowchart(base, parsed, { preserveMetadataLabels: Boolean(metadata) });
  return normalizeDocument(merged);
}

function extractMetadata(source) {
  const lines = String(source || "").split(/\r?\n/);
  const start = lines.findIndex((line) => line.trim() === "%% alexandria:metadata");
  if (start < 0) return null;
  const end = lines.findIndex((line, index) => index > start && line.trim() === "%% /alexandria:metadata");
  if (end < 0) return null;
  const jsonText = lines
    .slice(start + 1, end)
    .map((line) => line.replace(/^\s*%% ?/, ""))
    .join("\n");
  try {
    return JSON.parse(jsonText);
  } catch {
    return null;
  }
}

function parseFlowchartSubset(source) {
  const directionMatch = source.match(/^\s*(?:flowchart|graph)\s+(LR|RL|TB|BT|TD)\s*$/m);
  const direction = directionMatch ? directionMatch[1] : undefined;
  const nodes = [];
  const edges = [];
  const groups = [];
  const nodeIdSeen = new Set();
  const edgeIdSeen = new Set();
  let currentGroup = null;
  for (const rawLine of source.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line || line.startsWith("%%") || line.startsWith("class") || line.startsWith("click") || line.startsWith("style")) continue;
    const subgraph = line.match(/^subgraph\s+([A-Za-z][A-Za-z0-9_]*)\s*(?:\["(.+?)"\])?/);
    if (subgraph) {
      currentGroup = { id: subgraph[1], label: decodeLabel(subgraph[2] || subgraph[1]), node_ids: [] };
      groups.push(currentGroup);
      continue;
    }
    if (line === "end") {
      currentGroup = null;
      continue;
    }
    const edge = line.match(/^([A-Za-z][A-Za-z0-9_]*)\s*(-->|-.->|==>)\s*(?:\|([^|]*)\|\s*)?([A-Za-z][A-Za-z0-9_]*)/);
    if (edge) {
      const from = edge[1];
      const to = edge[4];
      const label = cleanString(edge[3] || "related_to", "related_to");
      const relation = EDGE_RELATIONS.includes(label) ? label : relationFromArrow(edge[2], label);
      edges.push(normalizeEdge({ id: `${from}_${relation}_${to}`, from, to, relation, label }, edgeIdSeen));
      continue;
    }
    const node = line.match(/^([A-Za-z][A-Za-z0-9_]*)\s*(?:\["([\s\S]+?)"\]|\[([^\]]+?)\]|\(\(([^)]+?)\)\)|\(([^)]+?)\)|\{([^}]+?)\})\s*$/);
    if (node) {
      const id = normalizeId(node[1], "node");
      const label = decodeLabel(node[2] || node[3] || node[4] || node[5] || node[6] || node[1]);
      if (!nodeIdSeen.has(id)) {
        nodeIdSeen.add(id);
        nodes.push({ id, label, type: "note", status: "active", tags: [] });
      }
      if (currentGroup && !currentGroup.node_ids.includes(id)) currentGroup.node_ids.push(id);
    }
  }
  return { direction, nodes, edges, groups: groups.filter((group) => group.node_ids.length > 0) };
}

function relationFromArrow(arrow, label) {
  if (arrow === "-.->") return "blocks";
  if (arrow === "==>") return "supersedes";
  return EDGE_RELATIONS.includes(label) ? label : "related_to";
}

function decodeLabel(value) {
  return String(value || "")
    .replace(/<br\s*\/?\s*>/gi, " ")
    .replace(/<[^>]+>/g, "")
    .replace(/&quot;/g, '"')
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&amp;/g, "&")
    .replace(/\s+/g, " ")
    .trim();
}

function mergeParsedFlowchart(base, parsed, { preserveMetadataLabels = false } = {}) {
  const doc = cloneDocument(base);
  if (parsed.direction) doc.direction = parsed.direction;
  if (parsed.nodes.length) {
    const nodeById = new Map(doc.nodes.map((node) => [node.id, node]));
    for (const parsedNode of parsed.nodes) {
      if (nodeById.has(parsedNode.id)) {
        if (!preserveMetadataLabels) {
          nodeById.get(parsedNode.id).label = parsedNode.label;
        }
      } else {
        nodeById.set(parsedNode.id, parsedNode);
      }
    }
    doc.nodes = [...nodeById.values()];
  }
  if (parsed.edges.length) doc.edges = parsed.edges;
  if (parsed.groups.length) {
    const existingById = new Map(doc.groups.map((group) => [group.id, group]));
    for (const group of parsed.groups) existingById.set(group.id, { ...existingById.get(group.id), ...group });
    doc.groups = [...existingById.values()];
  }
  return doc;
}

export function applyOps(rawDoc, rawOps, actor = "agent") {
  const doc = normalizeDocument(rawDoc);
  const ops = Array.isArray(rawOps) ? rawOps : asArray(rawOps?.ops).length ? rawOps.ops : [rawOps];
  const applied = [];
  const nodeById = new Map(doc.nodes.map((node) => [node.id, node]));
  const edgeById = new Map(doc.edges.map((edge) => [edge.id, edge]));
  const groupById = new Map(doc.groups.map((group) => [group.id, group]));

  for (const op of ops) {
    if (!op || typeof op !== "object") continue;
    const type = op.op || op.type;
    if (type === "add_node") {
      const node = normalizeNode(op.node || op, null);
      let id = node.id;
      if (nodeById.has(id)) id = uniqueId(id, new Set(nodeById.keys()), "node");
      node.id = id;
      nodeById.set(id, node);
      if (node.group) addNodeToGroup(groupById, node.group, id);
      applied.push(`added node ${id}`);
    } else if (type === "update_node" || type === "update_status") {
      const id = normalizeId(op.id || op.node_id, "node");
      const node = nodeById.get(id);
      if (!node) continue;
      const patch = op.patch && typeof op.patch === "object" ? op.patch : op;
      for (const key of ["label", "summary", "source_id", "route_id", "authority", "staleness"]) {
        if (patch[key] !== undefined) node[key] = cleanString(patch[key]);
      }
      if (patch.type && NODE_TYPES.includes(patch.type)) node.type = patch.type;
      if (patch.status && NODE_STATUSES.includes(patch.status)) node.status = patch.status;
      if (patch.tags) node.tags = asArray(patch.tags).map((tag) => cleanString(tag)).filter(Boolean);
      if (patch.group) {
        node.group = normalizeId(patch.group, "group");
        addNodeToGroup(groupById, node.group, id);
      }
      applied.push(`updated node ${id}`);
    } else if (type === "delete_node") {
      const id = normalizeId(op.id || op.node_id, "node");
      nodeById.delete(id);
      for (const [edgeId, edge] of edgeById) if (edge.from === id || edge.to === id) edgeById.delete(edgeId);
      for (const group of groupById.values()) group.node_ids = group.node_ids.filter((nodeId) => nodeId !== id);
      applied.push(`deleted node ${id}`);
    } else if (type === "add_edge") {
      const edge = normalizeEdge(op.edge || op, null);
      if (!nodeById.has(edge.from) || !nodeById.has(edge.to)) continue;
      let id = edge.id;
      if (edgeById.has(id)) id = uniqueId(id, new Set(edgeById.keys()), "edge");
      edge.id = id;
      edgeById.set(id, edge);
      applied.push(`added edge ${id}`);
    } else if (type === "update_edge") {
      const id = normalizeId(op.id || op.edge_id, "edge");
      const edge = edgeById.get(id);
      if (!edge) continue;
      const patch = op.patch && typeof op.patch === "object" ? op.patch : op;
      if (patch.label !== undefined) edge.label = cleanString(patch.label);
      if (patch.relation && EDGE_RELATIONS.includes(patch.relation)) edge.relation = patch.relation;
      if (patch.status !== undefined) edge.status = cleanString(patch.status);
      applied.push(`updated edge ${id}`);
    } else if (type === "delete_edge") {
      const id = normalizeId(op.id || op.edge_id, "edge");
      edgeById.delete(id);
      applied.push(`deleted edge ${id}`);
    } else if (type === "set_direction") {
      if (["LR", "RL", "TB", "BT", "TD"].includes(op.direction)) {
        doc.direction = op.direction;
        applied.push(`set direction ${op.direction}`);
      }
    } else if (type === "update_board" || type === "set_title") {
      const patch = op.patch && typeof op.patch === "object" ? op.patch : op;
      if (patch.title !== undefined) doc.title = cleanString(patch.title, doc.title);
      if (["LR", "RL", "TB", "BT", "TD"].includes(patch.direction)) doc.direction = patch.direction;
      if (patch.layout && typeof patch.layout === "object" && !Array.isArray(patch.layout)) doc.layout = { ...(doc.layout || {}), ...patch.layout };
      applied.push("updated board settings");
    } else if (type === "add_group") {
      const id = normalizeId(op.id || op.group?.id || op.label, "group");
      const label = cleanString(op.label || op.group?.label, id);
      const node_ids = asArray(op.node_ids || op.group?.node_ids).map((nodeId) => normalizeId(nodeId)).filter((nodeId) => nodeById.has(nodeId));
      groupById.set(id, { id, label, node_ids });
      applied.push(`added group ${id}`);
    }
  }

  doc.nodes = [...nodeById.values()];
  doc.edges = [...edgeById.values()].filter((edge) => nodeById.has(edge.from) && nodeById.has(edge.to));
  doc.groups = [...groupById.values()].filter((group) => group.node_ids.some((id) => nodeById.has(id)));
  if (applied.length) {
    doc.events = [
      ...asArray(doc.events),
      {
        id: `event_${stableHash(`${actor}:${applied.join("|")}:${nowIso()}`)}`,
        at: nowIso(),
        actor,
        action: "apply_ops",
        summary: applied.join("; "),
      },
    ].slice(-200);
  }
  return normalizeDocument(doc);
}

function addNodeToGroup(groupById, groupId, nodeId) {
  const id = normalizeId(groupId, "group");
  const group = groupById.get(id) || { id, label: titleCase(id), node_ids: [] };
  if (!group.node_ids.includes(nodeId)) group.node_ids.push(nodeId);
  groupById.set(id, group);
}

export function titleCase(value) {
  return String(value || "")
    .replace(/[_-]+/g, " ")
    .replace(/\b\w/g, (char) => char.toUpperCase());
}

export function memoryToNode(memory) {
  const id = normalizeId(memory.id || memory.source_id || memory.title, "memory");
  const label = cleanString(
    memory.aliases?.[0] || memory.title || memory.id || memory.text_preview || memory.text,
    id
  ).slice(0, 80);
  const summary = cleanString(memory.text_preview || memory.text || memory.summary || "").slice(0, 220);
  return {
    id,
    label,
    type: "memory",
    status: memory.staleness === "stale" ? "stale" : "active",
    summary,
    source_id: memory.id,
    authority: memory.authority || "medium",
    staleness: memory.staleness || "unknown",
    tags: asArray(memory.tags).slice(0, 10),
    metadata: {
      source_family: memory.source_family,
      safety_label: memory.safety_label,
      provenance: memory.provenance || {},
    },
  };
}

export function buildImportOpsFromMemories(memories, group = "alexandria_memory") {
  const ops = [{ op: "add_group", id: group, label: "Alexandria Memory", node_ids: [] }];
  for (const memory of asArray(memories)) {
    const node = memoryToNode(memory);
    node.group = group;
    ops.push({ op: "add_node", node });
  }
  return ops;
}
