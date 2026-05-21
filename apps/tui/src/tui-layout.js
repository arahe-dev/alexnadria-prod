// tui-layout.js — Alexandria TUI main layout (v2)

import {
  Container, Text, Markdown, Input, Spacer, CancellableLoader,
  matchesKey, truncateToWidth, visibleWidth,
} from "@earendil-works/pi-tui";
import chalk from "chalk";
import * as daemon from "./daemon-client.js";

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

export class AlexandriaTUI extends Container {
  constructor(tui) {
    super();
    this.tui = tui;
    this.messages = [];
    this.mode = "chat";
    this.workspaceId = "workspace_default";
    this.agentRole = "micro";
    this.activeRunId = null;
    this.pendingApprovalCount = 0;
    this.latestBriefingId = null;
    this.latestRouteId = null;
    this.streaming = false;
    this.sseSubscription = null;
    this._exiting = false;

    // Sub-components
    this._statusLine = new Text("", 0, 0);
    this._divider = new Text(chalk.dim("─".repeat(80)), 0, 0);
    this._transcriptContainer = new Container();
    this._loadingLine = new Text("", 1, 0);
    this._composer = new AlexandriaComposer();
    this._composer.onSubmit = (v) => this._handleSubmit(v);
    this._composer.onTabComplete = (p) => this._tabComplete(p);

    this.addChild(this._statusLine);
    this.addChild(this._divider);
    this.addChild(this._transcriptContainer);
    this.addChild(this._loadingLine);
    this.addChild(new Spacer());
    this.addChild(this._composer);

    this._boot();
  }

  // The composer is directly focused by TUI (Container has no handleInput).
  // Global keybindings are handled via tui.addInputListener() in index.js.

  async _boot() {
    try {
      const boot = await daemon.bootstrap();
      this.workspaceId = boot.state?.default_workspace_id || "workspace_default";

      const activeChatId = boot.state?.active_chat_id;
      if (activeChatId) {
        daemon.setChatId(activeChatId);
        await this._loadChat(activeChatId);
        this._addSystem("Resumed " + activeChatId);
      } else {
        const chat = await daemon.createChat("Alexandria chat");
        daemon.setChatId(chat.chat.id);
        this._updateChatState(chat);
        this._addSystem("New chat: " + chat.chat.id);
      }

      // Start SSE
      this._startSSE();
      this._refreshApprovals();
    } catch (err) {
      this._addSystem(chalk.red("Boot error: " + err.message));
    }
  }

  async _loadChat(id) {
    try {
      const chat = await daemon.getChat(id);
      this._updateChatState(chat);
    } catch (err) {
      this._addSystem(chalk.red("Cannot load chat: " + err.message));
    }
  }

  _updateChatState(chat) {
    if (!chat) return;
    this.messages = [];
    for (const msg of (chat.messages || [])) {
      this.messages.push({
        id: msg.id, role: msg.role, actor: msg.actor, content: msg.content,
        briefingId: msg.briefing_id, metadata: msg.metadata, createdAt: msg.created_at,
      });
    }
    this.latestBriefingId = (chat.briefings || []).at(-1)?.id || null;
    this.latestRouteId = (chat.briefings || []).at(-1)?.route_id || null;
    const runs = chat.runs || [];
    this.activeRunId = runs.find(r => r.status === "running")?.id || null;
    if (chat.chat?.default_integration_role) this.agentRole = chat.chat.default_integration_role;
    if (chat.chat?.session_mode) this.mode = chat.chat.session_mode;
    this._rebuildTranscript();
    this._updateStatusBar();
  }

