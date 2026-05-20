import fs from "node:fs/promises";
import path from "node:path";
import {
  documentToMermaid,
  normalizeDocument,
  normalizeId,
  stableHash,
} from "../alexandria_mermaid_board/board-model.js";

const DEFAULT_ALEXANDRIA_API = process.env.ALEXANDRIA_HOOK_API || "http://127.0.0.1:8767";
const DEFAULT_BOARD_API = process.env.ALEXANDRIA_MERMAID_BOARD_API || "http://127.0.0.1:8791";
const DEFAULT_ENGINE_ROOT = process.env.ALEXANDRIA_ENGINE_ROOT || "C:/ivy-data/alexandria/engine";
const ROUTES_DIR = path.join(DEFAULT_ENGINE_ROOT, "routes");

function argValue(name, fallback) {
  const index = process.argv.indexOf(name);
  return index >= 0 ? process.argv[index + 1] : fallback;
}

const alexandriaApi = argValue("--alexandria-api", DEFAULT_ALEXANDRIA_API).replace(/\/+$/, "");
const boardApi = argValue("--board-api", DEFAULT_BOARD_API).replace(/\/+$/, "");
const engineRoot = argValue("--engine-root", DEFAULT_ENGINE_ROOT);
const routesDir = argValue("--routes-dir", ROUTES_DIR);

function truncate(value, limit = 180) {
  const text = String(value || "").replace(/\s+/g, " ").trim();
  return text.length > limit ? `${text.slice(0, limit - 1)}…` : text;
}

function titleFromMemory(memory) {
  const alias = Array.isArray(memory.aliases) && memory.aliases.length ? memory.aliases[0] : "";
  const text = memory.text_preview || memory.text || memory.id;
  const first = String(text || "").split(/[\r\n.:]/).find(Boolean) || text;
  return truncate(alias || first || memory.id, 58);
}

function memoryNode(memory) {
  return {
    id: normalizeId(memory.id, "memory"),
    label: titleFromMemory(memory),
    type: "memory",
    status: memory.staleness === "stale" || memory.authority === "decoy" ? "stale" : "active",
    source_id: memory.id,
    authority: memory.authority || "unknown",
    staleness: memory.staleness || "unknown",
    summary: truncate(memory.text_preview || memory.text || memory.source_family || "", 220),
    tags: (memory.tags || []).slice(0, 14),
    group: groupIdForFamily(memory.source_family || "memory"),
    metadata: {
      kind: "alexandria_memory",
      source_family: memory.source_family,
      safety_label: memory.safety_label,
      exposure_policy: memory.exposure_policy,
      provenance: memory.provenance || {},
    },
  };
}

function groupIdForFamily(family) {
  return `family_${normalizeId(family || "memory", "memory")}`;
}

function routeShort(routeId) {
  return String(routeId || "route").replace(/^route_/, "r_").slice(-12);
}

function selectedIdsFromRoute(route) {
  if (Array.isArray(route.selected_ids)) return route.selected_ids;
  if (Array.isArray(route.route_proof?.selected_ids)) return route.route_proof.selected_ids;
  if (Array.isArray(route.route_proof?.selected_evidence)) {
    return route.route_proof.selected_evidence.map((item) => item.id).filter(Boolean);
  }
  return [];
}

function routeQuery(route) {
  return route.packet?.query || route.route_proof?.query || route.query || route.route_summary?.query || route.route_id;
}

function routeDecision(route) {
  return route.decision || route.route_proof?.decision || route.route_summary?.decision || "route";
}

