// tui-layout.js — Alexandria TUI (v2): streaming, bottom-up, timers, tool blocks, no emojis

import {
  Container, Text, Markdown, Input, Spacer, Loader,
  matchesKey, truncateToWidth, visibleWidth,
} from "@earendil-works/pi-tui";
import chalk from "chalk";
import * as daemon from "./daemon-client.js";

// ── Spinner frames (same braille set pi uses) ──
const SPINNER = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"];

// ── Markdown theme ──
const MD_THEME = {
  heading: (t) => chalk.bold.cyan(t),
  link: (t) => chalk.underline.blue(t),
  linkUrl: (t) => chalk.dim(t),
  code: (t) => chalk.yellow(t),
  codeBlock: (t) => t,
  codeBlockBorder: (t) => chalk.dim(t),
  quote: (t) => chalk.dim.italic(t),
  quoteBorder: (t) => chalk.dim(t),
  hr: (t) => chalk.dim(t),
  listBullet: (t) => chalk.dim(t),
  bold: (t) => chalk.bold(t),
  italic: (t) => chalk.italic(t),
  strikethrough: (t) => chalk.strikethrough(t),
  underline: (t) => chalk.underline(t),
};

// ── Helpers ──
function formatMs(ms) { return ms < 1000 ? `${ms}ms` : `${(ms/1000).toFixed(1)}s`; }

let nowCounter = 0;
function msgId() { return `m${Date.now()}_${++nowCounter}`; }

// ── Message store ──
class MessageStore {
  constructor() { this.items = []; }
  add(msg) { this.items.push(msg); }
  lastUser() { for (let i = this.items.length - 1; i >= 0; i--) if (this.items[i].role === "user") return this.items[i]; return null; }
  lastAssistant() { for (let i = this.items.length - 1; i >= 0; i--) if (this.items[i].role === "assistant") return this.items[i]; return null; }
  lastN(n) { return this.items.slice(-n); }
  clear() { this.items = []; }
};

// ── Main TUI ──
export class AlexandriaTUI extends Container {
  constructor(tui) {
    super();
    this.tui = tui;
    this.store = new MessageStore();
    this.mode = "chat";
    this.workspaceId = "workspace_default";
    this.agentRole = "micro";
    this.activeRunId = null;
    this.pendingApprovalCount = 0;
    this.streaming = false;
    this.streamAbort = null;
    this.sseSubscription = null;
    this._exiting = false;
    this.composerHistory = [];
    this.composerHistoryIdx = -1;

    // Sub-components
    this._spinnerLine = new Text("", 0, 0);
    this._statusLine = new Text("", 0, 0);
    this._divider = new Text(chalk.dim("─".repeat(80)), 0, 0);
    this._composer = new AlexandriaComposer();
    this._composer.onSubmit = (v) => this._handleSubmit(v);
    this._composer.onHistoryUp = () => this._historyUp();
    this._composer.onHistoryDown = () => this._historyDown();
    this._composer.onTabComplete = (p) => this._tabComplete(p);

    // Message blocks container
    this._messageBlocks = new Container();

    this.addChild(this._spinnerLine);
    this.addChild(this._statusLine);
    this.addChild(this._divider);
    this.addChild(this._messageBlocks);
    this.addChild(new Spacer());
    this.addChild(this._composer);

    this._boot();
  }

  // ── Boot ──
  async _boot() {
    try {
      const boot = await daemon.bootstrap();
      this.workspaceId = boot.state?.default_workspace_id || "workspace_default";
      const cid = boot.state?.active_chat_id;
      if (cid) {
        daemon.setChatId(cid);
        await this._loadChat(cid);
        this._addSystem("Resumed " + cid);
      } else {
        const chat = await daemon.createChat("Alexandria chat");
        daemon.setChatId(chat.chat.id);
        this._updateChatState(chat);
        this._addSystem("New chat: " + chat.chat.id);
      }
      this._startSSE();
      this._refreshApprovals();
    } catch (err) {
      this._addSystem(chalk.red("Boot error: " + err.message));
    }
  }

