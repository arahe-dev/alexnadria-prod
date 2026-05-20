# Alexandria Mermaid Control Board

From-scratch, no-Excalidraw control board for Alexandria.

Mermaid is the human/agent-facing language. The board stores an Alexandria metadata block inside Mermaid comments, renders a Mermaid SVG, and exposes graph-operation hooks so humans and agents mutate the same state.

## Design

```text
Mermaid source with embedded Alexandria metadata
  <-> typed BoardDocument
  <-> graph ops reducer
  <-> Mermaid renderer / human UI
  <-> Rust harness persistence API
  <-> Alexandria D-ACCA hooks
```

This deliberately avoids Excalidraw. Mermaid source is the canonical interchange language for the board; JSON graph ops are the stable mutation ABI.

## Run

From `MoME-MoCE-Exp`:

```powershell
cargo run --manifest-path .\rust\mermaid_board_harness\Cargo.toml -- serve `
  --static-dir .\alexandria_mermaid_board `
  --data-dir C:\ivy-data\alexandria\mermaid-board `
  --host 127.0.0.1 `
  --port 8791
```

Open:

```text
http://127.0.0.1:8791/index.html?api=http://127.0.0.1:8767
```

## Board-Side AI Agent

The UI includes an **AI + agent ops** panel. It asks the board's Rust harness to call a narrow local proxy for `deepseek-v4-flash` through the existing OpenCode Go Responses-compatible endpoint.

Security boundary:

- the browser owns the board prompt/ops workflow;
- the Rust harness only keeps the bearer token server-side and forwards to a loopback-only model proxy;
- the model can only propose JSON graph ops;
- ops are loaded into the patch editor and require explicit Apply.

Defaults:

```text
AI base URL: http://127.0.0.1:14531/v1
Model: deepseek-v4-flash
Token source: OPENCODE_GO_PROXY_KEY or ~/.codex/tmp/opencode-go-proxy.token
```

Start the OpenCode Go proxy if needed:

```powershell
C:\Users\arahe\bin\codex-go.cmd proxy start --model deepseek-v4-flash --json
```

Harness AI endpoints:

| method | path | role |
|---|---|---|
| `GET` | `/api/ai/health` | show model/proxy/token status without exposing secrets |
| `POST` | `/api/ai/ops` | ask DeepSeek to return `{ rationale, ops }` for the current board |

## Projection / View Modes

The board now keeps one canonical `BoardDocument` and derives non-destructive projections for visual steering:

| mode | role |
|---|---|
| `advanced` / `raw` | full canonical Mermaid board |
| `simplified` / `clustered` | board-side clusters from groups, tags, types, and source families |
| `packets` | briefings, route proofs, route-linked memories, and support edges |
| `agent_runs` | tasks, decisions, agent runs, checkpoints, repos, and execution context |
| `stale_conflict` | stale, rejected, blocked, superseded, and risk-linked context |
| `focus` / `selection` | selected item plus one-hop neighborhood |

Projection is client-side and reversible: the source editor and save API still operate on the canonical board.

## Human Manipulation Tools

Human controls emit the same graph ops used by agents:

- rename the board and switch Mermaid direction/layout flow;
- add memories / neurons with type, status, summary, tags, and group;
- inspect selected node/edge neighbors and jump across visible incident links;
- edit selected canonical nodes and edges from the inspector;
- duplicate canonical nodes;
- delete canonical nodes/edges with confirmation;
- quick-set selected status: active, running, blocked, done, stale;
- group selected canonical nodes.

Projection-only cluster nodes are intentionally read-only; switch to Advanced/raw to edit the canonical items.

## Alexandria Write / Proof Tools

The Alexandria panel includes human-triggered local calls:

- `Recent` loads the newest `/memories` records into the import list.
- `Fetch proof` loads `/proof/{route_id}` for a selected route/briefing node or route id in the briefing box.
- `Ingest selected` writes the selected canonical node label/summary back to Alexandria via `/ingest` as a `board_memory` record after confirmation, then links the node to the returned `source_id`.

No `/forget` action is exposed in the board UI.

## Quality-of-Life Controls

