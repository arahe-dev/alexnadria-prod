# Signal + Recall Board Second Brain Architecture

Date: 2026-05-11

Scope:

- `C:\tmp\signal-v01-tauri`
- `C:\Users\arahe\recall-board-excalidraw`
- IVY MoME/MoCE/ACCA direction as the memory/context routing layer

## Executive Summary

Signal and Recall Board are complementary halves of the same larger system.

Signal is the local-first coordination spine:

- human/agent pings and asks;
- iPhone/PWA replies through Tailscale/Web Push;
- append-only event log;
- message/reply lifecycle;
- context snapshots;
- artifact metadata and uploads;
- grants, capabilities, action intents, approvals, and worker execution boundaries.

Recall Board is the local-first visual memory surface:

- editable Excalidraw boards;
- local board persistence;
- daily boards;
- templates;
- board search;
- backlinks;
- subpages;
- transcript parsing;
- text graph export;
- AI context JSON export;
- Recall Graph IR v2 for renderer-agnostic AI-to-board generation.

The combined product should not be "a notes app with notifications." It should be a local, AI-agnostic context and memory tracker:

> Signal records the timeline of work. Recall Board renders and edits the knowledge graph. ACCA compiles the right slice of that graph into safe, compact context for any AI tool.

The key design is to make Signal the durable event/audit bus, Recall Board the visual and editorial interface, and ACCA the admissibility/router layer between memory and agents.

## Current Assets

### Signal Assets

Important local files:

- `C:\tmp\signal-v01-tauri\README.md`
- `C:\tmp\signal-v01-tauri\docs\ARCHITECTURE.md`
- `C:\tmp\signal-v01-tauri\docs\ARCHITECTURE_FEATURES.md`
- `C:\tmp\signal-v01-tauri\docs\EXPERIMENTAL_ACTIONS.md`
- `C:\tmp\signal-v01-tauri\docs\architecture-plan\01-core-architecture.md`
- `C:\tmp\signal-v01-tauri\crates\signal-core\src\models.rs`
- `C:\tmp\signal-v01-tauri\crates\signal-core\src\storage.rs`
- `C:\tmp\signal-v01-tauri\crates\signal-daemon\src\api.rs`

Relevant implemented concepts:

| Signal Concept | Why It Matters For Second Brain |
|---|---|
| Message/reply | Captures human-agent exchanges and decisions. |
| Ask/wait | Lets a workflow pause for human input and resume with structured JSON. |
| Event log | Gives a durable ordered timeline. |
| Hash-chained event records | Helps audit and replay local memory provenance. |
| ContextSnapshot | Captures repo/worktree state at a point in a message workflow. |
| ArtifactMetadata/upload | Stores linked files, screenshots, exports, patches, logs, and board packets. |
| Device capabilities | Lets phone/browser clients read/reply/ask/request artifacts with scoped permissions. |
| ActionIntent/ActionRun/Approval | Gives a safe route from human/agent requests to local worker actions. |
| signal-worker | Keeps command execution outside the daemon. |

Signal already exposes the surfaces needed for a memory tracker:

- `POST /api/events`
- `GET /api/events?after_seq=<seq>&limit=<n>`
- `POST /api/messages`
- `POST /api/ask`
- `GET /api/ask/{id}/wait`
- `POST /api/messages/{id}/context`
- `GET /api/messages/{id}/context`
- `POST /api/artifacts/upload`
- `GET /api/messages/{id}/artifacts`
- `POST /api/actions`
- `POST /api/approvals/{id}/decision`

The missing layer is semantic projection: events need to become board nodes, edges, decisions, commitments, tasks, and memory candidates.

### Recall Board Assets

Important local files:

- `C:\Users\arahe\recall-board-excalidraw\README.md`
- `C:\Users\arahe\recall-board-excalidraw\IMPLEMENTATION_PLAN.md`
- `C:\Users\arahe\recall-board-excalidraw\docs\wiki\AI-Context-and-Exports.md`
- `C:\Users\arahe\recall-board-excalidraw\src\boardTextGraph.ts`
- `C:\Users\arahe\recall-board-excalidraw\src\recallGraphIR.ts`
- `C:\Users\arahe\recall-board-excalidraw\src\exporters\aiContext.ts`
- `C:\Users\arahe\recall-board-excalidraw\src\exporters\textGraph.ts`
- `C:\Users\arahe\recall-board-excalidraw\src\transcriptParser.ts`
- `C:\Users\arahe\recall-board-excalidraw\src\utils\boardStorage.ts`
- `C:\Users\arahe\recall-board-excalidraw\src\utils\searchIndex.ts`
- `C:\Users\arahe\recall-board-excalidraw\src\utils\linkEngine.ts`
- `C:\Users\arahe\recall-board-excalidraw\src\utils\subpageEngine.ts`
- `C:\Users\arahe\recall-board-excalidraw\src\utils\dailyBoards.ts`

