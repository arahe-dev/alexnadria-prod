export const DEFAULT_API_BASE = "http://127.0.0.1:8767";

export class AlexandriaHookAdapter {
  constructor(apiBase = DEFAULT_API_BASE) {
    this.apiBase = normalizeApiBase(apiBase);
  }

  setApiBase(apiBase) {
    this.apiBase = normalizeApiBase(apiBase || DEFAULT_API_BASE);
    return this.apiBase;
  }

  async health() {
    return this.requestJson("/health");
  }

  async hooks() {
    return this.requestJson("/hooks");
  }

  async listMemories({ limit = 200, offset = 0, includeText = false } = {}) {
    const query = new URLSearchParams({
      limit: String(limit),
      offset: String(offset),
      include_text: String(Boolean(includeText)),
    });
    return this.requestJson(`/memories?${query.toString()}`);
  }

  async searchMemories(query, { limit = 24, includeText = false } = {}) {
    const params = new URLSearchParams({
      q: query,
      limit: String(limit),
      include_text: String(Boolean(includeText)),
    });
    return this.requestJson(`/search?${params.toString()}`);
  }

  async graphState({ project = "alexandria" } = {}) {
    const params = new URLSearchParams({ project });
    return this.requestJson(`/graph?${params.toString()}`);
  }

  async ingestMemory(payload) {
    return this.requestJson("/ingest", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  async buildPacket({ query, strategy = "helper-lazy", maxEvidenceItems = 6, includeProof = true }) {
    return this.requestJson("/packet", {
      method: "POST",
      body: JSON.stringify({
        query,
        strategy,
        include_proof: includeProof,
        max_evidence_items: maxEvidenceItems,
      }),
    });
  }

  async getProof(routeIdOrPath) {
    if (!routeIdOrPath) {
      return null;
    }
    const path = String(routeIdOrPath).startsWith("/") ? routeIdOrPath : `/proof/${encodeURIComponent(routeIdOrPath)}`;
    return this.requestJson(path);
  }

  async recordFeedback(payload) {
    return this.requestJson("/feedback", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  async updateGraph(payload) {
    return this.requestJson("/graph/update", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  async requestJson(path, options = {}) {
    const response = await fetch(`${this.apiBase}${path}`, {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    });
    const text = await response.text();
    let body = {};
    if (text) {
      body = JSON.parse(text);
    }
    if (!response.ok) {
      const message = body.message || body.error || `${response.status} ${response.statusText}`;
      throw new Error(message);
    }
    return body;
  }
}

export function normalizeApiBase(value) {
  return String(value || DEFAULT_API_BASE).trim().replace(/\/+$/, "");
}

export function createAlexandriaHooks(apiBase) {
  return new AlexandriaHookAdapter(apiBase);
}
