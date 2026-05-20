# Alexandria MVP Decisions

Date: 2026-05-19

Companion documents:

- `docs/ALEXANDRIA_USABLE_PROTOTYPE_SPEC_2026-05-19.md`
- `docs/ALEXANDRIA_INTERACTION_MAP_2026-05-19.md`

Status: concrete product decisions for the first buildable prototype.

## Decision Summary

1. **Endpoint readiness**
   Build the first app on the existing Alexandria hooks for health, memory list/search, packet compile, proof, graph read/update, feedback, ingest, and forget. Add a thin local app backend only for UI state that Alexandria does not currently own: chats, workspaces, packet history, sources, harness registry, run plans, notifications, settings, and audit.

2. **ChatGPT adapter**
   MVP ships with a guaranteed copy/open handoff and an optional browser-extension adapter for draft insertion. Do not depend on brittle DOM automation as the only path. Do not auto-send.

3. **Multi-agent concurrency**
   MVP supports one primary run plus one read-only helper per workspace by default. More parallelism is explicitly queued or requires an advanced override. Write access is exclusive per repo/worktree.

4. **Exact MVP cut line**
   Ship the smallest vertical slice that proves Alexandria's core value: search memories, inspect provenance, govern access, compile packets, inspect proof, use packet in chat/ChatGPT copy handoff, and audit the result. Harness orchestration beyond a manual/local planned run is not in the first cut.

## Endpoint Readiness Matrix

Readiness labels:

- **Ready**: current Alexandria hook exists and can back the UI directly or through a tiny adapter.
- **Partial**: current hook exists but needs schema/persistence/policy wrapper.
- **New App Backend**: not an Alexandria memory-core concern; implement in the local web app backend.
- **Defer**: not required for first MVP.

| Product Area | Required Capability | Current Hook / Route | Readiness | Decision |
|---|---|---|---|---|
| Service diagnostics | Health check | `GET /health` | Ready | Use directly for status pill and diagnostics. |
| Service diagnostics | Capability discovery | `GET /hooks` | Ready | Use directly to show backend readiness. |
| Library | Memory list | `GET /memories?limit=&offset=` | Ready | Use directly for v0 Library list. |
| Library | Memory search | `GET /search?q=&limit=&include_text=` | Ready | Use directly for search. Add UI-side filters first; backend filters later. |
| Library | Memory detail | `GET /memories` plus selected row data | Partial | If detail endpoint is absent, fetch list/search with `include_text=true` and cache by id. Add `GET /api/memories/{id}` wrapper. |
| Library | Memory create/import | `POST /ingest` | Partial | Use for approved memory import. Draft review needs app-side draft table first. |
| Library | Memory edit | none explicit | New App Backend | Do not fake edit unless backend can persist it. MVP can restrict edits to tags/access in app metadata. |
| Library | Memory access state | none explicit | New App Backend | Store access grants in app DB keyed by memory id. Packet compiler wrapper must enforce before calling `/packet` or before exposing packet. |
| Library | Forget memory | `POST /forget` | Partial | Use hook, but add app-side confirmation, audit, and post-delete verification search. Tombstone is app backend. |
| Packets | Compile packet | `POST /packet` | Ready | Use directly. Only `/packet.packet` is model-visible. |
| Packets | Packet proof | `GET /proof/{route_id}` | Ready | Use directly in Proof inspector. |
| Packets | Packet feedback | `POST /feedback` | Ready | Use directly for useful/wrong/partial/stale/unsafe ratings. |
| Packets | Packet history | none explicit | New App Backend | Store packet request, response, route id, target, workspace, user feedback. |
| Graph | Read graph | `GET /graph?project=` | Ready | Use for first graph view. Scope by project/workspace where possible. |
| Graph | Update graph links/projects | `POST /graph/update` | Ready | Use for relationship edits only after explicit UI action. |
| Workspaces | Workspace list/create/update | `POST /graph/update` has project hints only | New App Backend | Implement real workspace table in app DB. Sync optional project metadata to graph. |
| Chat | Conversations/messages | none | New App Backend | App owns chat history. Chat text does not become durable memory unless approved. |
| Chat | Agent answer over memory | `/search`, `/packet`, `/proof` | Partial | Chat agent may call packet/search. Store turns in app backend. |
| Chat | Tool permissions | none | New App Backend | App stores per-turn tool grants and audit. |
| ChatGPT handoff | Packet for external target | `POST /packet`, app access filter | Partial | Compile through app wrapper that excludes external-blocked memories. |
| ChatGPT handoff | Open/paste draft | none | New App Backend / Browser Extension | Implement copy/open first; extension adapter second. Never auto-send. |
| Sources | Source registry | none | New App Backend | App tracks source paths, status, import rules. |
| Sources | Source scan/import | `POST /ingest` after local parsing | Partial | MVP supports manual text/JSON import first. Folder/repo scan later. |
| Insights | Insight list/state | none | New App Backend | MVP can show only manually generated packet/search insights or defer. |
| Audit | Audit timeline | none | New App Backend | App must append all writes, handoffs, packet compiles, access changes, forgets. |
| Settings | App settings | none | New App Backend | Local settings file or SQLite table. |
| Notifications | In-app notifications | none | New App Backend | Required only for errors and blocked actions in MVP. Phone push deferred. |
| Harnesses | Harness registry | none | New App Backend | MVP supports manual/local placeholder harness records. |
| Harnesses | Launch agent run | none | Defer for first MVP | First cut can create planned run artifacts, not execute remote agents. |
| Harnesses | Run transcript/artifacts | none | Defer for first MVP | Add after local harness adapter exists. |
| Multi-agent | Parallel helper coordination | none | Defer for first MVP | Specify rules now; implement after single-run harness works. |

