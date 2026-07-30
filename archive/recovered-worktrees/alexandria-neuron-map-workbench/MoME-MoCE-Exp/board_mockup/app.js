/**
 * Alexandria Board Mockup — Variation 2 + Polish
 * Pure frontend, no backend. Real Alexandria memories as sample data.
 */

const SAMPLE_MEMORIES = [
  {
    id: "alexandria_chat_review_product_thesis_2026_05_13_084f9fda0d36",
    type: "memory", title: "Product Thesis: Context Admission Layer",
    gist: "Alexandria is a portable context admission layer for AI agents, not a memory app or RAG clone.",
    text: "Alexandria should be evaluated as a portable context admission layer for AI agents. The core product promise: before an AI agent acts, Alexandria decides what context is relevant, current, authoritative, safe, and allowed into the working packet. After work happens, Alexandria captures durable changes, decisions, corrections, and stale warnings.",
    authority: "high", staleness: "current", source_family: "doc_memory",
    agent: "codex", created_at: "2026-05-12",
    tags: ["alexandria", "product-thesis", "context-admission", "positioning"],
    x: 120, y: 100, width: 220
  },
  {
    id: "alexandria_current_state_codex_to_chatgpt_2026_05_13_a287fd7d0427",
    type: "memory", title: "Current State: Codex→ChatGPT Pipeline",
    gist: "Alexandria works as a portable context engine with D-ACCA/helper-lazy admission, MCP bridge, and cross-agent memory bootstrapping.",
    text: "Alexandria stores explicit memories, retrieves candidates, admits only useful evidence into a compact model-visible packet, and preserves a route proof. Runtime data lives in C:\\ivy-data\\alexandria. D-ACCA hook service on :8767, MCP bridge on :8790/mcp. ChatGPT via Cloudflare tunnel, Codex via bearer token.",
    authority: "high", staleness: "current", source_family: "workflow_trace",
    agent: "codex", created_at: "2026-05-12",
    tags: ["alexandria", "d-acca", "mcp", "chatgpt-app", "codex", "context-engine"],
    x: 420, y: 80, width: 220
  },
  {
    id: "chatgpt_conversation_polarquant-esque_database_planning_cdb6e00c9f67",
    type: "memory", title: "PolarKV: Compressed Candidate Index",
    gist: "PolarQuant-inspired sidecar for Alexandria retrieval. Lossy semantic keys, exact provenance.",
    text: "PolarKV splits representations: approximate compressed semantic keys generate candidates while exact values/provenance/authority/staleness remain lossless. corpus.sqlite stays source of truth. Retrieval: query embedding → PolarKV semantic search + FTS + graph expansion → candidate merge → D-ACCA admission → briefing/route proof.",
    authority: "high", staleness: "current", source_family: "doc_memory",
    agent: "chatgpt", created_at: "2026-05-13",
    tags: ["alexandria", "polarkv", "polarquant", "d-acca", "retrieval", "candidate-index"],
    x: 720, y: 120, width: 220
  },
  {
    id: "chatgpt_user-requested_design_packet_a2303397a61b",
    type: "briefing", title: "Neuron Map Design Packet",
    gist: "Human-first board experience with agent-manipulatable graph protocol. Apple-like, Excalidraw-like.",
    text: "Do not polish the current map; restart from a human-first board experience. Target: calm, Apple-like, mouse-first, explainable memory/control board. Living work board where humans adjust detail level, manipulate memories/tasks/summaries with mouse, and agents propose reviewable operations.",
    authority: "high", staleness: "current", source_family: "doc_memory",
    agent: "chatgpt", created_at: "2026-05-14",
    tags: ["alexandria", "recall", "neuron-map", "ux", "ui", "design-packet", "kimi-implementation"],
    x: 380, y: 320, width: 240
  },
  {
    id: "alexandria_chat_review_eval_quality_2026_05_13_e3acf3f63aa6",
    type: "memory", title: "Eval & Quality Methodology",
    gist: "Quality moat from evals and route debugging, not just interface. Parity and divergence mindset.",
    text: "Borrow Bread project's parity/divergence mindset: expected selected IDs, actual selected IDs, wrongly admitted/rejected, stale evidence admitted, useful evidence under-admitted, earliest gate of route failure. Add commands: alexandria eval run, explain route_id, regressions.",
    authority: "high", staleness: "current", source_family: "benchmark_artifact",
    agent: "codex", created_at: "2026-05-12",
    tags: ["alexandria", "evals", "quality", "bread", "route-debugging"],
    x: 120, y: 340, width: 220
  },
  {
    id: "alexandria_chat_review_dashboard_ux_2026_05_13_d362f244a8e3",
    type: "memory", title: "Dashboard UX: Context Packet Cockpit",
    gist: "Not a generic memory browser. Briefings, route proofs, project operating packets, stale warnings.",
    text: "Main UX objects: briefings, route proofs, project operating packets, memory inbox items, stale/conflict warnings, agent handoff sheets. Premium principle: show what matters for the next action, why it matters, and what should not be trusted.",
    authority: "medium", staleness: "current", source_family: "doc_memory",
    agent: "codex", created_at: "2026-05-12",
    tags: ["alexandria", "dashboard", "ux", "route-proof", "project-packet"],
    x: 120, y: 540, width: 220
  },
  {
    id: "codex_neuron_map_workbench_9323024db719",
    type: "memory", title: "Neuron Map Workbench Build",
    gist: "No-build temp frontend with portable hooks, typed neurons, briefing generation, agent handoff.",
    text: "Built no-build temp frontend under alexandria_neuron_map. Projects memories into typed neurons, supports filtering, search, draggable layout, manual links, inbox classification, memory admit through /ingest, selected-neuron briefing through /packet plus /proof, route proof display, OpenCode-style agent handoff.",
    authority: "high", staleness: "current", source_family: "workflow_trace",
    agent: "codex", created_at: "2026-05-13",
    tags: ["alexandria", "neuron-map", "temp-frontend", "portable-hooks", "playwright"],
    x: 680, y: 340, width: 220
  },
  {
    id: "pi_mermaid_board_milestone_human_manipulation_ac29b2e894d0",
    type: "memory", title: "Mermaid Board: Human Manipulation",
    gist: "Add/edit/duplicate/delete nodes, quick status buttons, grouping. Projection clusters read-only.",
    text: "Implemented human-side manipulation controls: add memory/neuron with type/status/summary/tags/group, edit selected canonical nodes and edges, duplicate, delete with confirmation, quick status buttons, grouping selected canonical nodes. Projection-only cluster nodes are read-only.",
    authority: "medium", staleness: "current", source_family: "workflow_trace",
    agent: "pi", created_at: "2026-05-14",
    tags: ["alexandria", "neuron-map", "mermaid", "human-control", "manipulation"],
    x: 680, y: 520, width: 220
  },
  {
    id: "codex_agent_executor_boundary_87518a0ddd35",
    type: "risk", title: "Agent Executor: Scaffold Only",
    gist: "Agent panel creates graph records but does NOT launch real workers. Queue = staged state.",
    text: "The Agent panel is a control-plane scaffold only. Start button creates persisted agent_run graph record with selected neuron IDs, route ID, prompt, runner label, status. Does not launch OpenCode, DeepSeek, MiniMax, Codex, ChatGPT, subprocess, or background worker. UI should say Queue or Stage Run rather than Start.",
    authority: "high", staleness: "current", source_family: "workflow_trace",
    agent: "codex", created_at: "2026-05-14",
    tags: ["alexandria", "neuron-map", "agent-control", "executor", "scaffold", "risk"],
    x: 400, y: 540, width: 240
  },
  {
    id: "chatgpt_conversation_9c499ed611e2",
    type: "summary", title: "ChatGPT Synthesis: Two Cents",
    gist: "Critical synthesis across product, architecture, research, UX, security, GTM. Strongest wedge = agent handoff.",
    text: "Alexandria should be built as pre-task and post-task context layer. Strongest wedge: agent handoff and context admission for AI coding/project teams. Main risk: buyers won't understand 'context admission' — outward pain should be 'stop re-explaining your codebase to every AI coding session.' Next best build: alexandria_briefing endpoint.",
    authority: "high", staleness: "current", source_family: "workflow_trace",
    agent: "chatgpt", created_at: "2026-05-12",
    tags: ["alexandria", "chat-review", "product", "gtm", "briefing", "context-admission", "agent-handoff"],
    x: 400, y: 720, width: 260
  }
];