function routeNodes(route) {
  const routeId = route.route_id || route.route_proof?.route_id || route.packet?.route_id || `route_${stableHash(JSON.stringify(route)).slice(0, 10)}`;
  const packetId = `packet_${normalizeId(routeId, "route")}`;
  const proofId = `proof_${normalizeId(routeId, "route")}`;
  const selected = selectedIdsFromRoute(route);
  return {
    packet: {
      id: packetId,
      label: `Packet ${routeShort(routeId)}`,
      type: "briefing",
      status: selected.length ? "active" : "proposed",
      route_id: routeId,
      summary: truncate(routeQuery(route), 220),
      tags: ["alexandria", "packet", route.strategy || "strategy"],
      group: "packets",
      metadata: {
        kind: "route_packet",
        decision: routeDecision(route),
        strategy: route.strategy,
        selected_ids: selected,
        latency_ms: route.latency_ms,
        artifact_errors: route.artifact_errors || [],
      },
    },
    proof: {
      id: proofId,
      label: `Proof ${routeShort(routeId)}`,
      type: "route_proof",
      status: route.artifact_errors?.length ? "blocked" : "active",
      route_id: routeId,
      summary: truncate(`${routeDecision(route)} · ${selected.length} selected · ${(route.latency_ms ?? route.route_proof?.latency_ms ?? 0)} ms`, 180),
      tags: ["alexandria", "route-proof", route.strategy || "strategy"],
      group: "route_proofs",
      metadata: {
        kind: "route_proof",
        proof_version: route.route_proof?.proof_version || route.route_summary?.proof_version,
        selected_ids: selected,
        rejected_count: route.route_proof?.rejected_evidence?.length || route.route_proof?.intent_guard_rejections?.length || 0,
      },
    },
  };
}

function graphAgentNode(run) {
  return {
    id: normalizeId(run.id, "agent_run"),
    label: truncate(run.goal || run.id, 58),
    type: "agent_run",
    status: run.status || "proposed",
    route_id: run.context_packet_id || "",
    summary: truncate(run.current_step || run.goal || "Agent run", 180),
    tags: ["alexandria", "agent_run", run.agent_type || "agent"],
    group: "graph_agent_runs",
    metadata: { kind: "graph_agent_run", ...run },
  };
}

function graphCheckpointNode(checkpoint) {
  return {
    id: normalizeId(checkpoint.id, "checkpoint"),
    label: truncate(checkpoint.conversation_title || checkpoint.id, 58),
    type: "checkpoint",
    status: "active",
    route_id: checkpoint.linked_briefing_id || "",
    summary: truncate(checkpoint.durable_summary || checkpoint.last_known_state || checkpoint.continuation_prompt || "Checkpoint", 180),
    tags: ["alexandria", "checkpoint", checkpoint.provider || "chat"],
    group: "graph_checkpoints",
    metadata: { kind: "graph_checkpoint", ...checkpoint },
  };
}

function graphSourceNode(source) {
  return {
    id: normalizeId(source.id, "source"),
    label: truncate(source.title || source.source_uri || source.id, 58),
    type: source.type?.includes("repo") ? "repo" : "source",
    status: "active",
    source_id: source.source_uri || source.id,
    summary: truncate(source.summary || source.source_uri || "Source object", 180),
    tags: ["alexandria", "source", source.type || "source"],
    group: "graph_sources",
    metadata: { kind: "graph_source_object", ...source },
  };
}

function addEdge(edges, from, to, relation = "related_to", label = relation, idBase = "") {
  const edge = {
    id: normalizeId(idBase || `${from}_${relation}_${to}`, "edge"),
    from: normalizeId(from, "from"),
    to: normalizeId(to, "to"),
    relation,
    label,
  };
  if (edge.from !== edge.to) edges.set(edge.id, edge);
}

async function jsonFetch(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: ${response.status} ${response.statusText}`);
  return response.json();
}

async function readRoutes() {
  let entries = [];
  try {
    entries = await fs.readdir(routesDir, { withFileTypes: true });
  } catch {
    return [];
  }
  const files = entries.filter((entry) => entry.isFile() && entry.name.endsWith(".json")).map((entry) => path.join(routesDir, entry.name)).sort();
  const routes = [];
  for (const file of files) {
    try {
      routes.push(JSON.parse(await fs.readFile(file, "utf8")));
    } catch (error) {
      console.warn(`Skipped route ${file}: ${error.message}`);
    }
  }
  return routes;
}

function tagHubs(memories, max = 18) {
  const counts = new Map();
  for (const memory of memories) {
    for (const tag of memory.tags || []) {
      const key = normalizeId(tag, "tag");
      if (!key || key.length < 3 || key.startsWith("agent_")) continue;
      counts.set(key, { tag, count: (counts.get(key)?.count || 0) + 1 });
    }
  }
  return [...counts.entries()]
    .filter(([, value]) => value.count >= 3)
    .sort((a, b) => b[1].count - a[1].count || a[0].localeCompare(b[0]))
    .slice(0, max)
    .map(([id, value]) => ({ id: `tag_${id}`, label: `#${value.tag}`, count: value.count }));
}