## ChatGPT Adapter Implementation Choice

### Chosen Path

Ship in this order:

1. **Copy/open handoff, guaranteed**
   Alexandria compiles an external-safe packet, renders the exact prompt, opens ChatGPT in a browser tab, and copies the prompt to clipboard. The user pastes or clicks a visible copy button. This is the reliable baseline.

2. **Browser extension adapter, optional**
   A small local Alexandria browser extension/content script can insert the prepared draft into ChatGPT's composer. It must only run on `chatgpt.com`, require user installation, and never press Send.

3. **Browser automation adapter, developer-only**
   Playwright or profile automation is allowed for testing, but not the primary product path. It is too brittle against DOM changes and login state.

### Why Not URL Prefill

ChatGPT does not provide a stable public "open new chat with this prompt prefilled" URL contract that Alexandria should rely on. Any URL hack would be brittle and likely break.

### Why Extension Over DOM Automation

The extension is still somewhat coupled to ChatGPT UI, but it is the least bad way to put text in the composer:

- it runs inside the browser with the user's session;
- it can be permission-scoped to ChatGPT;
- it can expose a clear "insert draft" action;
- it avoids Alexandria storing ChatGPT credentials;
- it can fail cleanly to copy mode.

### Adapter Requirements

The handoff card must show:

- target: ChatGPT;
- new or existing chat mode;
- exact prompt text;
- packet id;
- route id;
- included memory count;
- excluded private/sensitive count;
- external target warning;
- Open ChatGPT;
- Copy all;
- Save handoff;
- Cancel.

The extension must:

- insert text only after user clicks "Open ChatGPT Draft" or "Insert Draft";
- never auto-send;
- show insertion success/failure;
- leave the cursor in the composer;
- fail to copy mode if composer cannot be found;
- never read arbitrary ChatGPT conversation text unless a future explicit import feature is approved.

MVP acceptance:

- copy/open handoff works 100 percent of the time;
- automated insertion may be marked beta;
- no private memory enters the external packet;
- user sees the full text before leaving Alexandria;
- handoff is written to packet history and audit.

## Multi-Agent Concurrency Rules

These rules apply before building orchestration, so the UI cannot accidentally promise unsafe parallelism.

### Default Limits

| Scope | Default Limit |
|---|---:|
| Primary write-capable runs per repo/worktree | 1 |
| Read-only helper runs per primary run | 1 |
| Concurrent packet compiles | 4 |
| Concurrent source indexing jobs | 1 per source, 2 global |
| Concurrent ChatGPT handoffs | Unlimited saved drafts, 1 active browser insertion |
| Concurrent remote harness runs | 0 in first MVP; later 1 per harness by default |
| Concurrent high-authority/security loops | 1 global unless advanced override |

### Locking Rules

- A repo/worktree can have only one write-capable agent run at a time.
- Read-only helpers may run in parallel if they cannot edit files, execute destructive commands, or change access policy.
- A helper agent cannot grant itself memory access, write permissions, shell permissions, or release permissions.
- Packet compiles are immutable snapshots. A run uses the packet id it was launched with unless the user attaches a new packet.
- Access changes after launch do not silently alter the already-attached packet. They affect future packets only.
- Forgetting a memory during a run must mark the run context stale and prevent future reattachment of that memory.
- If two runs request the same write lock, the later run queues.
- If a run asks for a forbidden action, it blocks on an approval card or stops, depending on policy.

### Helper Agent Rules

A helper agent may:

- watch primary transcript;
- search accessible memories;
- compile suggested packets;
- summarize incoming context;
- flag stale/conflicting evidence;
- propose next instruction to the primary agent;
- create draft memories from run artifacts.