Relevant implemented concepts:

| Recall Concept | Why It Matters For Second Brain |
|---|---|
| Excalidraw board persistence | Human-editable visual memory. |
| AI context JSON | Model-readable board state without screenshots. |
| Text graph export | Compact graph of visible nodes, edges, unresolved arrows, and graph insights. |
| Recall Graph IR v2 | Canonical AI-to-board generation contract. |
| MiniSearch index | Local full-text search over boards, nodes, edges, annotations, and subpages. |
| Backlinks | Core second-brain graph navigation. |
| Subpages | Drilldown memory for a node without exploding the top-level board. |
| Daily boards | Natural work journal and daily command center. |
| Transcript parser | Converts agent/terminal transcripts into structured commands, files, errors, verification, commits, next steps. |

Recall Board already knows how to turn a messy visual canvas into structured context. The missing layer is live ingestion from Signal and durable semantic memory records.

## Combined Product Definition

Working name: Recall Signal, Signal Recall, or IVY Context OS.

Core user experience:

1. Agents, scripts, local models, and humans create events through Signal.
2. Signal persists the event stream, messages, replies, context snapshots, and artifacts.
3. A projection service reads Signal events and builds Recall memory objects.
4. Recall Board shows those memory objects as boards, daily timelines, task maps, decision graphs, and project knowledge graphs.
5. ACCA indexes the trusted parts and compiles compact context packets for Codex, OpenCode, Qwen, DeepSeek, Claude, or any other model/tool.
6. The user can inspect, correct, promote, pin, downgrade, or delete memory visually.
7. Every AI context packet can cite board nodes, Signal events, artifacts, snapshots, and commits.

The result is AI-agnostic because the core memory model is not tied to one provider. Models become clients of a local context API.

## High-Level Architecture

```mermaid
flowchart LR
    Agents["Agents / scripts / local models"] --> Signal["Signal daemon"]
    Phone["Phone PWA / human replies"] --> Signal
    Signal --> EventLog["Append-only event log"]
    Signal --> Snapshots["Context snapshots"]
    Signal --> Artifacts["Artifacts"]
    EventLog --> Projector["Recall projector"]
    Snapshots --> Projector
    Artifacts --> Projector
    Projector --> RecallStore["Recall memory store"]
    RecallStore --> Board["Recall Board UI"]
    Board --> RecallStore
    RecallStore --> ACCA["ACCA router/compiler"]
    ACCA --> Packet["Model context packet"]
    Packet --> AnyAI["Codex / OpenCode / Qwen / DeepSeek / Claude"]
    AnyAI --> Signal
```

## The Correct Division Of Responsibility

### Signal Owns The Timeline

Signal should own:

- event ordering;
- actor/source identity;
- message/reply state;
- ask/reply workflow;
- device and capability grants;
- action approvals;
- artifact hashes;
- context snapshots;
- audit chain;
- push/wake delivery.

Signal should not own:

- visual knowledge editing;
- graph layout;
- long-term semantic summarization;
- AI answer generation;
- board rendering.

### Recall Board Owns The Human Knowledge Surface

Recall Board should own:

- boards;
- board files;
- search UX;
- backlinks;
- visual relationships;
- subpages;
- templates;
- daily command center;
- transcript parse-back;
- graph and AI context exports.

Recall Board should not own:

- phone push delivery;
- device pairing;
- agent wake permissions;
- command execution;
- global event auditing.

### ACCA Owns Admissible Context

ACCA should own:

- whether a memory record is allowed into model context;
- authority scoring;
- freshness/staleness;
- contradiction handling;
- safety taint;
- compact packet construction;
- route proof;
- abstention when evidence is insufficient.

ACCA should not own:

- raw note editing;
- UI rendering;
- phone notifications;
- command execution.

## Canonical Data Model

The combined system needs one neutral memory object that can be derived from Signal, Recall Board, transcripts, code commits, chat logs, or imported docs.

Proposed schema:

