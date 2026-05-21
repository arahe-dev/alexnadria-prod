// daemon-client.js — HTTP + SSE client for the Alexandria daemon API

const DAEMON_URL = process.env.ALEXANDRIA_DAEMON_URL || "http://127.0.0.1:8795";

let chatId = null;

export function daemonUrl() { return DAEMON_URL; }
export function setChatId(id) { chatId = id; }
export function getChatId() { return chatId; }

async function req(method, path, body = null, timeout = 30) {
  const url = DAEMON_URL + path;
  const opts = {
    method,
    headers: { "Accept": "application/json" },
    signal: AbortSignal.timeout(timeout * 1000),
  };
  if (body !== null && method !== "GET") {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  const res = await fetch(url, opts);
  const text = await res.text();
  let parsed;
  try { parsed = JSON.parse(text); } catch { parsed = text; }
  if (!res.ok) {
    const err = new Error(typeof parsed === "object" ? (parsed.error || text) : text);
    err.status = res.status;
    err.body = parsed;
    throw err;
  }
  return parsed;
}

// ── Streaming chat message ──
export async function streamChatMessage(id, content, onEvent) {
  const url = DAEMON_URL + `/api/chats/${id}/stream`;
  const controller = new AbortController();
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json", "Accept": "text/event-stream" },
    body: JSON.stringify({ content }),
    signal: controller.signal,
  });
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buf = "";
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buf += decoder.decode(value, { stream: true });
      const parts = buf.split("\n\n");
      buf = parts.pop();
      for (const part of parts) {
        const lines = part.split("\n");
        let eventType = null;
        let dataLines = [];
        for (const line of lines) {
          if (line.startsWith("event:")) eventType = line.slice(6).trim();
          else if (line.startsWith("data:")) dataLines.push(line.slice(5).trim());
        }
        if (dataLines.length > 0) {
          try {
            const payload = JSON.parse(dataLines.join("\n"));
            if (eventType) payload.type = eventType;
            onEvent(payload);
          } catch {}
        }
      }
    }
  } finally {
    try { reader.cancel(); } catch {}
  }
  return { abort() { controller.abort(); } };
}

// ── Standard endpoints ──
export async function health() { return req("GET", "/health", null, 5); }
export async function bootstrap() { return req("GET", "/api/bootstrap", null, 5); }
export async function createChat(title = "Alexandria chat") { return req("POST", "/api/chats", { title }, 10); }
export async function getChat(id) { return req("GET", `/api/chats/${id}`, null, 10); }
export async function postMessage(id, content) { return req("POST", `/api/chats/${id}/messages`, { content }, 120); }
export async function compileBriefing(workspaceId, task) { return req("POST", "/api/briefings/compile", { workspace_id: workspaceId, task }, 30); }
export async function getBriefing(id) { return req("GET", `/api/briefings/${id}`, 10); }
export async function getProof(routeId) { return req("GET", `/api/proofs/${routeId}`, 10); }
export async function getWorkspaces() { return req("GET", "/api/workspaces", null, 10); }
export async function getIntegrations() { return req("GET", "/api/integrations", null, 10); }
export async function createHandoff(target, task, workspaceId, briefingId = null) {
  return req("POST", "/api/handoffs", { workspace_id: workspaceId || "workspace_default", target, task, briefing_id: briefingId }, 30);
}
export async function scheduleHandoff(id) { return req("POST", `/api/handoffs/${id}/schedule`, {}, 120); }
export async function getRun(id) { return req("GET", `/api/runs/${id}`, 10); }
export async function stopRun(id) { return req("POST", `/api/runs/${id}/stop`, {}, 10); }
export async function getApprovals(status = null) {
  const qs = status ? `?status=${status}` : "";
  return req("GET", `/api/approvals${qs}`, null, 10);
}
export async function approveApproval(id) { return req("POST", `/api/approvals/${id}/approve`, {}, 60); }
export async function createChatGPTHandoff(task, briefingId, chatId) {
  return req("POST", "/api/handoffs/chatgpt", { task, briefing_id: briefingId, chat_id: chatId }, 30);
}
export async function shutdown() { return req("POST", "/api/shutdown", {}, 5); }

// ── SSE Event Stream ──
let lastEventSeq = 0;
export function streamEvents(after, onEvent, onError) {
  let seq = after || lastEventSeq;
  const url = `${DAEMON_URL}/api/events/stream?after=${seq}`;
  const controller = new AbortController();
  (async () => {
    try {
      const res = await fetch(url, { headers: { "Accept": "text/event-stream", "Last-Event-ID": String(seq) }, signal: controller.signal });
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buf = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        const parts = buf.split("\n\n");
        buf = parts.pop();
        for (const part of parts) {
          const lines = part.split("\n");
          let eventType = null, dataLines = [], eventId = null;
          for (const line of lines) {
            if (line.startsWith("event:")) eventType = line.slice(6).trim();
            else if (line.startsWith("id:")) eventId = line.slice(3).trim();
            else if (line.startsWith("data:")) dataLines.push(line.slice(5).trim());
          }
          if (dataLines.length > 0) {
            try {
              const payload = JSON.parse(dataLines.join("\n"));
              if (eventType) payload.event_type = eventType;
              if (eventId) payload.seq = parseInt(eventId, 10);
              lastEventSeq = Math.max(lastEventSeq, payload.seq || 0);
              onEvent(payload);
            } catch {}
          }
        }
      }
    } catch (err) {
      if (err.name !== "AbortError" && onError) onError(err);
    }
  })();
  return { abort() { controller.abort(); } };
}