const EDGES = [
  { from: "alexandria_chat_review_product_thesis_2026_05_13_084f9fda0d36", to: "chatgpt_user-requested_design_packet_a2303397a61b", type: "supports" },
  { from: "alexandria_current_state_codex_to_chatgpt_2026_05_13_a287fd7d0427", to: "chatgpt_user-requested_design_packet_a2303397a61b", type: "produces" },
  { from: "chatgpt_conversation_polarquant-esque_database_planning_cdb6e00c9f67", to: "alexandria_current_state_codex_to_chatgpt_2026_05_13_a287fd7d0427", type: "supports" },
  { from: "alexandria_chat_review_eval_quality_2026_05_13_e3acf3f63aa6", to: "alexandria_chat_review_product_thesis_2026_05_13_084f9fda0d36", type: "supports" },
  { from: "alexandria_chat_review_dashboard_ux_2026_05_13_d362f244a8e3", to: "chatgpt_user-requested_design_packet_a2303397a61b", type: "supports" },
  { from: "codex_neuron_map_workbench_9323024db719", to: "chatgpt_user-requested_design_packet_a2303397a61b", type: "contradicts" },
  { from: "pi_mermaid_board_milestone_human_manipulation_ac29b2e894d0", to: "codex_neuron_map_workbench_9323024db719", type: "updates" },
  { from: "codex_agent_executor_boundary_87518a0ddd35", to: "codex_neuron_map_workbench_9323024db719", type: "blocks" },
  { from: "chatgpt_conversation_9c499ed611e2", to: "alexandria_chat_review_product_thesis_2026_05_13_084f9fda0d36", type: "summarizes" },
  { from: "chatgpt_conversation_9c499ed611e2", to: "alexandria_current_state_codex_to_chatgpt_2026_05_13_a287fd7d0427", type: "summarizes" },
];

