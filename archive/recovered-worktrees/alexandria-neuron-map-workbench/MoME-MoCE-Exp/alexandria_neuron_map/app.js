import { createAlexandriaHooks, DEFAULT_API_BASE, normalizeApiBase } from "./hooks.js";

const STORAGE_KEYS = {
  apiBase: "alexandria_neuron_map_api",
  layout: "alexandria_neuron_map_layout_v2",
  edges: "alexandria_neuron_map_edges_v2",
  filters: "alexandria_neuron_map_filters_v1",
};

const DEFAULT_CONFIG = {
  worktree: "C:\\ivy-worktrees\\alexandria-neuron-map-workbench",
  runtimeDataRoot: "C:\\ivy-data\\alexandria",
  timeZone: "Asia/Kolkata",
};

const CANVAS = {
  width: 1200,
  height: 780,
  margin: 180,
  minViewWidth: 260,
  maxViewWidth: 1680,
};

const TYPE_ORDER = [
  "briefing",
  "route_proof",
  "decision",
  "agent_run",
  "checkpoint",
  "repo",
  "issue",
  "code",
  "image",
  "link",
  "idea",
  "memory",
];

const TYPE_STYLE = {
  briefing: { color: "#007f73", label: "briefing" },
  route_proof: { color: "#5a5f00", label: "route" },
  decision: { color: "#a63d00", label: "decision" },
  agent_run: { color: "#7a3fb0", label: "agent" },
  checkpoint: { color: "#4169a8", label: "checkpoint" },
  repo: { color: "#2f6d39", label: "repo" },
  issue: { color: "#b7435a", label: "issue" },
  code: { color: "#335c67", label: "code" },
  image: { color: "#9b5f00", label: "media" },
  link: { color: "#006da8", label: "link" },
  idea: { color: "#8a5a00", label: "idea" },
  memory: { color: "#4f5b62", label: "memory" },
};

const state = {
  apiBase: DEFAULT_API_BASE,
  hooks: createAlexandriaHooks(DEFAULT_API_BASE),
  health: null,
  hookDiscovery: null,
  memories: [],
  graph: null,
  projects: [],
  agentRuns: [],
  checkpoints: [],
  sourceObjects: [],
  neurons: [],
  edges: [],
  manualEdges: loadJson(STORAGE_KEYS.edges, []),
  layout: loadJson(STORAGE_KEYS.layout, {}),
  filters: loadJson(STORAGE_KEYS.filters, { types: TYPE_ORDER, project: "alexandria" }),
  selectedIds: new Set(),
  selectedId: "",
  packet: null,
  proof: null,
  supporting: [],
  candidate: null,
  searchResultIds: new Set(),
  drag: null,
  suppressNextClick: false,
  view: { x: 0, y: 0, width: CANVAS.width, height: CANVAS.height },
  config: { ...DEFAULT_CONFIG },
};

const els = {};

document.addEventListener("DOMContentLoaded", () => {
  bindElements();
  bindEvents();
  const params = new URLSearchParams(window.location.search);
  state.config = readConfig(params);
  state.apiBase = normalizeApiBase(params.get("api") || localStorage.getItem(STORAGE_KEYS.apiBase) || DEFAULT_API_BASE);
  state.hooks = createAlexandriaHooks(state.apiBase);
  els.apiBaseInput.value = state.apiBase;
  renderFilters();
  refreshAll();
  exposePortableHooks();
});

function bindElements() {
  [
    "statusDot",
    "statusText",
    "apiBaseInput",
    "saveApiButton",
    "refreshButton",
    "memoryTotal",
    "projectFilter",
    "newProjectName",
    "createProjectButton",
    "searchInput",
    "searchButton",
    "typeFilters",
    "dropZone",
    "inboxText",
    "classifyButton",
    "admitButton",
    "inboxStatus",
    "candidatePreview",
    "selectionCount",
    "edgeRelation",
    "linkButton",
    "unlinkButton",
    "selectNeighborsButton",
    "copyGraphButton",
    "edgeList",
    "mapTitle",
    "mapSubtitle",
    "zoomOutButton",
    "zoomLabel",
    "zoomInButton",
    "actualSizeButton",
    "fitButton",
    "focusSelectionButton",
    "saveLayoutButton",
    "clearLayoutButton",
    "mapSvg",
    "minimapSvg",
    "edgesLayer",
    "nodesLayer",
    "selectedType",
    "selectedTitle",
    "selectedSummary",
    "selectedMeta",
    "tagList",
    "provenanceBox",
    "routeIdLabel",
    "briefingQuery",
    "briefingButton",
    "copyBriefingButton",
    "briefingOutput",
    "feedbackRating",
    "feedbackButton",
    "routeProofBox",
    "agentMode",
    "agentTemplate",
    "agentProviderSelect",
    "agentPromptButton",
    "copyAgentPromptButton",
    "startAgentButton",
    "pauseAgentButton",
    "completeAgentButton",
    "agentPrompt",
    "agentRunsList",
    "checkpointCount",
    "checkpointButton",
    "resumePacketButton",
    "resumePacket",
    "checkpointList",
    "logEntries",
  ].forEach((id) => {
    els[id] = document.getElementById(id);
  });
}

function bindEvents() {
  els.saveApiButton.addEventListener("click", () => {
    setApiBase(els.apiBaseInput.value);
    refreshAll();
  });
  els.refreshButton.addEventListener("click", refreshAll);
  els.createProjectButton.addEventListener("click", createProject);
  els.searchButton.addEventListener("click", searchAndFocus);
  els.searchInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      searchAndFocus();
    }
  });
  els.projectFilter.addEventListener("change", () => {
    state.filters.project = els.projectFilter.value;
    persistFilters();
    rebuildProjection();
  });
  els.classifyButton.addEventListener("click", classifyInbox);
  els.admitButton.addEventListener("click", admitCandidate);
  els.linkButton.addEventListener("click", linkSelected);
  els.unlinkButton.addEventListener("click", unlinkSelected);
  els.selectNeighborsButton.addEventListener("click", selectNeighbors);
  els.copyGraphButton.addEventListener("click", copyGraphJson);
  els.zoomOutButton.addEventListener("click", () => zoomAtCenter(1.22));
  els.zoomInButton.addEventListener("click", () => zoomAtCenter(0.82));
  els.actualSizeButton.addEventListener("click", resetView);
  els.fitButton.addEventListener("click", fitView);
  els.focusSelectionButton.addEventListener("click", focusSelection);
  els.saveLayoutButton.addEventListener("click", saveLayout);
  els.clearLayoutButton.addEventListener("click", resetLayout);
  els.briefingButton.addEventListener("click", generateBriefing);
  els.copyBriefingButton.addEventListener("click", copyBriefing);
  els.feedbackButton.addEventListener("click", submitFeedback);
  els.agentPromptButton.addEventListener("click", prepareAgentPrompt);
  els.copyAgentPromptButton.addEventListener("click", () => copyText(els.agentPrompt.value, "Copied agent prompt."));
  els.startAgentButton.addEventListener("click", startAgentRun);
  els.pauseAgentButton.addEventListener("click", () => updateLatestAgentRun("paused"));
  els.completeAgentButton.addEventListener("click", () => updateLatestAgentRun("complete"));
  els.checkpointButton.addEventListener("click", createCheckpoint);
  els.resumePacketButton.addEventListener("click", generateResumePacket);

  els.dropZone.addEventListener("dragover", (event) => {
    event.preventDefault();
    els.dropZone.classList.add("dragging");
  });
  els.dropZone.addEventListener("dragleave", () => els.dropZone.classList.remove("dragging"));
  els.dropZone.addEventListener("drop", handleDrop);

  els.mapSvg.addEventListener("pointermove", onPointerMove);
  els.mapSvg.addEventListener("pointerup", onPointerUp);
  els.mapSvg.addEventListener("pointerleave", onPointerUp);
  els.mapSvg.addEventListener("pointerdown", onCanvasPointerDown);
  els.mapSvg.addEventListener("dblclick", (event) => {
    event.preventDefault();
    zoomBy(0.68, svgPoint(event));
  });
  els.mapSvg.addEventListener("wheel", onWheelZoom, { passive: false });
  document.addEventListener("keydown", onKeyDown);
}

