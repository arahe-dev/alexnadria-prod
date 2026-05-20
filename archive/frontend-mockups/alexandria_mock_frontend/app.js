const icons = {
  chat: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M5 6.5A4.5 4.5 0 0 1 9.5 2h5A4.5 4.5 0 0 1 19 6.5v4A4.5 4.5 0 0 1 14.5 15H10l-5 4v-4.8A4.5 4.5 0 0 1 3 10.5v-4z"/></svg>',
  insights: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M5 19V11"/><path d="M12 19V5"/><path d="M19 19v-8"/><rect x="3" y="11" width="4" height="8" rx="1"/><rect x="10" y="5" width="4" height="14" rx="1"/><rect x="17" y="11" width="4" height="8" rx="1"/></svg>',
  learn: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v16H6.5A2.5 2.5 0 0 0 4 21.5z"/><path d="M4 5.5v16"/><path d="M8 7h8"/><path d="M8 11h6"/></svg>',
  workspaces: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M3 7.5A2.5 2.5 0 0 1 5.5 5H10l2 2h6.5A2.5 2.5 0 0 1 21 9.5v7A2.5 2.5 0 0 1 18.5 19h-13A2.5 2.5 0 0 1 3 16.5z"/></svg>'
};

const navItems = [
  { id: "chat", label: "Chat", icon: "chat" },
  { id: "insights", label: "Insights", icon: "insights" },
  { id: "learn", label: "Learn", icon: "learn" },
  { id: "workspaces", label: "Workspaces", icon: "workspaces" }
];

const insights = [
  ["Signal MVP reviews repeat", "You often restart security reviews because merge issues aren't fixed in the first Codex run.", "@SignalMVP / PR history", "New"],
  ["Codex needs repo context", "Codex runs are more effective when workspace context and PR details are attached upfront.", "Codex runs", "New"],
  ["Cheap summaries, strong decisions", "You prefer cheap models for summaries and stronger models for merge and review decisions.", "Chat history", "New"]
];

const workspaces = [
  {
    id: "signal",
    name: "@SignalMVP",
    chips: ["Repo connected", "Context ready", "Helper active"],
    detail: "Run Codex until all security issues are resolved and PR is clear to merge.",
    linked: [
      ["ChatGPT canvas", "Context assembled and ready", "Ready to send"],
      ["Codex helper", "Watching workspace and security tasks", "Active"],
      ["Today's PRs", "12 PRs found - 3 need review", "Updated 10m ago"]
    ]
  },
  {
    id: "ivy",
    name: "Ivy",
    chips: ["Repo connected", "Context ready"],
    detail: "Local LLM systems lab for hot-session runs, MoME tests, and tool safety."
  },
  {
    id: "alexandria",
    name: "Alexandria",
    chips: ["Memory server", "Design notes"],
    detail: "Product notes, memory bridge work, design direction, and app prototype."
  }
];

const state = {
  page: "chat",
  chatMode: "idle"
};

const navList = document.querySelector("#navList");
const pageHost = document.querySelector("#pageHost");
const toast = document.querySelector("#toast");

function setPage(page) {
  state.page = page;
  render();
}

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("visible");
  window.clearTimeout(showToast.timer);
  showToast.timer = window.setTimeout(() => toast.classList.remove("visible"), 1600);
}

function renderNav() {
  navList.innerHTML = navItems.map((item) => `
    <button class="nav-item ${state.page === item.id ? "active" : ""}" type="button" data-page="${item.id}">
      ${icons[item.icon]}
      <span>${item.label}</span>
    </button>
  `).join("");

  document.querySelectorAll("[data-page]").forEach((button) => {
    button.addEventListener("click", () => setPage(button.dataset.page));
  });
}