const CLUSTERS = [
  { id: "c1", title: "Project Direction", x: 80, y: 60, w: 320, h: 300, filter: "project-direction" },
  { id: "c2", title: "Design & Product", x: 340, y: 280, w: 320, h: 300, filter: "design-product" },
  { id: "c3", title: "Implementation", x: 640, y: 80, w: 320, h: 520, filter: "implementation" },
];

let state = {
  nodes: new Map(), edges: [], clusters: [],
  selected: new Set(), zoom: 1, pan: { x: 40, y: 30 },
  detailLevel: 'cluster', currentFilter: 'all', tool: 'select',
  dragging: null, dragOffset: { x: 0, y: 0 },
  lasso: null, connecting: null, panning: false, panStart: { x: 0, y: 0 },
  railCollapsed: false, inspectorCollapsed: false, focusMode: false,
  collapsedClusters: new Set(), collapsedSections: new Set(),
};

const app = document.getElementById('app');
const canvasViewport = document.getElementById('canvas-viewport');
const canvasLayer = document.getElementById('canvas-layer');
const connectionsLayer = document.getElementById('connections-layer');
const cardsLayer = document.getElementById('cards-layer');
const areasLayer = document.getElementById('areas-layer');
const selectionRect = document.getElementById('selection-rect');
const canvasEmpty = document.getElementById('canvas-empty');
const leftRail = document.getElementById('left-rail');
const rightInspector = document.getElementById('right-inspector');
const inspectorEmpty = document.getElementById('inspector-empty');
const inspectorMulti = document.getElementById('inspector-multi');
const inspectorContent = document.getElementById('inspector-content');
const zoomSlider = document.getElementById('zoom-slider');
const zoomValue = document.querySelector('.zoom-value');
const detailSelect = document.getElementById('detail-level');
const drawer = document.getElementById('bottom-drawer');
const drawerHandle = document.getElementById('drawer-handle');
const toast = document.getElementById('toast');
const shortcutsOverlay = document.getElementById('shortcuts-overlay');

function init() {
  SAMPLE_MEMORIES.forEach(m => state.nodes.set(m.id, { ...m }));
  state.edges = EDGES.map(e => ({ ...e }));
  state.clusters = CLUSTERS.map(c => ({ ...c }));
  renderAreas(); renderCards(); renderConnections(); updateTransform(); bindEvents();
  checkEmptyState();
}