function setApiBase(value) {
  state.apiBase = normalizeApiBase(value || DEFAULT_API_BASE);
  state.hooks = createAlexandriaHooks(state.apiBase);
  els.apiBaseInput.value = state.apiBase;
  localStorage.setItem(STORAGE_KEYS.apiBase, state.apiBase);
  log(`API base set to ${state.apiBase}`);
}

function currentProjectId() {
  return state.filters.project === "all" ? "alexandria" : (state.filters.project || "alexandria");
}

async function createProject() {
  const name = els.newProjectName.value.trim();
  if (!name) {
    log("Project name is empty.");
    return;
  }
  const id = slugify(name);
  return withBusy(async () => {
    const response = await state.hooks.updateGraph({
      project: id,
      project_name: name,
      projects: [{ id, name, current_state: "Created from neuron map." }],
    });
    applyGraphState(response.graph);
    state.filters.project = id;
    persistFilters();
    els.newProjectName.value = "";
    log(`Created project ${name}.`);
    rebuildProjection();
  }, "Create project failed");
}

async function refreshAll() {
  return withBusy(async () => {
    const [health, hookDiscovery, memoryResponse, graphResponse] = await Promise.all([
      state.hooks.health(),
      state.hooks.hooks(),
      state.hooks.listMemories({ limit: 300, includeText: true }),
      state.hooks.graphState({ project: currentProjectId() }).catch((error) => {
        log(`Graph store unavailable, using browser fallback: ${error.message}`);
        return null;
      }),
    ]);
    state.health = health;
    state.hookDiscovery = hookDiscovery;
    state.memories = Array.isArray(memoryResponse.items) ? memoryResponse.items : [];
    applyGraphState(graphResponse);
    setOnline(true, `${health.memory_count} memories - ${health.candidate_backend || "indexed"}`);
    log(`Loaded ${state.memories.length} memory records.`);
    rebuildProjection();
  }, "Refresh failed");
}

function applyGraphState(graph) {
  state.graph = graph;
  state.projects = Array.isArray(graph?.projects) ? graph.projects : defaultProjectsFromMemories();
  state.manualEdges = Array.isArray(graph?.edges) ? graph.edges : loadJson(STORAGE_KEYS.edges, []);
  state.agentRuns = Array.isArray(graph?.agent_runs) ? graph.agent_runs : [];
  state.checkpoints = Array.isArray(graph?.checkpoints) ? graph.checkpoints : [];
  state.sourceObjects = Array.isArray(graph?.source_objects) ? graph.source_objects : [];
  if (graph?.layouts && typeof graph.layouts === "object") {
    state.layout = graph.layouts[currentProjectId()] && !Number.isFinite(graph.layouts[currentProjectId()]?.x)
      ? graph.layouts[currentProjectId()]
      : graph.layouts;
  }
  renderProjects();
}

function defaultProjectsFromMemories() {
  const projects = new Map([["alexandria", { id: "alexandria", name: "Alexandria" }]]);
  for (const memory of state.memories) {
    for (const tag of memory.tags || []) {
      const value = String(tag || "").toLowerCase();
      if (["alexandria", "ivy", "acca", "polarkv", "signal", "recall", "bread"].includes(value)) {
        projects.set(value, { id: value, name: titleCase(value) });
      }
    }
  }
  return [...projects.values()];
}

function renderProjects() {
  const current = state.filters.project || "alexandria";
  const options = [
    ...state.projects.map((project) => ({ value: project.id, label: project.name || project.id })),
    { value: "all", label: "All projects" },
  ];
  const seen = new Set();
  els.projectFilter.replaceChildren(...options.filter((option) => {
    if (seen.has(option.value)) return false;
    seen.add(option.value);
    return true;
  }).map((option) => {
    const node = document.createElement("option");
    node.value = option.value;
    node.textContent = option.label;
    node.selected = option.value === current;
    return node;
  }));
}

function rebuildProjection() {
  const visibleMemories = filterMemories(state.memories);
  state.neurons = projectItemsToNeurons(visibleMemories);
  state.edges = buildEdges(state.neurons, state.manualEdges);
  els.memoryTotal.textContent = String(state.neurons.length);
  els.projectFilter.value = state.filters.project || "alexandria";
  renderMap();
  fitView();
  renderSelection();
  renderBriefing();
  renderEdgeList();
  renderAgentRuns();
  renderCheckpointList();
}

function readConfig(params) {
  return {
    worktree: params.get("worktree") || DEFAULT_CONFIG.worktree,
    runtimeDataRoot: params.get("runtime") || DEFAULT_CONFIG.runtimeDataRoot,
    timeZone: params.get("tz") || DEFAULT_CONFIG.timeZone,
  };
}

function filterMemories(memories) {
  const project = state.filters.project || "alexandria";
  const types = new Set(state.filters.types || TYPE_ORDER);
  return memories.filter((memory) => {
    const neuron = memoryToNeuron(memory);
    if (!types.has(neuron.type)) {
      return false;
    }
    if (project === "all") {
      return true;
    }
    const tags = new Set((memory.tags || []).map((tag) => String(tag).toLowerCase()));
    const provenanceProject = String(memory.provenance?.project || memory.project || "").toLowerCase();
    return tags.has(project) || provenanceProject === project || String(memory.id || "").toLowerCase().includes(project);
  });
}

function memoryToNeuron(memory, index = 0) {
  const tags = (memory.tags || []).map((tag) => String(tag).toLowerCase());
  const text = memory.text || memory.text_preview || "";
  const type = classifyNeuronType(memory, tags, text);
  const title = makeTitle(memory, text);
  const saved = state.layout[memory.id] || {};
  const fallback = defaultPosition(type, index, memory.id);
  return {
    id: memory.id,
    type,
    title,
    summary: summarize(text || memory.text_preview || title),
    text,
    sourceFamily: memory.source_family || "unknown",
    authority: memory.authority || "unknown",
    staleness: memory.staleness || "unknown",
    safetyLabel: memory.safety_label || "normal",
    createdAt: memory.created_at || "",
    tags,
    aliases: memory.aliases || [],
    provenance: memory.provenance || {},
    x: Number.isFinite(saved.x) ? saved.x : fallback.x,
    y: Number.isFinite(saved.y) ? saved.y : fallback.y,
  };
}

function projectItemsToNeurons(memories) {
  const graphItems = [
    ...state.agentRuns.map(agentRunToNeuron),
    ...state.checkpoints.map(checkpointToNeuron),
    ...state.sourceObjects.map(sourceObjectToNeuron),
  ].filter(Boolean);
  const neurons = [...memories.map(memoryToNeuron), ...graphItems];
  applyDefaultLayout(neurons);
  return neurons;
}

function agentRunToNeuron(run) {
  if (!projectMatches(run.project_id)) return null;
  const saved = state.layout[run.id] || {};
  const fallback = defaultPosition("agent_run", state.agentRuns.indexOf(run), run.id);
  return {
    id: run.id,
    type: "agent_run",
    title: cleanTitle(run.goal || run.id),
    summary: summarize(`${run.status || "queued"} - ${run.current_step || run.goal || "Agent run"}`),
    text: run.goal || "",
    sourceFamily: "workflow_trace",
    authority: "medium",
    staleness: run.status === "complete" ? "current" : "unknown",
    safetyLabel: "normal",
    createdAt: run.created_at || "",
    tags: ["alexandria", "agent", run.status || "queued", run.agent_type || "opencode"],
    aliases: [run.agent_type || "opencode", run.status || "queued"],
    provenance: run,
    x: Number.isFinite(saved.x) ? saved.x : fallback.x,
    y: Number.isFinite(saved.y) ? saved.y : fallback.y,
  };
}

function checkpointToNeuron(checkpoint) {
  if (!projectMatches(checkpoint.project_id)) return null;
  const saved = state.layout[checkpoint.id] || {};
  const fallback = defaultPosition("checkpoint", state.checkpoints.indexOf(checkpoint), checkpoint.id);
  return {
    id: checkpoint.id,
    type: "checkpoint",
    title: cleanTitle(checkpoint.conversation_title || checkpoint.id),
    summary: summarize(checkpoint.durable_summary || checkpoint.last_known_state || checkpoint.continuation_prompt || "Chat checkpoint"),
    text: checkpoint.continuation_prompt || checkpoint.durable_summary || "",
    sourceFamily: "workflow_trace",
    authority: "medium",
    staleness: "current",
    safetyLabel: "normal",
    createdAt: checkpoint.created_at || "",
    tags: ["alexandria", "checkpoint", checkpoint.provider || "chat"],
    aliases: [checkpoint.provider || "chat", checkpoint.conversation_title || "checkpoint"],
    provenance: checkpoint,
    x: Number.isFinite(saved.x) ? saved.x : fallback.x,
    y: Number.isFinite(saved.y) ? saved.y : fallback.y,
  };
}

