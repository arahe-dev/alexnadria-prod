import {
  DEFAULT_DOCUMENT,
  EDGE_RELATIONS,
  NODE_STATUSES,
  NODE_TYPES,
  VIEW_MODES,
  applyOps,
  buildImportOpsFromMemories,
  documentToMermaid,
  memoryToNode,
  normalizeDocument,
  normalizeId,
  normalizeViewMode,
  parseMermaidDocument,
  projectBoard,
  stableHash,
  titleCase,
  validateDocument,
} from "./board-model.js";

const MERMAID_CDN = "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
const STORAGE_KEY = "alexandria_mermaid_board_source_v0";
const API_STORAGE_KEY = "alexandria_mermaid_board_api_base";
const ALEXANDRIA_STORAGE_KEY = "alexandria_mermaid_board_alexandria_api";
const VIEW_MODE_STORAGE_KEY = "alexandria_mermaid_board_view_mode";
const ZOOM_STORAGE_KEY = "alexandria_mermaid_board_zoom";
const AUTOSAVE_STORAGE_KEY = "alexandria_mermaid_board_autosave";
const DEFAULT_BACKEND_BASE = window.location.origin;
const DEFAULT_ALEXANDRIA_API = new URLSearchParams(window.location.search).get("api") || "http://127.0.0.1:8767";

const state = {
  mermaid: null,
  renderCount: 0,
  source: "",
  doc: normalizeDocument(DEFAULT_DOCUMENT),
  viewDoc: normalizeDocument(DEFAULT_DOCUMENT),
  viewSource: "",
  viewMode: normalizeViewMode(localStorage.getItem(VIEW_MODE_STORAGE_KEY) || "advanced"),
  zoom: Number(localStorage.getItem(ZOOM_STORAGE_KEY) || "1") || 1,
  autoSave: localStorage.getItem(AUTOSAVE_STORAGE_KEY) === "true",
  autoSaveTimer: null,
  snapshots: [],
  history: { past: [], future: [] },
  selectedId: "mermaid_board",
  selectedEdgeId: "",
  lastSearchItems: [],
  backendBase: localStorage.getItem(API_STORAGE_KEY) || DEFAULT_BACKEND_BASE,
  alexandriaApi: localStorage.getItem(ALEXANDRIA_STORAGE_KEY) || DEFAULT_ALEXANDRIA_API,
  pendingOps: [],
  dirty: false,
};

const els = {};

document.addEventListener("DOMContentLoaded", async () => {
  bindElements();
  populateStaticSelects();
  bindEvents();
  await loadMermaid();
  await loadInitialBoard();
  exposeHooks();
  renderAll();
});

function bindElements() {
  for (const id of [
    "backendStatus",
    "renderStatus",
    "boardTitle",
    "focusCanvasButton",
    "sourceEditor",
    "applySourceButton",
    "formatSourceButton",
    "copySourceButton",
    "saveBackendButton",
    "loadBackendButton",
    "backendBaseInput",
    "autoSaveInput",
    "snapshotButton",
    "loadSnapshotsButton",
    "snapshotSelect",
    "loadSnapshotButton",
    "boardTitleInput",
    "boardDirectionInput",
    "updateBoardSettingsButton",
    "alexandriaApiInput",
    "searchInput",
    "searchButton",
    "recentMemoriesButton",
    "importSearchButton",
    "fetchProofButton",
    "ingestSelectedButton",
    "briefingQuery",
    "briefingButton",
    "nodeList",
    "edgeList",
    "mermaidCanvas",
    "selectionTitle",
    "selectionMeta",
    "selectionContext",
    "nodeLabelInput",
    "nodeTypeInput",
    "nodeStatusInput",
    "nodeSummaryInput",
    "nodeSourceInput",
    "edgeInspectorRelationInput",
    "updateNodeButton",
    "duplicateSelectedButton",
    "deleteSelectedButton",
    "addNodeLabel",
    "addNodeType",
    "addNodeStatus",
    "addNodeSummary",
    "addNodeTags",
    "addNodeGroup",
    "addNodeButton",
    "edgeFromInput",
    "edgeToInput",
    "edgeRelationInput",
    "edgeLabelInput",
    "addEdgeButton",
    "groupLabelInput",
    "addGroupButton",
    "aiInstructionInput",
    "aiHealthButton",
    "aiProposeButton",
    "opsEditor",
    "opsPreview",
    "loadQueuedOpsButton",
    "previewOpsButton",
    "applyOpsButton",
    "sampleOpsButton",
    "eventLog",
    "viewModeSelect",
    "boardSearchInput",
    "boardSearchButton",
    "undoButton",
    "redoButton",
    "copyViewSourceButton",
    "exportSvgButton",
    "zoomOutButton",
    "zoomInButton",
    "zoomResetButton",
    "zoomFitButton",
    "zoomLabel",
    "validationBox",
    "proofBox",
    "searchResults",
  ]) {
    els[id] = document.getElementById(id);
  }
}

function bindEvents() {
  els.focusCanvasButton.addEventListener("click", () => setCanvasFocus(!document.body.classList.contains("focus-canvas")));
  els.applySourceButton.addEventListener("click", applySourceFromEditor);
  els.formatSourceButton.addEventListener("click", () => {
    state.source = documentToMermaid(state.doc);
    els.sourceEditor.value = state.source;
    setDirty(true);
    renderAll();
  });
  els.copySourceButton.addEventListener("click", () => copyText(state.source, "Mermaid source copied."));
  els.saveBackendButton.addEventListener("click", saveToBackend);
  els.loadBackendButton.addEventListener("click", loadFromBackendAndRender);
  els.autoSaveInput.addEventListener("change", () => {
    state.autoSave = els.autoSaveInput.checked;
    localStorage.setItem(AUTOSAVE_STORAGE_KEY, String(state.autoSave));
    if (state.autoSave && state.dirty) scheduleAutoSave();
  });
  els.snapshotButton.addEventListener("click", saveSnapshot);
  els.loadSnapshotsButton.addEventListener("click", loadSnapshots);
  els.loadSnapshotButton.addEventListener("click", loadSelectedSnapshot);
  els.updateBoardSettingsButton.addEventListener("click", updateBoardSettings);
  els.backendBaseInput.addEventListener("change", () => {
    state.backendBase = normalizeBase(els.backendBaseInput.value || DEFAULT_BACKEND_BASE);
    localStorage.setItem(API_STORAGE_KEY, state.backendBase);
  });
  els.alexandriaApiInput.addEventListener("change", () => {
    state.alexandriaApi = normalizeBase(els.alexandriaApiInput.value || DEFAULT_ALEXANDRIA_API);
    localStorage.setItem(ALEXANDRIA_STORAGE_KEY, state.alexandriaApi);
  });
  els.searchButton.addEventListener("click", searchAlexandria);
  els.recentMemoriesButton.addEventListener("click", loadRecentMemories);
  els.importSearchButton.addEventListener("click", importSearchResults);
  els.fetchProofButton.addEventListener("click", fetchSelectedProof);
  els.ingestSelectedButton.addEventListener("click", ingestSelectedToAlexandria);
  els.briefingButton.addEventListener("click", generateBriefing);
  els.viewModeSelect.addEventListener("change", () => setViewMode(els.viewModeSelect.value));
  els.boardSearchButton.addEventListener("click", () => findBoardItem(els.boardSearchInput.value));
  els.boardSearchInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter") findBoardItem(els.boardSearchInput.value);
  });
  els.undoButton.addEventListener("click", undoBoardChange);
  els.redoButton.addEventListener("click", redoBoardChange);
  els.copyViewSourceButton.addEventListener("click", () => copyText(state.viewSource || state.source, "Projected Mermaid source copied."));
  els.exportSvgButton.addEventListener("click", exportRenderedSvg);
  els.zoomOutButton.addEventListener("click", () => setZoom(state.zoom - 0.1));
  els.zoomInButton.addEventListener("click", () => setZoom(state.zoom + 0.1));
  els.zoomResetButton.addEventListener("click", () => setZoom(1));
  els.zoomFitButton.addEventListener("click", fitZoomToCanvas);
  els.updateNodeButton.addEventListener("click", updateSelectedFromInspector);
  els.duplicateSelectedButton.addEventListener("click", duplicateSelected);
  els.deleteSelectedButton.addEventListener("click", deleteSelected);
  els.addNodeButton.addEventListener("click", addNodeFromForm);
  els.addEdgeButton.addEventListener("click", addEdgeFromForm);
  els.addGroupButton.addEventListener("click", groupSelectedNode);
  document.querySelectorAll("[data-quick-node-type]").forEach((button) => {
    button.addEventListener("click", () => quickNodeType(button.dataset.quickNodeType));
  });
  document.querySelectorAll("[data-quick-status]").forEach((button) => {
    button.addEventListener("click", () => setSelectedStatus(button.dataset.quickStatus));
  });
  els.aiHealthButton.addEventListener("click", checkAiHealth);
  els.aiProposeButton.addEventListener("click", proposeAiOps);
  els.loadQueuedOpsButton.addEventListener("click", loadQueuedOps);
  els.previewOpsButton.addEventListener("click", previewOpsFromEditor);
  els.applyOpsButton.addEventListener("click", applyOpsFromEditor);
  els.sampleOpsButton.addEventListener("click", writeSampleOps);
  els.sourceEditor.addEventListener("input", () => setDirty(true));
  document.addEventListener("keydown", handleKeyboardShortcuts);
}