function brainSvg() {
  return `
    <svg class="brain" id="brain" viewBox="0 0 520 300" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
      <path d="M166 176c-35-11-55-37-55-72 0-40 32-73 72-73 14 0 27 4 38 11 13-25 39-42 70-42 39 0 72 29 77 67 11-5 23-8 36-8 43 0 78 35 78 78 0 39-29 72-67 77"/>
      <path d="M181 177c-18 32 6 71 44 74 10 25 38 40 66 33 16 14 39 18 60 9 22-10 35-30 36-52 32-1 60-24 67-56"/>
      <path d="M230 79c29 20 38 48 27 86"/>
      <path d="M290 72c-25 28-30 59-15 95"/>
      <path d="M368 110c-31 5-53 24-64 56"/>
      <path d="M171 119c32 2 55 19 67 51"/>
      <path d="M247 178c-23 21-35 45-35 74"/>
      <path d="M315 178c22 23 31 49 27 80"/>
      <path d="M210 102l-24-25"/>
      <path d="M391 139l38-16"/>
      <path d="M246 230l-24 31"/>
      <path d="M344 228l32 30"/>
      <circle cx="210" cy="102" r="4" fill="currentColor"/>
      <circle cx="391" cy="139" r="4" fill="currentColor"/>
      <circle cx="246" cy="230" r="4" fill="currentColor"/>
      <circle cx="344" cy="228" r="4" fill="currentColor"/>
    </svg>
  `;
}

function composer(value = "", placeholder = "Ask Alexandria anything or give a command...") {
  return `
    <div class="composer">
      <button class="icon-button" type="button" data-toast="Add files opened" aria-label="Add files">+</button>
      <textarea aria-label="Command" placeholder="${placeholder}">${value}</textarea>
      <button class="icon-button" type="button" data-toast="Command queued" aria-label="Send">&gt;</button>
    </div>
  `;
}

function renderChat() {
  if (state.chatMode === "active") {
    renderActiveChat();
    return;
  }

  pageHost.innerHTML = `
    <div class="home-page">
      <div class="home-center">
        <button type="button" class="brain-button" aria-label="Pulse memory sketch">${brainSvg()}</button>
        <h1 class="home-title">Good Evening, Abdur.</h1>
        ${composer("", "Ask Alexandria anything or give a command...")}
        <div class="easter">
          <span>Easter egg: click the brain to see a gentle glow</span>
          <span>move through its branches.</span>
        </div>
        <div class="switch-row">
          <button class="segment active" type="button">Idle state</button>
          <button class="segment" type="button" id="activeMode">Active orchestration</button>
        </div>
      </div>
    </div>
  `;

  document.querySelector(".brain-button").addEventListener("click", () => {
    const brain = document.querySelector("#brain");
    brain.classList.remove("pulse");
    void brain.offsetWidth;
    brain.classList.add("pulse");
  });
  document.querySelector("#activeMode").addEventListener("click", () => {
    state.chatMode = "active";
    renderChat();
  });
  bindToasts();
}

function renderActiveChat() {
  pageHost.innerHTML = `
    <div class="chat-page">
      <div class="chat-thread">
        <article class="message user">
          <div class="message-head"><span>You</span><span>5:42 PM</span></div>
          <ol>
            <li>Launch OpenCode so I can use a cheap model to summarize all PRs made in the last 24 hours to the Signal Repo, then add a new subpage to @SignalMVP detailing these PRs.</li>
            <li>Start a conversation with ChatGPT about these PRs. Add relevant missing context from the workspace.</li>
            <li>Launch Codex and check for security issues. Fix all merge issues for the work tree we created last night. Let me know when ready to merge.</li>
          </ol>
        </article>
        <article class="message">
          <div class="message-head"><span>Alexandria</span><span>5:43 PM</span></div>
          <p style="margin-bottom:18px">On it. Orchestrating your tasks...</p>
          <div class="orchestration">
            ${step("1. OpenCode launched", "Summarizing PRs from the last 24 hours and creating a subpage.", "@SignalMVP / Today's PRs", "subpage", "Completed")}
            ${step("2. ChatGPT context ready", "Conversation started with relevant workspace context added.", "ChatGPT canvas", "ready to send", "Completed")}
            ${step("3. Codex helper watching", "Security review running, merge issues resolving, and progress monitoring active.", "Security Review Task / Codex", "Orca", "Watching...", true)}
          </div>
        </article>
      </div>
      <div class="chat-composer">
        ${composer("", "Ask Alexandria anything or give a command...")}
        <div class="switch-row">
          <button class="segment" type="button" id="idleMode">Idle state</button>
          <button class="segment active" type="button">Active orchestration</button>
        </div>
      </div>
    </div>
  `;
  document.querySelector("#idleMode").addEventListener("click", () => {
    state.chatMode = "idle";
    renderChat();
  });
  bindToasts();
}