function sourceObjectToNeuron(source) {
  if (!projectMatches(source.project_id)) return null;
  const saved = state.layout[source.id] || {};
  const sourceText = `${source.type} ${source.source_uri}`;
  const type = /issue/i.test(sourceText)
    ? "issue"
    : (/github|pull_request|repo|action/i.test(sourceText) ? "repo" : "link");
  const fallback = defaultPosition(type, state.sourceObjects.indexOf(source), source.id);
  return {
    id: source.id,
    type,
    title: cleanTitle(source.title || source.source_uri || source.id),
    summary: summarize(source.summary || source.source_uri || "Source object"),
    text: source.summary || source.source_uri || "",
    sourceFamily: "doc_memory",
    authority: "medium",
    staleness: "unknown",
    safetyLabel: "normal",
    createdAt: source.created_at || "",
    tags: ["alexandria", source.type || type, type],
    aliases: [source.title || source.source_uri || source.id],
    provenance: source,
    x: Number.isFinite(saved.x) ? saved.x : fallback.x,
    y: Number.isFinite(saved.y) ? saved.y : fallback.y,
  };
}

function projectMatches(projectId) {
  const project = state.filters.project || "alexandria";
  return project === "all" || !projectId || String(projectId).toLowerCase() === project;
}

function applyDefaultLayout(neurons) {
  const groups = new Map(TYPE_ORDER.map((type) => [type, []]));
  for (const neuron of neurons) {
    groups.get(neuron.type)?.push(neuron);
  }
  const center = { x: 600, y: 390 };
  for (const [clusterIndex, type] of TYPE_ORDER.entries()) {
    const members = groups.get(type) || [];
    if (!members.length) {
      continue;
    }
    const angle = -Math.PI / 2 + (clusterIndex / TYPE_ORDER.length) * Math.PI * 2;
    const clusterRadius = 270;
    const cluster = {
      x: center.x + Math.cos(angle) * clusterRadius,
      y: center.y + Math.sin(angle) * clusterRadius,
    };
    members.forEach((neuron, memberIndex) => {
      if (state.layout[neuron.id]) {
        return;
      }
      const localRing = 42 + Math.floor(memberIndex / 6) * 72;
      const localAngle = (memberIndex % 6) * (Math.PI / 3) + clusterIndex * 0.17;
      neuron.x = clamp(cluster.x + Math.cos(localAngle) * localRing, 70, 1130);
      neuron.y = clamp(cluster.y + Math.sin(localAngle) * localRing, 70, 710);
    });
  }
}

function classifyNeuronType(memory, tags, text) {
  const id = String(memory.id || "").toLowerCase();
  const family = String(memory.source_family || "").toLowerCase();
  const haystack = `${id} ${family} ${tags.join(" ")} ${text}`.toLowerCase();
  if (haystack.includes("briefing")) return "briefing";
  if (haystack.includes("route-proof") || haystack.includes("route_proof") || haystack.includes("proof")) return "route_proof";
  if (haystack.includes("decision")) return "decision";
  if (haystack.includes("agent") || haystack.includes("opencode") || haystack.includes("minimax")) return "agent_run";
  if (haystack.includes("checkpoint") || haystack.includes("resume")) return "checkpoint";
  if (haystack.includes("github") || haystack.includes("repo") || haystack.includes("pull_request")) return "repo";
  if (haystack.includes("issue") || haystack.includes("bug")) return "issue";
  if (family === "source_code" || haystack.includes("code")) return "code";
  if (haystack.includes("image") || haystack.includes("video") || haystack.includes("graphic")) return "image";
  if (haystack.includes("http://") || haystack.includes("https://") || haystack.includes("link")) return "link";
  if (haystack.includes("idea") || haystack.includes("notebook") || haystack.includes("plan")) return "idea";
  return "memory";
}

function makeTitle(memory, text) {
  const alias = Array.isArray(memory.aliases) && memory.aliases.length ? memory.aliases[0] : "";
  const firstLine = String(text || memory.text_preview || "").split(/\r?\n/).find(Boolean) || "";
  const colonTitle = firstLine.includes(":") ? firstLine.split(":")[0] : firstLine;
  return cleanTitle(colonTitle || alias || memory.id);
}

function cleanTitle(value) {
  return String(value || "")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, 72);
}

function summarize(value) {
  const text = String(value || "").replace(/\s+/g, " ").trim();
  return text.length > 260 ? `${text.slice(0, 257)}...` : text;
}

function defaultPosition(type, index, id) {
  const typeIndex = Math.max(0, TYPE_ORDER.indexOf(type));
  const band = typeIndex % 4;
  const column = Math.floor(typeIndex / 4);
  const jitter = hashNumber(id) % 90;
  return {
    x: 170 + column * 300 + (index % 4) * 34 + jitter * 0.4,
    y: 120 + band * 155 + Math.floor(index / 4) * 22 + jitter * 0.25,
  };
}

function buildEdges(neurons, manualEdges) {
  const byId = new Map(neurons.map((neuron) => [neuron.id, neuron]));
  const edges = [];
  const edgeKeys = new Set();
  for (const edge of manualEdges) {
    if (byId.has(edge.from) && byId.has(edge.to)) {
      addEdge(edges, edgeKeys, { ...edge, kind: "manual" });
    }
  }
  for (const neuron of neurons) {
    const parents = neuron.provenance?.parent_neuron_ids || [];
    for (const parentId of parents) {
      if (byId.has(parentId) && byId.has(neuron.id)) {
        addEdge(edges, edgeKeys, {
          id: `inferred:${parentId}:${neuron.id}`,
          from: parentId,
          to: neuron.id,
          relation: neuron.type === "checkpoint" ? "checkpoint_for" : "produced_by_agent",
          confidence: 0.8,
          kind: "inferred",
        });
      }
    }
  }
  const tagBuckets = new Map();
  for (const neuron of neurons) {
    for (const tag of neuron.tags.slice(0, 10)) {
      if (!tagBuckets.has(tag)) {
        tagBuckets.set(tag, []);
      }
      tagBuckets.get(tag).push(neuron);
    }
  }
  for (const [tag, members] of tagBuckets) {
    if (members.length < 2 || members.length > 10) {
      continue;
    }
    const sorted = [...members].sort((a, b) => a.id.localeCompare(b.id)).slice(0, 8);
    for (let index = 0; index < sorted.length - 1 && edges.length < 120; index += 1) {
      addEdge(edges, edgeKeys, {
        id: `auto:${tag}:${sorted[index].id}:${sorted[index + 1].id}`,
        from: sorted[index].id,
        to: sorted[index + 1].id,
        relation: `shared:${tag}`,
        confidence: 0.45,
        kind: "auto",
      });
    }
  }
  return edges;
}

function addEdge(edges, edgeKeys, edge) {
  if (edge.from === edge.to) {
    return;
  }
  const key = `${edge.from}::${edge.relation || "related_to"}::${edge.to}`;
  if (edgeKeys.has(key)) {
    return;
  }
  edgeKeys.add(key);
  edges.push(edge);
}

function renderFilters() {
  els.typeFilters.replaceChildren(
    ...TYPE_ORDER.map((type) => {
      const label = document.createElement("label");
      label.className = "type-toggle";
      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.checked = (state.filters.types || TYPE_ORDER).includes(type);
      checkbox.addEventListener("change", () => {
        const active = new Set(state.filters.types || TYPE_ORDER);
        if (checkbox.checked) {
          active.add(type);
        } else {
          active.delete(type);
        }
        state.filters.types = TYPE_ORDER.filter((item) => active.has(item));
        persistFilters();
        rebuildProjection();
      });
      const swatch = document.createElement("span");
      swatch.className = "type-swatch";
      swatch.style.background = TYPE_STYLE[type].color;
      label.append(checkbox, swatch, document.createTextNode(TYPE_STYLE[type].label));
      return label;
    }),
  );
}