- Timestamped snapshots in the Rust harness, with list/load controls.
- Optional autosave to the Rust harness after graph/source mutations.
- Local undo/redo for graph and source mutations.
- Find/jump to nodes in the current view.
- Copy the current projected Mermaid view and export the rendered SVG.
- Zoom out/in/reset/fit for large SVG boards.
- Focus-canvas mode for presentation/large-board inspection.
- Keyboard shortcuts: Ctrl/Cmd+S save, Ctrl/Cmd+F find, Ctrl/Cmd+Z undo, Ctrl/Cmd+Shift+Z or Ctrl/Cmd+Y redo, Ctrl/Cmd+D duplicate, Ctrl/Cmd+B focus canvas, Escape exits focus, Delete/Backspace delete.
- Agent/human ops preview shows node/edge diff before Apply.
- Load queued external ops from the Rust harness for human review.

## Stable Browser Hooks

The page exposes:

```js
window.AlexandriaMermaidBoardHooks
```

Current hook version:

```text
alexandria.mermaid_control_board.hooks.v0.1
```

Methods:

- `getViewModes()`
- `getViewMode()`
- `setViewMode(mode)`
- `projectDocument(document, mode, options)`
- `getDocument()`
- `getViewDocument(mode)`
- `getMermaidSource()`
- `getViewMermaidSource(mode)`
- `setMermaidSource(source)`
- `loadQueuedOps()`
- `previewOps(ops)`
- `applyOps(ops, actor)`
- `updateBoard(patch)`
- `addNode(node)`
- `updateNode(id, patch)`
- `deleteNode(id)`
- `addEdge(edge)`
- `updateEdge(id, patch)`
- `deleteEdge(id)`
- `addGroup(group)`
- `undo()` / `redo()` / `getHistoryState()`
- `setZoom(zoom)`
- `setCanvasFocus(enabled)`
- `getRenderedSvg()` / `exportRenderedSvg()`
- `findNode(query)`
- `selectNode(id)`
- `selectEdge(id)`
- `searchAlexandria(query)`
- `loadRecentMemories()`
- `fetchSelectedProof()`
- `ingestSelectedToAlexandria()`
- `importMemories(memories)`
- `generateBriefing()`
- `checkAiHealth()`
- `proposeAiOps()`
- `saveToBackend()`
- `saveSnapshot()` / `loadSnapshots()` / `loadSelectedSnapshot()`
- `loadFromBackend()`
- `renderNow()`

## Backend Hooks

The Rust harness exposes:

| method | path | role |
|---|---|---|
| `GET` | `/api/health` | service status |
| `GET` | `/api/board` | load persisted Mermaid source/document |
| `POST` | `/api/board` | save Mermaid source/document |
| `GET` | `/api/events` | read event log |
| `POST` | `/api/events` | append event |
| `GET` | `/api/ops` | read recent external op proposals |
| `POST` | `/api/ops` | append external op proposal |
| `GET` | `/api/snapshots` | list recent board snapshots |
| `POST` | `/api/snapshots` | save timestamped board snapshot |
| `GET` | `/api/ai/health` | local DeepSeek proxy status |
| `POST` | `/api/ai/ops` | DeepSeek graph-op proposal |

## Graph Ops ABI

```json
{
  "actor": "agent",
  "ops": [
    {
      "op": "add_node",
      "node": {
        "id": "route_proof_cockpit",
        "label": "Route proof cockpit",
        "type": "route_proof",
        "status": "proposed"
      }
    },
    {
      "op": "add_edge",
      "edge": {
        "from": "alexandria_engine",
        "to": "route_proof_cockpit",
        "relation": "proves",
        "label": "explains admission"
      }
    }
  ]
}
```

Supported node types:

```text
memory, briefing, route_proof, task, agent_run, checkpoint, repo, decision, note, source
```

Supported edge relations:

```text
related_to, supports, blocks, depends_on, grounds, produces, proves, supersedes, contains, next
```

## Mermaid Metadata Block

The source contains a machine-readable block ignored by Mermaid:

```mermaid
%% alexandria:metadata
%% { "schema": "alexandria-mermaid-board-v0", "nodes": [], "edges": [] }
%% /alexandria:metadata
flowchart LR
  a["A"] -->|supports| b["B"]
```

Humans can edit Mermaid directly. Agents should prefer graph ops unless making a reviewed source patch.

## Alexandria Fit

- Search memories into graph nodes.
- Generate D-ACCA packet/route-proof nodes from selected context.
- Keep agent runs as staged graph records, not real execution.
- Preserve route IDs, source IDs, authority, staleness, and status in metadata.
- Alternate frontends can use either `/api/board` or the graph ops ABI.