function step(title, copy, receiptTitle, tag, status, pulse = false) {
  return `
    <div class="step">
      <span class="check">ok</span>
      <div>
        <p class="step-title">${title}</p>
        <p class="step-copy">${copy}</p>
        <div class="receipt">
          <span class="receipt-icon">[]</span>
          <span class="receipt-title">${receiptTitle}</span>
          <span class="chip">${tag}</span>
          <span class="badge ${status === "Completed" ? "green" : "blue"}">${status}</span>
        </div>
      </div>
      ${pulse ? '<span class="pulse-ring"></span>' : '<span></span>'}
    </div>
  `;
}

function renderBoard(focus) {
  pageHost.innerHTML = `
    <div class="board-page">
      ${insightsPanel(focus === "insights")}
      ${learnPanel(focus === "learn")}
      ${workspacesPanel(focus === "workspaces")}
      ${contextDrawer()}
    </div>
  `;
  document.querySelectorAll("[data-filter]").forEach((button) => {
    button.addEventListener("click", () => {
      document.querySelectorAll("[data-filter]").forEach((item) => item.classList.remove("active"));
      button.classList.add("active");
      showToast(`${button.textContent.trim()} filter selected`);
    });
  });
  bindToasts();
}

function insightsPanel(focus) {
  return `
    <section class="panel ${focus ? "focus" : ""}">
      <div class="panel-header">
        <div>
          <h1>Insights</h1>
          <p class="panel-subtitle">What Alexandria noticed</p>
        </div>
      </div>
      <div class="panel-actions" style="margin-bottom:16px">
        <button class="small-button active" type="button" data-filter="new">New</button>
        <button class="small-button" type="button" data-filter="saved">Saved</button>
        <button class="small-button" type="button" data-filter="dismissed">Dismissed</button>
      </div>
      <div class="card-list">
        ${insights.map((item) => `
          <article class="card">
            <div class="card-title-row">
              <h3>${item[0]}</h3>
              <span class="badge blue">${item[3]}</span>
            </div>
            <p>${item[1]}</p>
            <div class="source">Source: ${item[2]}</div>
            <div class="card-footer">
              <button type="button" data-toast="Insight saved">Save</button>
              <button type="button" data-toast="Insight dismissed">Dismiss</button>
              <button type="button" data-toast="Rule created">Rule</button>
            </div>
          </article>
        `).join("")}
        <div class="view-row"><span>View all insights</span><span>&gt;</span></div>
      </div>
    </section>
  `;
}

function learnPanel(focus) {
  return `
    <section class="panel ${focus ? "focus" : ""}">
      <div class="panel-header">
        <div>
          <h1>Learn</h1>
          <p class="panel-subtitle">Approved knowledge</p>
        </div>
      </div>
      <div class="memory-tabs">
        ${["All", "Preferences", "Project facts", "Runbooks", "People", "Approved memories", "Draft memories (2)"].map((label, index) => `
          <button class="${index === 0 ? "active" : ""}" type="button" data-toast="${label} selected">${label}</button>
        `).join("")}
      </div>
      <article class="card active memory-feature">
        <span class="pin">P</span>
        <p class="memory-quote">Review SignalMVP PRs by checking security first, then run Codex until clear.</p>
        <div class="source">Context: @SignalMVP - Created 5 days ago</div>
        <div class="memory-actions">
          ${["Edit", "Forget", "Pin", "Use in Chat", "Proof"].map((label) => `<button type="button" data-toast="${label} clicked">${label}</button>`).join("")}
        </div>
      </article>
      <div class="card" style="margin-top:14px">
        <div class="card-title-row">
          <h3>Draft memories waiting (2)</h3>
          <span>^</span>
        </div>
        <div class="draft-row">
          <p>When you ask for a summary, use cheap model first, upgrade only if details are missing.</p>
          <button class="small-button" type="button" data-toast="Draft review opened">Review</button>
          <button class="small-button" type="button" data-toast="Draft dismissed">X</button>
        </div>
        <div class="draft-row">
          <p>Ivy hot-session runs should keep static prefix byte-identical for cache reuse.</p>
          <button class="small-button" type="button" data-toast="Draft review opened">Review</button>
          <button class="small-button" type="button" data-toast="Draft dismissed">X</button>
        </div>
      </div>
      <div class="view-row"><span>View all memories</span><span>&gt;</span></div>
    </section>
  `;
}