function renderMap() {
  const byId = new Map(state.neurons.map((neuron) => [neuron.id, neuron]));
  els.edgesLayer.replaceChildren(
    ...state.edges
      .map((edge) => {
        const from = byId.get(edge.from);
        const to = byId.get(edge.to);
        if (!from || !to) return null;
        const line = svgEl("line", {
          x1: from.x,
          y1: from.y,
          x2: to.x,
          y2: to.y,
          class: `edge ${edge.kind === "manual" ? "manual-edge" : ""} ${edge.kind === "inferred" ? "inferred-edge" : ""}`,
        });
        line.dataset.edgeId = edge.id;
        return line;
      })
      .filter(Boolean),
  );
  const orderedNodes = [...state.neurons].sort((a, b) => Number(state.selectedIds.has(a.id)) - Number(state.selectedIds.has(b.id)));
  els.nodesLayer.replaceChildren(...orderedNodes.map(renderNode));
  renderMiniMap();
  updateViewClass();
}

function renderMiniMap() {
  if (!els.minimapSvg) return;
  const nodeDots = state.neurons.map((neuron) => {
    const style = TYPE_STYLE[neuron.type] || TYPE_STYLE.memory;
    return svgEl("circle", {
      cx: neuron.x,
      cy: neuron.y,
      r: state.selectedIds.has(neuron.id) ? 18 : 10,
      fill: style.color,
      class: "minimap-node",
    });
  });
  const view = state.view;
  const frame = svgEl("rect", {
    x: view.x,
    y: view.y,
    width: view.width,
    height: view.height,
    class: "minimap-frame",
  });
  els.minimapSvg.replaceChildren(...nodeDots, frame);
}

function renderNode(neuron) {
  const selected = state.selectedIds.has(neuron.id);
  const searchHit = state.searchResultIds.has(neuron.id);
  const label = trimMiddle(neuron.title, 26);
  const labelWidth = clamp(label.length * 6.4 + 22, 76, 190);
  const group = svgEl("g", {
    class: `node ${selected ? "selected" : ""} ${searchHit ? "search-hit" : ""}`,
    transform: `translate(${neuron.x} ${neuron.y})`,
    tabindex: "0",
  });
  group.dataset.neuronId = neuron.id;
  const style = TYPE_STYLE[neuron.type] || TYPE_STYLE.memory;
  const radius = selected ? 24 : 20;
  group.append(
    svgEl("title", {}, `${neuron.title}\n${neuron.type}`),
    svgEl("circle", {
      r: radius,
      class: `node-circle authority-${neuron.authority}`,
      fill: style.color,
    }),
    svgEl("text", {
      x: 0,
      y: 4,
      class: "node-glyph",
      "text-anchor": "middle",
    }, glyphForType(neuron.type)),
    svgEl("rect", {
      x: -labelWidth / 2,
      y: 29,
      width: labelWidth,
      height: 22,
      rx: 11,
      class: "node-label-bg",
    }),
    svgEl("text", {
      x: 0,
      y: 44,
      class: "node-label",
      "text-anchor": "middle",
    }, label),
  );
  group.addEventListener("pointerdown", (event) => onNodePointerDown(event, neuron.id));
  group.addEventListener("click", (event) => {
    if (state.suppressNextClick) {
      state.suppressNextClick = false;
      return;
    }
    event.stopPropagation();
    toggleSelection(neuron.id, event.shiftKey || event.ctrlKey || event.metaKey);
  });
  group.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      toggleSelection(neuron.id, event.shiftKey || event.ctrlKey || event.metaKey);
    }
  });
  return group;
}

function glyphForType(type) {
  return {
    briefing: "B",
    route_proof: "R",
    decision: "D",
    agent_run: "A",
    checkpoint: "C",
    repo: "G",
    issue: "!",
    code: "<>",
    image: "I",
    link: "@",
    idea: "*",
    memory: "M",
  }[type] || "M";
}

function toggleSelection(id, additive) {
  if (!additive) {
    state.selectedIds.clear();
  }
  if (state.selectedIds.has(id) && additive) {
    state.selectedIds.delete(id);
  } else {
    state.selectedIds.add(id);
    state.selectedId = id;
  }
  renderMap();
  renderSelection();
  renderEdgeList();
}

function renderSelection() {
  const selected = selectedNeurons();
  els.selectionCount.textContent = String(selected.length);
  const neuron = selected.find((item) => item.id === state.selectedId) || selected[0];
  if (!neuron) {
    els.selectedType.textContent = "none";
    els.selectedTitle.textContent = "No selection";
    els.selectedSummary.textContent = "Select a node from the map.";
    els.selectedMeta.replaceChildren();
    els.tagList.replaceChildren();
    els.provenanceBox.textContent = "{}";
    return;
  }
  els.selectedType.textContent = TYPE_STYLE[neuron.type]?.label || neuron.type;
  els.selectedTitle.textContent = neuron.title;
  els.selectedSummary.textContent = neuron.summary || "No summary.";
  els.selectedMeta.replaceChildren(
    metaItem("ID", neuron.id),
    metaItem("Family", neuron.sourceFamily),
    metaItem("Authority", neuron.authority),
    metaItem("Staleness", neuron.staleness),
    metaItem("Safety", neuron.safetyLabel),
    metaItem("Created", neuron.createdAt || "-"),
  );
  els.tagList.replaceChildren(...neuron.tags.slice(0, 16).map((tag) => {
    const pill = document.createElement("span");
    pill.className = "tag";
    pill.textContent = tag;
    return pill;
  }));
  els.provenanceBox.textContent = JSON.stringify(neuron.provenance || {}, null, 2);
}

function renderEdgeList() {
  if (!els.edgeList) return;
  const selected = new Set(state.selectedIds);
  const byId = new Map(state.neurons.map((neuron) => [neuron.id, neuron]));
  const relevant = state.manualEdges
    .filter((edge) => !selected.size || selected.has(edge.from) || selected.has(edge.to))
    .slice(0, 8);
  if (!relevant.length) {
    els.edgeList.innerHTML = `<p class="muted">No durable links for this selection.</p>`;
    return;
  }
  els.edgeList.replaceChildren(...relevant.map((edge) => {
    const row = document.createElement("div");
    row.className = "edge-row";
    const from = byId.get(edge.from)?.title || edge.from;
    const to = byId.get(edge.to)?.title || edge.to;
    row.innerHTML = `<strong>${escapeHtml(edge.relation || "related_to")}</strong><span>${escapeHtml(trimMiddle(from, 20))} -> ${escapeHtml(trimMiddle(to, 20))}</span>`;
    return row;
  }));
}

function metaItem(label, value) {
  const item = document.createElement("div");
  item.className = "meta-item";
  item.innerHTML = `<span>${escapeHtml(label)}</span><strong>${escapeHtml(value)}</strong>`;
  return item;
}

async function searchAndFocus() {
  const query = els.searchInput.value.trim();
  if (!query) {
    state.searchResultIds.clear();
    return refreshAll();
  }
  return withBusy(async () => {
    const result = await state.hooks.searchMemories(query, { limit: 48, includeText: true });
    state.memories = Array.isArray(result.items) ? result.items : [];
    state.searchResultIds = new Set(state.memories.map((item) => String(item.id)));
    log(`Search returned ${state.memories.length} candidate neurons.`);
    rebuildProjection();
    focusSelectionOrSearch();
  }, "Search failed");
}

async function handleDrop(event) {
  event.preventDefault();
  els.dropZone.classList.remove("dragging");
  const file = event.dataTransfer.files?.[0];
  if (file) {
    const text = await file.text();
    els.inboxText.value = text.slice(0, 12000);
  } else {
    els.inboxText.value = event.dataTransfer.getData("text/plain") || els.inboxText.value;
  }
  classifyInbox();
}

function classifyInbox() {
  const text = els.inboxText.value.trim();
  if (!text) {
    state.candidate = null;
    els.candidatePreview.textContent = "{}";
    els.inboxStatus.textContent = "empty";
    return;
  }
  const tags = inferTags(text);
  const type = inferInboxType(text, tags);
  state.candidate = {
    text,
    source: "alexandria_neuron_map_inbox",
    project: currentProjectId(),
    source_family: sourceFamilyForInboxType(type),
    authority: "medium",
    staleness: "current",
    tags: unique(["alexandria", "neuron-map", type, ...tags]).slice(0, 12),
    aliases: unique([type, ...tags, firstWords(text, 6)]).slice(0, 12),
    provenance: {
      generator: "alexandria_neuron_map",
      admitted_from: "inbox",
      local_created_at: new Date().toISOString(),
    },
  };
  els.candidatePreview.textContent = JSON.stringify(state.candidate, null, 2);
  els.inboxStatus.textContent = type;
}