A helper agent may not:

- edit code;
- execute shell;
- approve actions;
- change memory access;
- forget memories;
- publish releases;
- push branches;
- bypass packet proof.

### Loop Rules

Every looped run must have:

- max loops;
- max runtime;
- stop condition;
- required verification command or review source;
- approval gates;
- notification condition;
- final artifact expectation.

"Loop until zero bugs" must be represented as:

> Repeat until configured scanners/review steps report zero current P0/P1 findings, or until loop/runtime cap is reached.

It must never be represented as universal proof that no security bugs exist.

### Conflict Handling

| Conflict | Resolution |
|---|---|
| Two write runs target same worktree | Second queues or user chooses a different worktree. |
| Helper proposes context with private memory | UI shows exclusion; helper cannot include it. |
| User forgets memory used by active run | Run is marked context-stale; future packets exclude it. |
| Access policy changes mid-run | Existing packet remains auditable; new packet required. |
| Primary and helper disagree | Show both claims with packet/proof links; user decides. |
| Remote harness goes offline | Run pauses/failed depending on heartbeat timeout. |
| Loop exceeds cap | Stop and summarize partial state. |

## Exact MVP Cut Line

The first MVP is **Alexandria Context Library v0**, not full agent orchestration.

### Must Ship In First MVP

These are required. Without them, the product has not proven its core value.

1. **App shell**
   - sidebar navigation;
   - service status;
   - diagnostics;
   - settings for local endpoint.

2. **Library**
   - real memory list from `GET /memories`;
   - real search from `GET /search`;
   - memory detail drawer;
   - source/provenance display;
   - memory state/access metadata in app DB;
   - mark agent-readable/private;
   - forget flow using `POST /forget`;
   - post-forget verification.

3. **Packets**
   - packet builder;
   - real compile via `POST /packet`;
   - model-visible packet preview;
   - proof inspector via `GET /proof/{route_id}`;
   - selected/rejected evidence;
   - packet history in app DB;
   - feedback via `POST /feedback`.

4. **Workspaces**
   - create/list/rename/archive workspace in app DB;
   - assign memories to workspace through app metadata;
   - workspace-scoped Library search;
   - workspace-scoped packet compile.

5. **Chat**
   - local chat history;
   - chat turn can call search/packet;
   - context-used card;
   - proof link from answer;
   - no automatic durable memory writes.

6. **ChatGPT handoff**
   - external-safe packet compile;
   - preview exact prompt;
   - copy all;
   - open ChatGPT;
   - save handoff to packet history/audit;
   - no auto-send.

7. **Audit**
   - append audit events for memory access changes, forgets, packet compiles, feedback, handoffs, workspace changes, and settings changes.

8. **Minimum visualization**
   - graph read view from `GET /graph?project=`;
   - click node to open inspector;
   - no rich board editor.

9. **Brutal QA**
   - manual test checklist from the interaction map;
   - no fake-toast primary actions;
   - all visible MVP buttons wired or disabled with reason.

### Explicitly Not In First MVP

These wait until the core library/packet loop works:

- remote harness installation;
- actual Codex/OpenCode/Qwen launch from Alexandria;
- parallel agent execution;
- helper agent runtime;
- MSI packaging automation;
- phone notifications;
- browser extension ChatGPT insertion as required path;
- source folder/repo auto-indexing beyond manual import;
- full insight engine;
- packet diff UI;
- workspace health dashboard;
- rich graph editing beyond basic relationship update;
- collaborative accounts;
- cloud sync.

### First MVP User Story

The first MVP is successful if the user can do this:

1. Open Alexandria and see the local memory service is online.
2. Search real memories.
3. Open a memory and inspect source/provenance/access.
4. Mark one memory private from agents.
5. Compile a packet for a workspace question.
6. Inspect selected and rejected evidence.
7. Open the proof.
8. Verify the private memory is excluded.
9. Prepare a ChatGPT handoff with the packet.
10. See the exact text, copy it, and open ChatGPT.
11. Find the packet and handoff later in history/audit.
12. Forget a test memory and verify it no longer appears in search or packets.

That is the first cut. If that is not solid, agent orchestration will only multiply the failure surface.

## Next Build Decision

Build order should be:

1. local app backend SQLite schema for UI-owned state;
2. health + Library over live Alexandria hooks;
3. packet builder + proof inspector;
4. access metadata enforcement wrapper;
5. chat history + context-used cards;
6. ChatGPT copy/open handoff;
7. workspace scoping;
8. forget verification and audit;
9. only then local harness planning.

Do not start with multi-agent automation.