/* === Rendering === */
function renderAreas() {
  areasLayer.innerHTML = '';
  state.clusters.forEach(c => {
    const el = document.createElement('div');
    const isCollapsed = state.collapsedClusters.has(c.id);
    el.className = 'area-node' + (isCollapsed ? ' collapsed' : '');
    el.style.left = c.x + 'px'; el.style.top = c.y + 'px';
    if (!isCollapsed) { el.style.width = c.w + 'px'; el.style.height = c.h + 'px'; }
    el.dataset.clusterId = c.id;
    const count = [...state.nodes.values()].filter(n =>
      n.x >= c.x && n.x <= c.x + c.w && n.y >= c.y && n.y <= c.y + c.h
    ).length;
    const btnLabel = isCollapsed ? '▸' : '▾';
    el.innerHTML = `
      <div class="area-title">${c.title}</div>
      <div class="area-count">${count} nodes</div>
      <span class="area-collapse-btn" title="${isCollapsed ? 'Expand' : 'Collapse'} cluster">${btnLabel}</span>
    `;
    // Click title or count to toggle collapse
    el.querySelector('.area-title').addEventListener('click', (e) => { e.stopPropagation(); toggleCluster(c.id); });
    el.querySelector('.area-count').addEventListener('click', (e) => { e.stopPropagation(); toggleCluster(c.id); });
    el.querySelector('.area-collapse-btn').addEventListener('click', (e) => { e.stopPropagation(); toggleCluster(c.id); });
    areasLayer.appendChild(el);
  });
}

function toggleCluster(clusterId) {
  if (state.collapsedClusters.has(clusterId)) {
    state.collapsedClusters.delete(clusterId);
    showToast('Cluster expanded');
  } else {
    state.collapsedClusters.add(clusterId);
    showToast('Cluster collapsed');
  }
  renderAreas(); renderCards(); renderConnections();
}

function renderCards() {
  cardsLayer.innerHTML = '';
  let visibleCount = 0;
  state.nodes.forEach(node => {
    if (state.currentFilter !== 'all') {
      const cluster = state.clusters.find(c => c.filter === state.currentFilter);
      if (!cluster) return;
      if (node.x < cluster.x || node.x > cluster.x + cluster.w ||
          node.y < cluster.y || node.y > cluster.y + cluster.h) return;
    }
    // Check if node is inside a collapsed cluster
    const inCollapsedCluster = state.clusters.some(c =>
      state.collapsedClusters.has(c.id) &&
      node.x >= c.x && node.x <= c.x + c.w &&
      node.y >= c.y && node.y <= c.y + c.h
    );
    if (inCollapsedCluster) return;
    visibleCount++;
    const el = document.createElement('div');
    el.className = 'card';
    el.dataset.id = node.id;
    el.style.left = node.x + 'px';
    el.style.top = node.y + 'px';
    el.style.width = (node.width || 200) + 'px';
    if (state.selected.has(node.id)) el.classList.add('selected');

    const evidenceHTML = state.detailLevel === 'evidence' ? `
      <div class="card-evidence">
        <div class="evidence-row"><span class="label">Agent</span><span>${node.agent}</span></div>
        <div class="evidence-row"><span class="label">Created</span><span>${node.created_at}</span></div>
        <div class="evidence-row"><span class="label">Authority</span><span>${node.authority}</span></div>
      </div>
    ` : '';

    const gist = state.detailLevel === 'overview' ? '' : `<div class="card-gist">${node.gist}</div>`;
    const chips = state.detailLevel === 'overview' ? '' : `<div class="card-meta">${node.tags.slice(0, 2).map(t => `<span class="card-chip">${t}</span>`).join('')}</div>`;

    el.innerHTML = `
      <div class="card-header">
        <span class="card-type ${node.type}">${node.type}</span>
        <span class="card-status ${node.staleness}"></span>
      </div>
      <div class="card-title">${node.title}</div>
      ${gist}
      ${chips}
      ${evidenceHTML}
    `;
    cardsLayer.appendChild(el);
  });
  canvasEmpty.style.display = visibleCount === 0 ? 'flex' : 'none';
}

function renderConnections() {
  connectionsLayer.innerHTML = '';
  state.edges.forEach(edge => {
    const from = state.nodes.get(edge.from);
    const to = state.nodes.get(edge.to);
    if (!from || !to) return;
    if (state.currentFilter !== 'all') {
      const cluster = state.clusters.find(c => c.filter === state.currentFilter);
      if (!cluster) return;
      const fIn = from.x >= cluster.x && from.x <= cluster.x + cluster.w && from.y >= cluster.y && from.y <= cluster.y + cluster.h;
      const tIn = to.x >= cluster.x && to.x <= cluster.x + cluster.w && to.y >= cluster.y && to.y <= cluster.y + cluster.h;
      if (!fIn || !tIn) return;
    }
    // Skip if either node is in a collapsed cluster
    const inCollapsed = (n) => state.clusters.some(c =>
      state.collapsedClusters.has(c.id) &&
      n.x >= c.x && n.x <= c.x + c.w && n.y >= c.y && n.y <= c.y + c.h
    );
    if (inCollapsed(from) || inCollapsed(to)) return;
    const fw = from.width || 200, fh = 100;
    const tw = to.width || 200, th = 100;
    const x1 = from.x + fw / 2, y1 = from.y + fh / 2;
    const x2 = to.x + tw / 2, y2 = to.y + th / 2;
    const line = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    line.setAttribute('d', computeBezier(x1, y1, x2, y2));
    line.setAttribute('class', `connection-line ${edge.type} ${isEdgeStrong(edge) ? 'strong' : ''}`);
    connectionsLayer.appendChild(line);
  });
}

