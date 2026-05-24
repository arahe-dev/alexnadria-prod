// daemon-client.js — HTTP + SSE client for the Alexandria daemon API

const DAEMON_URL = process.env.ALEXANDRIA_DAEMON_URL || "http://127.0.0.1:8795";

let chatId = null;

export function daemonUrl() { return DAEMON_URL; }
export function setChatId(id) { chatId = id; }
export function getChatId() { return chatId; }

function parseJsonText(text, fallback = null) {
  if (!text) return fallback;
  try {
    return JSON.parse(text);
  } catch {
    return fallback ?? text;
  }
}

function errorFromResponse(res, text, fallback) {
  const parsed = parseJsonText(text, text);
  const message = typeof parsed === "object" && parsed !== null
    ? (parsed.error || parsed.message || fallback)
    : (parsed || fallback);
  const err = new Error(message);
  err.status = res.status;
  err.body = parsed;
  return err;
}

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
  const parsed = parseJsonText(text, text);
  if (!res.ok) {
    throw errorFromResponse(res, text, `${method} ${path} failed with HTTP ${res.status}`);
  }
  return parsed;
}

function parseSseBlock(part) {
  const lines = part.split("\n");
  let eventType = null;
  let eventId = null;
  const dataLines = [];
  for (const line of lines) {
    if (line.startsWith("event:")) eventType = line.slice(6).trim();
    else if (line.startsWith("id:")) eventId = line.slice(3).trim();
    else if (line.startsWith("data:")) dataLines.push(line.slice(5).trim());
  }
  if (dataLines.length === 0) return null;
  const payload = JSON.parse(dataLines.join("\n"));
  if (eventType) payload.type = eventType;
  if (eventId) payload.seq = Number.parseInt(eventId, 10);
  return payload;
}

// Streaming chat message. Returns immediately with an abort handle; await `done`.
export function streamChatMessage(id, content, onEvent, onError = null) {
  const url = DAEMON_URL + `/api/chats/${id}/stream`;
  const controller = new AbortController();
  let reader = null;
  const done = (async () => {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept": "text/event-stream" },
      body: JSON.stringify({ content }),
      signal: controller.signal,
    });
    if (!res.ok) {
      throw errorFromResponse(res, await res.text(), `stream failed with HTTP ${res.status}`);
    }
    if (!res.body) throw new Error("stream response had no body");

    reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buf = "";
    let streamComplete = false;
    try {
      while (true) {
        const { done: readerDone, value } = await reader.read();
        if (readerDone) {
          streamComplete = true;
          break;
        }
        buf += decoder.decode(value, { stream: true });
        const parts = buf.split("\n\n");
        buf = parts.pop() || "";
        for (const part of parts) {
          let payload = null;
          try {
            payload = parseSseBlock(part);
          } catch (err) {
            payload = { type: "error", error: `Malformed stream event: ${err.message}` };
            if (onError) onError(err);
          }
          if (payload) onEvent(payload);
        }
      }
    } finally {
      if (reader && !streamComplete) {
        try {
          await reader.cancel();
        } catch (err) {
          if (onError) onError(err);
        }
      }
    }
  })();
  return { abort() { controller.abort(); }, done };
}

// ── Standard endpoints ──
export async function health() { return req("GET", "/health", null, 5); }
export async function bootstrap() { return req("GET", "/api/bootstrap", null, 5); }
export async function createChat(title = "Alexandria chat") { return req("POST", "/api/chats", { title }, 10); }
export async function getChat(id) { return req("GET", `/api/chats/${encodeURIComponent(id)}`, null, 10); }
export async function postMessage(id, content) { return req("POST", `/api/chats/${encodeURIComponent(id)}/messages`, { content }, 120); }
export async function compileBriefing(workspaceId, task) { return req("POST", "/api/briefings/compile", { workspace_id: workspaceId, task }, 30); }
export async function getBriefing(id) { return req("GET", `/api/briefings/${encodeURIComponent(id)}`, null, 10); }
export async function getProof(routeId) { return req("GET", `/api/proofs/${encodeURIComponent(routeId)}`, null, 10); }
export async function getWorkspaces() { return req("GET", "/api/workspaces", null, 10); }
export async function getIntegrations() { return req("GET", "/api/integrations", null, 10); }
export async function createHandoff(target, task, workspaceId, briefingId = null) {
  return req("POST", "/api/handoffs", { workspace_id: workspaceId || "workspace_default", target, task, briefing_id: briefingId }, 30);
}
export async function scheduleHandoff(id) { return req("POST", `/api/handoffs/${encodeURIComponent(id)}/schedule`, {}, 120); }
export async function getHandoffs() { return req("GET", "/api/handoffs", null, 10); }
export async function getRuns() { return req("GET", "/api/runs", null, 10); }
export async function getRun(id) { return req("GET", `/api/runs/${encodeURIComponent(id)}`, null, 10); }
export async function stopRun(id) { return req("POST", `/api/runs/${encodeURIComponent(id)}/stop`, {}, 10); }
export async function getApprovals(status = null) {
  const qs = status ? `?status=${encodeURIComponent(status)}` : "";
  return req("GET", `/api/approvals${qs}`, null, 10);
}
export async function approveApproval(id) { return req("POST", `/api/approvals/${encodeURIComponent(id)}/approve`, {}, 60); }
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
      if (!res.ok) {
        throw errorFromResponse(res, await res.text(), `event stream failed with HTTP ${res.status}`);
      }
      if (!res.body) throw new Error("event stream response had no body");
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
          let payload = null;
          try {
            payload = parseSseBlock(part);
          } catch (err) {
            if (onError) onError(new Error(`Malformed event stream payload: ${err.message}`));
            continue;
          }
          if (payload) {
            if (payload.type) {
              payload.event_type = payload.type;
              delete payload.type;
            }
            lastEventSeq = Math.max(lastEventSeq, payload.seq || 0);
            onEvent(payload);
          }
        }
      }
    } catch (err) {
      if (err.name !== "AbortError" && onError) onError(err);
    }
  })();
  return { abort() { controller.abort(); } };
}