async function loadMermaid() {
  try {
    const module = await import(MERMAID_CDN);
    state.mermaid = module.default;
    state.mermaid.initialize({
      startOnLoad: false,
      securityLevel: "loose",
      theme: "base",
      maxTextSize: 2000000,
      flowchart: { useMaxWidth: true, htmlLabels: true, curve: "basis", defaultRenderer: "elk" },
    });
    status("renderStatus", "Mermaid loaded", "ok");
  } catch (error) {
    status("renderStatus", `Mermaid failed to load: ${error.message}`, "bad");
  }
}

async function loadInitialBoard() {
  els.backendBaseInput.value = state.backendBase;
  els.autoSaveInput.checked = state.autoSave;
  els.alexandriaApiInput.value = state.alexandriaApi;
  const loaded = await loadFromBackend({ silent: true });
  if (loaded) {
    status("backendStatus", "Loaded from Rust harness", "ok");
    return;
  }
  const stored = localStorage.getItem(STORAGE_KEY);
  if (stored) {
    state.source = stored;
    state.doc = parseMermaidDocument(stored);
    status("backendStatus", "Loaded browser cache", "busy");
  } else {
    state.doc = normalizeDocument(DEFAULT_DOCUMENT);
    state.source = documentToMermaid(state.doc);
    status("backendStatus", "New local board", "busy");
  }
  els.sourceEditor.value = state.source;
}

function renderAll() {
  state.doc = normalizeDocument(state.doc);
  state.source = state.source || documentToMermaid(state.doc);
  state.viewDoc = projectBoard(state.doc, state.viewMode, { seedIds: [state.selectedId, state.selectedEdgeId].filter(Boolean) });
  state.viewSource = documentToMermaid(state.viewDoc);
  els.boardTitle.textContent = state.doc.title;
  els.boardTitleInput.value = state.doc.title;
  els.boardDirectionInput.value = state.doc.direction;
  els.sourceEditor.value = state.source;
  els.viewModeSelect.value = state.viewMode;
  renderHistoryControls();
  renderZoomLabel();
  renderValidation();
  renderLists();
  renderInspector();
  renderEventLog();
  renderMermaid();
}

async function renderMermaid() {
  if (!state.mermaid) {
    els.mermaidCanvas.textContent = "Mermaid renderer unavailable. Edit source and use hooks/API until CDN/module is available.";
    return;
  }
  const id = `amb_${++state.renderCount}_${Date.now()}`;
  status("renderStatus", "Rendering Mermaid...", "busy");
  try {
    const result = await state.mermaid.render(id, state.viewSource || state.source);
    els.mermaidCanvas.innerHTML = result.svg;
    if (typeof result.bindFunctions === "function") result.bindFunctions(els.mermaidCanvas);
    wireSvgInteractivity();
    applyZoom();
    status("renderStatus", "Rendered", "ok");
  } catch (error) {
    els.mermaidCanvas.innerHTML = `<pre class="render-error"></pre>`;
    els.mermaidCanvas.querySelector("pre").textContent = String(error?.message || error);
    status("renderStatus", "Render failed", "bad");
  }
}

function wireSvgInteractivity() {
  const svg = els.mermaidCanvas.querySelector("svg");
  if (!svg) return;
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", state.viewDoc?.title || state.doc.title);
  const viewDoc = currentViewDoc();
  const nodesById = new Map(viewDoc.nodes.map((node) => [node.id, node]));

  for (const group of svg.querySelectorAll("g.node, g.flowchart-label")) {
    const text = group.textContent?.replace(/\s+/g, " ").trim().toLowerCase() || "";
    const rawId = group.id || "";
    const node = [...nodesById.values()].find((candidate) => rawId.includes(candidate.id) || text.includes(candidate.label.toLowerCase()));
    if (!node) continue;
    group.classList.add("amb-clickable");
    if (node.id === state.selectedId) group.classList.add("amb-selected-node");
    group.addEventListener("click", (event) => {
      event.preventDefault();
      event.stopPropagation();
      selectNode(node.id);
    });
  }

  for (const path of svg.querySelectorAll("g.edgePath, path.flowchart-link")) {
    const label = path.textContent?.replace(/\s+/g, " ").trim().toLowerCase() || "";
    const edge = [...viewDoc.edges].find((candidate) => label && (candidate.label || candidate.relation || "").toLowerCase().includes(label));
    if (!edge) continue;
    path.classList.add("amb-clickable");
    path.addEventListener("click", (event) => {
      event.preventDefault();
      event.stopPropagation();
      selectEdge(edge.id);
    });
  }

  els.mermaidCanvas.addEventListener("click", (event) => {
    if (event.target === els.mermaidCanvas || event.target === svg) {
      state.selectedId = "";
      state.selectedEdgeId = "";
      renderInspector();
      renderLists();
    }
  }, { once: true });
}

