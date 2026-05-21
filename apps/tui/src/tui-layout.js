// tui-layout.js — Alexandria TUI (v3): fixed prompts, suggestion strip, spinner, verified keys

import {
  Container, Text, Markdown, Input, Spacer,
  matchesKey, truncateToWidth, visibleWidth,
} from "@earendil-works/pi-tui";
import chalk from "chalk";
import * as daemon from "./daemon-client.js";

// ── Braille spinner frames ──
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

function formatMs(ms) { return ms < 1000 ? `${ms}ms` : `${(ms/1000).toFixed(1)}s`; }

let _id = 0;
function mid() { return `m${Date.now()}_${++_id}`; }

// ── Message store ──
class Store {
  constructor() { this.items = []; }
  add(m) { this.items.push(m); }
  last(n) { return this.items.slice(-n); }
  clear() { this.items = []; }
}

// ── Main TUI ──
export class AlexandriaTUI extends Container {
  constructor(tui) {
    super();
    this.tui = tui;
    this.store = new Store();
    this.mode = "chat";
    this.workspaceId = "workspace_default";
    this.agentRole = "micro";
    this.activeRunId = null;
    this.pendingApprovalCount = 0;
    this.streaming = false;
    this.streamAbort = null;
    this.sseSubscription = null;
    this._exiting = false;
    this.history = [];
    this.historyIdx = -1;
    this._draft = "";
    this._spinnerFrame = 0;
    this._spinnerActive = false;

    // Build sub-components
    this._statusLine = new Text("", 0, 0);
    this._divider = new Text("", 0, 0);
    this._messages = new Container();

    // Suggestion strip (shows command/mention completions above composer)
    this._suggestionLine = new Text("", 0, 0);

    // Spinner area (between messages and suggestions)
    this._spinnerText = new Text("", 0, 0);

    // Composer
    this._composer = new AlexandriaComposer();
    this._composer.onSubmit = (v) => this._submit(v);
    this._composer.onHistoryUp = () => this._histUp();
    this._composer.onHistoryDown = () => this._histDown();
    this._composer.onValueChanged = (v) => this._onValueChanged(v);

    // Layout order: status, divider, messages, spinner, suggestion, spacer, composer
    this.addChild(this._statusLine);
    this.addChild(this._divider);
    this.addChild(this._messages);
    this.addChild(this._spinnerText);
    this.addChild(this._suggestionLine);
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
        this._addSys("Resumed " + cid);
      } else {
        const chat = await daemon.createChat("Alexandria chat");
        daemon.setChatId(chat.chat.id);
        this._fromChat(chat);
        this._addSys("New: " + chat.chat.id);
      }
      this._startSSE();
      this._refreshApprovals();
    } catch (e) { this._addSys(chalk.red("Boot: " + e.message)); }
  }

  async _loadChat(id) { try { this._fromChat(await daemon.getChat(id)); } catch {} }

  _fromChat(c) {
    if (!c) return;
    this.store.clear();
    for (const m of (c.messages || [])) {
      this.store.add({ id: m.id, role: m.role, actor: m.actor, content: m.content, elapsedMs: m.metadata?.elapsed_ms || null, toolCalls: [], ts: m.created_at });
    }
    const runs = c.runs || [];
    this.activeRunId = runs.find(r => r.status === "running")?.id || null;
    if (c.chat?.default_integration_role) this.agentRole = c.chat.default_integration_role;
    if (c.chat?.session_mode) this.mode = c.chat.session_mode;
    this._rebuild();
    this._bar();
  }

  // ── Status bar ──
  _bar() {
    const left = `[${this.mode}]  @${this.agentRole}  ws:${this.workspaceId}`;
    const chips = [];
    if (this.activeRunId) chips.push("run active");
    if (this.pendingApprovalCount > 0) chips.push(`${this.pendingApprovalCount} pending`);
    const right = chips.length > 0 ? chips.join("  ") : "core ok";
    const w = this.tui.terminal.columns || 100;
    const lw = visibleWidth(left), rw = visibleWidth(right);
    const pad = Math.max(1, w - lw - rw - 2);
    this._statusLine.setText(chalk.dim(left + " ".repeat(pad) + right));
  }

  // ── Messages ──
  _rebuild() {
    this._messages.children = [];
    const show = this.store.last(50);
    let lastTime = 0;
    for (let i = 0; i < show.length; i++) {
      const m = show[i];
      const mt = new Date(m.ts || 0).getTime();
      if (i > 0 && mt - lastTime > 300000) {
        this._messages.addChild(new Text(chalk.dim(`-- ${Math.round((Date.now() - mt)/60000)}m ago --`), 1, 0));
      }
      lastTime = mt;
      this._messages.addChild(this._renderMsg(m));
    }
    this.tui.requestRender(true);
  }

  _renderMsg(m) {
    if (m.role === "system") return new Text(chalk.dim("  " + m.content), 1, 0);
    if (m.role === "user") {
      const c = new Container();
      c.addChild(new Text(chalk.green.bold("you"), 1, 0));
      c.addChild(new Markdown(m.content, 3, 0, MD_THEME));
      return c;
    }
    const actor = m.actor || "@micro";
    const colorFn = actor === "@micro" ? chalk.yellow : actor === "@reviewer" ? chalk.magenta : chalk.cyan;
    const c = new Container();
    let hdr = colorFn.bold(actor);
    if (m.elapsedMs != null) hdr += "  " + chalk.dim(formatMs(m.elapsedMs));
    c.addChild(new Text(hdr, 1, 0));
    if (m.toolCalls && m.toolCalls.length > 0) {
      for (const tc of m.toolCalls) {
        c.addChild(new Text(chalk.dim(`  [${tc.name}${tc._summary ? " " + tc._summary : ""}]`), 2, 0));
      }
    }
    if (m.content) c.addChild(new Markdown(m.content, 2, 0, MD_THEME));
    return c;
  }

  _addSys(txt) {
    this.store.add({ id: mid(), role: "system", actor: "system", content: txt, elapsedMs: null, toolCalls: null, ts: new Date().toISOString() });
    this._messages.addChild(this._renderMsg(this.store.items.at(-1)));
    this.tui.requestRender(true);
  }

  // ── Spinner ──
  _spin(show) {
    this._spinnerActive = show;
    if (show) {
      this._spinnerText.setText(chalk.cyan(SPINNER[0] + " thinking..."));
      this.tui.requestRender();
      this._spinnerTimer = setInterval(() => {
        if (!this._spinnerActive) return;
        this._spinnerFrame = (this._spinnerFrame + 1) % SPINNER.length;
        this._spinnerText.setText(chalk.cyan(SPINNER[this._spinnerFrame] + " thinking..."));
        this.tui.requestRender();
      }, 100);
    } else {
      if (this._spinnerTimer) { clearInterval(this._spinnerTimer); this._spinnerTimer = null; }
      this._spinnerText.setText("");
      this.tui.requestRender();
    }
  }

  // ── Suggestion strip ──
  _updateSuggestions(text) {
    const completions = this._getCompletions(text);
    if (completions.length > 0) {
      const preview = completions.slice(0, 6).join("  ");
      this._suggestionLine.setText(chalk.dim(preview));
    } else {
      this._suggestionLine.setText("");
    }
    this.tui.requestRender();
  }

  _getCompletions(prefix) {
    if (prefix.startsWith("/")) {
      return ["/new", "/clear", "/status", "/brief", "/handoff", "/handoff chatgpt", "/schedule", "/approve", "/runs", "/proof", "/agent @", "/workspace", "/mode chat", "/mode brief", "/mode build", "/context", "/help", "/q"].filter(c => c.startsWith(prefix));
    }
    if (prefix.startsWith("@")) {
      return ["@micro", "@reviewer", "@specialist", "@alexandria"].filter(r => r.startsWith(prefix));
    }
    return [];
  }

  _onValueChanged(value) {
    if (value.startsWith("/") || value.startsWith("@")) {
      this._updateSuggestions(value);
    } else {
      this._suggestionLine.setText("");
      this.tui.requestRender();
    }
  }

  // ── History ──
  _histUp() {
    if (this.history.length === 0) return;
    if (this.historyIdx === this.history.length) this._draft = this._composer.getValue();
    if (this.historyIdx > 0) {
      this.historyIdx--;
      this._composer.setValue(this.history[this.historyIdx]);
    }
  }

  _histDown() {
    if (this.historyIdx < this.history.length - 1) {
      this.historyIdx++;
      this._composer.setValue(this.history[this.historyIdx]);
    } else if (this.historyIdx === this.history.length - 1) {
      this.historyIdx = this.history.length;
      this._composer.setValue(this._draft || "");
    }
  }

  // ── Submit ──
  async _submit(value) {
    const v = value.trim();
    if (!v) return;
    const cid = daemon.getChatId();

    // Save to history
    this.history.push(v);
    this.historyIdx = this.history.length;
    this._draft = "";
    this._suggestionLine.setText("");

    // Slash commands
    if (v.startsWith("/")) { await this._slash(v, cid); return; }

    if (!cid) { this._addSys("No active chat. Use /new."); return; }

    this._composer.setValue("");
    const actor = this._resolveActor(v);
    this.store.add({ id: mid(), role: "user", actor: "user", content: v, elapsedMs: null, toolCalls: null, ts: new Date().toISOString() });
    this._messages.addChild(this._renderMsg(this.store.items.at(-1)));
    this.tui.requestRender(true);

    // Placeholder for streaming
    const phId = mid();
    this.store.add({ id: phId, role: "assistant", actor, content: "", elapsedMs: null, toolCalls: [], ts: new Date().toISOString() });
    const phIdx = this.store.items.length - 1;
    this._messages.addChild(new Text("", 0, 0)); // dummy, replaced

    this._spin(true);
    this.streaming = true;
    const startTs = performance.now();
    const toolCalls = [];
    let fullText = "";

    try {
      const stream = await daemon.streamChatMessage(cid, v, (evt) => {
        if (evt.type === "chunk") {
          this._spin(false);
          fullText += evt.text;
          this.store.items[phIdx].content = fullText;
          this._replaceLastMsg(phIdx);
        } else if (evt.type === "tool_call") {
          this._spin(false);
          const cs = performance.now();
          toolCalls.push({ name: evt.name, _startTs: cs, _summary: null });
          this.store.items[phIdx].toolCalls = [...toolCalls];
          this._replaceLastMsg(phIdx);
        } else if (evt.type === "tool_result") {
          const tc = toolCalls.find(t => t.name === evt.name && t._startTs && !t._summary);
          if (tc) {
            tc._summary = formatMs(Math.round(performance.now() - tc._startTs));
            tc._startTs = null;
          }
          this.store.items[phIdx].toolCalls = [...toolCalls];
          this._replaceLastMsg(phIdx);
        } else if (evt.type === "done") {
          if (!fullText) fullText = evt.content || "";
          this.store.items[phIdx].content = fullText;
          this.store.items[phIdx].elapsedMs = evt.elapsed_ms || Math.round(performance.now() - startTs);
          this.store.items[phIdx].toolCalls = [...toolCalls];
          this._replaceLastMsg(phIdx);
        }
      });
      this.streamAbort = stream;
    } catch (e) {
      this._addSys(chalk.red("Error: " + e.message));
    } finally {
      this.streaming = false;
      this.streamAbort = null;
      this._spin(false);
    }
  }

  _replaceLastMsg(idx) {
    const kids = this._messages.children;
    if (kids.length > 0) kids[kids.length - 1] = this._renderMsg(this.store.items[idx]);
    this.tui.requestRender();
  }

  _resolveActor(txt) {
    if (txt.startsWith("@reviewer")) return "@reviewer";
    if (txt.startsWith("@specialist")) return "@specialist";
    if (txt.startsWith("@alexandria")) return "@alexandria";
    return "@" + this.agentRole;
  }

  // ── Slash commands ──
  async _slash(cmd, cid) {
    const parts = cmd.split(/\s+/);
    const name = parts[0].toLowerCase();
    const rest = parts.slice(1).join(" ").trim();

    const passOld = async () => {
      if (!cid) { this._addSys("No active chat."); return; }
      this._addSys("Running " + cmd);
      this._spin(true);
      try {
        const res = await daemon.postMessage(cid, cmd);
        const r = res.assistant_message;
        this.store.add({ id: mid(), role: "assistant", actor: r.actor, content: r.content, elapsedMs: r.metadata?.elapsed_ms || null, toolCalls: [], ts: new Date().toISOString() });
        this._messages.addChild(this._renderMsg(this.store.items.at(-1)));
        this.tui.requestRender(true);
      } catch (e) { this._addSys(chalk.red(e.message)); }
      finally { this._spin(false); }
    };

    switch (name) {
      case "/q": case "/quit": case "/exit": this._addSys("Goodbye."); this.onExit(); return;
      case "/new":
        try {
          const chat = await daemon.createChat("Alexandria chat");
          daemon.setChatId(chat.chat.id);
          this.store.clear(); this._rebuild();
          this._addSys("New: " + chat.chat.id); this._bar();
        } catch (e) { this._addSys(chalk.red(e.message)); }
        return;
      case "/clear": this.store.clear(); this._rebuild(); this._addSys("Cleared."); return;
      case "/status":
        try {
          const h = await daemon.health();
          this._addSys(`daemon: ${h.ok ? "ok" : "down"}  core: ${h.core_ok ? "ok" : "degraded"}  memories: ${h.core?.memory_count || "?"}  mode: ${this.mode}  agent: @${this.agentRole}`);
        } catch (e) { this._addSys(chalk.red(e.message)); }
        return;
      case "/brief":
        if (!rest) { this._addSys("Usage: /brief <task>"); return; }
        this._spin(true);
        try { await daemon.compileBriefing(this.workspaceId, rest); this._addSys("Briefing compiled."); }
        catch (e) { this._addSys(chalk.red(e.message)); }
        finally { this._spin(false); }
        if (cid) { await daemon.postMessage(cid, `/brief ${rest}`); await this._loadChat(cid); }
        return;
      case "/handoff": if (parts[1] === "chatgpt") { await passOld(); return; }
        if (!rest) { this._addSys("Usage: /handoff [@specialist|local|<id>] <task>"); return; }
        await passOld(); return;
      case "/schedule":
        if (!rest) { this._addSys("Usage: /schedule <handoff_id>"); return; }
        this._spin(true);
        try {
          const r = await daemon.scheduleHandoff(rest);
          if (r.kind === "approval_required") { this._addSys(`Approval required: ${r.approval.id}. Use /approve ${r.approval.id}.`); this._refreshApprovals(); }
          else { this._addSys(`Run ${r.id} ${r.status}.`); this.activeRunId = r.id; this._bar(); }
          if (cid) await this._loadChat(cid);
        } catch (e) { this._addSys(chalk.red(e.message)); }
        finally { this._spin(false); }
        return;
      case "/approve":
        if (!rest) {
          try { const a = await daemon.getApprovals("pending"); this._addSys((a.approvals || []).map(x => x.id).join(", ") || "No pending."); } catch {}
          return;
        }
        this._spin(true);
        try {
          const r = await daemon.approveApproval(rest);
          if (r.run) { this._addSys(`Approved. Run ${r.run.id} ${r.run.status}.`); this.activeRunId = r.run.id; }
          else { this._addSys(`Approved ${rest}.`); }
          this._refreshApprovals(); this._bar();
          if (cid) await this._loadChat(cid);
        } catch (e) { this._addSys(chalk.red(e.message)); }
        finally { this._spin(false); }
        return;
      case "/runs": if (cid) await passOld(); else this._addSys("No active chat."); return;
      case "/proof":
        if (!rest) { this._addSys("No route id."); return; }
        try { const p = await daemon.getProof(rest); this._addSys(`Proof: ${p.decision || p.route_proof?.decision || "unknown"}`); }
        catch (e) { this._addSys(chalk.red(e.message)); }
        return;
      case "/agent":
        const role = rest.replace("@", "").trim();
        if (!["micro", "specialist", "reviewer"].includes(role)) { this._addSys("Usage: /agent @micro|@specialist|@reviewer"); return; }
        this.agentRole = role; this._bar();
        if (cid) { await daemon.postMessage(cid, "/agent @" + role); await this._loadChat(cid); }
        return;
      case "/workspace":
        if (!rest) { this._addSys("Current: " + this.workspaceId); return; }
        this.workspaceId = rest; this._bar();
        if (cid) { await daemon.postMessage(cid, "/workspace " + rest); await this._loadChat(cid); }
        return;
      case "/mode":
        if (!rest) { this._addSys("Current: " + this.mode); return; }
        if (!["chat", "brief", "build"].includes(rest)) { this._addSys("Mode: chat, brief, or build"); return; }
        this.mode = rest; this._bar(); this._addSys("Mode: " + rest);
        return;
      case "/context":
        this._addSys(["Mode: " + this.mode + "  Agent: @" + this.agentRole, "Workspace: " + this.workspaceId, "Active run: " + (this.activeRunId || "none"), "Pending: " + this.pendingApprovalCount, "Messages: " + this.store.items.length].join("\n"));
        return;
      case "/help":
        this._addSys("Commands: /new /clear /status /brief /handoff /schedule /approve /runs /proof /agent /workspace /mode /context /help /q\nMentions: @micro @reviewer @specialist @alexandria\nKeys: Enter send  Tab complete  Up/Down history  Ctrl+C abort  Ctrl+L redraw");
        return;
      default: await passOld();
    }
  }

  // ── SSE ──
  _startSSE() {
    if (this.sseSubscription) this.sseSubscription.abort();
    this.sseSubscription = daemon.streamEvents(0, (evt) => {
      const t = evt.event_type || "";
      if (t.startsWith("run.")) { this.activeRunId = t === "run.started" ? evt.run_id : null; this._bar(); }
      if (t.startsWith("approval.")) this._refreshApprovals();
    }, () => { if (!this._exiting) setTimeout(() => this._startSSE(), 3000); });
  }

  async _refreshApprovals() {
    try { const r = await daemon.getApprovals("pending"); this.pendingApprovalCount = (r.approvals || []).length; this._bar(); } catch {}
  }

  // ── Exit ──
  onExit() {
    this._exiting = true;
    if (this.sseSubscription) { this.sseSubscription.abort(); this.sseSubscription = null; }
    if (this.streamAbort) { try { this.streamAbort.abort(); } catch {} }
    this._spin(false);
    this.tui.stop();
    setTimeout(() => process.exit(0), 200);
  }

  render(width) {
    this._bar();
    this._divider.setText(chalk.dim("─".repeat(Math.max(width, 1))));

    // Render all content, then slice to show only the bottom (viewport)
    const allLines = super.render(width);
    const termRows = this.tui.terminal.rows || 24;
    // Reserve 1 row for keyboard hint line shown on stderr
    const maxVisible = Math.max(8, termRows - 1);

    if (allLines.length > maxVisible) {
      // Show only the bottom maxVisible lines (bottom-up feel)
      return allLines.slice(allLines.length - maxVisible);
    }
    return allLines;
  }
}

