# Alexandria Mermaid Control Board Plan

Date: 2026-05-14

## Product Goal

Build a from-scratch, no-Excalidraw, Mermaid-native control board that can be manipulated by both humans and agents, and can plug into Alexandria as a visual context-admission cockpit.

The board should feel like an editable project control surface, but the durable language should be text-first and source-control-friendly.

## Core Decisions

1. **Mermaid is the board language.**
   - Human-readable source is first class.
   - Flowchart/subgraph/class/click features are used directly.
   - Mermaid comments carry Alexandria metadata that Mermaid ignores.

2. **Graph ops are the mutation ABI.**
   - Agents should submit operations like `add_node`, `update_node`, `add_edge`, `delete_edge`.
   - Humans can use controls or edit Mermaid source directly.
   - Both paths go through the same reducer.

3. **No Excalidraw dependency.**
   - Rendering is Mermaid SVG.
   - The board does not use Excalidraw scene JSON, bindings, or parser assumptions.

4. **Rust harness is deliberately thin.**
   - Serve static files.
   - Persist Mermaid source + document JSON.
   - Append event/op logs.
   - Keep frontend replaceable through `/api/board` and `/api/ops`.

5. **Alexandria remains the authority layer.**
   - Search imports memories as nodes.
   - Packet generation creates briefing + route-proof nodes.
   - Source IDs, route IDs, authority, staleness, and status live in metadata.

## Architecture

```text
Mermaid source
  -> metadata parser
  -> BoardDocument
  -> graph-op reducer
  -> Mermaid serializer
  -> Mermaid SVG renderer

Rust harness
  -> GET/POST /api/board
  -> GET/POST /api/events
  -> GET/POST /api/ops
  -> GET/POST /api/snapshots

Alexandria hooks
  -> /search
  -> /packet
  -> /proof/{route_id} later
```

## Mermaid Source Shape

```mermaid
%%{init: {"theme":"base","securityLevel":"loose"}}%%
%% alexandria:metadata
%% { "schema": "alexandria-mermaid-board-v0", "nodes": [], "edges": [] }
%% /alexandria:metadata
flowchart LR
  subgraph context["Context"]
    memory_a["Memory A"]
  end
  memory_a -->|grounds| briefing_a
```

## Stable Hooks

Browser hook:

```js
window.AlexandriaMermaidBoardHooks
```

Backend hooks:

```text
GET  /api/health
GET  /api/board
POST /api/board
GET  /api/events
POST /api/events
GET  /api/ops
POST /api/ops
GET  /api/snapshots
POST /api/snapshots
```

## Current MVP Built

- Static no-build frontend in `alexandria_mermaid_board/`.
- Rust harness in `rust/mermaid_board_harness/`.
- Mermaid source editor.
- Mermaid SVG render.
- Inspector for selected nodes.
- Human node/edge add controls.
- Agent ops JSON patch panel.
- Alexandria search import.
- Alexandria packet/briefing node generation.
- Browser hooks for agent control.
- Projection modes: advanced/raw, simplified/clustered, packets, agent runs, stale/conflict, focus selection.
- Stable projection hooks for alternate frontends: get/set view mode, project document, view Mermaid source.
- Human manipulation tools: rename board/set direction, inspect/jump neighbors, add memories/neurons with metadata, edit nodes/edges, duplicate, delete with confirmation, quick status, group selected.
- Alexandria tools: load recent memories, fetch selected route proof, and ingest selected canonical board node as a human-confirmed `board_memory` through `/ingest`; no forget UI exposed.
- QoL tools: harness snapshots, optional autosave, undo/redo, node find, projected Mermaid copy, SVG export, focus-canvas mode, SVG zoom/reset/fit, keyboard shortcuts, ops diff preview, external ops queue loading.
- Board-side AI panel that uses DeepSeek v4 Flash through a narrow Rust proxy.
- AI proposals return JSON graph ops and are staged for human apply/reject.
- Tests for parser/serializer/reducer.
- Visual screenshot proof via Playwright.

## Next Iteration To Reach Full Excalidraw-Class Feel

1. Add minimap and richer graph viewport controls.
2. Add full source diff view for DeepSeek/agent patch proposals.
3. Add multi-select bulk ops.
4. Add more Mermaid diagram modes: sequence, timeline, mindmap, quadrant, architecture/block as alternate projections.
6. Add route-proof inspector that fetches `/proof/{route_id}`.
7. Add selection sets and multi-node briefing.
8. Add human confirmation policies for destructive ops.
9. Add local packaged desktop wrapper only after the web harness is stable.