function applySourceFromEditor() {
  const source = els.sourceEditor.value;
  const parsed = parseMermaidDocument(source);
  const validation = validateDocument(parsed);
  if (!validation.valid) {
    renderValidation(validation.errors);
    return;
  }
  pushHistory();
  state.doc = parsed;
  state.source = source;
  localStorage.setItem(STORAGE_KEY, state.source);
  setDirty(true);
  renderAll();
}

function renderValidation(extraErrors = []) {
  const validation = validateDocument(state.doc);
  const viewValidation = validateDocument(currentViewDoc());
  const errors = [...validation.errors, ...viewValidation.errors.map((error) => `view: ${error}`), ...extraErrors];
  const mode = VIEW_MODES.find((item) => item.id === state.viewMode) || VIEW_MODES[0];
  if (errors.length) {
    els.validationBox.className = "validation bad";
    els.validationBox.textContent = errors.join("\n");
  } else {
    els.validationBox.className = "validation ok";
    els.validationBox.textContent = `${mode.label}: ${currentViewDoc().nodes.length}/${state.doc.nodes.length} nodes, ${currentViewDoc().edges.length}/${state.doc.edges.length} edges. Canonical Mermaid stays editable.`;
  }
}

function currentViewDoc() {
  return state.viewDoc || state.doc;
}

function pushHistory() {
  state.history.past.push(normalizeDocument(state.doc));
  if (state.history.past.length > 80) state.history.past.shift();
  state.history.future = [];
  renderHistoryControls();
}

function undoBoardChange() {
  const previous = state.history.past.pop();
  if (!previous) return;
  state.history.future.push(normalizeDocument(state.doc));
  state.doc = previous;
  state.source = documentToMermaid(state.doc);
  localStorage.setItem(STORAGE_KEY, state.source);
  setDirty(true);
  renderAll();
}

function redoBoardChange() {
  const next = state.history.future.pop();
  if (!next) return;
  state.history.past.push(normalizeDocument(state.doc));
  state.doc = next;
  state.source = documentToMermaid(state.doc);
  localStorage.setItem(STORAGE_KEY, state.source);
  setDirty(true);
  renderAll();
}

function renderHistoryControls() {
  if (!els.undoButton || !els.redoButton) return;
  els.undoButton.disabled = state.history.past.length === 0;
  els.redoButton.disabled = state.history.future.length === 0;
}

function findBoardItem(query) {
  const needle = String(query || "").trim().toLowerCase();
  if (!needle) return null;
  const match = currentViewDoc().nodes.find((node) => [node.id, node.label, node.summary, ...(node.tags || [])]
    .filter(Boolean)
    .join(" ")
    .toLowerCase()
    .includes(needle));
  if (!match) {
    status("renderStatus", `No node matching "${needle}"`, "busy");
    return null;
  }
  selectNode(match.id);
  status("renderStatus", `Found ${match.label}`, "ok");
  return match;
}

function setZoom(value) {
  state.zoom = Math.max(0.35, Math.min(2.5, Number(value) || 1));
  localStorage.setItem(ZOOM_STORAGE_KEY, String(state.zoom));
  renderZoomLabel();
  applyZoom();
}

function setCanvasFocus(enabled) {
  document.body.classList.toggle("focus-canvas", Boolean(enabled));
  els.focusCanvasButton.textContent = enabled ? "Exit focus" : "Focus canvas";
  window.setTimeout(fitZoomToCanvas, 80);
  return Boolean(enabled);
}

function renderZoomLabel() {
  if (els.zoomLabel) els.zoomLabel.textContent = `${Math.round(state.zoom * 100)}%`;
}

function applyZoom() {
  const svg = els.mermaidCanvas?.querySelector("svg");
  if (!svg) return;
  svg.style.transformOrigin = "top left";
  svg.style.transform = `scale(${state.zoom})`;
  svg.style.marginRight = `${Math.max(0, state.zoom - 1) * 100}%`;
  svg.style.marginBottom = `${Math.max(0, state.zoom - 1) * 100}%`;
}

function fitZoomToCanvas() {
  const svg = els.mermaidCanvas?.querySelector("svg");
  if (!svg) return;
  const viewBox = svg.viewBox?.baseVal;
  let width = viewBox?.width || svg.getBoundingClientRect().width || 1;
  if (!width || width < 10) width = 920;
  const available = Math.max(320, els.mermaidCanvas.clientWidth - 56);
  setZoom(available / width);
}

function getRenderedSvg() {
  const svg = els.mermaidCanvas?.querySelector("svg");
  return svg ? svg.outerHTML : "";
}

