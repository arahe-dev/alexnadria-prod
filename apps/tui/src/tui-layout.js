// tui-layout.js -- Alexandria TUI: full-screen transcript, command palette, tool trace.

import {
  Container, Text, Markdown, Input,
  matchesKey, truncateToWidth, visibleWidth,
} from "@earendil-works/pi-tui";
import chalk from "chalk";
import * as daemon from "./daemon-client.js";

const SPINNER = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"];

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

const COMMANDS = [
  ["/brief ", "Compile an Alexandria context briefing"],
  ["/search ", "Search durable memories"],
  ["/proof ", "Inspect a route proof; blank uses latest route"],
  ["/tools", "Show recent Alexandria tool calls"],
  ["/runs", "Show recent specialist runs"],
  ["/handoffs", "Show recent handoffs"],
  ["/handoff ", "Create a handoff to local/specialist/ChatGPT"],
  ["/schedule ", "Schedule a prepared handoff"],
  ["/approve ", "Approve a pending gated action"],
  ["/status", "Daemon, core, memory, mode, and agent status"],
  ["/memories", "List recent memories"],
  ["/workspaces", "List configured workspaces"],
  ["/integrations", "List configured integrations"],
  ["/agent @", "Switch default agent role"],
  ["/workspace ", "Switch workspace"],
  ["/mode ", "Switch chat, brief, or build mode"],
  ["/context", "Show current session context"],
  ["/new", "Start a fresh Alexandria chat"],
  ["/clear", "Clear the visible transcript"],
  ["/help", "Show commands and keys"],
  ["/q", "Exit"],
];

const MENTIONS = [
  ["@micro ", "Ask the local model with Alexandria tools"],
  ["@reviewer ", "Ask the reviewer integration"],
  ["@specialist ", "Prepare a specialist handoff"],
  ["@alexandria ", "Ask the Alexandria assistant"],
];

const LONG_TASK_MESSAGES = [
  "scribbling",
  "doodling",
  "panicking",
  "brainstorming",
  "meandering",
  "cooking",
  "cross-checking",
  "threading context",
  "sorting evidence",
];

const BUSY_MESSAGE_INTERVAL_MS = 4000;

function formatMs(ms) {
  return ms < 1000 ? `${ms}ms` : `${(ms / 1000).toFixed(1)}s`;
}

let _id = 0;
function mid() {
  return `m${Date.now()}_${++_id}`;
}

function fitLine(line, width) {
  const clipped = truncateToWidth(String(line ?? ""), Math.max(1, width));
  const pad = Math.max(0, width - visibleWidth(clipped));
  return clipped + " ".repeat(pad);
}

function stripEmoji(value) {
  return String(value ?? "")
    .replace(/[\uFE0F\u200D]/gu, "")
    .replace(/\p{Extended_Pictographic}/gu, "")
    .replace(/[\u{1F1E6}-\u{1F1FF}]/gu, "");
}

function rule(width, color = chalk.dim) {
  return color("─".repeat(Math.max(1, width)));
}

function leftRight(left, right, width) {
  const lw = visibleWidth(left);
  const rw = visibleWidth(right);
  const pad = Math.max(1, width - lw - rw);
  return fitLine(left + " ".repeat(pad) + right, width);
}

function parseJson(value) {
  if (!value || typeof value !== "string") return {};
  try {
    const parsed = JSON.parse(value);
    return parsed && typeof parsed === "object" ? parsed : {};
  } catch {
    return {};
  }
}

function summarizeTool(name, result = {}) {
  if (!result || typeof result !== "object") return "";
  if (name === "alexandria_status") return `mem=${result.memory_count ?? "?"}`;
  if (name === "alexandria_search_memories" || name === "alexandria_list_memories") {
    const items = result.items || result.memories || [];
    return `count=${result.count ?? items.length}`;
  }
  if (name === "alexandria_pick_memories") return `route=${result.route_id || "?"}`;
  if (name === "alexandria_get_proof") return `decision=${result.decision || result.route_proof?.decision || "?"}`;
  if (name === "alexandria_compile_briefing" || name === "alexandria_get_briefing") return `briefing=${result.briefing_id || result.id || "?"}`;
  if (Array.isArray(result.workspaces)) return `count=${result.workspaces.length}`;
  if (Array.isArray(result.integrations)) return `count=${result.integrations.length}`;
  if (Array.isArray(result.runs)) return `count=${result.runs.length}`;
  if (Array.isArray(result.handoffs)) return `count=${result.handoffs.length}`;
  if (Array.isArray(result.approvals)) return `count=${result.approvals.length}`;
  return result.status || "";
}

function isAbortError(error) {
  return error?.name === "AbortError" || /abort/i.test(String(error?.message || ""));
}