async function admitCandidate() {
  if (!state.candidate) {
    classifyInbox();
  }
  if (!state.candidate) {
    return;
  }
  return withBusy(async () => {
    const result = await state.hooks.ingestMemory({
      source: "alexandria_neuron_map",
      project: currentProjectId(),
      items: [state.candidate],
    });
    const url = firstUrl(state.candidate.text);
    if (url) {
      await state.hooks.updateGraph({
        project: currentProjectId(),
        source_objects: [sourceObjectFromCandidate(url, state.candidate, result.ids?.[0] || "")],
      }).then((response) => applyGraphState(response.graph)).catch((error) => log(`Source object not saved: ${error.message}`));
    }
    log(`Admitted ${result.ingested} neuron candidate: ${(result.ids || []).join(", ")}`);
    els.inboxText.value = "";
    state.candidate = null;
    els.candidatePreview.textContent = "{}";
    await refreshAll();
  }, "Admit failed");
}

function inferInboxType(text, tags) {
  const lower = text.toLowerCase();
  if (lower.includes("github") || lower.includes("repo") || /github\.com\/[^/\s]+\/[^/\s]+/.test(lower) || /\/pull\/\d+/.test(lower)) return "repo";
  if (/https?:\/\//.test(text)) return "link";
  if (lower.includes("agent") || lower.includes("opencode") || lower.includes("minimax")) return "agent_run";
  if (lower.includes("checkpoint") || lower.includes("resume")) return "checkpoint";
  if (lower.includes("decision") || lower.includes("decided")) return "decision";
  if (lower.includes("briefing") || lower.includes("handoff")) return "briefing";
  if (lower.includes("pr ")) return "repo";
  if (lower.includes("todo") || lower.includes("next action")) return "idea";
  return tags.includes("code") ? "code" : "idea";
}

function sourceFamilyForInboxType(type) {
  if (type === "decision" || type === "briefing" || type === "link") return "doc_memory";
  if (type === "agent_run" || type === "checkpoint") return "workflow_trace";
  if (type === "code") return "source_code";
  return "workflow_trace";
}

function sourceObjectFromCandidate(url, candidate, neuronId) {
  const parsed = parseSourceUrl(url);
  return {
    id: parsed.id,
    type: parsed.type,
    title: parsed.title || candidate.aliases?.[candidate.aliases.length - 1] || url,
    source_uri: url,
    summary: candidate.text,
    neuron_id: neuronId,
  };
}

function parseSourceUrl(url) {
  try {
    const parsed = new URL(url);
    const parts = parsed.pathname.split("/").filter(Boolean);
    if (/github\.com$/i.test(parsed.hostname) && parts.length >= 2) {
      const [owner, repo, section, number] = parts;
      if (section === "pull" && number) {
        return {
          id: `source_github_${slugify(owner)}_${slugify(repo)}_pr_${slugify(number)}`,
          type: "pull_request",
          title: `${owner}/${repo} PR #${number}`,
        };
      }
      if (section === "issues" && number) {
        return {
          id: `source_github_${slugify(owner)}_${slugify(repo)}_issue_${slugify(number)}`,
          type: "issue",
          title: `${owner}/${repo} issue #${number}`,
        };
      }
      if (section === "actions") {
        return {
          id: `source_github_${slugify(owner)}_${slugify(repo)}_actions_${hashNumber(url)}`,
          type: "github_action",
          title: `${owner}/${repo} actions`,
        };
      }
      return {
        id: `source_github_${slugify(owner)}_${slugify(repo)}`,
        type: "repo",
        title: `${owner}/${repo}`,
      };
    }
  } catch {
    return { id: `source_${hashNumber(url)}`, type: "url", title: url };
  }
  return { id: `source_${hashNumber(url)}`, type: "url", title: url };
}

function inferTags(text) {
  const lower = text.toLowerCase();
  const tags = [];
  for (const tag of [
    "mcp",
    "oauth",
    "ngrok",
    "briefing",
    "route-proof",
    "frontend",
    "agent",
    "opencode",
    "minimax",
    "deepseek",
    "github",
    "repo",
    "pull-request",
    "polarkv",
    "code",
    "security",
    "evals",
  ]) {
    if (lower.includes(tag.replace("-", " ")) || lower.includes(tag)) {
      tags.push(tag);
    }
  }
  return tags;
}

async function linkSelected() {
  const selected = [...state.selectedIds];
  if (selected.length !== 2) {
    log("Select exactly two neurons to link.");
    return;
  }
  const edge = {
    id: `manual:${Date.now()}`,
    from: selected[0],
    to: selected[1],
    relation: els.edgeRelation.value,
    confidence: 1,
    created_by: "user",
  };
  const previous = [...state.manualEdges];
  state.manualEdges = [...state.manualEdges, edge];
  return withBusy(async () => {
    try {
      await persistManualEdges({ edges: [edge] });
    } catch (error) {
      state.manualEdges = previous;
      throw error;
    }
    rebuildProjection();
    log(`Linked ${selected[0]} -> ${selected[1]} as ${edge.relation}.`);
  }, "Link failed");
}

async function unlinkSelected() {
  const selected = [...state.selectedIds];
  if (selected.length !== 2) {
    log("Select exactly two neurons to unlink.");
    return;
  }
  const set = new Set(selected);
  const removeIds = state.manualEdges
    .filter((edge) => set.has(edge.from) && set.has(edge.to))
    .map((edge) => edge.id);
  if (!removeIds.length) {
    log("No manual link found between selected neurons.");
    return;
  }
  const previous = [...state.manualEdges];
  state.manualEdges = state.manualEdges.filter((edge) => !removeIds.includes(edge.id));
  return withBusy(async () => {
    try {
      await persistManualEdges({ remove_edge_ids: removeIds });
    } catch (error) {
      state.manualEdges = previous;
      throw error;
    }
    rebuildProjection();
    log(`Removed ${removeIds.length} manual link(s).`);
  }, "Unlink failed");
}

function selectNeighbors() {
  if (!state.selectedIds.size) {
    log("Select a neuron before expanding neighbors.");
    return;
  }
  const expanded = new Set(state.selectedIds);
  for (const edge of state.edges) {
    if (state.selectedIds.has(edge.from)) expanded.add(edge.to);
    if (state.selectedIds.has(edge.to)) expanded.add(edge.from);
  }
  state.selectedIds = expanded;
  state.selectedId = [...expanded][0] || "";
  renderMap();
  renderSelection();
  renderEdgeList();
  focusSelection();
  log(`Selected ${expanded.size} linked neuron(s).`);
}

function copyGraphJson() {
  const graph = window.AlexandriaNeuronMapHooks?.exportGraph?.() || {
    neurons: state.neurons,
    edges: state.edges,
  };
  copyText(JSON.stringify(graph, null, 2), "Copied graph JSON.");
}

async function generateBriefing() {
  const selected = selectedNeurons();
  const selectedLine = selected.map((neuron) => `${neuron.title} (${neuron.id})`).join("; ");
  const query = `${els.briefingQuery.value.trim()}\n\nSelected neurons: ${selectedLine || "none"}`.trim();
  if (!query) {
    log("Briefing query is empty.");
    return;
  }
  return withBusy(async () => {
    const [packet, supporting] = await Promise.all([
      state.hooks.buildPacket({ query, strategy: "helper-lazy", maxEvidenceItems: 6, includeProof: true }),
      state.hooks.searchMemories(query, { limit: 12, includeText: false }),
    ]);
    state.packet = packet;
    state.supporting = Array.isArray(supporting.items) ? supporting.items : [];
    const proofPath = packet._proof_path || packet.route_id;
    state.proof = proofPath ? await state.hooks.getProof(proofPath) : null;
    log(`Generated route ${packet.route_id || "without route id"} with ${(packet.selected_ids || []).length} admitted item(s).`);
    renderBriefing();
  }, "Briefing failed");
}

function renderBriefing() {
  els.routeIdLabel.textContent = state.packet?.route_id || "no route";
  els.routeProofBox.textContent = JSON.stringify(state.proof?.route_proof || state.proof || {}, null, 2);
  if (!state.packet) {
    els.briefingOutput.innerHTML = `<p class="muted">No briefing yet.</p>`;
    return;
  }
  const admitted = state.packet.packet?.evidence || [];
  const selected = new Set((state.packet.selected_ids || []).map(String));
  const supporting = state.supporting.filter((item) => !selected.has(String(item.id))).slice(0, 6);
  const rejected = extractRejectedEvidence().slice(0, 6);
  const html = [
    `<div class="briefing-stat"><span>Decision</span><strong>${escapeHtml(state.packet.decision || "unknown")}</strong></div>`,
    `<div class="briefing-stat"><span>Confidence</span><strong>${Math.round((state.packet.confidence || 0) * 100)}%</strong></div>`,
    `<h3>Admitted</h3>`,
    admitted.length ? admitted.map(evidenceCard).join("") : `<p class="muted">No admitted evidence.</p>`,
    `<h3>Supporting</h3>`,
    supporting.length ? supporting.map(memoryMiniCard).join("") : `<p class="muted">No supporting search results.</p>`,
    `<h3>Rejected / guarded</h3>`,
    rejected.length ? rejected.map(rejectedCard).join("") : `<p class="muted">No rejected evidence surfaced in this proof.</p>`,
  ].join("");
  els.briefingOutput.innerHTML = html;
}

function extractRejectedEvidence() {
  const proof = state.proof?.route_proof || state.proof || state.packet?.route_proof || {};
  const buckets = [
    proof.rejected,
    proof.rejected_candidates,
    proof.rejected_evidence,
    proof.suppressed_evidence,
    proof.guardrail_rejections,
    proof.conflicts,
  ];
  return buckets.flatMap((bucket) => Array.isArray(bucket) ? bucket : []);
}

function evidenceCard(item) {
  return `<article class="mini-card">
    <strong>${escapeHtml(item.id)}</strong>
    <p>${escapeHtml(summarize(item.text || item.text_preview || ""))}</p>
  </article>`;
}

function memoryMiniCard(item) {
  return `<article class="mini-card">
    <strong>${escapeHtml(item.id)}</strong>
    <p>${escapeHtml(item.text_preview || item.text || "")}</p>
  </article>`;
}

function rejectedCard(item) {
  const id = item.id || item.memory_id || item.candidate_id || item.source_id || "rejected";
  const reason = item.reason || item.decision_reason || item.reject_reason || item.label || item.trigger || "";
  const text = item.text || item.text_preview || item.summary || JSON.stringify(item);
  return `<article class="mini-card guarded-card">
    <strong>${escapeHtml(id)}</strong>
    <p>${escapeHtml(reason ? `${reason}: ${summarize(text)}` : summarize(text))}</p>
  </article>`;
}

function copyBriefing() {
  if (!state.packet) {
    log("No briefing to copy.");
    return;
  }
  const admitted = state.packet.packet?.evidence || [];
  const supporting = state.supporting.slice(0, 8);
  const rejected = extractRejectedEvidence().slice(0, 8);
  const text = [
    `# Alexandria Briefing`,
    ``,
    `Route: ${state.packet.route_id || "none"}`,
    `Decision: ${state.packet.decision || "unknown"}`,
    `Selected: ${(state.packet.selected_ids || []).join(", ") || "none"}`,
    ``,
    `## Admitted Evidence`,
    ...admitted.map((item) => `- ${item.id}: ${summarize(item.text || item.text_preview || "")}`),
    ``,
    `## Supporting Memories`,
    ...supporting.map((item) => `- ${item.id}: ${item.text_preview || ""}`),
    ``,
    `## Rejected / Guarded`,
    ...rejected.map((item) => `- ${item.id || item.memory_id || item.candidate_id || "rejected"}: ${item.reason || item.reject_reason || item.label || ""}`),
  ].join("\n");
  copyText(text, "Copied briefing markdown.");
}

async function submitFeedback() {
  if (!state.packet?.route_id) {
    log("Generate a briefing before sending feedback.");
    return;
  }
  return withBusy(async () => {
    await state.hooks.recordFeedback({
      route_id: state.packet.route_id,
      rating: els.feedbackRating.value,
      note: `Neuron map feedback for selected ids: ${[...state.selectedIds].join(", ")}`,
      expected_ids: [...state.selectedIds],
      tags: ["neuron-map", "briefing"],
    });
    log(`Saved ${els.feedbackRating.value} feedback for ${state.packet.route_id}.`);
  }, "Feedback failed");
}

function prepareAgentPrompt() {
  const selected = selectedNeurons();
  const ids = selected.map((neuron) => neuron.id);
  const mode = els.agentTemplate.value;
  const runner = els.agentProviderSelect?.value || "opencode:deepseek-v4-flash";
  const admitted = state.packet?.selected_ids || [];
  const prompt = [
    `Use Alexandria context before working.`,
    `Mode: ${mode}`,
    `Runner: ${runner}`,
    `Worktree: ${state.config.worktree}`,
    `Selected neuron ids: ${ids.join(", ") || "none"}`,
    `Latest route id: ${state.packet?.route_id || "none"}`,
    `Admitted ids: ${admitted.join(", ") || "none"}`,
    ``,
    `Rules:`,
    `- Keep runtime data under ${state.config.runtimeDataRoot}.`,
    `- Do not expose tunnel URLs, tokens, owner PINs, bearer tokens, path secrets, or authtokens.`,
    `- Do not add destructive forget to the MCP surface.`,
    `- Keep the neuron-map hooks portable for the future real UI.`,
    `- After changes, run relevant tests and report exact files touched.`,
    `- When creating graph state, use durable graph/update objects: projects, edges, layouts, agent_runs, checkpoints, and source_objects.`,
    ``,
    `Task: continue the Alexandria neuron-map workbench from the selected context.`,
  ].join("\n");
  els.agentPrompt.value = prompt;
  log("Prepared agent handoff prompt.");
}

async function startAgentRun() {
  const prompt = els.agentPrompt.value.trim() || prepareAgentPrompt() || els.agentPrompt.value.trim();
  const selected = selectedNeurons();
  const run = {
    id: `agent_run_${Date.now()}`,
    project_id: currentProjectId(),
    parent_neuron_ids: selected.map((neuron) => neuron.id),
    agent_type: els.agentProviderSelect?.value || "opencode:deepseek-v4-flash",
    status: "queued",
    goal: prompt || "Continue selected Alexandria neuron-map work.",
    context_packet_id: state.packet?.route_id || "",
    current_step: "Queued from neuron map workbench.",
  };
  return withBusy(async () => {
    const response = await state.hooks.updateGraph({ project: currentProjectId(), agent_runs: [run] });
    applyGraphState(response.graph);
    rebuildProjection();
    log(`Created agent run ${run.id}.`);
  }, "Start agent run failed");
}

async function updateLatestAgentRun(status) {
  const latest = [...state.agentRuns].sort((a, b) => String(b.updated_at || "").localeCompare(String(a.updated_at || "")))[0];
  if (!latest) {
    log("No agent run to update.");
    return;
  }
  return withBusy(async () => {
    const response = await state.hooks.updateGraph({
      project: latest.project_id || currentProjectId(),
      agent_runs: [{ ...latest, status, current_step: status === "complete" ? "Marked complete from neuron map." : `Marked ${status} from neuron map.` }],
    });
    applyGraphState(response.graph);
    rebuildProjection();
    log(`Agent run ${latest.id} marked ${status}.`);
  }, "Update agent run failed");
}

function renderAgentRuns() {
  if (!els.agentRunsList) return;
  const runs = [...state.agentRuns].sort((a, b) => String(b.updated_at || "").localeCompare(String(a.updated_at || ""))).slice(0, 5);
  if (!runs.length) {
    els.agentRunsList.innerHTML = `<p class="muted">No agent runs yet.</p>`;
    return;
  }
  els.agentRunsList.replaceChildren(...runs.map((run) => {
    const row = document.createElement("button");
    row.className = `run-row status-${escapeClass(run.status || "queued")}`;
    row.type = "button";
    row.innerHTML = `<strong>${escapeHtml(run.status || "queued")} · ${escapeHtml(run.agent_type || "agent")}</strong><span>${escapeHtml(summarize(run.goal || run.id))}</span>`;
    row.addEventListener("click", () => {
      state.selectedIds.clear();
      state.selectedIds.add(run.id);
      state.selectedId = run.id;
      renderMap();
      renderSelection();
    });
    return row;
  }));
}

async function createCheckpoint() {
  const selected = selectedNeurons();
  const title = selected[0]?.title || "Alexandria checkpoint";
  const packet = generateResumeText();
  const checkpoint = {
    id: `checkpoint_${Date.now()}`,
    project_id: currentProjectId(),
    provider: "codex",
    conversation_title: title,
    durable_summary: selected.map((neuron) => `${neuron.title}: ${neuron.summary}`).join("\n\n") || "Checkpoint from neuron map.",
    parent_neuron_ids: selected.map((neuron) => neuron.id),
    linked_briefing_id: state.packet?.route_id || "",
    continuation_prompt: packet,
  };
  return withBusy(async () => {
    const response = await state.hooks.updateGraph({ project: currentProjectId(), checkpoints: [checkpoint] });
    applyGraphState(response.graph);
    rebuildProjection();
    els.resumePacket.value = packet;
    log(`Saved checkpoint ${checkpoint.id}.`);
  }, "Checkpoint failed");
}

function generateResumePacket() {
  els.resumePacket.value = generateResumeText();
  log("Generated resume packet.");
}

function generateResumeText() {
  const selected = selectedNeurons();
  return [
    `You are resuming Alexandria work from a neuron-map checkpoint.`,
    `Project: ${currentProjectId()}`,
    `Selected neurons: ${selected.map((neuron) => neuron.id).join(", ") || "none"}`,
    `Latest route id: ${state.packet?.route_id || "none"}`,
    ``,
    `Context:`,
    ...selected.map((neuron) => `- ${neuron.title}: ${neuron.summary}`),
    ``,
    `Rules: preserve provenance, do not expose secrets, do not expose destructive forget, and write updates back to Alexandria when useful.`,
  ].join("\n");
}

function renderCheckpointList() {
  if (!els.checkpointCount) return;
  els.checkpointCount.textContent = String(state.checkpoints.length);
  if (!els.checkpointList) return;
  const checkpoints = [...state.checkpoints].sort((a, b) => String(b.updated_at || "").localeCompare(String(a.updated_at || ""))).slice(0, 5);
  if (!checkpoints.length) {
    els.checkpointList.innerHTML = `<p class="muted">No checkpoints yet.</p>`;
    return;
  }
  els.checkpointList.replaceChildren(...checkpoints.map((checkpoint) => {
    const row = document.createElement("button");
    row.className = "run-row status-complete";
    row.type = "button";
    row.innerHTML = `<strong>${escapeHtml(checkpoint.provider || "checkpoint")}</strong><span>${escapeHtml(summarize(checkpoint.conversation_title || checkpoint.id))}</span>`;
    row.addEventListener("click", () => {
      state.selectedIds.clear();
      state.selectedIds.add(checkpoint.id);
      state.selectedId = checkpoint.id;
      els.resumePacket.value = checkpoint.continuation_prompt || "";
      renderMap();
      renderSelection();
      focusSelection();
    });
    return row;
  }));
}

function selectedNeurons() {
  const ids = state.selectedIds;
  return state.neurons.filter((neuron) => ids.has(neuron.id));
}

function onKeyDown(event) {
  if (isTypingTarget(event.target)) {
    return;
  }
  if (event.key === "Escape") {
    state.selectedIds.clear();
    state.selectedId = "";
    renderMap();
    renderSelection();
    renderEdgeList();
    log("Cleared selection.");
    return;
  }
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
    event.preventDefault();
    els.searchInput.focus();
    els.searchInput.select();
    return;
  }
  if (event.key === "+" || event.key === "=") {
    event.preventDefault();
    zoomAtCenter(0.82);
    return;
  }
  if (event.key === "-") {
    event.preventDefault();
    zoomAtCenter(1.22);
    return;
  }
  if (event.key.toLowerCase() === "f") {
    event.preventDefault();
    focusSelection();
    return;
  }
  if ((event.key === "Delete" || event.key === "Backspace") && state.selectedIds.size === 2) {
    event.preventDefault();
    unlinkSelected();
  }
}