function computeBezier(x1, y1, x2, y2) {
  const dx = Math.abs(x2 - x1) * 0.4;
  return `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`;
}
function isEdgeStrong(edge) { return ['supports', 'produces', 'summarizes'].includes(edge.type); }

function updateTransform() {
  canvasLayer.style.transform = `translate(${state.pan.x}px, ${state.pan.y}px) scale(${state.zoom})`;
}

function checkEmptyState() {
  // handled inside renderCards via visibleCount
}

/* === Inspector === */
function showInspector(node) {
  inspectorEmpty.style.display = 'none';
  inspectorMulti.style.display = 'none';
  inspectorContent.style.display = 'flex';

  document.getElementById('insp-type').textContent = node.type;
  document.getElementById('insp-type').className = 'node-type ' + node.type;
  document.getElementById('insp-title').textContent = node.title;
  document.getElementById('insp-authority').textContent = node.authority;
  document.getElementById('insp-staleness').textContent = node.staleness;
  document.getElementById('insp-source').textContent = node.source_family;
  document.getElementById('insp-summary').textContent = node.gist;
  document.getElementById('insp-text').textContent = node.text;
  document.getElementById('insp-agent').textContent = node.agent;
  document.getElementById('insp-created').textContent = node.created_at;
  document.getElementById('insp-source-family').textContent = node.source_family;
  document.getElementById('insp-id').textContent = node.id.substring(0, 24) + '…';

  const tagsEl = document.getElementById('insp-tags');
  tagsEl.innerHTML = node.tags.map(t => `<span class="tag">${t}</span>`).join('');

  const linksEl = document.getElementById('insp-links');
  const linked = state.edges.filter(e => e.from === node.id || e.to === node.id);
  linksEl.innerHTML = linked.map(e => {
    const otherId = e.from === node.id ? e.to : e.from;
    const other = state.nodes.get(otherId);
    if (!other) return '';
    const rel = e.from === node.id ? e.type : e.type + ' (incoming)';
    return `<li><span class="rel-type">${rel}</span> → ${other.title}</li>`;
  }).join('');
}

function showMultiInspector() {
  inspectorEmpty.style.display = 'none';
  inspectorContent.style.display = 'none';
  inspectorMulti.style.display = 'flex';
  document.getElementById('multi-count').textContent = state.selected.size;

  const types = {};
  state.selected.forEach(id => {
    const n = state.nodes.get(id);
    if (n) types[n.type] = (types[n.type] || 0) + 1;
  });
  const typesEl = document.getElementById('multi-types');
  typesEl.innerHTML = Object.entries(types).map(([type, count]) =>
    `<span class="multi-type-chip">${count}× ${type}</span>`
  ).join('');
}

function hideInspector() {
  inspectorEmpty.style.display = 'flex';
  inspectorContent.style.display = 'none';
  inspectorMulti.style.display = 'none';
}

/* === Selection === */
function selectNode(id, additive = false) {
  if (!additive) state.selected.clear();
  if (id) state.selected.add(id);
  renderCards();
  if (state.selected.size === 1) {
    showInspector(state.nodes.get([...state.selected][0]));
  } else if (state.selected.size > 1) {
    showMultiInspector();
  } else {
    hideInspector();
  }
}

/* === Panel toggles === */
function toggleRail() {
  state.railCollapsed = !state.railCollapsed;
  leftRail.classList.toggle('collapsed', state.railCollapsed);
  showToast(state.railCollapsed ? 'Sidebar hidden' : 'Sidebar shown');
}

function toggleInspector() {
  state.inspectorCollapsed = !state.inspectorCollapsed;
  rightInspector.classList.toggle('collapsed', state.inspectorCollapsed);
  showToast(state.inspectorCollapsed ? 'Inspector hidden' : 'Inspector shown');
}