async function main() {
  const [memoriesResponse, graph] = await Promise.all([
    jsonFetch(`${alexandriaApi}/memories?limit=500&offset=0&include_text=false`),
    jsonFetch(`${alexandriaApi}/graph?project=all`).catch(() => ({})),
  ]);
  const memories = memoriesResponse.items || [];
  const routes = await readRoutes();
  const nodes = [];
  const edges = new Map();
  const groups = [];

  nodes.push(
    {
      id: "alexandria_engine",
      label: "Alexandria engine",
      type: "memory",
      status: "active",
      summary: `${memories.length} memories, ${routes.length} packets/routes, ${(graph.edges || []).length} graph edge(s).`,
      tags: ["alexandria", "engine"],
      group: "core",
      metadata: { kind: "root", alexandriaApi, engineRoot },
    },
    { id: "memory_corpus", label: "Memory corpus", type: "source", status: "active", summary: `${memories.length} stored memories`, tags: ["memory"], group: "core" },
    { id: "packet_archive", label: "Packet archive", type: "briefing", status: "active", summary: `${routes.length} stored packets / route proofs`, tags: ["packet"], group: "core" },
    { id: "neuron_graph_state", label: "Neuron graph state", type: "source", status: "active", summary: `${(graph.agent_runs || []).length} agent runs, ${(graph.checkpoints || []).length} checkpoints`, tags: ["graph"], group: "core" },
  );

  groups.push(
    { id: "core", label: "Alexandria Core", node_ids: ["alexandria_engine", "memory_corpus", "packet_archive", "neuron_graph_state"] },
    { id: "packets", label: "Packets", node_ids: [] },
    { id: "route_proofs", label: "Route Proofs", node_ids: [] },
    { id: "graph_agent_runs", label: "Agent Runs", node_ids: [] },
    { id: "graph_checkpoints", label: "Checkpoints", node_ids: [] },
    { id: "graph_sources", label: "Source Objects", node_ids: [] },
  );

  const memoryNodes = memories.map(memoryNode);
  nodes.push(...memoryNodes);
  const familyGroups = new Map();
  for (const memory of memories) {
    const family = memory.source_family || "memory";
    const id = groupIdForFamily(family);
    if (!familyGroups.has(id)) familyGroups.set(id, { id, label: `Memory: ${family}`, node_ids: [] });
    familyGroups.get(id).node_ids.push(normalizeId(memory.id, "memory"));
  }
  groups.push(...familyGroups.values());
  for (const group of familyGroups.values()) {
    const representative = group.node_ids[0];
    if (representative) addEdge(edges, "memory_corpus", representative, "contains", group.label, `corpus_family_${group.id}`);
  }

  for (const route of routes) {
    const { packet, proof } = routeNodes(route);
    nodes.push(packet, proof);
    groups.find((group) => group.id === "packets").node_ids.push(packet.id);
    groups.find((group) => group.id === "route_proofs").node_ids.push(proof.id);
    addEdge(edges, "packet_archive", packet.id, "contains", "packet", `archive_${packet.id}`);
    addEdge(edges, proof.id, packet.id, "proves", "proves", `${proof.id}_proves_${packet.id}`);
    for (const selectedId of selectedIdsFromRoute(route)) {
      const memId = normalizeId(selectedId, "memory");
      if (memoryNodes.some((node) => node.id === memId)) {
        addEdge(edges, memId, packet.id, "grounds", "admitted", `${memId}_grounds_${packet.id}`);
      }
    }
  }

  for (const run of graph.agent_runs || []) {
    const node = graphAgentNode(run);
    nodes.push(node);
    groups.find((group) => group.id === "graph_agent_runs").node_ids.push(node.id);
    addEdge(edges, "neuron_graph_state", node.id, "contains", "agent", `graph_${node.id}`);
    if (run.context_packet_id) addEdge(edges, `packet_${normalizeId(run.context_packet_id, "route")}`, node.id, "supports", "context", `packet_to_${node.id}`);
    for (const parent of run.parent_neuron_ids || []) addEdge(edges, parent, node.id, "produces", "agent run", `${parent}_produces_${node.id}`);
  }

  for (const checkpoint of graph.checkpoints || []) {
    const node = graphCheckpointNode(checkpoint);
    nodes.push(node);
    groups.find((group) => group.id === "graph_checkpoints").node_ids.push(node.id);
    addEdge(edges, "neuron_graph_state", node.id, "contains", "checkpoint", `graph_${node.id}`);
    for (const parent of checkpoint.parent_neuron_ids || []) addEdge(edges, parent, node.id, "produces", "checkpoint", `${parent}_checkpoint_${node.id}`);
  }

  for (const source of graph.source_objects || []) {
    const node = graphSourceNode(source);
    nodes.push(node);
    groups.find((group) => group.id === "graph_sources").node_ids.push(node.id);
    addEdge(edges, "neuron_graph_state", node.id, "contains", "source", `graph_${node.id}`);
  }

  for (const edge of graph.edges || []) {
    addEdge(edges, edge.from, edge.to, edge.relation || "related_to", edge.relation || "manual", edge.id || "graph_edge");
  }

  addEdge(edges, "alexandria_engine", "memory_corpus", "contains", "stores");
  addEdge(edges, "alexandria_engine", "packet_archive", "produces", "routes");
  addEdge(edges, "alexandria_engine", "neuron_graph_state", "contains", "graph");

  const nodeIds = new Set(nodes.map((node) => normalizeId(node.id, "node")));
  const filteredEdges = [...edges.values()].filter((edge) => nodeIds.has(edge.from) && nodeIds.has(edge.to));
  const normalizedGroups = groups
    .map((group) => ({ ...group, node_ids: [...new Set((group.node_ids || []).map((id) => normalizeId(id, "node")).filter((id) => nodeIds.has(id)))] }))
    .filter((group) => group.node_ids.length > 0);

  const document = normalizeDocument({
    schema: "alexandria-mermaid-board-v0",
    id: "alexandria-all-memory-packet-board",
    title: "Alexandria All Memories / Neurons / Packets",
    direction: "LR",
    layout: { renderer: "elk", curve: "basis", htmlLabels: true },
    permissions: {
      agent_can: ["add_node", "add_edge", "update_node", "update_status", "propose_ops"],
      human_required: ["delete_node", "delete_edge", "mark_memory_stale", "start_executor"],
    },
    groups: normalizedGroups,
    nodes,
    edges: filteredEdges,
    events: [{
      id: `event_${Date.now()}`,
      at: new Date().toISOString().replace(/\.\d{3}Z$/, "Z"),
      actor: "build_alexandria_mermaid_board",
      action: "snapshot",
      summary: `Imported ${memories.length} memories, ${routes.length} route packets, ${(graph.edges || []).length} graph edges, ${(graph.agent_runs || []).length} agent runs, ${(graph.checkpoints || []).length} checkpoints.`,
    }],
  });
  const source = documentToMermaid(document);
  await fs.mkdir("out/alexandria_mermaid_board", { recursive: true });
  await fs.writeFile("out/alexandria_mermaid_board/alexandria_all_board.json", JSON.stringify(document, null, 2), "utf8");
  await fs.writeFile("out/alexandria_mermaid_board/alexandria_all_board.mmd", source, "utf8");

  const saveResponse = await fetch(`${boardApi}/api/board`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ source, document, generated_at: new Date().toISOString(), source_counts: { memories: memories.length, routes: routes.length, graph_edges: (graph.edges || []).length } }),
  });
  if (!saveResponse.ok) throw new Error(`save board failed: ${saveResponse.status} ${await saveResponse.text()}`);
  const saved = await saveResponse.json();
  console.log(JSON.stringify({
    saved: true,
    boardApi,
    alexandriaApi,
    memories: memories.length,
    route_packets: routes.length,
    graph_edges: (graph.edges || []).length,
    agent_runs: (graph.agent_runs || []).length,
    checkpoints: (graph.checkpoints || []).length,
    nodes: document.nodes.length,
    edges: document.edges.length,
    groups: document.groups.length,
    artifacts: ["out/alexandria_mermaid_board/alexandria_all_board.json", "out/alexandria_mermaid_board/alexandria_all_board.mmd"],
    backend: saved,
  }, null, 2));
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