function isTypingTarget(target) {
  const tag = target?.tagName?.toLowerCase();
  return tag === "input" || tag === "textarea" || tag === "select" || target?.isContentEditable;
}

function onNodePointerDown(event, id) {
  const neuron = state.neurons.find((item) => item.id === id);
  if (!neuron) return;
  event.preventDefault();
  event.stopPropagation();
  const point = svgPoint(event);
  state.drag = {
    type: "node",
    id,
    startX: point.x,
    startY: point.y,
    nodeX: neuron.x,
    nodeY: neuron.y,
    moved: false,
  };
  els.mapSvg.classList.add("dragging-node");
}

function onCanvasPointerDown(event) {
  if (event.button !== 0 || event.target.closest?.(".node")) {
    return;
  }
  event.preventDefault();
  const rect = els.mapSvg.getBoundingClientRect();
  state.drag = {
    type: "pan",
    startClientX: event.clientX,
    startClientY: event.clientY,
    startView: { ...state.view },
    rectWidth: rect.width,
    rectHeight: rect.height,
    moved: false,
  };
  els.mapSvg.classList.add("panning");
}

function onPointerMove(event) {
  if (!state.drag) return;
  if (state.drag.type === "pan") {
    const dx = ((event.clientX - state.drag.startClientX) * state.drag.startView.width) / state.drag.rectWidth;
    const dy = ((event.clientY - state.drag.startClientY) * state.drag.startView.height) / state.drag.rectHeight;
    if (Math.abs(dx) + Math.abs(dy) > 3) {
      state.drag.moved = true;
    }
    setView({
      ...state.drag.startView,
      x: state.drag.startView.x - dx,
      y: state.drag.startView.y - dy,
    });
    return;
  }
  const point = svgPoint(event);
  const dx = point.x - state.drag.startX;
  const dy = point.y - state.drag.startY;
  if (Math.abs(dx) + Math.abs(dy) > 3) {
    state.drag.moved = true;
  }
  const neuron = state.neurons.find((item) => item.id === state.drag.id);
  if (!neuron) return;
  neuron.x = clamp(state.drag.nodeX + dx, 40, 1160);
  neuron.y = clamp(state.drag.nodeY + dy, 50, 740);
  state.layout[neuron.id] = { x: neuron.x, y: neuron.y };
  renderMap();
}