  async _loadChat(id) {
    try { this._updateChatState(await daemon.getChat(id)); } catch {}
  }

  _updateChatState(chat) {
    if (!chat) return;
    this.store.clear();
    for (const msg of (chat.messages || [])) {
      this.store.add({
        id: msg.id, role: msg.role, actor: msg.actor, content: msg.content,
        elapsedMs: msg.metadata?.elapsed_ms || null,
        toolCalls: [],  // historical tool calls not reconstructed — only live ones shown
        createdAt: msg.created_at,
      });
    }
    const runs = chat.runs || [];
    this.activeRunId = runs.find(r => r.status === "running")?.id || null;
    if (chat.chat?.default_integration_role) this.agentRole = chat.chat.default_integration_role;
    if (chat.chat?.session_mode) this.mode = chat.chat.session_mode;
    this._rebuildBlocks();
    this._updateStatusBar();
  }

  // ── Status bar (compact, no internal IDs) ──
  _updateStatusBar() {
    const left = `[${this.mode}]  @${this.agentRole}  ws:${this.workspaceId}`;
    const parts = [];
    if (this.activeRunId) parts.push(`run active`);
    if (this.pendingApprovalCount > 0) parts.push(`${this.pendingApprovalCount} pending`);
    const right = parts.length > 0 ? parts.join("  ") : "core ok";
    const termWidth = this.tui.terminal.columns || 100;
    const leftW = visibleWidth(left);
    const rightW = visibleWidth(right);
    const pad = Math.max(1, termWidth - leftW - rightW - 2);
    this._statusLine.setText(chalk.dim(left + " ".repeat(pad) + right));
  }

  // ── Message rendering ──
  _rebuildBlocks() {
    this._messageBlocks.children = [];
    const show = this.store.lastN(50);
    let lastTime = 0;
    for (let i = 0; i < show.length; i++) {
      const msg = show[i];
      const msgTime = new Date(msg.createdAt || 0).getTime();
      if (i > 0 && msgTime - lastTime > 300000) { // 5 min gap
        this._messageBlocks.addChild(new Text(chalk.dim(`-- ${Math.round((Date.now() - msgTime)/60000)}m ago --`), 1, 0));
      }
      lastTime = msgTime;
      this._messageBlocks.addChild(this._renderMessage(msg));
    }
    this.tui.requestRender(true);
  }

  _renderMessage(msg) {
    if (msg.role === "system") {
      return new Text(chalk.dim("  " + msg.content), 1, 0);
    }
    if (msg.role === "user") {
      const c = new Container();
      c.addChild(new Text(chalk.green.bold("you"), 1, 0));
      c.addChild(new Markdown(msg.content, 3, 0, MD_THEME));
      return c;
    }
    // assistant
    const actor = msg.actor || "@micro";
    const colorFn = actor === "@micro" ? chalk.yellow : actor === "@reviewer" ? chalk.magenta : chalk.cyan;
    const c = new Container();

    // Header line: actor + timer
    let header = colorFn.bold(actor);
    if (msg.elapsedMs != null) {
      header += "  " + chalk.dim(formatMs(msg.elapsedMs));
    }
    c.addChild(new Text(header, 1, 0));

    // Tool call blocks
    if (msg.toolCalls && msg.toolCalls.length > 0) {
      for (const tc of msg.toolCalls) {
        const resultSummary = tc._resultSummary || "";
        const line = `  [${tc.name}${resultSummary ? " -> " + resultSummary : ""}]`;
        c.addChild(new Text(chalk.dim(line), 2, 0));
      }
    }

    // Content
    if (msg.content) {
      c.addChild(new Markdown(msg.content, 2, 0, MD_THEME));
    }
    return c;
  }

  _addSystem(content) {
    this.store.add({ id: msgId(), role: "system", actor: "system", content, elapsedMs: null, toolCalls: null, createdAt: new Date().toISOString() });
    this._messageBlocks.addChild(this._renderMessage(this.store.items.at(-1)));
    this.tui.requestRender(true);
  }