```json
{
  "schema": "ivy-memory-record-v1",
  "id": "mem_...",
  "kind": "decision | task | fact | question | artifact | board_node | transcript_summary | context_snapshot | run_result",
  "title": "Short label",
  "body": "Human-readable memory text",
  "source": {
    "system": "signal | recall | codex | opencode | git | manual",
    "uri": "signal://event/123 or recall-board://board/node",
    "event_seq": 123,
    "artifact_id": "...",
    "board_id": "...",
    "element_id": "...",
    "snapshot_id": "...",
    "commit": "..."
  },
  "time": {
    "created_at": "2026-05-11T00:00:00Z",
    "observed_at": "2026-05-11T00:00:00Z",
    "valid_from": null,
    "valid_until": null
  },
  "authority": {
    "level": "system | user | repo | test | agent | inferred | low",
    "confidence": 0.0,
    "verified_by": ["test", "human", "commit", "route_proof"]
  },
  "visibility": "private | ai_readable | actionable",
  "tags": ["ivy", "mome", "decision"],
  "links": [
    { "rel": "supports", "target": "mem_..." },
    { "rel": "contradicts", "target": "mem_..." },
    { "rel": "derived_from", "target": "signal://event/123" }
  ],
  "state": "active | stale | rejected | archived",
  "safety": {
    "taint": [],
    "contains_secret": false,
    "path_exposure": "none | relative | absolute | private"
  }
}
```

This record is the bridge between the two apps and IVY ACCA.

## Event To Board Projection

Signal events should project into Recall boards.

Example mapping:

| Signal Event | Recall Projection |
|---|---|
| `signal.ask.created` | Question node on daily/project board. |
| `signal.reply.created` | Human decision node linked to ask. |
| `signal.message.created` | Work item or note node. |
| `signal.context.captured` | Snapshot artifact node linked to message/task. |
| `signal.artifact.uploaded` | Evidence/artifact node with hash and preview. |
| `signal.action.created` | Action/task node. |
| `signal.action.completed` | Verification/result node. |
| `signal.auth.denied` | Risk/security node. |

Projection should be append-first and idempotent:

```mermaid
flowchart TD
    Event["Signal event seq N"] --> Normalize["Normalize to memory record"]
    Normalize --> Barrier["ACCA/write barrier"]
    Barrier -->|accepted| Record["Memory record"]
    Barrier -->|rejected| Reject["Rejected memory with reason"]
    Record --> BoardNode["Recall board node"]
    Record --> SearchDoc["Search document"]
    Record --> AccaDoc["ACCA corpus document"]
```

## Board To Event Projection

Recall edits should also emit events when they affect durable memory:

| Recall Action | Signal Event |
|---|---|
| Create board | `recall.board.created` |
| Save board | `recall.board.saved` |
| Create board node | `recall.node.created` |
| Link node to board | `recall.link.created` |
| Create subpage | `recall.subpage.created` |
| Promote node to memory | `recall.memory.promoted` |
| Mark stale | `recall.memory.stale_marked` |
| Attach artifact | `recall.artifact.linked` |
| Export AI context | `recall.context.exported` |

This makes manual curation visible to agents and future context compilers.

## AI-Agnostic Context API

Add a small local context service over Signal + Recall + ACCA.

Minimum endpoints:

```text
GET  /api/context/search?q=...&limit=...
POST /api/context/compile
GET  /api/context/packet/{id}
GET  /api/context/proof/{id}
POST /api/memory/records
GET  /api/memory/records/{id}
POST /api/memory/records/{id}/promote
POST /api/memory/records/{id}/mark-stale
POST /api/recall/boards/{id}/ai-context
```

Example compile request:

```json
{
  "query": "what did we decide about DeepSeek as router",
  "consumer": {
    "tool": "codex",
    "model": "gpt-5.5",
    "context_budget_tokens": 1800
  },
  "scope": {
    "projects": ["ivy", "mome-moce"],
    "since": "2026-05-01",
    "visibility": ["ai_readable"]
  },
  "mode": "answer | code | audit | handoff"
}
```

Example response:

```json
{
  "packet_id": "pkt_...",
  "answerability": "answerable",
  "context_markdown": "...",
  "evidence": [
    {
      "record_id": "mem_...",
      "source_uri": "signal://event/123",
      "authority": "user",
      "freshness": "current"
    }
  ],
  "route_proof": {
    "query_features": {},
    "accepted": [],
    "rejected": [],
    "abstention_reason": null
  }
}
```

Any AI client can call this, regardless of provider.

## UX Concept

### Recall Daily Command Center