class Store {
  constructor() { this.items = []; }
  add(m) { this.items.push(m); }
  last(n) { return this.items.slice(-n); }
  clear() { this.items = []; }
}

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
    this.memoryCount = "?";
    this.coreOk = null;
    this.activeChatId = null;
    this.lastBriefingId = null;
    this.lastRouteId = null;
    this.lastActivity = "ready";
    this.activityBusy = false;
    this.toolLog = [];
    this.suggestions = [];
    this.paletteIndex = 0;
    this.paletteOffset = 0;
    this.paletteSuppressValue = null;
    this.streaming = false;
    this.streamAbort = null;
    this.sseSubscription = null;
    this._exiting = false;
    this.history = [];
    this.historyIdx = -1;
    this._draft = "";
    this._spinnerFrame = 0;
    this._gleamFrame = 0;
    this._spinnerTimer = null;
    this._busyStartedAt = null;
    this._busyMessage = null;
    this._nextBusyMessageAt = 0;
    this._lastBusyMessage = null;

    this._messages = new Container();
    this._composer = new AlexandriaComposer();
    this._composer.onSubmit = (v) => this._submit(v);
    this._composer.onHistoryUp = () => this._histUp();
    this._composer.onHistoryDown = () => this._histDown();
    this._composer.onValueChanged = (v) => this._onValueChanged(v);
    this._composer.onComplete = () => this._completeComposer();
    this._composer.onPaletteMove = (delta) => this._movePalette(delta);
    this._composer.onPaletteSelect = () => this._selectPalette();

    this._boot();
  }

  async _boot() {
    try {
      const boot = await daemon.bootstrap();
      this._syncHealth(boot.health);
      this.workspaceId = boot.state?.default_workspace_id || "workspace_default";

      const chat = await daemon.createChat("Alexandria chat");
      daemon.setChatId(chat.chat.id);
      this.activeChatId = chat.chat.id;
      this._fromChat(chat);
      this._addSys("Alexandria TUI v0.3 - " + chat.chat.id);
      this._addSys("Use /brief for context packets, /search for memory lookup, /tools for tool traces.");
      this._startSSE();
      this._refreshApprovals();
      this._setActivity("ready");
    } catch (e) {
      this._addSys(chalk.red("Boot: " + e.message));
      this._setActivity("boot failed");
    }
  }

  _syncHealth(health) {
    if (!health) return;
    this.coreOk = Boolean(health.core_ok);
    this.memoryCount = health.core?.memory_count ?? this.memoryCount;
  }

  async _loadChat(id) {
    try {
      this._fromChat(await daemon.getChat(id));
      return true;
    } catch (e) {
      this._setActivity(`refresh failed: ${e.message || e}`);
      return false;
    }
  }

  _fromChat(c) {
    if (!c) return;
    this.activeChatId = c.chat?.id || this.activeChatId;
    this.store.clear();
    for (const m of (c.messages || [])) {
      this.store.add({
        id: m.id,
        role: m.role,
        actor: m.actor,
        content: m.content,
        elapsedMs: m.metadata?.elapsed_ms || null,
        routeId: m.metadata?.route_id || null,
        toolCalls: [],
        ts: m.created_at,
      });
    }
    const briefings = c.briefings || [];
    const latestBriefing = briefings.at(-1);
    this.lastBriefingId = latestBriefing?.id || this.lastBriefingId;
    this.lastRouteId = latestBriefing?.route_id || this.lastRouteId;
    const runs = c.runs || [];
    this.activeRunId = runs.find(r => r.status === "running")?.id || null;
    if (c.chat?.workspace_id) this.workspaceId = c.chat.workspace_id;
    if (c.chat?.default_integration_role) this.agentRole = c.chat.default_integration_role;
    if (c.chat?.session_mode) this.mode = c.chat.session_mode;
    this.toolLog = (c.tool_calls || []).slice(-10).map((tc) => {
      const result = parseJson(tc.result_json);
      return {
        id: tc.id,
        name: tc.tool_name,
        status: tc.status,
        summary: summarizeTool(tc.tool_name, result),
      };
    });
    this._rebuild();
  }

  _rebuild() {
    this._messages.children = [];
    const show = this.store.last(80);
    let lastTime = 0;
    for (let i = 0; i < show.length; i++) {
      const m = show[i];
      const mt = new Date(m.ts || 0).getTime();
      if (i > 0 && mt - lastTime > 300000) {
        this._messages.addChild(new Text(chalk.dim(`-- ${Math.round((Date.now() - mt) / 60000)}m ago --`), 1, 0));
      }
      lastTime = mt;
      this._messages.addChild(this._renderMsg(m));
    }
    this.tui.requestRender(true);
  }

  _renderMsg(m) {
    if (m.role === "system") return new Text(chalk.dim("  " + stripEmoji(m.content)), 1, 0);
    if (m.role === "user") {
      const c = new Container();
      c.addChild(new Text(chalk.green("> ") + stripEmoji(m.content), 1, 0));
      return c;
    }
    const c = new Container();
    let hdr = chalk.dim(". ");
    if (m.elapsedMs != null) hdr += "  " + chalk.dim(formatMs(m.elapsedMs));
    if (m.routeId) hdr += "  " + chalk.dim(m.routeId);
    c.addChild(new Text(hdr, 1, 0));
    if (m.toolCalls && m.toolCalls.length > 0) {
      for (const tc of m.toolCalls) {
        const summary = tc.summary || tc._summary || "";
        const status = tc.status || (tc._summary ? "done" : "running");
        c.addChild(new Text(chalk.dim(`  [${status}] ${tc.name}${summary ? " " + summary : ""}`), 2, 0));
      }
    }
    if (m.content) c.addChild(new Markdown(stripEmoji(m.content), 2, 0, MD_THEME));
    return c;
  }

  _addSys(txt) {
    this.store.add({ id: mid(), role: "system", actor: "system", content: txt, elapsedMs: null, toolCalls: null, ts: new Date().toISOString() });
    this._messages.addChild(this._renderMsg(this.store.items.at(-1)));
    this.tui.requestRender(true);
  }

  _setActivity(text, busy = false) {
    this.lastActivity = text;
    this.activityBusy = busy;
    if (busy && !this._busyMessage) this._setBusyMessage();
    this.tui.requestRender();
  }

  _spin(show, text = "thinking") {
    this.activityBusy = show;
    if (show) {
      this.lastActivity = text;
      const now = Date.now();
      this._busyStartedAt = now;
      this._setBusyMessage(now);
      if (!this._spinnerTimer) {
        this._spinnerTimer = setInterval(() => {
          if (!this.activityBusy) return;
          this._spinnerFrame = (this._spinnerFrame + 1) % SPINNER.length;
          this._gleamFrame = (this._gleamFrame + 1) % 1000000;
          this.tui.requestRender();
        }, 100);
      }
      this.tui.requestRender();
      return;
    }
    if (this._spinnerTimer) {
      clearInterval(this._spinnerTimer);
      this._spinnerTimer = null;
    }
    this._busyStartedAt = null;
    this._busyMessage = null;
    this._nextBusyMessageAt = 0;
    this.tui.requestRender();
  }

  _matchingEntries(prefix) {
    if (prefix.startsWith("/")) return COMMANDS.filter(([cmd]) => cmd.trimEnd().startsWith(prefix));
    if (prefix.startsWith("@")) return MENTIONS.filter(([mention]) => mention.trimEnd().startsWith(prefix));
    return [];
  }

  _onValueChanged(value) {
    if (this.paletteSuppressValue && value === this.paletteSuppressValue) {
      this.suggestions = [];
      this.paletteIndex = 0;
      this.paletteOffset = 0;
      this.tui.requestRender();
      return;
    }
    this.paletteSuppressValue = null;
    this.suggestions = this._matchingEntries(value);
    this.paletteIndex = 0;
    this.paletteOffset = 0;
    this.tui.requestRender();
  }

  _completeComposer() {
    if (!this._selectPalette()) {
      const value = this._composer.getValue();
      const entries = this._matchingEntries(value);
      if (entries.length === 1) {
        this.paletteSuppressValue = entries[0][0];
        this._composer.setValue(entries[0][0]);
      } else {
        this.suggestions = entries;
      }
    }
    this.tui.requestRender();
  }

  _movePalette(delta) {
    if (!this.suggestions.length) return false;
    const count = this.suggestions.length;
    this.paletteIndex = (this.paletteIndex + delta + count) % count;
    if (this.paletteIndex < this.paletteOffset) this.paletteOffset = this.paletteIndex;
    if (this.paletteIndex >= this.paletteOffset + 5) this.paletteOffset = this.paletteIndex - 4;
    this.tui.requestRender();
    return true;
  }

  _selectPalette() {
    if (!this.suggestions.length) return false;
    const selected = this.suggestions[this.paletteIndex];
    if (!selected) return false;
    this.paletteSuppressValue = selected[0];
    this.suggestions = [];
    this.paletteIndex = 0;
    this.paletteOffset = 0;
    this._composer.setValue(selected[0]);
    this.tui.requestRender();
    return true;
  }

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

  async _submit(value) {
    const v = value.trim();
    if (!v) return;
    const cid = daemon.getChatId();

    this.history.push(v);
    this.historyIdx = this.history.length;
    this._draft = "";
    this.suggestions = [];
    this._composer.setValue("");

    if (v.startsWith("/")) {
      await this._slash(v, cid);
      return;
    }
    await this._sendPrompt(v, cid);
  }

  async _sendPrompt(v, cid = daemon.getChatId(), displayValue = v) {
    if (!cid) {
      this._addSys("No active chat. Use /new.");
      return;
    }
    const actor = this._resolveActor(v);
    this.store.add({ id: mid(), role: "user", actor: "user", content: displayValue, elapsedMs: null, toolCalls: null, ts: new Date().toISOString() });
    this._messages.addChild(this._renderMsg(this.store.items.at(-1)));

    const phId = mid();
    this.store.add({ id: phId, role: "assistant", actor, content: "", elapsedMs: null, toolCalls: [], ts: new Date().toISOString() });
    this._messages.addChild(new Text("", 0, 0));

    this._spin(true, "thinking");
    this.streaming = true;
    const startTs = performance.now();
    const toolCalls = [];
    let fullText = "";

    try {
      const placeholder = () => this.store.items.find((item) => item.id === phId);
      const updatePlaceholder = (fn) => {
        const item = placeholder();
        if (!item) return;
        fn(item);
        this._rebuild();
      };
      let streamFailure = null;
      const stream = daemon.streamChatMessage(cid, v, (evt) => {
        if (evt.type === "error" || evt.error) {
          streamFailure = new Error(evt.error || "stream failed");
          this._setActivity("stream error");
          return;
        }
        if (evt.type === "chunk") {
          fullText += evt.text;
          updatePlaceholder((item) => { item.content = fullText; });
        } else if (evt.type === "tool_call") {
          const cs = performance.now();
          const record = { name: evt.name, status: "running", arguments: evt.arguments || {}, _startTs: cs, _summary: null };
          toolCalls.push(record);
          this.toolLog.push({ name: evt.name, status: "running", summary: this._argumentSummary(evt.arguments) });
          this.toolLog = this.toolLog.slice(-10);
          updatePlaceholder((item) => { item.toolCalls = [...toolCalls]; });
          this._setActivity(`${evt.name} running`, true);
        } else if (evt.type === "tool_result") {
          const tc = toolCalls.find(t => t.name === evt.name && t._startTs && !t._summary);
          const summary = summarizeTool(evt.name, evt.result);
          if (tc) {
            tc.status = "done";
            tc.summary = summary;
            tc._summary = formatMs(Math.round(performance.now() - tc._startTs));
            tc._startTs = null;
          }
          this.toolLog.push({ name: evt.name, status: "done", summary });
          this.toolLog = this.toolLog.slice(-10);
          updatePlaceholder((item) => { item.toolCalls = [...toolCalls]; });
          this._setActivity(`${evt.name} done${summary ? " - " + summary : ""}`);
        } else if (evt.type === "done") {
          if (!fullText) fullText = evt.content || "";
          const elapsedMs = evt.elapsed_ms || Math.round(performance.now() - startTs);
          updatePlaceholder((item) => {
            item.content = fullText;
            item.elapsedMs = elapsedMs;
            item.toolCalls = [...toolCalls];
            item.routeId = evt.route_id || null;
          });
          this.lastBriefingId = evt.briefing_id || this.lastBriefingId;
          this.lastRouteId = evt.route_id || this.lastRouteId;
          this._setActivity(`done in ${formatMs(elapsedMs)}`);
        }
      }, (err) => {
        this._setActivity(`stream warning: ${err.message || err}`);
      });
      this.streamAbort = stream;
      await stream.done;
      if (streamFailure) throw streamFailure;
    } catch (e) {
      this._removeEmptyAssistant(phId);
      if (isAbortError(e)) {
        this._addSys("Cancelled.");
        this._setActivity("cancelled");
      } else {
        this._addSys(chalk.red("Error: " + (e.message || e)));
        this._setActivity("error");
      }
    } finally {
      this.streaming = false;
      this.streamAbort = null;
      this._spin(false);
    }
  }

  _argumentSummary(args) {
    if (!args || typeof args !== "object") return "";
    if (args.query) return truncateToWidth(String(args.query), 28);
    if (args.task) return truncateToWidth(String(args.task), 28);
    if (args.route_id) return args.route_id;
    if (args.briefing_id) return args.briefing_id;
    return "";
  }

  _removeEmptyAssistant(id) {
    const idx = this.store.items.findIndex((item) => item.id === id);
    if (idx < 0) return;
    const item = this.store.items[idx];
    const hasContent = Boolean(String(item.content || "").trim());
    const hasTools = Array.isArray(item.toolCalls) && item.toolCalls.length > 0;
    if (hasContent || hasTools) return;
    this.store.items.splice(idx, 1);
    this._rebuild();
  }

  cancelStream() {
    if (!this.streaming || !this.streamAbort) return false;
    try {
      this.streamAbort.abort();
      return true;
    } catch (e) {
      this._addSys(chalk.red("Cancel failed: " + (e.message || e)));
      return false;
    }
  }

  _resolveActor(txt) {
    if (txt.startsWith("@reviewer")) return "@reviewer";
    if (txt.startsWith("@specialist")) return "@specialist";
    if (txt.startsWith("@alexandria")) return "@alexandria";
    return "@" + this.agentRole;
  }

  async _slash(cmd, cid) {
    const parts = cmd.split(/\s+/);
    const name = parts[0].toLowerCase();
    const rest = parts.slice(1).join(" ").trim();

    const passOld = async () => {
      if (!cid) { this._addSys("No active chat."); return; }
      this._setActivity("running " + cmd, true);
      this._spin(true, "running command");
      try {
        const res = await daemon.postMessage(cid, cmd);
        const r = res.assistant_message;
        this.store.add({ id: mid(), role: "assistant", actor: r.actor, content: r.content, elapsedMs: r.metadata?.elapsed_ms || null, toolCalls: [], ts: new Date().toISOString() });
        this._messages.addChild(this._renderMsg(this.store.items.at(-1)));
        this._fromChat(res.chat);
        this._setActivity("command complete");
      } catch (e) {
        this._addSys(chalk.red(e.message));
        this._setActivity("command failed");
      } finally {
        this._spin(false);
      }
    };

    switch (name) {
      case "/q": case "/quit": case "/exit":
        this._addSys("Goodbye.");
        this.onExit();
        return;
      case "/new":
        try {
          const chat = await daemon.createChat("Alexandria chat");
          daemon.setChatId(chat.chat.id);
          this._fromChat(chat);
          this._addSys("New chat: " + chat.chat.id);
          this._setActivity("new chat ready");
        } catch (e) { this._addSys(chalk.red(e.message)); }
        return;
      case "/clear":
        this.store.clear();
        this._rebuild();
        this._addSys("Cleared.");
        return;
      case "/status":
        try {
          const h = await daemon.health();
          this._syncHealth(h);
          this._addSys(`daemon: ${h.ok ? "ok" : "down"}  core: ${h.core_ok ? "ok" : "degraded"}  memories: ${h.core?.memory_count || "?"}  mode: ${this.mode}  agent:${this.agentRole}`);
          this._setActivity("status refreshed");
        } catch (e) { this._addSys(chalk.red(e.message)); }
        return;
      case "/brief":
      case "/packet":
        if (!rest) { this._addSys("Usage: /brief <task>"); return; }
        if (cid) await passOld();
        else {
          this._spin(true, "compiling briefing");
          try {
            const b = await daemon.compileBriefing(this.workspaceId, rest);
            this.lastBriefingId = b.id;
            this.lastRouteId = b.route_id;
            this._addSys(`Briefing ${b.id} route=${b.route_id}`);
          } catch (e) { this._addSys(chalk.red(e.message)); }
          finally { this._spin(false); }
        }
        return;
      case "/search":
        if (!rest) { this._addSys("Usage: /search <memory query>"); return; }
        await this._sendPrompt(`@micro Search Alexandria memories for: ${rest}. Cite memory ids and keep the answer compact.`, cid, cmd);
        return;
      case "/memories":
        await this._sendPrompt("@micro Use alexandria_list_memories to show recent memories with ids and one-line purpose.", cid, cmd);
        return;
      case "/tools":
        this._showTools();
        if (cid) await this._loadChat(cid);
        return;
      case "/runs":
        try {
          const r = await daemon.getRuns();
          const lines = (r.runs || []).slice(0, 8).map(x => `${x.id} ${x.status} ${x.task || ""}`);
          this._addSys(lines.length ? lines.join("\n") : "No runs.");
        } catch (e) { this._addSys(chalk.red(e.message)); }
        return;
      case "/handoffs":
        try {
          const r = await daemon.getHandoffs();
          const lines = (r.handoffs || []).slice(0, 8).map(x => `${x.id} ${x.status} target=${x.target_integration_id} ${x.task || ""}`);
          this._addSys(lines.length ? lines.join("\n") : "No handoffs.");
        } catch (e) { this._addSys(chalk.red(e.message)); }
        return;
      case "/handoff":
        if (parts[1] === "chatgpt") { await passOld(); return; }
        if (!rest) { this._addSys("Usage: /handoff [@specialist|local|<id>] <task>"); return; }
        await passOld();
        return;
      case "/schedule":
        if (!rest) { this._addSys("Usage: /schedule <handoff_id>"); return; }
        this._spin(true, "scheduling handoff");
        try {
          const r = await daemon.scheduleHandoff(rest);
          if (r.kind === "approval_required") {
            this._addSys(`Approval required: ${r.approval.id}. Use /approve ${r.approval.id}.`);
            this._refreshApprovals();
          } else {
            this._addSys(`Run ${r.id} ${r.status}.`);
            this.activeRunId = r.id;
          }
          if (cid) await this._loadChat(cid);
          this._setActivity("schedule complete");
        } catch (e) {
          this._addSys(chalk.red(e.message));
          this._setActivity("schedule failed");
        } finally { this._spin(false); }
        return;
      case "/approve":
        if (!rest) {
          try {
            const a = await daemon.getApprovals("pending");
            this._addSys((a.approvals || []).map(x => `${x.id} ${x.action_type}`).join("\n") || "No pending approvals.");
          } catch (e) {
            this._addSys(chalk.red(e.message || e));
            this._setActivity("approval lookup failed");
          }
          return;
        }
        this._spin(true, "approving");
        try {
          const r = await daemon.approveApproval(rest);
          if (r.run) {
            this._addSys(`Approved. Run ${r.run.id} ${r.run.status}.`);
            this.activeRunId = r.run.id;
          } else {
            this._addSys(`Approved ${rest}.`);
          }
          this._refreshApprovals();
          if (cid) await this._loadChat(cid);
          this._setActivity("approval complete");
        } catch (e) {
          this._addSys(chalk.red(e.message));
          this._setActivity("approval failed");
        } finally { this._spin(false); }
        return;
      case "/proof": {
        const routeId = rest || this.lastRouteId;
        if (!routeId) { this._addSys("No route id yet. Run /brief first."); return; }
        try {
          const p = await daemon.getProof(routeId);
          this._addSys(`Proof ${routeId}: ${p.decision || p.route_proof?.decision || "unknown"}`);
          this._setActivity("proof loaded");
        } catch (e) { this._addSys(chalk.red(e.message)); }
        return;
      }
      case "/agent": {
        const role = rest.replace("@", "").trim();
        if (!["micro", "specialist", "reviewer"].includes(role)) { this._addSys("Usage: /agent @micro|@specialist|@reviewer"); return; }
        this.agentRole = role;
        if (cid) { await daemon.postMessage(cid, "/agent @" + role); await this._loadChat(cid); }
        this._setActivity("agent set to " + role);
        return;
      }
      case "/workspace":
        if (!rest) { this._addSys("Current workspace: " + this.workspaceId); return; }
        this.workspaceId = rest;
        if (cid) { await daemon.postMessage(cid, "/workspace " + rest); await this._loadChat(cid); }
        this._setActivity("workspace set");
        return;
      case "/workspaces":
        try {
          const r = await daemon.getWorkspaces();
          this._addSys((r.workspaces || []).map(x => `${x.id} ${x.name} ${x.status}`).join("\n") || "No workspaces.");
        } catch (e) { this._addSys(chalk.red(e.message)); }
        return;
      case "/integrations":
        try {
          const r = await daemon.getIntegrations();
          this._addSys((r.integrations || []).map(x => `${x.id} role=${x.role} kind=${x.kind}`).join("\n") || "No integrations.");
        } catch (e) { this._addSys(chalk.red(e.message)); }
        return;
      case "/mode":
        if (!rest) { this._addSys("Current mode: " + this.mode); return; }
        if (!["chat", "brief", "build"].includes(rest)) { this._addSys("Mode: chat, brief, or build"); return; }
        this.mode = rest;
        this._addSys("Mode: " + rest);
        return;
      case "/context":
        this._addSys([
          `Mode: ${this.mode}  Agent: ${this.agentRole}`,
          `Workspace: ${this.workspaceId}`,
          `Chat: ${this.activeChatId || "none"}`,
          `Briefing: ${this.lastBriefingId || "none"}`,
          `Route: ${this.lastRouteId || "none"}`,
          `Active run: ${this.activeRunId || "none"}`,
          `Pending approvals: ${this.pendingApprovalCount}`,
          `Messages: ${this.store.items.length}`,
        ].join("\n"));
        return;
      case "/help":
        this._addSys("Commands: /brief /search /proof /tools /runs /handoffs /handoff /schedule /approve /status /memories /workspaces /integrations /agent /workspace /mode /context /new /clear /q\nMentions: @micro @reviewer @specialist @alexandria\nKeys: Enter send  Tab complete  Up/Down history  Esc clear  Ctrl+C abort/exit  Ctrl+L redraw");
        return;
      default:
        await passOld();
    }
  }

  _showTools() {
    if (!this.toolLog.length) {
      this._addSys("No Alexandria tool calls yet.");
      return;
    }
    this._addSys(this.toolLog.slice(-10).map((t) => {
      const bits = [t.id, t.status, t.name, t.summary].filter(Boolean);
      return bits.join(" ");
    }).join("\n"));
  }

  _startSSE() {
    if (this.sseSubscription) this.sseSubscription.abort();
    this.sseSubscription = daemon.streamEvents(0, (evt) => {
      const t = evt.event_type || "";
      if (t === "run.started") this.activeRunId = evt.run_id;
      if (t === "run.completed" || t === "run.failed" || t === "run.stopped") this.activeRunId = null;
      if (t.startsWith("run.")) this._setActivity(t.replace(".", " "));
      if (t.startsWith("approval.")) this._refreshApprovals();
      if (t === "tool.result" || t === "tool.failed") {
        this.toolLog.push({
          id: evt.payload?.tool_call_id,
          name: evt.payload?.tool_name,
          status: evt.payload?.status || (t === "tool.failed" ? "failed" : "done"),
          summary: evt.payload?.summary ? summarizeTool(evt.payload.tool_name, evt.payload.summary) : "",
        });
        this.toolLog = this.toolLog.slice(-10);
      }
    }, () => {
      if (!this._exiting) setTimeout(() => this._startSSE(), 3000);
    });
  }

  async _refreshApprovals() {
    try {
      const r = await daemon.getApprovals("pending");
      this.pendingApprovalCount = (r.approvals || []).length;
      this.tui.requestRender();
    } catch (e) {
      this._setActivity(`approval refresh failed: ${e.message || e}`);
    }
  }

  onExit() {
    this._exiting = true;
    if (this.sseSubscription) { this.sseSubscription.abort(); this.sseSubscription = null; }
    if (this.streamAbort) {
      try {
        this.streamAbort.abort();
      } catch (e) {
        this._setActivity(`abort failed: ${e.message || e}`);
      }
    }
    this._spin(false);
    this.tui.stop();
    setTimeout(() => process.exit(0), 200);
  }

  _header(width) {
    const left = chalk.bold("Alexandria");
    const right = chalk.dim(`chat ${this.activeChatId || "new"}  ${daemon.daemonUrl()}`);
    const state = `[${this.mode}]  agent:${this.agentRole}  ws:${this.workspaceId}`;
    const health = `${this.coreOk === false ? "core degraded" : "core ok"}  mem:${this.memoryCount}  route:${this.lastRouteId || "none"}`;
    return [
      rule(width, chalk.yellow),
      leftRight(left, right, width),
      leftRight(chalk.dim(state), chalk.dim(health), width),
      rule(width),
    ];
  }

  _workingLines(width) {
    const glyph = this.activityBusy ? chalk.cyan(SPINNER[this._spinnerFrame] + " ") : chalk.dim(":: ");
    const tool = this.toolLog.at(-1);
    const toolText = tool ? chalk.dim(`  last tool: ${tool.name || "tool"} ${tool.status || ""}${tool.summary ? " " + tool.summary : ""}`) : "";
    const activity = this.activityBusy ? this._busyText() : (this.lastActivity || "ready");
    return [fitLine(glyph + activity + toolText, width)];
  }

  _busyText() {
    const now = Date.now();
    if (!this._busyMessage || now >= this._nextBusyMessageAt) this._setBusyMessage(now);
    return this._gleam(this._busyMessage);
  }

  _setBusyMessage(now = Date.now()) {
    this._busyMessage = this._pickBusyMessage(this._busyMessage || this._lastBusyMessage);
    this._lastBusyMessage = this._busyMessage;
    this._nextBusyMessageAt = now + BUSY_MESSAGE_INTERVAL_MS;
  }

  _pickBusyMessage(previous = null) {
    const choices = LONG_TASK_MESSAGES.length > 1 && previous
      ? LONG_TASK_MESSAGES.filter((message) => message !== previous)
      : LONG_TASK_MESSAGES;
    return choices[Math.floor(Math.random() * choices.length)] || "thinking";
  }

  _gleam(text) {
    const colorsByDistance = [chalk.whiteBright, chalk.white, chalk.gray, chalk.dim];
    const focus = (this._gleamFrame ?? this._spinnerFrame ?? 0) % Math.max(1, text.length);
    return [...text].map((ch, i) => {
      const distance = Math.abs(i - focus);
      const color = colorsByDistance[Math.min(distance, colorsByDistance.length - 1)];
      return color(ch);
    }).join("");
  }

  _paletteLines(width) {
    const value = this._composer.getValue();
    let entries = this.suggestions;
    const active = value.startsWith("/") || value.startsWith("@");
    if (!active) return [];
    if (!entries.length) return [fitLine(chalk.dim("No matches"), width)];
    const selectable = active && this.suggestions.length > 0;
    const offset = selectable ? this.paletteOffset : 0;
    const visible = entries.slice(offset, offset + 5);
    const end = Math.min(offset + visible.length, entries.length);
    const range = entries.length > 5 ? ` ${offset + 1}-${end}/${entries.length}` : "";
    const heading = `command palette${range}`;
    const lines = [fitLine(chalk.dim(heading), width)];
    const labelWidth = Math.min(24, Math.max(10, ...visible.map(([label]) => visibleWidth(label))));
    for (let i = 0; i < visible.length; i++) {
      const [label, description] = visible[i];
      const absolute = offset + i;
      const marker = selectable && absolute === this.paletteIndex ? chalk.yellow(">") : " ";
      const labelText = (selectable && absolute === this.paletteIndex ? chalk.bold.cyan : chalk.cyan)(label.padEnd(labelWidth));
      lines.push(fitLine(`${marker} ${labelText}  ${chalk.dim(description)}`, width));
    }
    if (entries.length > 5) lines.push(fitLine(chalk.dim("  Up/Down select; Enter, Space, or Tab selects"), width));
    return lines;
  }

  _footer(width) {
    const left = chalk.dim("Enter select/send  Space select  Up/Down select/history  Ctrl+C cancel/exit  Ctrl+L redraw");
    const right = chalk.dim(this.activityBusy ? "working" : "ready");
    return leftRight(left, right, width);
  }

  render(width) {
    const termRows = this.tui.terminal.rows || 24;
    const header = this._header(width);
    const composer = this._composer.render(width).map(line => fitLine(line, width));
    const palette = this._paletteLines(width);
    const working = this._workingLines(width);
    const footer = [this._footer(width)];
    const bottom = [
      ...working,
      rule(width, chalk.magenta),
      ...composer,
      ...palette,
      rule(width),
      ...footer,
    ];
    const available = Math.max(1, termRows - header.length - bottom.length);
    let transcript = this._messages.render(width).map(line => fitLine(line, width));
    if (!transcript.length) {
      transcript = [
        fitLine(chalk.dim("No messages yet. Start with /brief <task>, /search <query>, or type @ for agent targets."), width),
      ];
    }
    transcript = transcript.slice(-available);
    while (transcript.length < available) transcript.unshift(" ".repeat(width));
    const lines = [...header, ...transcript, ...bottom].slice(0, termRows);
    while (lines.length < termRows) lines.push(" ".repeat(width));
    return lines.map(line => fitLine(line, width));
  }
}