  _addAssistant(actor, content, elapsedMs = null, toolCalls = null) {
    this.store.add({ id: msgId(), role: "assistant", actor, content, elapsedMs, toolCalls: toolCalls ? [...toolCalls] : null, createdAt: new Date().toISOString() });
    this._messageBlocks.addChild(this._renderMessage(this.store.items.at(-1)));
    this.tui.requestRender(true);
  }

  _addUser(content) {
    this.store.add({ id: msgId(), role: "user", actor: "user", content, elapsedMs: null, toolCalls: null, createdAt: new Date().toISOString() });
    this._messageBlocks.addChild(this._renderMessage(this.store.items.at(-1)));
    this.tui.requestRender(true);
  }

  // ── Spinner ──
  _showSpinner() {
    let frame = 0;
    this._spinnerInterval = setInterval(() => {
      this._spinnerLine.setText(chalk.cyan(SPINNER[frame % SPINNER.length] + " thinking..."));
      this.tui.requestRender();
      frame++;
    }, 100);
  }

  _hideSpinner() {
    if (this._spinnerInterval) { clearInterval(this._spinnerInterval); this._spinnerInterval = null; }
    this._spinnerLine.setText("");
    this.tui.requestRender();
  }

  // ── Submit / streaming ──
  async _handleSubmit(value) {
    const trimmed = value.trim();
    if (!trimmed) return;
    const cid = daemon.getChatId();

    // Slash commands — pass through to old path (no streaming needed for commands)
    if (trimmed.startsWith("/")) {
      await this._handleSlash(trimmed, cid);
      return;
    }

    if (!cid) { this._addSystem("No active chat. Use /new to start."); return; }

    // Add to composer history
    this.composerHistory.push(trimmed);
    this.composerHistoryIdx = this.composerHistory.length;

    this._addUser(trimmed);
    this._composer.setValue("");
    this._showSpinner();
    this.streaming = true;

    const startTs = performance.now();
    const toolCalls = [];
    let fullText = "";

    // Create a placeholder assistant message that we'll update
    const placeholderId = msgId();
    this.store.add({ id: placeholderId, role: "assistant", actor: this._resolveActor(trimmed), content: "", elapsedMs: null, toolCalls: [], createdAt: new Date().toISOString() });
    const placeholderIdx = this.store.items.length - 1;
    this._messageBlocks.addChild(new Text("", 0, 0)); // will be replaced on rebuild
    this.tui.requestRender(true);

    try {
      const stream = await daemon.streamChatMessage(cid, trimmed, (event) => {
        if (event.type === "chunk") {
          this._hideSpinner();
          fullText += event.text;
          this.store.items[placeholderIdx].content = fullText;
          // Update last child of messageBlocks
          const children = this._messageBlocks.children;
          if (children.length > 0) {
            children[children.length - 1] = this._renderMessage(this.store.items[placeholderIdx]);
          }
          this.tui.requestRender();
        } else if (event.type === "tool_call") {
          this._hideSpinner();
          const callStart = performance.now();
          const tc = { name: event.name, arguments: event.arguments, _startTs: callStart };
          toolCalls.push(tc);
          this.store.items[placeholderIdx].toolCalls = [...toolCalls];
          const children = this._messageBlocks.children;
          if (children.length > 0) {
            children[children.length - 1] = this._renderMessage(this.store.items[placeholderIdx]);
          }
          this.tui.requestRender();
        } else if (event.type === "tool_result") {
          // Find the matching tool call and add timing
          const tc = toolCalls.find(t => t.name === event.name && t._startTs != null && !t._resultSummary);
          if (tc) {
            tc._resultSummary = `${formatMs(Math.round(performance.now() - tc._startTs))}`;
            tc._startTs = null;
          }
          this.store.items[placeholderIdx].toolCalls = [...toolCalls];
          const children = this._messageBlocks.children;
          if (children.length > 0) {
            children[children.length - 1] = this._renderMessage(this.store.items[placeholderIdx]);
          }
          this.tui.requestRender();
        } else if (event.type === "done") {
          if (!fullText) fullText = event.content || "";
          this.store.items[placeholderIdx].content = fullText;
          const elapsed = event.elapsed_ms || Math.round(performance.now() - startTs);
          this.store.items[placeholderIdx].elapsedMs = elapsed;
          this.store.items[placeholderIdx].toolCalls = [...toolCalls];

          // Final render
          const children = this._messageBlocks.children;
          if (children.length > 0) {
            children[children.length - 1] = this._renderMessage(this.store.items[placeholderIdx]);
          }
          this.tui.requestRender(true);
        }
      });
      this.streamAbort = stream;
    } catch (err) {
      this._addSystem(chalk.red("Stream error: " + err.message));
      this.store.items[placeholderIdx].content = fullText || "(error)";
      this.store.items[placeholderIdx].elapsedMs = Math.round(performance.now() - startTs);
    } finally {
      this.streaming = false;
      this.streamAbort = null;
      this._hideSpinner();
      this._rebuildBlocks();
    }
  }