function exportRenderedSvg() {
  const svgText = getRenderedSvg();
  if (!svgText) {
    status("renderStatus", "No SVG to export yet", "bad");
    return null;
  }
  const blob = new Blob([svgText], { type: "image/svg+xml;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `${normalizeId(state.doc.title, "alexandria_board")}_${state.viewMode}.svg`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
  status("renderStatus", "SVG exported", "ok");
  return svgText;
}

function isTypingTarget(target) {
  return Boolean(target?.closest?.("input, textarea, select, [contenteditable='true']"));
}

function handleKeyboardShortcuts(event) {
  const mod = event.ctrlKey || event.metaKey;
  const key = event.key.toLowerCase();
  if (mod && key === "s") {
    event.preventDefault();
    saveToBackend();
    return;
  }
  if (mod && key === "f") {
    event.preventDefault();
    els.boardSearchInput.focus();
    els.boardSearchInput.select();
    return;
  }
  if (isTypingTarget(event.target)) return;
  if (mod && key === "z" && event.shiftKey) {
    event.preventDefault();
    redoBoardChange();
  } else if (mod && key === "z") {
    event.preventDefault();
    undoBoardChange();
  } else if (mod && key === "y") {
    event.preventDefault();
    redoBoardChange();
  } else if (mod && key === "d") {
    event.preventDefault();
    duplicateSelected();
  } else if (mod && key === "b") {
    event.preventDefault();
    setCanvasFocus(!document.body.classList.contains("focus-canvas"));
  } else if (key === "escape" && document.body.classList.contains("focus-canvas")) {
    event.preventDefault();
    setCanvasFocus(false);
  } else if (key === "delete" || key === "backspace") {
    event.preventDefault();
    deleteSelected();
  }
}

function renderLists() {
  const viewDoc = currentViewDoc();
  els.nodeList.replaceChildren(...viewDoc.nodes.map((node) => {
    const button = document.createElement("button");
    button.className = `list-item ${node.id === state.selectedId ? "active" : ""}`;
    button.type = "button";
    button.innerHTML = `<strong>${escapeHtml(node.label)}</strong><span>${escapeHtml(node.type)} · ${escapeHtml(node.status)}</span>`;
    button.addEventListener("click", () => selectNode(node.id));
    return button;
  }));
  els.edgeList.replaceChildren(...viewDoc.edges.map((edge) => {
    const button = document.createElement("button");
    button.className = `list-item ${edge.id === state.selectedEdgeId ? "active" : ""}`;
    button.type = "button";
    button.innerHTML = `<strong>${escapeHtml(edge.from)} → ${escapeHtml(edge.to)}</strong><span>${escapeHtml(edge.label || edge.relation)}</span>`;
    button.addEventListener("click", () => selectEdge(edge.id));
    return button;
  }));
  fillSelect(els.edgeFromInput, state.doc.nodes.map((node) => [node.id, node.label]));
  fillSelect(els.edgeToInput, state.doc.nodes.map((node) => [node.id, node.label]));
}

function renderInspector() {
  const canonicalNode = state.doc.nodes.find((item) => item.id === state.selectedId);
  const canonicalEdge = state.doc.edges.find((item) => item.id === state.selectedEdgeId);
  const node = canonicalNode || currentViewDoc().nodes.find((item) => item.id === state.selectedId);
  const edge = canonicalEdge || currentViewDoc().edges.find((item) => item.id === state.selectedEdgeId);
  if (node) {
    els.selectionTitle.textContent = node.label;
    const projectionOnly = canonicalNode ? "" : " · projection-only";
    els.selectionMeta.textContent = `${node.id} · ${node.type} · ${node.status}${projectionOnly}`;
    els.nodeLabelInput.value = node.label || "";
    els.nodeTypeInput.value = node.type || "note";
    els.nodeStatusInput.value = node.status || "active";
    els.edgeInspectorRelationInput.value = "related_to";
    els.nodeSummaryInput.value = node.summary || "";
    els.nodeSourceInput.value = node.source_id || node.route_id || "";
    renderSelectionContext(node, null);
  } else if (edge) {
    els.selectionTitle.textContent = `${edge.from} → ${edge.to}`;
    els.selectionMeta.textContent = `${edge.id} · ${edge.relation}`;
    els.nodeLabelInput.value = edge.label || edge.relation || "";
    els.nodeTypeInput.value = "note";
    els.nodeStatusInput.value = edge.status || "active";
    els.edgeInspectorRelationInput.value = edge.relation || "related_to";
    els.nodeSummaryInput.value = JSON.stringify(edge, null, 2);
    els.nodeSourceInput.value = "";
    renderSelectionContext(null, edge);
  } else {
    els.selectionTitle.textContent = "No selection";
    els.selectionMeta.textContent = "Click a Mermaid node or list item.";
    els.nodeLabelInput.value = "";
    els.edgeInspectorRelationInput.value = "related_to";
    els.nodeSummaryInput.value = "";
    els.nodeSourceInput.value = "";
    renderSelectionContext(null, null);
  }
}

function renderSelectionContext(node, edge) {
  if (!els.selectionContext) return;
  if (node) {
    const viewDoc = currentViewDoc();
    const incident = viewDoc.edges.filter((item) => item.from === node.id || item.to === node.id).slice(0, 12);
    if (!incident.length) {
      els.selectionContext.textContent = "No visible neighbors in this view.";
      return;
    }
    const rows = incident.map((item) => {
      const neighborId = item.from === node.id ? item.to : item.from;
      const neighbor = viewDoc.nodes.find((candidate) => candidate.id === neighborId);
      const button = document.createElement("button");
      button.type = "button";
      button.innerHTML = `<strong>${escapeHtml(item.from === node.id ? "out" : "in")}</strong> ${escapeHtml(item.relation)} · ${escapeHtml(neighbor?.label || neighborId)}`;
      button.addEventListener("click", () => selectNode(neighborId));
      return button;
    });
    els.selectionContext.replaceChildren(...rows);
    return;
  }
  if (edge) {
    const from = currentViewDoc().nodes.find((item) => item.id === edge.from);
    const to = currentViewDoc().nodes.find((item) => item.id === edge.to);
    const fromButton = document.createElement("button");
    fromButton.type = "button";
    fromButton.textContent = `From: ${from?.label || edge.from}`;
    fromButton.addEventListener("click", () => selectNode(edge.from));
    const toButton = document.createElement("button");
    toButton.type = "button";
    toButton.textContent = `To: ${to?.label || edge.to}`;
    toButton.addEventListener("click", () => selectNode(edge.to));
    els.selectionContext.replaceChildren(fromButton, toButton);
    return;
  }
  els.selectionContext.textContent = "Select a node to see neighbors.";
}

function renderEventLog() {
  const rows = [...(state.doc.events || [])].slice(-18).reverse();
  els.eventLog.replaceChildren(...rows.map((event) => {
    const div = document.createElement("div");
    div.className = "event-row";
    div.innerHTML = `<time>${escapeHtml(event.at || "")}</time><strong>${escapeHtml(event.actor || "system")}</strong><span>${escapeHtml(event.summary || event.action || "event")}</span>`;
    return div;
  }));
}

function selectNode(id) {
  state.selectedId = id;
  state.selectedEdgeId = "";
  if (state.viewMode === "focus") {
    renderAll();
    return;
  }
  renderLists();
  renderInspector();
  renderMermaid();
}

function selectEdge(id) {
  state.selectedEdgeId = id;
  state.selectedId = "";
  if (state.viewMode === "focus") {
    renderAll();
    return;
  }
  renderLists();
  renderInspector();
}

function setViewMode(mode) {
  state.viewMode = normalizeViewMode(mode);
  localStorage.setItem(VIEW_MODE_STORAGE_KEY, state.viewMode);
  renderAll();
}

function updateBoardSettings() {
  mutateWithOps([{ op: "update_board", patch: {
    title: els.boardTitleInput.value,
    direction: els.boardDirectionInput.value,
  } }], "human");
}

function updateSelectedFromInspector() {
  if (state.selectedEdgeId) {
    if (!state.doc.edges.some((edge) => edge.id === state.selectedEdgeId)) {
      renderValidation(["Selected edge is projection-only; switch to Advanced/raw before editing."]);
      return;
    }
    mutateWithOps([{ op: "update_edge", id: state.selectedEdgeId, patch: {
      label: els.nodeLabelInput.value,
      relation: els.edgeInspectorRelationInput.value,
      status: els.nodeStatusInput.value,
    } }], "human");
    return;
  }
  if (!state.selectedId) return;
  if (!state.doc.nodes.some((node) => node.id === state.selectedId)) {
    renderValidation(["Selected item is projection-only; switch to Advanced/raw or select a canonical node before editing."]);
    return;
  }
  const patch = {
    label: els.nodeLabelInput.value,
    type: els.nodeTypeInput.value,
    status: els.nodeStatusInput.value,
    summary: els.nodeSummaryInput.value,
  };
  const sourceRef = els.nodeSourceInput.value.trim();
  if (sourceRef.startsWith("route_")) patch.route_id = sourceRef;
  else if (sourceRef) patch.source_id = sourceRef;
  mutateWithOps([{ op: "update_node", id: state.selectedId, patch }], "human");
}

function setSelectedStatus(status) {
  if (!NODE_STATUSES.includes(status)) return;
  if (state.selectedId) {
    mutateWithOps([{ op: "update_node", id: state.selectedId, patch: { status, ...(status === "stale" ? { staleness: "stale" } : {}) } }], "human");
  } else if (state.selectedEdgeId) {
    mutateWithOps([{ op: "update_edge", id: state.selectedEdgeId, patch: { status } }], "human");
  }
}

function duplicateSelected() {
  const node = state.doc.nodes.find((item) => item.id === state.selectedId);
  if (!node) {
    renderValidation(["Select a canonical node to duplicate."]);
    return;
  }
  const copy = {
    ...node,
    id: `${node.id}_copy`,
    label: `${node.label} copy`,
    status: "proposed",
    metadata: { ...(node.metadata || {}), duplicated_from: node.id },
  };
  mutateWithOps([{ op: "add_node", node: copy }], "human");
}

function deleteSelected() {
  if (state.selectedId) {
    const node = state.doc.nodes.find((item) => item.id === state.selectedId);
    if (!node) {
      renderValidation(["Projection-only nodes cannot be deleted; switch to Advanced/raw first."]);
      return;
    }
    if (!window.confirm(`Delete node "${node.label}" and its incident edges?`)) return;
    state.selectedId = "";
    mutateWithOps([{ op: "delete_node", id: node.id }], "human");
    return;
  }
  if (state.selectedEdgeId) {
    const edge = state.doc.edges.find((item) => item.id === state.selectedEdgeId);
    if (!edge) {
      renderValidation(["Projection-only edges cannot be deleted; switch to Advanced/raw first."]);
      return;
    }
    if (!window.confirm(`Delete edge ${edge.from} → ${edge.to}?`)) return;
    state.selectedEdgeId = "";
    mutateWithOps([{ op: "delete_edge", id: edge.id }], "human");
  }
}

function addNodeFromForm() {
  const label = els.addNodeLabel.value.trim();
  if (!label) return;
  const group = normalizeId(els.addNodeGroup.value, "");
  const node = {
    id: normalizeId(label, "node"),
    label,
    type: els.addNodeType.value,
    status: els.addNodeStatus.value || "active",
    summary: els.addNodeSummary.value.trim(),
    tags: splitTags(els.addNodeTags.value),
    ...(group ? { group } : {}),
  };
  mutateWithOps([{ op: "add_node", node }], "human");
  els.addNodeLabel.value = "";
  els.addNodeSummary.value = "";
  els.addNodeTags.value = "";
}

function addEdgeFromForm() {
  if (!els.edgeFromInput.value || !els.edgeToInput.value || els.edgeFromInput.value === els.edgeToInput.value) return;
  mutateWithOps([{ op: "add_edge", edge: {
    from: els.edgeFromInput.value,
    to: els.edgeToInput.value,
    relation: els.edgeRelationInput.value,
    label: els.edgeLabelInput.value || els.edgeRelationInput.value,
  } }], "human");
  els.edgeLabelInput.value = "";
}

function quickNodeType(type) {
  if (!NODE_TYPES.includes(type)) return;
  els.addNodeType.value = type;
  if (!els.addNodeLabel.value.trim()) {
    els.addNodeLabel.value = type === "memory" ? "New memory" : type === "agent_run" ? "New agent run" : `New ${titleCase(type)}`;
    els.addNodeLabel.select();
  }
}

function groupSelectedNode() {
  const node = state.doc.nodes.find((item) => item.id === state.selectedId);
  if (!node) {
    renderValidation(["Select a canonical node to group."]);
    return;
  }
  const label = els.groupLabelInput.value.trim();
  if (!label) return;
  const id = normalizeId(label, "group");
  mutateWithOps([
    { op: "add_group", id, label, node_ids: [node.id] },
    { op: "update_node", id: node.id, patch: { group: id } },
  ], "human");
}

function splitTags(value) {
  return String(value || "")
    .split(/[#,\n]/)
    .map((tag) => tag.trim())
    .filter(Boolean)
    .slice(0, 24);
}

async function loadQueuedOps() {
  try {
    const payload = await getJson(`${normalizeBase(state.backendBase)}/api/ops`);
    const queue = payload.ops_queue || [];
    if (!queue.length) {
      renderOpsPreview({ ok: false, error: "No queued ops in the Rust harness yet." });
      return [];
    }
    const latest = queue[0]?.payload || queue[0];
    els.opsEditor.value = JSON.stringify(latest, null, 2);
    previewOpsFromEditor();
    status("backendStatus", `Loaded ${queue.length} queued op proposal(s)`, "ok");
    return queue;
  } catch (error) {
    renderOpsPreview({ ok: false, error: `Load queued ops failed: ${error.message}` });
    status("backendStatus", `Ops queue failed: ${error.message}`, "bad");
    return [];
  }
}

function readOpsFromEditor() {
  const value = JSON.parse(els.opsEditor.value || "[]");
  return Array.isArray(value) ? value : value.ops || [value];
}

function previewOpsFromEditor() {
  try {
    const ops = readOpsFromEditor();
    const preview = previewOps(ops);
    renderOpsPreview(preview);
    return preview;
  } catch (error) {
    renderOpsPreview({ ok: false, error: `Invalid ops JSON: ${error.message}` });
    renderValidation([`Invalid ops JSON: ${error.message}`]);
    return null;
  }
}

function previewOps(ops) {
  const before = normalizeDocument(state.doc);
  const after = applyOps(before, ops, "preview");
  const validation = validateDocument(after);
  return {
    ok: validation.valid,
    errors: validation.errors,
    before,
    after,
    summary: summarizeDocumentDiff(before, after),
    source: documentToMermaid(after),
  };
}

function renderOpsPreview(preview) {
  if (!preview) return;
  els.opsPreview.className = `ops-preview ${preview.ok ? "ok" : "bad"}`;
  if (!preview.ok) {
    els.opsPreview.textContent = preview.error || preview.errors?.join("\n") || "Preview failed.";
    return;
  }
  els.opsPreview.textContent = [
    `Preview: ${preview.after.nodes.length} nodes, ${preview.after.edges.length} edges, ${preview.after.groups.length} groups`,
    ...preview.summary,
  ].join("\n");
}

function summarizeDocumentDiff(before, after) {
  const beforeNodes = new Map(before.nodes.map((node) => [node.id, node]));
  const afterNodes = new Map(after.nodes.map((node) => [node.id, node]));
  const beforeEdges = new Map(before.edges.map((edge) => [edge.id, edge]));
  const afterEdges = new Map(after.edges.map((edge) => [edge.id, edge]));
  const lines = [];
  for (const [id, node] of afterNodes) {
    const prior = beforeNodes.get(id);
    if (!prior) lines.push(`+ node ${id}: ${node.label}`);
    else if (JSON.stringify({ label: prior.label, type: prior.type, status: prior.status, summary: prior.summary }) !== JSON.stringify({ label: node.label, type: node.type, status: node.status, summary: node.summary })) {
      lines.push(`~ node ${id}: ${prior.status} → ${node.status}, ${prior.label} → ${node.label}`);
    }
  }
  for (const id of beforeNodes.keys()) if (!afterNodes.has(id)) lines.push(`- node ${id}`);
  for (const [id, edge] of afterEdges) {
    const prior = beforeEdges.get(id);
    if (!prior) lines.push(`+ edge ${id}: ${edge.from} → ${edge.to} (${edge.relation})`);
    else if (JSON.stringify({ from: prior.from, to: prior.to, relation: prior.relation, label: prior.label, status: prior.status }) !== JSON.stringify({ from: edge.from, to: edge.to, relation: edge.relation, label: edge.label, status: edge.status })) {
      lines.push(`~ edge ${id}: ${prior.relation} → ${edge.relation}`);
    }
  }
  for (const id of beforeEdges.keys()) if (!afterEdges.has(id)) lines.push(`- edge ${id}`);
  return lines.length ? lines.slice(0, 80) : ["No graph changes would be applied."];
}

function applyOpsFromEditor() {
  try {
    const ops = readOpsFromEditor();
    const preview = previewOps(ops);
    renderOpsPreview(preview);
    if (!preview.ok) return;
    mutateWithOps(ops, "agent");
  } catch (error) {
    renderOpsPreview({ ok: false, error: `Invalid ops JSON: ${error.message}` });
    renderValidation([`Invalid ops JSON: ${error.message}`]);
  }
}

async function checkAiHealth() {
  try {
    const health = await getJson(`${normalizeBase(state.backendBase)}/api/ai/health`);
    status(
      "backendStatus",
      `AI ${health.model || "model"}: ${health.token_present ? "token found" : "no token"}`,
      health.token_present ? "ok" : "busy"
    );
  } catch (error) {
    status("backendStatus", `AI health failed: ${error.message}`, "bad");
  }
}

async function proposeAiOps() {
  const instruction = els.aiInstructionInput.value.trim();
  if (!instruction) {
    status("backendStatus", "AI instruction is empty", "bad");
    return;
  }
  status("backendStatus", "DeepSeek proposing graph ops...", "busy");
  try {
    const response = await postJson(`${normalizeBase(state.backendBase)}/api/ai/ops`, {
      instruction,
      selected_id: state.selectedId || state.selectedEdgeId || "",
      view_mode: state.viewMode,
      document: state.doc,
      view_document: currentViewDoc(),
      source: state.source,
    });
    const text = extractModelText(response.raw);
    const parsed = parseOpsFromModelText(text);
    els.opsEditor.value = JSON.stringify(parsed, null, 2);
    previewOpsFromEditor();
    status("backendStatus", `AI proposed ${(parsed.ops || []).length} op(s)`, "ok");
  } catch (error) {
    status("backendStatus", `AI proposal failed: ${error.message}`, "bad");
  }
}

function extractModelText(raw) {
  if (!raw) return "";
  if (typeof raw.output_text === "string" && raw.output_text.trim()) return raw.output_text;
  if (typeof raw.text === "string" && raw.text.trim()) return raw.text;
  const chunks = [];
  if (Array.isArray(raw.output)) {
    for (const item of raw.output) {
      if (typeof item?.content === "string") chunks.push(item.content);
      if (Array.isArray(item?.content)) {
        for (const part of item.content) {
          if (typeof part?.text === "string") chunks.push(part.text);
          if (typeof part?.output_text === "string") chunks.push(part.output_text);
          if (typeof part?.content === "string") chunks.push(part.content);
        }
      }
      if (typeof item?.arguments === "string") chunks.push(item.arguments);
    }
  }
  if (Array.isArray(raw.choices)) {
    for (const choice of raw.choices) {
      if (typeof choice?.message?.content === "string") chunks.push(choice.message.content);
      if (typeof choice?.text === "string") chunks.push(choice.text);
    }
  }
  return chunks.join("\n").trim() || JSON.stringify(raw);
}

function parseOpsFromModelText(text) {
  const stripped = String(text || "").trim().replace(/^```(?:json)?/i, "").replace(/```$/i, "").trim();
  try {
    const parsed = JSON.parse(stripped);
    if (Array.isArray(parsed)) return { rationale: "array response", ops: parsed };
    if (Array.isArray(parsed.ops)) return parsed;
  } catch {
    const start = stripped.indexOf("{");
    const end = stripped.lastIndexOf("}");
    if (start >= 0 && end > start) {
      const parsed = JSON.parse(stripped.slice(start, end + 1));
      if (Array.isArray(parsed.ops)) return parsed;
    }
  }
  throw new Error("model did not return JSON with ops[]");
}

function writeSampleOps() {
  const sample = {
    actor: "agent",
    ops: [
      {
        op: "add_node",
        node: {
          id: "route_proof_cockpit",
          label: "Route proof cockpit",
          type: "route_proof",
          status: "proposed",
          summary: "Surface admitted, supporting, rejected, stale, and conflicting context for the selected task.",
          tags: ["alexandria", "proof"],
        },
      },
      {
        op: "add_edge",
        edge: {
          from: "alexandria_engine",
          to: "route_proof_cockpit",
          relation: "proves",
          label: "explains admission",
        },
      },
    ],
  };
  els.opsEditor.value = JSON.stringify(sample, null, 2);
}

function mutateWithOps(ops, actor = "human") {
  pushHistory();
  state.doc = applyOps(state.doc, ops, actor);
  state.source = documentToMermaid(state.doc);
  localStorage.setItem(STORAGE_KEY, state.source);
  setDirty(true);
  renderAll();
}

async function searchAlexandria() {
  const query = els.searchInput.value.trim();
  if (!query) return;
  const url = `${normalizeBase(state.alexandriaApi)}/search?${new URLSearchParams({ q: query, limit: "8", include_text: "false" })}`;
  try {
    const payload = await getJson(url);
    state.lastSearchItems = payload.items || [];
    renderSearchResults();
  } catch (error) {
    els.searchResults.textContent = `Search failed: ${error.message}`;
  }
}

async function loadRecentMemories() {
  const url = `${normalizeBase(state.alexandriaApi)}/memories?${new URLSearchParams({ limit: "12", offset: "0" })}`;
  try {
    const payload = await getJson(url);
    state.lastSearchItems = payload.items || [];
    renderSearchResults();
    status("backendStatus", `Loaded ${state.lastSearchItems.length}/${payload.total ?? state.lastSearchItems.length} memories`, "ok");
    return state.lastSearchItems;
  } catch (error) {
    els.searchResults.textContent = `Recent memories failed: ${error.message}`;
    status("backendStatus", `Recent memories failed: ${error.message}`, "bad");
    return [];
  }
}

function renderSearchResults() {
  if (!state.lastSearchItems.length) {
    els.searchResults.textContent = "No search results.";
    return;
  }
  els.searchResults.replaceChildren(...state.lastSearchItems.map((item) => {
    const div = document.createElement("div");
    div.className = "search-result";
    div.innerHTML = `<strong>${escapeHtml(item.id)}</strong><span>${escapeHtml(item.text_preview || item.text || item.source_family || "")}</span>`;
    return div;
  }));
}

function importSearchResults() {
  if (!state.lastSearchItems.length) return;
  mutateWithOps(buildImportOpsFromMemories(state.lastSearchItems), "alexandria");
}

function selectedCanonicalNode() {
  return state.doc.nodes.find((node) => node.id === state.selectedId) || null;
}

async function fetchSelectedProof() {
  const node = selectedCanonicalNode();
  const routeId = node?.route_id || (node?.source_id?.startsWith("route_") ? node.source_id : "") || els.briefingQuery.value.trim();
  if (!routeId || !routeId.startsWith("route_")) {
    els.proofBox.textContent = "Select a node with route_id or enter a route_... id in the briefing box.";
    return null;
  }
  try {
    const proof = await getJson(`${normalizeBase(state.alexandriaApi)}/proof/${encodeURIComponent(routeId)}`);
    const summary = proof.route_summary || {
      route_id: proof.route_id || routeId,
      decision: proof.decision,
      selected_ids: proof.selected_ids,
    };
    els.proofBox.textContent = JSON.stringify(summary, null, 2);
    status("backendStatus", `Fetched proof ${routeId.slice(-8)}`, "ok");
    return proof;
  } catch (error) {
    els.proofBox.textContent = `Proof fetch failed: ${error.message}`;
    status("backendStatus", `Proof failed: ${error.message}`, "bad");
    return null;
  }
}

async function ingestSelectedToAlexandria() {
  const node = selectedCanonicalNode();
  if (!node) {
    els.proofBox.textContent = "Select a canonical node to ingest as an Alexandria memory.";
    return null;
  }
  const text = [node.label, node.summary].filter(Boolean).join("\n\n").trim();
  if (!text) {
    els.proofBox.textContent = "Selected node has no label/summary text to ingest.";
    return null;
  }
  if (!window.confirm(`Ingest selected node "${node.label}" into Alexandria memory?`)) return null;
  const payload = {
    items: [{
      id: node.source_id || node.id,
      text,
      source_family: "board_memory",
      authority: node.authority || "medium",
      staleness: node.staleness || (node.status === "stale" ? "stale" : "current"),
      tags: [...new Set([...(node.tags || []), "mermaid-board", "human-curated"])].slice(0, 16),
      aliases: [node.label, node.id].filter(Boolean),
    }],
  };
  try {
    const result = await postJson(`${normalizeBase(state.alexandriaApi)}/ingest`, payload);
    const importedId = result.ids?.[0];
    if (importedId) mutateWithOps([{ op: "update_node", id: node.id, patch: { source_id: importedId, authority: node.authority || "medium" } }], "alexandria");
    els.proofBox.textContent = JSON.stringify({ ingest: { ingested: result.ingested, ids: result.ids, memory_count: result.memory_count } }, null, 2);
    status("backendStatus", `Ingested ${result.ingested || 0} memory`, "ok");
    return result;
  } catch (error) {
    els.proofBox.textContent = `Ingest failed: ${error.message}`;
    status("backendStatus", `Ingest failed: ${error.message}`, "bad");
    return null;
  }
}

async function generateBriefing() {
  const selectedNodes = state.selectedId
    ? state.doc.nodes.filter((node) => node.id === state.selectedId)
    : state.doc.nodes.filter((node) => node.status === "running" || node.status === "active").slice(0, 6);
  const query = els.briefingQuery.value.trim() || selectedNodes.map((node) => `${node.label}: ${node.summary || ""}`).join("\n") || state.doc.title;
  try {
    const payload = await postJson(`${normalizeBase(state.alexandriaApi)}/packet`, {
      query,
      strategy: "helper-lazy",
      include_proof: true,
      max_evidence_items: 6,
    });
    const routeId = payload.route_id || `route_${stableHash(query)}`;
    const briefId = `brief_${stableHash(routeId)}`;
    const proofId = `proof_${stableHash(routeId)}`;
    const selectedIds = payload.selected_ids || [];
    const ops = [
      { op: "add_group", id: "briefings", label: "Briefings", node_ids: [briefId, proofId] },
      {
        op: "add_node",
        node: {
          id: briefId,
          label: `Briefing ${routeId.slice(-8)}`,
          type: "briefing",
          status: selectedIds.length ? "active" : "proposed",
          route_id: routeId,
          summary: `${selectedIds.length} admitted evidence item(s). ${payload.decision || "packet"}`,
          tags: ["alexandria", "briefing"],
          group: "briefings",
          metadata: { selected_ids: selectedIds, packet: payload.packet || null },
        },
      },
      {
        op: "add_node",
        node: {
          id: proofId,
          label: `Route proof ${routeId.slice(-8)}`,
          type: "route_proof",
          status: "active",
          route_id: routeId,
          summary: payload.route_summary?.decision || payload.decision || "Route proof stored in Alexandria.",
          tags: ["alexandria", "route-proof"],
          group: "briefings",
          metadata: { route_summary: payload.route_summary || {}, route_proof: payload.route_proof || null },
        },
      },
      { op: "add_edge", edge: { from: proofId, to: briefId, relation: "proves", label: "proves" } },
    ];
    for (const node of selectedNodes.slice(0, 8)) {
      ops.push({ op: "add_edge", edge: { from: node.id, to: briefId, relation: "grounds", label: "grounds" } });
    }
    for (const id of selectedIds) {
      const nodeId = normalizeId(id, "memory");
      if (state.doc.nodes.some((node) => node.id === nodeId)) {
        ops.push({ op: "add_edge", edge: { from: nodeId, to: briefId, relation: "grounds", label: "admitted" } });
      }
    }
    mutateWithOps(ops, "alexandria");
    state.selectedId = briefId;
    renderAll();
  } catch (error) {
    renderValidation([`Briefing failed: ${error.message}`]);
  }
}

async function saveToBackend({ silent = false, label = "Saved to Rust harness" } = {}) {
  const payload = { source: state.source, document: state.doc, saved_at: new Date().toISOString() };
  try {
    await postJson(`${normalizeBase(state.backendBase)}/api/board`, payload);
    window.clearTimeout(state.autoSaveTimer);
    setDirty(false);
    if (!silent || label) status("backendStatus", label, "ok");
  } catch (error) {
    status("backendStatus", `Save failed: ${error.message}`, "bad");
  }
}

async function saveSnapshot() {
  const payload = { source: state.source, document: state.doc, saved_at: new Date().toISOString() };
  try {
    const result = await postJson(`${normalizeBase(state.backendBase)}/api/snapshots`, payload);
    status("backendStatus", `Snapshot saved ${result.file || ""}`.trim(), "ok");
    await loadSnapshots({ silent: true });
    return result;
  } catch (error) {
    status("backendStatus", `Snapshot failed: ${error.message}`, "bad");
    return null;
  }
}

async function loadSnapshots({ silent = false } = {}) {
  try {
    const payload = await getJson(`${normalizeBase(state.backendBase)}/api/snapshots`);
    state.snapshots = payload.snapshots || [];
    fillSelect(els.snapshotSelect, state.snapshots.map((snapshot, index) => [String(index), `${snapshot.title || snapshot.file} · ${snapshot.node_count || 0}n/${snapshot.edge_count || 0}e`]));
    if (!silent) status("backendStatus", `Loaded ${state.snapshots.length} snapshot(s)`, "ok");
    return state.snapshots;
  } catch (error) {
    status("backendStatus", `Snapshot list failed: ${error.message}`, "bad");
    return [];
  }
}

function loadSelectedSnapshot() {
  const snapshot = state.snapshots[Number(els.snapshotSelect.value || 0)];
  const payload = snapshot?.payload;
  if (!payload?.source && !payload?.document) {
    status("backendStatus", "Select a snapshot first", "busy");
    return;
  }
  pushHistory();
  state.doc = payload.document ? normalizeDocument(payload.document) : parseMermaidDocument(payload.source);
  state.source = payload.source || documentToMermaid(state.doc);
  localStorage.setItem(STORAGE_KEY, state.source);
  setDirty(true);
  status("backendStatus", `Loaded snapshot ${snapshot.file || ""}`.trim(), "ok");
  renderAll();
}

async function loadFromBackendAndRender() {
  const loaded = await loadFromBackend({ silent: false });
  if (loaded) renderAll();
}

async function loadFromBackend({ silent = false } = {}) {
  try {
    const payload = await getJson(`${normalizeBase(state.backendBase)}/api/board`);
    if (payload?.source) {
      state.source = payload.source;
      state.doc = payload.document ? normalizeDocument(payload.document) : parseMermaidDocument(payload.source);
      els.sourceEditor.value = state.source;
      setDirty(false);
      if (!silent) status("backendStatus", "Loaded from Rust harness", "ok");
      return true;
    }
    if (!silent) status("backendStatus", "No backend board yet", "busy");
    return false;
  } catch (error) {
    if (!silent) status("backendStatus", `Load failed: ${error.message}`, "bad");
    return false;
  }
}

function setDirty(value) {
  state.dirty = Boolean(value);
  if (state.dirty) {
    status("backendStatus", state.autoSave ? "Unsaved changes · autosave queued" : "Unsaved changes", "busy");
    scheduleAutoSave();
  }
}

function scheduleAutoSave() {
  if (!state.autoSave) return;
  window.clearTimeout(state.autoSaveTimer);
  state.autoSaveTimer = window.setTimeout(() => {
    saveToBackend({ silent: true, label: "Autosaved" });
  }, 900);
}

function exposeHooks() {
  window.__ambSelectNode = (id) => selectNode(id);
  window.AlexandriaMermaidBoardHooks = {
    version: "alexandria.mermaid_control_board.hooks.v0.2",
    getViewModes: () => VIEW_MODES.map((mode) => ({ ...mode })),
    getViewMode: () => state.viewMode,
    setViewMode: async (mode) => {
      setViewMode(mode);
      return { ok: true, mode: state.viewMode, document: currentViewDoc(), source: state.viewSource };
    },
    projectDocument: (document, mode = state.viewMode, options = {}) => projectBoard(document || state.doc, mode, options),
    getDocument: () => normalizeDocument(state.doc),
    getViewDocument: (mode = state.viewMode) => projectBoard(state.doc, mode, { seedIds: [state.selectedId, state.selectedEdgeId].filter(Boolean) }),
    getMermaidSource: () => state.source,
    getViewMermaidSource: (mode = state.viewMode) => documentToMermaid(projectBoard(state.doc, mode, { seedIds: [state.selectedId, state.selectedEdgeId].filter(Boolean) })),
    setMermaidSource: async (source) => {
      pushHistory();
      state.source = String(source || "");
      state.doc = parseMermaidDocument(state.source);
      localStorage.setItem(STORAGE_KEY, state.source);
      renderAll();
      return { ok: true, document: state.doc };
    },
    loadQueuedOps,
    previewOps: (ops) => previewOps(ops),
    applyOps: async (ops, actor = "agent") => {
      mutateWithOps(ops, actor);
      return { ok: true, document: state.doc, source: state.source };
    },
    updateBoard: async (patch) => {
      mutateWithOps([{ op: "update_board", patch }], "hook");
      return state.doc;
    },
    addNode: async (node) => {
      mutateWithOps([{ op: "add_node", node }], "hook");
      return state.doc;
    },
    updateNode: async (id, patch) => {
      mutateWithOps([{ op: "update_node", id, patch }], "hook");
      return state.doc;
    },
    deleteNode: async (id) => {
      mutateWithOps([{ op: "delete_node", id }], "hook");
      return state.doc;
    },
    addEdge: async (edge) => {
      mutateWithOps([{ op: "add_edge", edge }], "hook");
      return state.doc;
    },
    updateEdge: async (id, patch) => {
      mutateWithOps([{ op: "update_edge", id, patch }], "hook");
      return state.doc;
    },
    deleteEdge: async (id) => {
      mutateWithOps([{ op: "delete_edge", id }], "hook");
      return state.doc;
    },
    addGroup: async (group) => {
      mutateWithOps([{ op: "add_group", ...(group || {}) }], "hook");
      return state.doc;
    },
    undo: async () => {
      undoBoardChange();
      return { ok: true, document: state.doc, source: state.source };
    },
    redo: async () => {
      redoBoardChange();
      return { ok: true, document: state.doc, source: state.source };
    },
    getHistoryState: () => ({ undo: state.history.past.length, redo: state.history.future.length }),
    setZoom: async (zoom) => {
      setZoom(zoom);
      return { ok: true, zoom: state.zoom };
    },
    setCanvasFocus: async (enabled) => ({ ok: true, focus: setCanvasFocus(enabled) }),
    getRenderedSvg,
    exportRenderedSvg,
    findNode: (query) => findBoardItem(query),
    selectNode,
    selectEdge,
    searchAlexandria: async (query) => {
      els.searchInput.value = query;
      await searchAlexandria();
      return state.lastSearchItems;
    },
    loadRecentMemories,
    fetchSelectedProof,
    ingestSelectedToAlexandria,
    importMemories: async (memories) => {
      mutateWithOps(buildImportOpsFromMemories(memories), "hook");
      return state.doc;
    },
    generateBriefing,
    checkAiHealth,
    proposeAiOps,
    saveToBackend,
    saveSnapshot,
    loadSnapshots,
    loadSelectedSnapshot,
    loadFromBackend: loadFromBackendAndRender,
    renderNow: renderAll,
  };
}

function fillSelect(select, entries) {
  const current = select.value;
  select.replaceChildren(...entries.map(([value, label]) => {
    const option = document.createElement("option");
    option.value = value;
    option.textContent = label;
    option.selected = value === current;
    return option;
  }));
}

function populateStaticSelects() {
  fillSelect(els.viewModeSelect, VIEW_MODES.map((item) => [item.id, item.label]));
  fillSelect(els.nodeTypeInput, NODE_TYPES.map((item) => [item, titleCase(item)]));
  fillSelect(els.addNodeType, NODE_TYPES.map((item) => [item, titleCase(item)]));
  fillSelect(els.nodeStatusInput, NODE_STATUSES.map((item) => [item, titleCase(item)]));
  fillSelect(els.addNodeStatus, NODE_STATUSES.map((item) => [item, titleCase(item)]));
  fillSelect(els.edgeRelationInput, EDGE_RELATIONS.map((item) => [item, titleCase(item)]));
  fillSelect(els.edgeInspectorRelationInput, EDGE_RELATIONS.map((item) => [item, titleCase(item)]));
  els.addNodeStatus.value = "active";
}

function status(id, message, tone = "busy") {
  const el = els[id];
  if (!el) return;
  el.className = `status-pill ${tone}`;
  el.textContent = message;
}

function normalizeBase(value) {
  return String(value || "").trim().replace(/\/+$/, "");
}

async function getJson(url) {
  const response = await fetch(url);
  const text = await response.text();
  const body = text ? JSON.parse(text) : {};
  if (!response.ok) throw new Error(body.message || body.error || response.statusText);
  return body;
}

async function postJson(url, payload) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const text = await response.text();
  const body = text ? JSON.parse(text) : {};
  if (!response.ok) throw new Error(body.message || body.error || response.statusText);
  return body;
}

async function copyText(text, success = "Copied.") {
  await navigator.clipboard.writeText(text);
  status("backendStatus", success, "ok");
}

function escapeHtml(value) {
  return String(value || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