class AlexandriaComposer extends Input {
  constructor() {
    super();
    this.onHistoryUp = null;
    this.onHistoryDown = null;
    this.onValueChanged = null;
    this.onComplete = null;
    this.onPaletteMove = null;
    this.onPaletteSelect = null;
  }

  handleInput(data) {
    if (matchesKey(data, "tab") || data === "\t") {
      if (this.onComplete) this.onComplete();
      return;
    }
    if (data === " ") {
      if (this.onPaletteSelect && this.onPaletteSelect()) return;
    }
    if (matchesKey(data, "up")) {
      if (this.onPaletteMove && this.onPaletteMove(-1)) return;
      if (this.onHistoryUp) this.onHistoryUp();
      return;
    }
    if (matchesKey(data, "down")) {
      if (this.onPaletteMove && this.onPaletteMove(1)) return;
      if (this.onHistoryDown) this.onHistoryDown();
      return;
    }
    if (matchesKey(data, "enter") && !matchesKey(data, "shift+enter")) {
      if (this.onPaletteSelect && this.onPaletteSelect()) return;
      if (this.onSubmit) this.onSubmit(this.getValue());
      return;
    }
    if (matchesKey(data, "escape")) {
      this.setValue("");
      if (this.onValueChanged) this.onValueChanged("");
      return;
    }
    super.handleInput(data);
    if (this.onValueChanged) this.onValueChanged(this.getValue());
  }

  setValue(value) {
    super.setValue(value);
    if (this.onValueChanged) this.onValueChanged(value);
  }

  render(width) {
    const prefix = chalk.green("> ");
    const prefixW = visibleWidth(prefix);
    const inputW = Math.max(5, width - (prefixW - 2));
    const raw = super.render(inputW);
    if (raw.length > 0) {
      let line = raw[0];
      if (line.startsWith("> ")) line = line.slice(2);
      const maxContent = width - prefixW;
      line = truncateToWidth(line, maxContent);
      const pad = " ".repeat(Math.max(0, maxContent - visibleWidth(line)));
      return [prefix + line + pad];
    }
    return [prefix + " ".repeat(Math.max(0, width - prefixW))];
  }
}