function workspacesPanel(focus) {
  return `
    <section class="panel ${focus ? "focus" : ""}">
      <div class="panel-header">
        <div>
          <h1>Workspaces</h1>
          <p class="panel-subtitle">Where the work lives</p>
        </div>
        <button class="small-button" type="button" data-toast="New workspace opened">+ New workspace</button>
      </div>
      ${workspaceRows()}
      <div class="view-row"><span>View all workspaces</span><span>&gt;</span></div>
    </section>
  `;
}

function workspaceRows() {
  const signal = workspaces[0];
  return `
    <article class="workspace-row">
      <div class="workspace-top">
        <p class="workspace-name">${signal.name}</p>
        <div class="panel-actions">${signal.chips.map((text) => `<span class="badge ${text.includes("ready") ? "blue" : "green"}">${text}</span>`).join("")}<span>^</span></div>
      </div>
      <div class="workspace-detail">
        <div class="card-title-row">
          <div>
            <div class="source">Active task</div>
            <h3>Security Review</h3>
            <p>${signal.detail}</p>
          </div>
          <span class="badge blue">In progress</span>
        </div>
        <div class="source" style="margin-top:14px">Linked actions</div>
        <div class="linked-list">
          ${signal.linked.map((item) => `
            <div class="linked-row">
              <div><strong>${item[0]}</strong><p style="margin:3px 0 0;color:var(--muted);font-size:12px">${item[1]}</p></div>
              <span class="badge ${item[2].includes("Ready") || item[2].includes("Active") ? "green" : "blue"}">${item[2]}</span>
            </div>
          `).join("")}
        </div>
      </div>
    </article>
    ${workspaces.slice(1).map((workspace) => `
      <article class="workspace-row">
        <div class="workspace-top">
          <p class="workspace-name">${workspace.name}</p>
          <div class="panel-actions">${workspace.chips.map((text) => `<span class="badge ${text.includes("ready") ? "blue" : "green"}">${text}</span>`).join("")}<span>v</span></div>
        </div>
      </article>
    `).join("")}
  `;
}

function contextDrawer() {
  return `
    <aside class="panel drawer">
      <div class="drawer-head">
        <h2>Context attached</h2>
        <button class="small-button" type="button" data-toast="Context drawer closed">X</button>
      </div>
      <p>This context will be attached to your next request.</p>
      <div class="drawer-section">
        <p class="drawer-label">Workspace</p>
        <div class="receipt" style="grid-template-columns:26px 1fr">
          <span class="receipt-icon">GH</span>
          <span class="receipt-title">@SignalMVP</span>
        </div>
      </div>
      <div class="drawer-section">
        <p class="drawer-label">Includes</p>
        <div class="include-list">
          ${["Today's PRs (12)", "Recent commits", "Code structure", "PR review notes", "Security guidelines"].map((item) => `
            <div class="include-row"><span class="check-light">ok</span><span>${item}</span></div>
          `).join("")}
        </div>
      </div>
      <div class="drawer-section">
        <p class="drawer-label">Tools</p>
        <div class="tool-grid">
          ${["ChatGPT", "Codex", "OpenCode", "Orca helper"].map((tool) => `<span class="tool">${tool}</span>`).join("")}
        </div>
      </div>
      <button class="edit-context" type="button" data-toast="Context editor opened">Edit context</button>
      <button class="small-button" type="button" data-toast="Context cleared">Clear</button>
    </aside>
  `;
}

function bindToasts() {
  document.querySelectorAll("[data-toast]").forEach((button) => {
    button.addEventListener("click", () => showToast(button.dataset.toast));
  });
}

function render() {
  renderNav();
  if (state.page === "chat") renderChat();
  if (state.page === "insights") renderBoard("insights");
  if (state.page === "learn") renderBoard("learn");
  if (state.page === "workspaces") renderBoard("workspaces");
}

document.querySelector(".brand").addEventListener("click", () => setPage("chat"));
render();