// ── Composer — fixed prompt, Tab/arrows, suggestion callback ──
class AlexandriaComposer extends Input {
  constructor() {
    super();
    this.onHistoryUp = null;
    this.onHistoryDown = null;
    this.onValueChanged = null;
  }

  handleInput(data) {
    // Tab: complete from current value
    if (matchesKey(data, "tab") || data === "\t") {
      if (this.onValueChanged) this.onValueChanged(this.getValue());
      return; // Tab is consumed; suggestion strip shows options
    }

    // Up: history
    if (matchesKey(data, "up")) {
      if (this.onHistoryUp) this.onHistoryUp();
      return;
    }

    // Down: history forward
    if (matchesKey(data, "down")) {
      if (this.onHistoryDown) this.onHistoryDown();
      return;
    }

    // Enter without Shift: submit
    if (matchesKey(data, "enter") && !matchesKey(data, "shift+enter")) {
      if (this.onSubmit) this.onSubmit(this.getValue());
      return;
    }

    // Escape: clear
    if (matchesKey(data, "escape")) {
      this.setValue("");
      if (this.onValueChanged) this.onValueChanged("");
      return;
    }

    // Let Input handle character insertion, cursor movement, deletion
    super.handleInput(data);

    // After any value change, update suggestions
    if (this.onValueChanged) this.onValueChanged(this.getValue());
  }

  setValue(value) {
    super.setValue(value);
    if (this.onValueChanged) this.onValueChanged(value);
  }

  render(width) {
    const prefix = chalk.green("you> ");
    const prefixW = visibleWidth(prefix);
    // Input internally uses "> " (2 chars). We replace with our prefix.
    // Account for the 3-char difference (5 - 2 = 3 extra)
    const inputW = Math.max(5, width - (prefixW - 2));
    const raw = super.render(inputW);
    if (raw.length > 0) {
      let line = raw[0];
      // Strip Input's internal "> " prompt
      if (line.startsWith("> ")) line = line.slice(2);
      // Ensure final visible width never exceeds terminal
      const maxContent = width - prefixW;
      line = truncateToWidth(line, maxContent);
      const pad = " ".repeat(Math.max(0, maxContent - visibleWidth(line)));
      return [prefix + line + pad];
    }
    return [prefix + " ".repeat(Math.max(0, width - prefixW))];
  }
}