  _resolveActor(text) {
    if (text.startsWith("@reviewer")) return "@reviewer";
    if (text.startsWith("@specialist")) return "@specialist";
    if (text.startsWith("@alexandria")) return "@alexandria";
    return "@" + this.agentRole;
  }

  // ── Composer history ──
  _historyUp() {
    if (this.composerHistory.length === 0) return;
    if (this.composerHistoryIdx === this.composerHistory.length) {
      // Save current draft
      this._composerDraft = this._composer.getValue();
    }
    if (this.composerHistoryIdx > 0) {
      this.composerHistoryIdx--;
      this._composer.setValue(this.composerHistory[this.composerHistoryIdx]);
    }
  }

  _historyDown() {
    if (this.composerHistoryIdx < this.composerHistory.length - 1) {
      this.composerHistoryIdx++;
      this._composer.setValue(this.composerHistory[this.composerHistoryIdx]);
    } else if (this.composerHistoryIdx === this.composerHistory.length - 1) {
      this.composerHistoryIdx = this.composerHistory.length;
      this._composer.setValue(this._composerDraft || "");
    }
  }

  // ── Tab complete ──
  _tabComplete(prefix) {
    const cmds = [
      "/new", "/clear", "/status", "/brief ", "/handoff ", "/handoff chatgpt ",
      "/schedule ", "/approve ", "/runs", "/proof ", "/agent @",
      "/workspace ", "/mode ", "/context ", "/help", "/q",
    ];
    if (prefix.startsWith("/")) {
      const result = cmds.filter(c => c.startsWith(prefix));
      // Show completions inline
      if (result.length > 1 && result.length <= 6) {
        this._addSystem("  " + result.join("  "));
      }
      return result;
    }
    if (prefix.startsWith("@")) {
      return ["@micro ", "@reviewer ", "@specialist ", "@alexandria "].filter(r => r.startsWith(prefix));
    }
    return [];
  }