function toggleFocusMode() {
  state.focusMode = !state.focusMode;
  app.classList.toggle('focus-mode', state.focusMode);
  if (state.focusMode) {
    // Create return button if not exists
    let btn = document.getElementById('focus-return-btn');
    if (!btn) {
      btn = document.createElement('button');
      btn.id = 'focus-return-btn';
      btn.className = 'focus-return';
      btn.innerHTML = `<svg viewBox="0 0 16 16" width="12" height="12" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M8 3v10M3 8l5-5 5 5"/></svg> Exit Focus`;
      btn.addEventListener('click', toggleFocusMode);
      app.appendChild(btn);
    } else {
      btn.style.display = 'flex';
    }
  } else {
    const btn = document.getElementById('focus-return-btn');
    if (btn) btn.style.display = 'none';
  }
  showToast(state.focusMode ? 'Focus mode' : 'Normal mode');
}

function showShortcuts() { shortcutsOverlay.style.display = 'flex'; }
function hideShortcuts() { shortcutsOverlay.style.display = 'none'; }

/* === Events === */
function bindEvents() {
  canvasViewport.addEventListener('mousedown', onMouseDown);
  window.addEventListener('mousemove', onMouseMove);
  window.addEventListener('mouseup', onMouseUp);
  canvasViewport.addEventListener('wheel', onWheel, { passive: false });
  canvasViewport.addEventListener('touchstart', onTouchStart, { passive: false });
  canvasViewport.addEventListener('touchmove', onTouchMove, { passive: false });
  canvasViewport.addEventListener('touchend', onTouchEnd);

  zoomSlider.addEventListener('input', (e) => {
    state.zoom = parseFloat(e.target.value);
    zoomValue.textContent = Math.round(state.zoom * 100) + '%';
    updateTransform();
  });
  document.getElementById('zoom-in').addEventListener('click', () => changeZoom(0.15));
  document.getElementById('zoom-out').addEventListener('click', () => changeZoom(-0.15));
  document.getElementById('fit-view').addEventListener('click', fitView);
  detailSelect.addEventListener('change', (e) => {
    state.detailLevel = e.target.value;
    renderCards();
    showToast(`Detail: ${state.detailLevel}`);
  });

  document.getElementById('rail-toggle').addEventListener('click', toggleRail);
  document.getElementById('inspector-close').addEventListener('click', toggleInspector);
  document.getElementById('focus-mode').addEventListener('click', toggleFocusMode);
  document.getElementById('shortcuts-btn').addEventListener('click', showShortcuts);
  document.getElementById('shortcuts-close').addEventListener('click', hideShortcuts);
  shortcutsOverlay.addEventListener('click', (e) => { if (e.target === shortcutsOverlay) hideShortcuts(); });

  document.querySelectorAll('.rail-list li[data-filter]').forEach(li => {
    li.addEventListener('click', () => {
      document.querySelectorAll('.rail-list li[data-filter]').forEach(l => l.classList.remove('filter-active'));
      li.classList.add('filter-active');
      state.currentFilter = li.dataset.filter;
      renderCards(); renderConnections(); renderAreas();
    });
  });

  // Collapsible rail sections
  document.querySelectorAll('.rail-section h3').forEach(h3 => {
    h3.addEventListener('click', () => {
      const section = h3.closest('.rail-section');
      const key = section.dataset.section;
      section.classList.toggle('collapsed');
      if (section.classList.contains('collapsed')) {
        state.collapsedSections.add(key);
      } else {
        state.collapsedSections.delete(key);
      }
    });
  });

  document.querySelectorAll('.tool-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.tool-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      state.tool = btn.dataset.tool;
      // Cancel connect if switching away
      if (state.connecting && state.tool !== 'connect') {
        state.connecting = null;
        renderCards();
      }
      showToast(`Tool: ${state.tool}`);
    });
  });

  drawerHandle.addEventListener('click', () => drawer.classList.toggle('open'));

  window.addEventListener('keydown', (e) => {
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA' || e.target.tagName === 'SELECT') {
      if (e.key === 'Escape') e.target.blur();
      return;
    }
    if (shortcutsOverlay.style.display !== 'none' && e.key === 'Escape') {
      hideShortcuts(); return;
    }
    switch (e.key.toLowerCase()) {
      case 'v': setTool('select'); break;
      case 'h': setTool('hand'); break;
      case 'a': setTool('add-card'); break;
      case 'c': setTool('connect'); break;
      case 'g': setTool('area'); break;
      case '[': toggleRail(); break;
      case ']': toggleInspector(); break;
      case 'f': toggleFocusMode(); break;
      case '?': case '/':
        if (e.shiftKey) showShortcuts();
        break;
      case 'escape':
        if (state.connecting) {
          state.connecting = null;
          renderCards();
          showToast('Connect cancelled');
        } else {
          state.selected.clear();
          hideInspector();
          renderCards();
        }
        break;
      case 'delete': case 'backspace':
        if (state.selected.size > 0) {
          state.selected.forEach(id => state.nodes.delete(id));
          state.edges = state.edges.filter(e => !state.selected.has(e.from) && !state.selected.has(e.to));
          state.selected.clear();
          renderCards(); renderConnections(); renderAreas();
          hideInspector();
          showToast('Deleted');
        }
        break;
    }
  });
}