function onPointerUp() {
  if (!state.drag) return;
  if (state.drag.type === "node" && state.drag.moved) {
    void saveLayout(false);
    state.suppressNextClick = true;
  }
  state.drag = null;
  els.mapSvg.classList.remove("dragging-node", "panning");
}

function svgPoint(event) {
  const point = els.mapSvg.createSVGPoint();
  point.x = event.clientX;
  point.y = event.clientY;
  return point.matrixTransform(els.mapSvg.getScreenCTM().inverse());
}

async function saveLayout(announce = true) {
  for (const neuron of state.neurons) {
    state.layout[neuron.id] = { x: neuron.x, y: neuron.y };
  }
  localStorage.setItem(STORAGE_KEYS.layout, JSON.stringify(state.layout));
  if (state.graph) {
    const response = await state.hooks.updateGraph({
      project: currentProjectId(),
      layouts: state.layout,
    });
    applyGraphState(response.graph);
  }
  if (announce) log("Saved map layout.");
}

async function resetLayout() {
  const ids = state.neurons.map((neuron) => neuron.id);
  state.layout = {};
  localStorage.removeItem(STORAGE_KEYS.layout);
  if (state.graph) {
    const response = await state.hooks.updateGraph({
      project: currentProjectId(),
      clear_layout_ids: ids,
    });
    applyGraphState(response.graph);
  }
  rebuildProjection();
  log("Reset map layout.");
}

function resetView() {
  setView({ x: 0, y: 0, width: CANVAS.width, height: CANVAS.height });
}