  // ── Slash commands ──
  async _handleSlash(cmd, cid) {
    const parts = cmd.split(/\s+/);
    const name = parts[0].toLowerCase();
    const rest = parts.slice(1).join(" ").trim();

    const passOld = async () => {
      if (!cid) { this._addSystem("No active chat."); return; }
      this._addUser(cmd);
      this._composer.setValue("");
      this._showSpinner();
      try {
        const res = await daemon.postMessage(cid, cmd);
        const r = res.assistant_message;
        // Get elapsed from metadata
        const elapsed = r.metadata?.elapsed_ms || null;
        this._addAssistant(r.actor, r.content, elapsed, []);
      } catch (err) { this._addSystem(chalk.red(err.message)); }
      finally { this._hideSpinner(); }
    };

    switch (name) {
      case "/q": case "/quit": case "/exit":
        this._addSystem("Goodbye.");
        this.onExit(); return;

      case "/new":
        try {
          const chat = await daemon.createChat("Alexandria chat");
          daemon.setChatId(chat.chat.id);
          this.store.clear(); this._rebuildBlocks();
          this._addSystem("New: " + chat.chat.id);
          this._updateStatusBar();
        } catch (err) { this._addSystem(chalk.red(err.message)); }
        return;

      case "/clear":
        this.store.clear(); this._rebuildBlocks();
        this._addSystem("Cleared.");
        return;

      case "/status":
        try {
          const h = await daemon.health();
          this._addSystem(`daemon: ${h.ok ? "ok" : "down"}  core: ${h.core_ok ? "ok" : "degraded"}  memories: ${h.core?.memory_count || "?"}  mode: ${this.mode}  agent: @${this.agentRole}`);
        } catch (err) { this._addSystem(chalk.red(err.message)); }
        return;

      case "/brief": {
        if (!rest) { this._addSystem("Usage: /brief <task>"); return; }
        this._addSystem("Compiling briefing...");
        this._showSpinner();
        try {
          const b = await daemon.compileBriefing(this.workspaceId, rest);
          this._addSystem(`Briefing compiled.`);
          this._updateStatusBar();
        } catch (err) { this._addSystem(chalk.red(err.message)); }
        finally { this._hideSpinner(); }
        if (cid) { await daemon.postMessage(cid, `/brief ${rest}`); await this._loadChat(cid); }
        return;
      }

      case "/handoff":
        if (parts[1] === "chatgpt") { await passOld(); return; }
        if (!rest) { this._addSystem("Usage: /handoff [@specialist|local|<id>] <task>"); return; }
        await passOld(); return;

      case "/schedule": {
        if (!rest) { this._addSystem("Usage: /schedule <handoff_id>"); return; }
        this._showSpinner();
        try {
          const r = await daemon.scheduleHandoff(rest);
          if (r.kind === "approval_required") {
            this._addSystem(`Approval required: ${r.approval.id}. Use /approve ${r.approval.id}.`);
            this._refreshApprovals();
          } else {
            this._addSystem(`Run ${r.id} ${r.status}.`);
            this.activeRunId = r.id; this._updateStatusBar();
          }
          if (cid) await this._loadChat(cid);
        } catch (err) { this._addSystem(chalk.red(err.message)); }
        finally { this._hideSpinner(); }
        return;
      }

      case "/approve": {
        if (!rest) {
          try {
            const approvals = await daemon.getApprovals("pending");
            const items = (approvals.approvals || []).map(a => a.id).join(", ");
            this._addSystem(items || "No pending approvals.");
          } catch {}
          return;
        }
        this._showSpinner();
        try {
          const r = await daemon.approveApproval(rest);
          if (r.run) { this._addSystem(`Approved ${rest}. Run ${r.run.id} ${r.run.status}.`); this.activeRunId = r.run.id; }
          else { this._addSystem(`Approved ${rest}.`); }
          this._refreshApprovals(); this._updateStatusBar();
          if (cid) await this._loadChat(cid);
        } catch (err) { this._addSystem(chalk.red(err.message)); }
        finally { this._hideSpinner(); }
        return;
      }

      case "/runs": if (cid) await passOld(); else this._addSystem("No active chat."); return;
      case "/proof": {
        const rid = rest || "";
        if (!rid) { this._addSystem("No route proof id."); return; }
        try {
          const proof = await daemon.getProof(rid);
          this._addSystem(`Proof: ${proof.decision || proof.route_proof?.decision || "unknown"}`);
        } catch (err) { this._addSystem(chalk.red(err.message)); }
        return;
      }
      case "/agent": {
        const role = rest.replace("@", "").trim();
        if (!["micro", "specialist", "reviewer"].includes(role)) {
          this._addSystem("Usage: /agent @micro|@specialist|@reviewer"); return;
        }
        this.agentRole = role; this._updateStatusBar();
        if (cid) { await daemon.postMessage(cid, "/agent @" + role); await this._loadChat(cid); }
        return;
      }
      case "/workspace":
        if (!rest) { this._addSystem("Current: " + this.workspaceId); return; }
        this.workspaceId = rest; this._updateStatusBar();
        if (cid) { await daemon.postMessage(cid, "/workspace " + rest); await this._loadChat(cid); }
        return;
      case "/mode": {
        if (!rest) { this._addSystem("Current: " + this.mode); return; }
        if (!["chat", "brief", "build"].includes(rest)) { this._addSystem("Mode must be: chat, brief, or build"); return; }
        this.mode = rest; this._updateStatusBar(); this._addSystem("Mode: " + rest);
        return;
      }
      case "/context":
        this._addSystem([
          "Mode: " + this.mode + "  Agent: @" + this.agentRole,
          "Workspace: " + this.workspaceId,
          "Active run: " + (this.activeRunId || "none"),
          "Pending: " + this.pendingApprovalCount,
          "Messages: " + this.store.items.length,
        ].join("\n"));
        return;
      case "/help":
        this._addSystem([
          "/new /clear /status /brief /handoff /schedule /approve",
          "/runs /proof /agent /workspace /mode /context /help /q",
          "Mentions: @micro @reviewer @specialist @alexandria",
          "Keys: Enter send  Tab complete  Up/Down history  Ctrl+C abort",
        ].join("\n"));
        return;
      default:
        // Pass unknown slash commands to daemon via old POST (non-streaming)
        await passOld();
    }
  }