Turn the existing Recall daily command center into the home screen for the whole system.

Daily board should show:

- today's asks;
- important replies/decisions;
- active agent tasks;
- failed runs;
- commits;
- artifacts;
- reminders;
- stale memory warnings;
- "needs curation" queue.

### Project Memory Board

Each project gets a board:

- decisions;
- architecture nodes;
- open questions;
- experiments;
- commits;
- run results;
- artifacts;
- contradictions;
- stale assumptions;
- roadmap.

### Context Inspector

Before an AI receives context, show:

- query;
- packet preview;
- cited records;
- why each record was included;
- rejected records and reasons;
- stale/conflict warnings;
- token size;
- target agent/model.

This is the user-facing version of ACCA route proof.

### Phone Flow

Phone should not become the whole second brain. It should be the interrupt/decision surface:

- approve/deny action;
- answer blocked ask;
- pin message to board;
- mark memory as important;
- request "send this to Recall";
- request "summarize today's board";
- request "wake Codex with this context packet."

Signal is already the right delivery channel for this.

## Implementation Plan

### Phase 0: No Merge, Just Bridge

Goal: connect the apps without rewriting either.

Build:

- `signal-recall-bridge` small local script/service.
- Poll `GET /api/events`.
- Maintain last seen `seq`.
- Convert Signal events to memory records.
- Write JSONL to `C:\ivy\memory\signal_recall_records.jsonl`.
- Generate a Recall Graph IR board from recent records.
- Import that IR into Recall Board manually.

Acceptance:

- A Signal ask/reply appears as a Recall Graph IR node/edge pair.
- The projection is idempotent.
- Re-running does not duplicate nodes.
- No Signal or Recall source code modifications required.

### Phase 1: Signal Artifact Export To Recall

Goal: make Signal artifacts visible as board evidence.

Build:

- CLI command or bridge action: `export-message-to-recall`.
- For a message id, fetch message, replies, context snapshots, artifacts.
- Emit:
  - Recall Graph IR;
  - AI context JSON;
  - memory JSONL records.

Acceptance:

- One message thread becomes a small editable board.
- Artifacts are represented by hash/metadata nodes.
- Context snapshots are linked to the triggering message.

### Phase 2: Recall Board Signal Client

Goal: Recall can read Signal event stream directly.

Build in Recall Board:

- settings for Signal server URL and token;
- "Import Signal Thread" command;
- "Open Signal Inbox" panel;
- "Pin Signal Message To Board";
- "Create Ask From Selected Node";
- "Attach Current Board AI Context As Signal Artifact."

Acceptance:

- From Recall, import a Signal ask/reply thread into current board.
- From Recall, send an ask through Signal referencing a selected node.
- Board AI context can be uploaded as a Signal artifact.

### Phase 3: Shared Memory Store

Goal: stop using localStorage for important second-brain indexes.

Build:

- SQLite memory store, likely under Signal or a sibling crate.
- Tables:
  - `memory_records`;
  - `memory_links`;
  - `memory_sources`;
  - `memory_packets`;
  - `memory_rejections`;
  - `board_projection_state`.
- Tauri commands in Recall Board to query and mutate the store.

Acceptance:

- Board search includes Signal-derived memory records.
- Signal event stream can rebuild memory records.
- Recall Board can edit/promote/stale-mark records.

### Phase 4: ACCA Context Compiler

Goal: make the combined system useful to any AI agent.

Build:

- index over memory records and board text graphs;
- write barrier for new records;
- deterministic search/routing;
- route proof;
- context packet API;
- CLI:
  - `recall-context search`;
  - `recall-context compile`;
  - `recall-context inject --tool codex`.

Acceptance:

- Codex/OpenCode can ask for a context packet by query.
- Context packets cite Signal event ids, board ids, element ids, artifacts, and snapshots.
- Stale/private/unsafe records are rejected or downgraded.

### Phase 5: Agent Outcome Loop

Goal: prove usefulness beyond pretty memory.

Build:

- benchmark tasks with ACCA off/on;
- automatic run transcript capture;
- Signal pings for blocked decisions;
- Recall board summaries of each task;
- outcome metrics:
  - task success;
  - time to completion;
  - number of wrong edits;
  - number of repeated questions;
  - token budget;
  - user interventions.

Acceptance:

- At least one real project workflow improves with Recall/Signal/ACCA context.

## Minimum Bridge Prototype

The fastest useful prototype is a one-way bridge:

```mermaid
flowchart LR
    Signal["Signal event log"] --> Bridge["signal-recall-bridge"]
    Bridge --> JSONL["memory records JSONL"]
    Bridge --> IR["Recall Graph IR"]
    IR --> Board["Recall Board import"]
    JSONL --> ACCA["ACCA corpus"]
```

Prototype files:

```text
C:\ivy\scripts\signal_recall_bridge.py
C:\ivy\memory\signal_recall_records.jsonl
C:\ivy\memory\signal_recall_projection_state.json
C:\ivy\memory\signal_recall_board.ir.json
```

Why this first:

- no Tauri UI work;
- no database migration;
- no risk to Signal push;
- no risk to Recall board editing;
- immediate visible value.

## Concrete Memory Types

### Decision

Source:

- Signal ask/reply;
- Recall selected node;
- transcript parser next step/commit note.

Board rendering:

- diamond or special decision card;
- edge from question to decision;
- links to evidence artifacts.

ACCA policy:

- high authority if replied by human;
- medium if inferred from agent transcript;
- stale if contradicted later.

### Task

Source:

- Signal action intent;
- agent todo;
- Recall checklist node.

Board rendering:

- task card with state;
- links to runs, blockers, owner.

ACCA policy:

- allowed as planning context;
- not allowed to override current user instruction.

### Evidence

Source:

- Signal artifact;
- context snapshot;
- board AI export;
- test output;
- commit.

Board rendering:

- evidence card;
- artifact hash/metadata;
- preview if safe.

ACCA policy:

- authority depends on source kind;
- test/commit evidence beats chat claims.

### Stale Assumption

Source:

- user marks stale;
- newer event contradicts older record;
- repo state changes.

Board rendering:

- warning card;
- edge to replacement record.

ACCA policy:

- excluded by default;
- may appear in route proof as rejected evidence.

## Security Model

Important rules:

1. Signal daemon still must not execute shell commands.
2. `signal-worker` remains the execution boundary.
3. Recall Board should not receive raw admin tokens by default.
4. Use scoped device/grant tokens for Recall integration.
5. Board content is private by default.
6. AI-readable export must be explicit.
7. Artifact content should be fetched only through safe media/type rules.
8. ACCA write barrier must run before memory enters the AI corpus.
9. Private absolute paths must be hashed/redacted unless explicitly promoted.
10. The phone may approve actions, but action execution remains local and policy-checked.

## How This Differs From Supermemory And Generic RAG

This is not just "save memories and search them."

Differences:

- local-first event log and visual board editing;
- phone-in-the-loop decisions;
- audit chain and context snapshots;
- graph-aware board context;
- AI-agnostic packet API;
- deterministic ACCA admission;
- write barrier before context injection;
- explicit stale/conflict handling;
- user-curated visual memory, not only automatic chat memory.

The novelty is in the combination:

> event-sourced human-agent coordination + editable visual knowledge graph + deterministic context compiler.

## Recommended Next Step

Build Phase 0 immediately: a one-way bridge from Signal event log to Recall Graph IR and ACCA memory JSONL.

First deliverable:

```text
Given a Signal message/ask/reply thread, produce:
1. a Recall Graph IR board;
2. a memory JSONL file;
3. an ACCA-compatible corpus export;
4. a short route-proof-like explanation of what was accepted, rejected, and why.
```

This would prove the architecture without risking either app.

## Open Questions

1. Should the shared memory store live inside Signal, Recall, or a third `ivy-context-core` service?
2. Should Recall Board switch subpages from localStorage to file/SQLite before integration?
3. Should Signal events store full semantic payloads, or only links to content-addressed artifacts?
4. Should ACCA context packets include board coordinates, or only semantic graph nodes/edges?
5. How should conflicting human decisions be represented visually?
6. What is the right default retention policy for artifacts and context snapshots?
7. Should phone actions be allowed to create boards, or only mark/pin/approve?
8. How should model-specific packet adapters differ for Codex, OpenCode, Qwen, DeepSeek, and Claude?

## Final Recommendation

Do not merge the apps into one monolith.

Use this structure:

- Signal remains the event/audit/phone/action kernel.
- Recall Board remains the visual knowledge editor.
- ACCA/IVY becomes the context compiler.
- A bridge service projects events into memory records and boards.

This is the cleanest route to an "ultimate AI-agnostic context and memory tracker" because it preserves each component's strongest property:

- Signal is reliable coordination.
- Recall Board is editable understanding.
- ACCA is safe context selection.