  // ── Status bar ──
  _updateStatusBar() {
    const modeLabel = `[${this.mode}]`;
    const agentLabel = `@${this.agentRole}`;
    const runLabel = this.activeRunId ? ` run:${this.activeRunId}` : "";
    const approvalLabel = this.pendingApprovalCount > 0 ? ` ⚠${this.pendingApprovalCount}` : "";
    const briefingLabel = this.latestBriefingId ? ` brf:${this.latestBriefingId}` : "";
    const routeLabel = this.latestRouteId ? ` route:${this.latestRouteId}` : "";
    const left = `${modeLabel} ${agentLabel} ws:${this.workspaceId}${runLabel}${approvalLabel}`;
    const right = `${briefingLabel}${routeLabel}`;

    const termWidth = this.tui.terminal.columns || 100;
    const maxLeft = Math.floor(termWidth * 0.55);
    const leftTrimmed = truncateToWidth(left, maxLeft);
    const remaining = termWidth - visibleWidth(leftTrimmed) - 3;
    const rightTrimmed = truncateToWidth(right, remaining);
    const pad = " ".repeat(Math.max(0, termWidth - visibleWidth(leftTrimmed) - visibleWidth(rightTrimmed) - 2));

    this._statusLine.setText(
      chalk.bgBlue.white(" " + leftTrimmed + pad + " │ " + rightTrimmed + " ")
    );
  }

  // ── Transcript ──
  _rebuildTranscript() {
    this._transcriptContainer.children = [];
    const show = Math.min(this.messages.length, 50);
    for (const msg of this.messages.slice(-show)) {
      this._transcriptContainer.addChild(this._renderMessage(msg));
    }
    this.tui.requestRender(true);
  }

  _renderMessage(msg) {
    if (msg.role === "system") {
      return new Text(chalk.dim("  ⚡ " + msg.content), 1, 0);
    }
    if (msg.role === "user") {
      const c = new Container();
      c.addChild(new Text(chalk.green.bold("you"), 1, 0));
      c.addChild(new Markdown(msg.content, 3, 0, MD_THEME));
      return c;
    }
    // assistant
    const actor = msg.actor || "@alexandria";
    const colorFn = actor === "@micro" ? chalk.yellow : actor === "@reviewer" ? chalk.magenta : actor === "@alexandria" ? chalk.cyan : chalk.white;
    const c = new Container();
    c.addChild(new Text(colorFn.bold(actor), 1, 0));

    // Meta line
    if (msg.metadata) {
      const metas = [];
      if (msg.metadata.action === "briefing.created") metas.push("📋 briefing");
      if (msg.metadata.action === "handoff.created" || msg.metadata.action === "chat.handoff.proposed")
        metas.push("🔧 handoff " + (msg.metadata.handoff_id || ""));
      if (msg.metadata.action === "run.scheduled") metas.push("▶ run " + (msg.metadata.run_id || ""));
      if (msg.metadata.action === "approval.required") metas.push("⏳ approval " + (msg.metadata.approval_id || ""));
      if (msg.metadata.tool_call_count > 0) metas.push("🔍 " + msg.metadata.tool_call_count + " tool(s)");
      if (metas.length > 0) {
        c.addChild(new Text(chalk.dim("  " + metas.join(" · ")), 2, 0));
      }
    }

    if (msg.content) {
      c.addChild(new Markdown(msg.content, 2, 0, MD_THEME));
    }
    return c;
  }

  _addAssistant(actor, content, briefingId = null, metadata = null) {
    const last = this.messages.at(-1);
    if (last && last.role === "assistant" && last.content === content) return;
    this.messages.push({
      id: "msg_" + Date.now(), role: "assistant", actor, content, briefingId, metadata,
      createdAt: new Date().toISOString(),
    });
    this._transcriptContainer.addChild(this._renderMessage(this.messages.at(-1)));
    this.tui.requestRender(true);
  }

  _addSystem(content) {
    this.messages.push({
      id: "sys_" + Date.now(), role: "system", actor: "system", content, metadata: null,
      createdAt: new Date().toISOString(),
    });
    this._transcriptContainer.addChild(this._renderMessage(this.messages.at(-1)));
    this.tui.requestRender(true);
  }

  _addUser(content) {
    this.messages.push({
      id: "usr_" + Date.now(), role: "user", actor: "user", content, metadata: null,
      createdAt: new Date().toISOString(),
    });
    this._transcriptContainer.addChild(this._renderMessage(this.messages.at(-1)));
    this.tui.requestRender(true);
  }