function setTool(name) {
  state.tool = name;
  document.querySelectorAll('.tool-btn').forEach(b => {
    b.classList.toggle('active', b.dataset.tool === name);
  });
}

function changeZoom(delta) {
  state.zoom = Math.max(0.3, Math.min(2, state.zoom + delta));
  zoomSlider.value = state.zoom;
  zoomValue.textContent = Math.round(state.zoom * 100) + '%';
  updateTransform();
}

function fitView() {
  if (state.nodes.size === 0) return;
  const nodes = [...state.nodes.values()];
  const xs = nodes.map(n => n.x);
  const ys = nodes.map(n => n.y);
  const minX = Math.min(...xs) - 40;
  const minY = Math.min(...ys) - 40;
  const maxX = Math.max(...xs.map((x, i) => x + (nodes[i].width || 200))) + 40;
  const maxY = Math.max(...ys) + 160 + 40;
  const vw = canvasViewport.clientWidth;
  const vh = canvasViewport.clientHeight;
  state.zoom = Math.min(vw / (maxX - minX), vh / (maxY - minY), 1.5);
  state.pan.x = -minX * state.zoom + 20;
  state.pan.y = -minY * state.zoom + 20;
  zoomSlider.value = state.zoom;
  zoomValue.textContent = Math.round(state.zoom * 100) + '%';
  updateTransform();
}

function canvasPos(evt) {
  const rect = canvasViewport.getBoundingClientRect();
  const clientX = evt.touches ? evt.touches[0].clientX : evt.clientX;
  const clientY = evt.touches ? evt.touches[0].clientY : evt.clientY;
  return {
    x: (clientX - rect.left - state.pan.x) / state.zoom,
    y: (clientY - rect.top - state.pan.y) / state.zoom,
  };
}

function onMouseDown(e) {
  if (e.button !== 0) return;
  const pos = canvasPos(e);
  const cardEl = e.target.closest('.card');

  if (state.tool === 'connect' && cardEl) {
    const id = cardEl.dataset.id;
    if (!state.connecting) {
      state.connecting = id;
      cardEl.classList.add('connect-source');
      showToast('Select target node');
      return;
    } else if (state.connecting !== id) {
      state.edges.push({ from: state.connecting, to: id, type: 'supports' });
      state.connecting = null;
      renderConnections(); renderCards();
      showToast('Connected'); return;
    }
  }

  if (state.tool === 'hand' || e.shiftKey) {
    state.panning = true;
    state.panStart = { x: e.clientX, y: e.clientY, px: state.pan.x, py: state.pan.y };
    canvasViewport.classList.add('panning');
    return;
  }

  if (cardEl) {
    const id = cardEl.dataset.id;
    if (state.tool === 'select') {
      selectNode(id, e.metaKey || e.ctrlKey);
      state.dragging = id;
      const node = state.nodes.get(id);
      state.dragOffset = { x: pos.x - node.x, y: pos.y - node.y };
    }
    return;
  }

  if (e.target.closest('.area-node')) return;

  if (state.tool === 'select') {
    state.lasso = { x: pos.x, y: pos.y, w: 0, h: 0 };
    selectionRect.style.display = 'block';
    selectionRect.style.left = pos.x + 'px';
    selectionRect.style.top = pos.y + 'px';
    selectionRect.style.width = '0px';
    selectionRect.style.height = '0px';
    if (!e.metaKey && !e.ctrlKey) {
      state.selected.clear(); hideInspector();
    }
  }
}