  // ── SSE events ──
  _startSSE() {
    if (this.sseSubscription) this.sseSubscription.abort();
    this.sseSubscription = daemon.streamEvents(0, (evt) => this._onSSE(evt), () => {
      if (!this._exiting) setTimeout(() => this._startSSE(), 3000);
    });
  }

  _onSSE(event) {
    const t = event.event_type || "";
    if (t.startsWith("run.")) {
      this.activeRunId = t === "run.started" ? event.run_id : null;
      this._updateStatusBar();
    }
    if (t.startsWith("approval.")) this._refreshApprovals();
  }

  async _refreshApprovals() {
    try {
      const r = await daemon.getApprovals("pending");
      this.pendingApprovalCount = (r.approvals || []).length;
      this._updateStatusBar();
    } catch {}
  }

  // ── Exit ──
  onExit() {
    this._exiting = true;
    if (this.sseSubscription) { this.sseSubscription.abort(); this.sseSubscription = null; }
    if (this.streamAbort) { try { this.streamAbort.abort(); } catch {} }
    this.tui.stop();
    setTimeout(() => process.exit(0), 200);
  }

  render(width) {
    this._updateStatusBar();
    this._divider.setText(chalk.dim("─".repeat(Math.max(width, 1))));
    return super.render(width);
  }
}

// ── Composer with history, cursor movement, tab ──
class AlexandriaComposer extends Input {
  constructor() {
    super();
    this.onHistoryUp = null;
    this.onHistoryDown = null;
    this.onTabComplete = null;
  }

  handleInput(data) {
    if (matchesKey(data, "tab")) {
      if (this.onTabComplete) {
        const completions = this.onTabComplete(this.getValue());
        if (completions.length === 1) {
          this.setValue(completions[0]);
          return;
        }
      }
      return;
    }

    if (matchesKey(data, "up")) {
      if (this.onHistoryUp) this.onHistoryUp();
      return;
    }

    if (matchesKey(data, "down")) {
      if (this.onHistoryDown) this.onHistoryDown();
      return;
    }

    if (matchesKey(data, "enter") && !matchesKey(data, "shift+enter")) {
      const value = this.getValue();
      if (this.onSubmit) this.onSubmit(value);
      return;
    }

    if (matchesKey(data, "escape")) {
      this.setValue("");
      return;
    }

    super.handleInput(data);
  }

  render(width) {
    const prefix = chalk.green("you> ");
    const prefixLen = visibleWidth(prefix);
    const inputWidth = Math.max(20, width - prefixLen);
    const lines = super.render(inputWidth);
    if (lines.length > 0) lines[0] = prefix + lines[0];
    return lines;
  }
}