  _showLoading() {
    this._loadingLine.setText(chalk.dim.italic("  thinking..."));
    this.tui.requestRender();
  }

  _hideLoading() {
    this._loadingLine.setText("");
    this.tui.requestRender();
  }

  // ── SSE ──
  _startSSE() {
    if (this.sseSubscription) this.sseSubscription.abort();
    this.sseSubscription = daemon.streamEvents(0, (evt) => this._onSSE(evt), (err) => {
      if (!this._exiting) setTimeout(() => this._startSSE(), 3000);
    });
  }

  _onSSE(event) {
    const t = event.event_type || "";
    const cid = daemon.getChatId();
    if (t === "chat.message.sent" || t === "chat.agent.reply" || t === "tool.call" || t === "tool.result") {
      if (cid) this._loadChat(cid);
    }
    if (t.startsWith("run.")) {
      this.activeRunId = t === "run.started" ? event.run_id : null;
      this._updateStatusBar();
      if (cid) this._loadChat(cid);
    }
    if (t.startsWith("briefing.")) {
      const p = event.payload || {};
      this.latestBriefingId = p.briefing_id || this.latestBriefingId;
      this.latestRouteId = p.route_id || this.latestRouteId;
      this._updateStatusBar();
    }
    if (t === "handoff.created" || t === "handoff.scheduled") {
      if (cid) this._loadChat(cid);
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

  // ── Submit ──
  async _handleSubmit(value) {
    const trimmed = value.trim();
    if (!trimmed) return;
    const cid = daemon.getChatId();

    // Slash commands
    if (trimmed.startsWith("/")) {
      await this._handleSlash(trimmed, cid);
      return;
    }

    // Mentions (route through daemon)
    if (!cid) {
      this._addSystem("No active chat. Type /new to start.");
      return;
    }

    this._addUser(trimmed);
    this._composer.setValue("");
    this._showLoading();
    this.streaming = true;

    try {
      const res = await daemon.postMessage(cid, trimmed);
      const reply = res.assistant_message;
      this._addAssistant(reply.actor, reply.content, reply.briefing_id, reply.metadata);
      this.latestBriefingId = reply.briefing_id || this.latestBriefingId;
      this._updateStatusBar();
    } catch (err) {
      this._addSystem(chalk.red("Error: " + err.message));
    } finally {
      this.streaming = false;
      this._hideLoading();
    }
  }

  // ── Slash commands ──
  async _handleSlash(cmd, cid) {
    const parts = cmd.split(/\s+/);
    const name = parts[0].toLowerCase();
    const rest = parts.slice(1).join(" ").trim();

    const passToDaemon = async () => {
      if (!cid) { this._addSystem("No active chat. Use /new."); return; }
      this._addUser(cmd);
      this._composer.setValue("");
      this._showLoading();
      try {
        const res = await daemon.postMessage(cid, cmd);
        const r = res.assistant_message;
        this._addAssistant(r.actor, r.content, r.briefing_id, r.metadata);
      } catch (err) {
        this._addSystem(chalk.red(err.message));
      } finally { this._hideLoading(); }
    };

    switch (name) {
      case "/q": case "/quit": case "/exit":
        this._addSystem("Goodbye.");
        this.onExit();
        return;

      case "/new":
        try {
          const chat = await daemon.createChat("Alexandria chat");
          daemon.setChatId(chat.chat.id);
          this.messages = [];
          this.latestBriefingId = null; this.latestRouteId = null;
          this.activeRunId = null;
          this._rebuildTranscript();
          this._addSystem("New chat: " + chat.chat.id);
          this._updateStatusBar();
        } catch (err) { this._addSystem(chalk.red(err.message)); }
        return;

      case "/clear":
        this.messages = []; this._rebuildTranscript();
        this._addSystem("Transcript cleared.");
        return;

      case "/status":
        try {
          const h = await daemon.health();
          this._addSystem(`daemon: ${h.ok ? "ok" : "down"}  core: ${h.core_ok ? "ok" : "degraded"}  memories: ${h.core?.memory_count || "?"}  mode: ${this.mode}  agent: @${this.agentRole}  ws: ${this.workspaceId}`);
        } catch (err) { this._addSystem(chalk.red(err.message)); }
        return;

      case "/brief": {
        if (!rest) { this._addSystem("Usage: /brief <task>"); return; }
        this._addSystem("Compiling briefing: " + rest);
        this._showLoading();
        try {
          const b = await daemon.compileBriefing(this.workspaceId, rest);
          this.latestBriefingId = b.id; this.latestRouteId = b.route_id;
          this._addAssistant("@alexandria", `Briefing ${b.id} · route ${b.route_id}.`);
          this._updateStatusBar();
        } catch (err) { this._addSystem(chalk.red(err.message)); }
        finally { this._hideLoading(); }
        return;
      }

      case "/handoff": {
        if (parts[1] === "chatgpt") {
          const task = parts.slice(2).join(" ").trim() || "critique this context";
          await passToDaemon();
          return;
        }
        if (!rest) { this._addSystem("Usage: /handoff [@specialist|local|<id>] <task>"); return; }
        await passToDaemon();
        return;
      }

      case "/schedule": {
        if (!rest) { this._addSystem("Usage: /schedule <handoff_id>"); return; }
        this._addSystem("Scheduling " + rest + "...");
        this._showLoading();
        try {
          const r = await daemon.scheduleHandoff(rest);
          if (r.kind === "approval_required") {
            this._addSystem("⏳ Approval required: " + r.approval.id + ". Use /approve " + r.approval.id);
            this._refreshApprovals();
          } else {
            this._addSystem("▶ Run " + r.id + " " + r.status);
            this.activeRunId = r.id;
            this._updateStatusBar();
          }
          if (cid) await this._loadChat(cid);
        } catch (err) { this._addSystem(chalk.red(err.message)); }
        finally { this._hideLoading(); }
        return;
      }

      case "/approve": {
        if (!rest) {
          try {
            const approvals = await daemon.getApprovals("pending");
            const items = (approvals.approvals || []).map(a => a.id + ":" + a.action_type).join(", ");
            this._addSystem(items || "No pending approvals.");
          } catch (err) { this._addSystem(chalk.red(err.message)); }
          return;
        }
        this._showLoading();
        try {
          const r = await daemon.approveApproval(rest);
          if (r.run) {
            this._addSystem("✅ Approved " + rest + ". Run " + r.run.id + " " + r.run.status + ".");
            this.activeRunId = r.run.id;
          } else {
            this._addSystem("✅ Approved " + rest + ".");
          }
          this._refreshApprovals();
          if (cid) await this._loadChat(cid);
        } catch (err) { this._addSystem(chalk.red(err.message)); }
        finally { this._hideLoading(); }
        return;
      }

      case "/runs":
        if (cid) await passToDaemon();
        else this._addSystem("Recent runs: use /runs in an active chat.");
        return;

      case "/proof": {
        const rid = rest || this.latestRouteId;
        if (!rid) { this._addSystem("No route proof available."); return; }
        try {
          const proof = await daemon.getProof(rid);
          const summary = {
            route_id: proof.route_id || rid,
            decision: proof.decision || proof.route_proof?.decision || "unknown",
            selected_ids: proof.selected_ids || proof.route_proof?.selected_ids || [],
            activated_experts: proof.activated_experts || [],
          };
          this._addSystem("Proof: " + JSON.stringify(summary, null, 2));
        } catch (err) { this._addSystem(chalk.red(err.message)); }
        return;
      }

      case "/agent": {
        const role = rest.replace("@", "").trim();
        if (!["micro", "specialist", "reviewer"].includes(role)) {
          this._addSystem("Usage: /agent @micro|@specialist|@reviewer");
          return;
        }
        this.agentRole = role;
        this._updateStatusBar();
        if (cid) {
          await daemon.postMessage(cid, "/agent @" + role);
          await this._loadChat(cid);
        }
        return;
      }

      case "/workspace":
        if (!rest) { this._addSystem("Current: " + this.workspaceId); return; }
        this.workspaceId = rest;
        this._updateStatusBar();
        if (cid) { await daemon.postMessage(cid, "/workspace " + rest); await this._loadChat(cid); }
        return;

      case "/mode": {
        if (!rest) { this._addSystem("Current mode: " + this.mode); return; }
        if (!["chat", "brief", "build"].includes(rest)) {
          this._addSystem("Mode must be: chat, brief, or build");
          return;
        }
        this.mode = rest;
        this._updateStatusBar();
        this._addSystem("Mode: " + rest);
        return;
      }

      case "/context": {
        this._addSystem([
          "Briefing: " + (this.latestBriefingId || "none"),
          "Route: " + (this.latestRouteId || "none"),
          "Mode: " + this.mode + "  Agent: @" + this.agentRole,
          "Workspace: " + this.workspaceId,
          "Active run: " + (this.activeRunId || "none"),
          "Pending approvals: " + this.pendingApprovalCount,
          "Messages: " + this.messages.length,
        ].join("\n"));
        return;
      }

      case "/help": {
        this._addSystem([
          "Alexandria TUI — slash commands",
          "  /new          Start fresh chat",
          "  /clear        Clear transcript",
          "  /status       Daemon/core health & model info",
          "  /brief <task> Compile Alexandria briefing",
          "  /handoff [@specialist|local|<id>] <task>",
          "  /handoff chatgpt <task>",
          "  /schedule <id>  Launch handoff as run",
          "  /approve [id]   List/approve pending",
          "  /runs         Recent specialist runs",
          "  /proof [route] Route proof inspection",
          "  /agent @role  Switch default @micro/@specialist/@reviewer",
          "  /workspace <id>  Switch workspace",
          "  /mode <chat|brief|build>  Session mode",
          "  /context      Current context summary",
          "  /help         This list",
          "  /q  /quit  /exit   Exit TUI",
          "",
          "Mentions: @micro @reviewer @specialist @alexandria",
          "Keys: Enter=send  Tab=complete  Ctrl+C=cancel",
        ].join("\n"));
        return;
      }

      default:
        await passToDaemon();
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
      return cmds.filter(c => c.startsWith(prefix));
    }
    if (prefix.startsWith("@")) {
      return ["@micro ", "@reviewer ", "@specialist ", "@alexandria "]
        .filter(r => r.startsWith(prefix));
    }
    return [];
  }

  // ── Exit ──
  onExit() {
    this._exiting = true;
    if (this.sseSubscription) { this.sseSubscription.abort(); this.sseSubscription = null; }
    this.tui.stop();
    setTimeout(() => process.exit(0), 200);
  }

  render(width) {
    this._updateStatusBar();
    this._divider.setText(chalk.dim("─".repeat(Math.max(width, 1))));
    return super.render(width);
  }
}


// ── Alexandria composer (Input wrapper with Enter=submit, Tab=complete) ──
class AlexandriaComposer extends Input {
  constructor() {
    super();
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
        if (completions.length > 1) {
          // Show completions by appending to value
          const prefix = this.getValue();
          const common = _commonPrefix(completions);
          if (common.length > prefix.length) {
            this.setValue(common);
            return;
          }
          // Show options in value temporarily
          this.setValue(prefix + " [" + completions.map(c => c.slice(prefix.length)).join("|") + "]");
          return;
        }
      }
      return;
    }

    if (matchesKey(data, "enter") && !matchesKey(data, "shift+enter")) {
      const value = this.getValue();
      if (this.onSubmit) this.onSubmit(value);
      return;
    }

    // Escape clears composer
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
    if (lines.length > 0) {
      lines[0] = prefix + lines[0];
    }
    return lines;
  }
}

function _commonPrefix(strings) {
  if (strings.length === 0) return "";
  let p = strings[0];
  for (const s of strings) {
    while (!s.startsWith(p)) p = p.slice(0, -1);
    if (!p) return "";
  }
  return p;
}