function onMouseMove(e) {
  const pos = canvasPos(e);

  if (state.dragging) {
    const node = state.nodes.get(state.dragging);
    node.x = pos.x - state.dragOffset.x;
    node.y = pos.y - state.dragOffset.y;
    const el = document.querySelector(`.card[data-id="${state.dragging}"]`);
    if (el) { el.style.left = node.x + 'px'; el.style.top = node.y + 'px'; el.classList.add('dragging'); }
    renderConnections(); renderAreas();
    return;
  }

  if (state.panning) {
    state.pan.x = state.panStart.px + (e.clientX - state.panStart.x);
    state.pan.y = state.panStart.py + (e.clientY - state.panStart.y);
    updateTransform(); return;
  }

  if (state.lasso) {
    state.lasso.w = pos.x - state.lasso.x;
    state.lasso.h = pos.y - state.lasso.y;
    const x = Math.min(state.lasso.x, state.lasso.x + state.lasso.w);
    const y = Math.min(state.lasso.y, state.lasso.y + state.lasso.h);
    const w = Math.abs(state.lasso.w), h = Math.abs(state.lasso.h);
    selectionRect.style.left = x + 'px'; selectionRect.style.top = y + 'px';
    selectionRect.style.width = w + 'px'; selectionRect.style.height = h + 'px';
    state.nodes.forEach((node, id) => {
      const nw = node.width || 200, nh = 100;
      const intersects = node.x + nw > x && node.x < x + w && node.y + nh > y && node.y < y + h;
      if (intersects) state.selected.add(id);
      else if (!e.metaKey && !e.ctrlKey) state.selected.delete(id);
    });
    renderCards(); return;
  }
}

function onMouseUp(e) {
  if (state.dragging) {
    const el = document.querySelector(`.card[data-id="${state.dragging}"]`);
    if (el) el.classList.remove('dragging');
    state.dragging = null; renderConnections();
  }
  if (state.panning) { state.panning = false; canvasViewport.classList.remove('panning'); }
  if (state.lasso) {
    state.lasso = null; selectionRect.style.display = 'none';
    if (state.selected.size === 1) showInspector(state.nodes.get([...state.selected][0]));
    else if (state.selected.size > 1) showMultiInspector();
  }
}

function onWheel(e) {
  e.preventDefault();
  if (e.ctrlKey || e.metaKey) {
    const rect = canvasViewport.getBoundingClientRect();
    const mx = e.clientX - rect.left, my = e.clientY - rect.top;
    const wx = (mx - state.pan.x) / state.zoom, wy = (my - state.pan.y) / state.zoom;
    const dz = e.deltaY > 0 ? -0.08 : 0.08;
    const newZoom = Math.max(0.3, Math.min(2, state.zoom + dz));
    state.pan.x = mx - wx * newZoom; state.pan.y = my - wy * newZoom;
    state.zoom = newZoom;
    zoomSlider.value = state.zoom;
    zoomValue.textContent = Math.round(state.zoom * 100) + '%';
    updateTransform();
  } else {
    state.pan.x -= e.deltaX; state.pan.y -= e.deltaY;
    updateTransform();
  }
}

let touchStartDist = 0, touchStartZoom = 1;
let touchStartPan = { x: 0, y: 0 };
function onTouchStart(e) {
  if (e.touches.length === 2) {
    touchStartDist = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
    touchStartZoom = state.zoom;
  } else if (e.touches.length === 1) {
    touchStartPan = { x: e.touches[0].clientX, y: e.touches[0].clientY, px: state.pan.x, py: state.pan.y };
  }
}
function onTouchMove(e) {
  e.preventDefault();
  if (e.touches.length === 2) {
    const dist = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
    state.zoom = Math.max(0.3, Math.min(2, touchStartZoom * (dist / touchStartDist)));
    zoomSlider.value = state.zoom;
    zoomValue.textContent = Math.round(state.zoom * 100) + '%';
    updateTransform();
  } else if (e.touches.length === 1) {
    state.pan.x = touchStartPan.px + (e.touches[0].clientX - touchStartPan.x);
    state.pan.y = touchStartPan.py + (e.touches[0].clientY - touchStartPan.y);
    updateTransform();
  }
}
function onTouchEnd(e) {}

let toastTimer = null;
function showToast(msg) {
  toast.textContent = msg;
  toast.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove('show'), 2000);
}

document.addEventListener('DOMContentLoaded', init);