function fitView() {
  if (!state.neurons.length) return;
  const xs = state.neurons.map((neuron) => neuron.x);
  const ys = state.neurons.map((neuron) => neuron.y);
  const minX = Math.min(...xs) - 120;
  const minY = Math.min(...ys) - 120;
  const maxX = Math.max(...xs) + 120;
  const maxY = Math.max(...ys) + 120;
  const boxWidth = Math.max(420, maxX - minX);
  const boxHeight = Math.max(300, maxY - minY);
  const rect = els.mapSvg.getBoundingClientRect();
  const screenRatio = rect.width && rect.height ? rect.width / rect.height : CANVAS.width / CANVAS.height;
  const boxRatio = boxWidth / boxHeight;
  const view = boxRatio > screenRatio
    ? { x: minX, y: minY - (boxWidth / screenRatio - boxHeight) / 2, width: boxWidth, height: boxWidth / screenRatio }
    : { x: minX - (boxHeight * screenRatio - boxWidth) / 2, y: minY, width: boxHeight * screenRatio, height: boxHeight };
  setView(view);
}

function focusSelection() {
  const selected = selectedNeurons();
  if (!selected.length) {
    fitView();
    return;
  }
  fitNodes(selected, 150);
}

function focusSelectionOrSearch() {
  const hits = state.neurons.filter((neuron) => state.searchResultIds.has(neuron.id));
  if (state.selectedIds.size) {
    focusSelection();
  } else if (hits.length) {
    fitNodes(hits.slice(0, 18), 160);
  }
}

function fitNodes(nodes, padding = 120) {
  if (!nodes.length) return;
  const xs = nodes.map((neuron) => neuron.x);
  const ys = nodes.map((neuron) => neuron.y);
  const minX = Math.min(...xs) - padding;
  const minY = Math.min(...ys) - padding;
  const maxX = Math.max(...xs) + padding;
  const maxY = Math.max(...ys) + padding;
  const rect = els.mapSvg.getBoundingClientRect();
  const screenRatio = rect.width && rect.height ? rect.width / rect.height : CANVAS.width / CANVAS.height;
  const boxWidth = Math.max(260, maxX - minX);
  const boxHeight = Math.max(220, maxY - minY);
  const view = (boxWidth / boxHeight) > screenRatio
    ? { x: minX, y: minY - (boxWidth / screenRatio - boxHeight) / 2, width: boxWidth, height: boxWidth / screenRatio }
    : { x: minX - (boxHeight * screenRatio - boxWidth) / 2, y: minY, width: boxHeight * screenRatio, height: boxHeight };
  setView(view);
}

function zoomAtCenter(factor) {
  zoomBy(factor, {
    x: state.view.x + state.view.width / 2,
    y: state.view.y + state.view.height / 2,
  });
}

function onWheelZoom(event) {
  event.preventDefault();
  const factor = event.deltaY > 0 ? 1.12 : 0.89;
  zoomBy(factor, svgPoint(event));
}

function zoomBy(factor, anchor) {
  const width = clamp(state.view.width * factor, CANVAS.minViewWidth, CANVAS.maxViewWidth);
  const height = width * (state.view.height / state.view.width);
  const scale = width / state.view.width;
  setView({
    x: anchor.x - (anchor.x - state.view.x) * scale,
    y: anchor.y - (anchor.y - state.view.y) * scale,
    width,
    height,
  });
}

function setView(next) {
  const view = clampView(next);
  state.view = view;
  els.mapSvg.setAttribute("viewBox", `${view.x} ${view.y} ${view.width} ${view.height}`);
  renderMiniMap();
  updateViewClass();
}

function clampView(view) {
  const width = clamp(view.width, CANVAS.minViewWidth, CANVAS.maxViewWidth);
  const height = width * (view.height / view.width || CANVAS.height / CANVAS.width);
  const minX = -CANVAS.margin;
  const minY = -CANVAS.margin;
  const maxX = CANVAS.width + CANVAS.margin - width;
  const maxY = CANVAS.height + CANVAS.margin - height;
  return {
    x: minX > maxX ? (minX + maxX) / 2 : clamp(view.x, minX, maxX),
    y: minY > maxY ? (minY + maxY) / 2 : clamp(view.y, minY, maxY),
    width,
    height,
  };
}

function updateViewClass() {
  if (!els.mapSvg || !els.zoomLabel) return;
  const zoom = CANVAS.width / state.view.width;
  els.zoomLabel.textContent = `${Math.round(zoom * 100)}%`;
  els.mapSvg.dataset.zoom = zoom > 1.75 ? "near" : "far";
}

async function persistManualEdges(update = {}) {
  localStorage.setItem(STORAGE_KEYS.edges, JSON.stringify(state.manualEdges));
  if (state.graph) {
    const response = await state.hooks.updateGraph({
      project: currentProjectId(),
      ...update,
    });
    applyGraphState(response.graph);
  }
}

function persistFilters() {
  localStorage.setItem(STORAGE_KEYS.filters, JSON.stringify(state.filters));
}

function exposePortableHooks() {
  window.AlexandriaNeuronMapHooks = {
    version: "alexandria.neuron_map.temp_hooks.v0.1",
    state,
    setApiBase,
    refreshAll,
    classifyInbox,
    admitCandidate,
    generateBriefing,
    prepareAgentPrompt,
    createProject,
    linkSelected,
    unlinkSelected,
    selectNeighbors,
    focusSelection,
    saveLayout,
    startAgentRun,
    updateLatestAgentRun,
    createCheckpoint,
    generateResumePacket,
    submitFeedback,
    copyGraphJson,
    exportGraph: () => ({
      neurons: state.neurons,
      edges: state.edges,
      projects: state.projects,
      agent_runs: state.agentRuns,
      checkpoints: state.checkpoints,
      source_objects: state.sourceObjects,
      selected_ids: [...state.selectedIds],
      packet: state.packet,
      proof: state.proof,
      view: state.view,
    }),
    importManualEdges: async (edges) => {
      state.manualEdges = Array.isArray(edges) ? edges : [];
      await persistManualEdges({ edges: state.manualEdges });
      rebuildProjection();
    },
  };
}

async function withBusy(fn, errorPrefix) {
  try {
    document.body.classList.add("busy");
    return await fn();
  } catch (error) {
    setOnline(false, error.message || "Error");
    log(`${errorPrefix}: ${error.message || error}`);
    throw error;
  } finally {
    document.body.classList.remove("busy");
  }
}

function setOnline(online, text) {
  els.statusDot.classList.toggle("online", Boolean(online));
  els.statusText.textContent = text;
}

function log(message) {
  const item = document.createElement("span");
  item.textContent = `${new Date().toLocaleTimeString("en-IN", { timeZone: state.config.timeZone })} IST - ${message}`;
  els.logEntries.prepend(item);
  while (els.logEntries.children.length > 18) {
    els.logEntries.lastElementChild.remove();
  }
}

function svgEl(name, attrs = {}, text = "") {
  const element = document.createElementNS("http://www.w3.org/2000/svg", name);
  for (const [key, value] of Object.entries(attrs)) {
    element.setAttribute(key, value);
  }
  if (text) {
    element.textContent = text;
  }
  return element;
}

function loadJson(key, fallback) {
  try {
    const value = localStorage.getItem(key);
    return value ? JSON.parse(value) : fallback;
  } catch {
    return fallback;
  }
}

function hashNumber(value) {
  let hash = 0;
  for (const char of String(value || "")) {
    hash = (hash * 31 + char.charCodeAt(0)) >>> 0;
  }
  return hash;
}

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

function trimMiddle(value, max) {
  const text = String(value || "");
  if (text.length <= max) return text;
  const left = Math.ceil((max - 3) / 2);
  const right = Math.floor((max - 3) / 2);
  return `${text.slice(0, left)}...${text.slice(-right)}`;
}

function firstWords(text, count) {
  return String(text || "").split(/\s+/).filter(Boolean).slice(0, count).join(" ");
}

function firstUrl(text) {
  return String(text || "").match(/https?:\/\/[^\s)]+/)?.[0] || "";
}

function unique(values) {
  return [...new Set(values.map((value) => String(value || "").trim().toLowerCase()).filter(Boolean))];
}

function slugify(value) {
  return String(value || "project")
    .toLowerCase()
    .replace(/[^a-z0-9_-]+/g, "_")
    .replace(/_+/g, "_")
    .replace(/^_+|_+$/g, "")
    .slice(0, 72) || "project";
}

function titleCase(value) {
  return String(value || "")
    .split(/[-_\s]+/)
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

function escapeClass(value) {
  return slugify(value).replaceAll("_", "-");
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

async function copyText(text, successMessage) {
  if (!text) {
    log("Nothing to copy.");
    return;
  }
  await navigator.clipboard.writeText(text);
  log(successMessage);
}
