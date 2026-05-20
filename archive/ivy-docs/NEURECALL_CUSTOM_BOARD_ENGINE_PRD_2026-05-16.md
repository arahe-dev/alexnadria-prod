# NeuRecall PRD: Lightweight Context Board and Custom Engine

Date: 2026-05-16
Status: Draft
Owner: IVY / Alexandria local systems lab
Related context: Alexandria route `route_1778927318207_747c3dd7bd`; admitted memory `uploaded_pasted_text_file_b2e093f608aa`

## Summary

NeuRecall is a local-first context board for humans and AI agents. It lets a human visually arrange ideas, memories, files, GitHub history, route proofs, and agent work into a structured board. It also lets AI agents read and update that same board through deterministic tools.

The product should feel like a calm Excalidraw-style smart board, but the internal model should behave like Alexandria: structured records, route proofs, append-only events, explicit provenance, and compact context admission.

The central technical decision is to build a custom lightweight board engine instead of using tldraw, Excalidraw, React Flow, or any canvas library as the source of truth.

## Problem

Current AI memory and second-brain tools tend to split into two weak categories:

1. Text retrieval systems that find related notes but do not provide a navigable, human-readable working surface.
2. Visual whiteboards that feel good for humans but store semantic state as drawing objects, making them hard for agents to inspect, trust, and update safely.

NeuRecall should close that gap. The board must be understandable and editable by humans, but also structured enough for agents to operate on safely.

## Product Thesis

The board is not a drawing. The board is a visual projection of a context graph.

NeuRecall should maintain a small deterministic graph backend that stores nodes, edges, groups, layouts, memory references, route references, and event history. Any visual renderer, including SVG, canvas, tldraw, or a future native UI, should be an adapter over that graph.

## Goals

- Provide a lightweight local board for Alexandria memories, D-ACCA packets, route proofs, GitHub imports, and human-created ideas.
- Let humans and AI agents mutate the board through the same validated command path.
- Keep storage compatible with the Alexandria helper-lazy / D-ACCA style: JSONL records, materialized state, route artifacts, and proofable updates.
- Make the first version fast, local, inspectable, and small.
- Preserve a clean separation between raw storage, memory recall, context admission, board visualization, and agent-permitted action.
- Support an open-source SDK path once the core model stabilizes.

## Non-Goals

- Do not build a heavy collaborative whiteboard platform in v0.
- Do not make tldraw, Excalidraw, React Flow, or any UI package the canonical board engine.
- Do not add Postgres, a vector database, or a sync server for the MVP.
- Do not store core semantic state only inside a renderer snapshot.
- Do not let AI agents write arbitrary board JSON directly.
- Do not make the first product noisy, metric-heavy, or dashboard-like.

## Target Users

- The builder using Alexandria and IVY locally.
- AI agents that need a structured visual workspace.
- Developers using local memory, MCP tools, and GitHub history.
- Future open-source users who want a minimal AI-readable board over their own local context corpus.

## Core Use Cases

### Human to Board

A human can create, move, tag, group, connect, collapse, and filter nodes. The interaction should feel close to a simple whiteboard, but every meaningful action becomes a structured board operation.

Example:

```json
{
  "op": "connect",
  "from": "node_neurecall_engine",
  "to": "node_alexandria_routes",
  "relation": "uses_proof_artifacts"
}
```

### AI to Board

An AI agent can inspect the current board and propose deterministic operations such as creating nodes, connecting existing memories, grouping selected work, or laying out a subspace.

The AI does not draw pixels. It calls board tools.

Example:

```json
{
  "op": "create_node",
  "kind": "idea",
  "label": "Custom board reducer",
  "tags": ["neurecall", "engine", "mvp"]
}
```

### Alexandria Memory to Board

A user can search or route through Alexandria, then attach selected memory IDs to board nodes without copying entire memory text into the board.

Example:

```json
{
  "op": "attach_memory",
  "node_id": "node_recall_sketch_notes",
  "memory_id": "uploaded_pasted_text_file_b2e093f608aa",
  "route_id": "route_1778927318207_747c3dd7bd"
}
```

### Packet to Board

A D-ACCA or helper-lazy packet can be expanded into a board view:

- query node;
- admitted evidence nodes;
- supporting or rejected evidence if explicitly requested;
- route proof node;
- feedback status;
- next-action node.

### GitHub to Board

A GitHub repository import can create nodes for repositories, branches, PRs, commits, files, and hot paths. The first version should summarize and graph imported metadata; it should not attempt to replace GitHub.

## Product Principles

- Simple first, advanced second.
- The board must be readable by humans and addressable by agents.
- Provenance is part of the object model, not a sidebar afterthought.
- Visual state is useful, but semantic state is canonical.
- Every AI mutation should be inspectable, reversible, and attributable.
- Renderer independence is a product feature.

## Proposed Architecture

```text
Alexandria D-ACCA engine
  dataset/corpus/corpus_items.jsonl
  routes/route_*.json
  feedback.jsonl
  imports.jsonl
        |
        v
NeuRecall board engine
  graph/graph_events.jsonl
  graph/graph_state.json
  graph/layouts.json
        |
        +--> local HTTP hooks
        +--> MCP tools
        +--> SVG renderer
        +--> optional tldraw adapter later
```

## Storage Layout

Use the existing Alexandria runtime root:

```text
C:\ivy-data\alexandria\engine\
  dataset\corpus\corpus_items.jsonl
  routes\route_*.json
  feedback.jsonl
  imports.jsonl
  graph\
    graph_events.jsonl
    graph_state.json
    layouts.json
    board_views.jsonl
```

`graph_events.jsonl` is the source of truth for board mutations.

`graph_state.json` is the materialized current board state.

`layouts.json` stores positions and view presets.

`board_views.jsonl` stores named views, filters, or snapshots.

## Custom Board Engine

The custom engine should be a small deterministic graph command engine, initially written in Python stdlib to match the Alexandria services.

Suggested module:

```text
scripts/neurecall_board_service.py
```

Core functions:

```text
validate_op(op, state) -> validation_result
apply_op(state, op) -> new_state
append_event(op, result) -> event_id
materialize_state(events) -> graph_state
layout_state(state, scope, mode) -> layout_patch
build_view(state, filters) -> board_view
expand_from_packet(packet, proof) -> board_ops
```

The engine should be deterministic: the same event log should produce the same state, except for explicit layout operations that write stable coordinates.

## Board Data Model

### Node

```json
{
  "id": "node_neurecall_engine",
  "kind": "idea",
  "label": "NeuRecall custom board engine",
  "summary": "Deterministic graph reducer over Alexandria-style JSONL storage.",
  "tags": ["neurecall", "engine"],
  "refs": [
    {
      "type": "memory",
      "id": "uploaded_pasted_text_file_b2e093f608aa"
    }
  ],
  "provenance": {
    "created_by": "human",
    "created_at": "2026-05-16T00:00:00Z"
  }
}
```

### Edge

```json
{
  "id": "edge_engine_uses_routes",
  "from": "node_neurecall_engine",
  "to": "node_d_acca_routes",
  "relation": "uses",
  "label": "uses route proofs",
  "tags": ["architecture"]
}
```

### Group / Subspace

```json
{
  "id": "subspace_mvp",
  "label": "MVP",
  "node_ids": ["node_neurecall_engine", "node_svg_renderer"],
  "collapsed": false
}
```

### Layout

```json
{
  "node_neurecall_engine": { "x": 320, "y": 180 },
  "node_d_acca_routes": { "x": 720, "y": 180 }
}
```

## Board Operations

Initial operation set:

```text
create_node
update_node
delete_node
connect
disconnect
move_node
group_nodes
ungroup_nodes
collapse_subspace
expand_subspace
tag_node
untag_node
attach_memory
attach_route
create_view
set_view_filter
layout
import_github_summary
```

Deletion should be soft by default. Destructive deletion can be a later explicit maintenance operation.

## HTTP Hook Contract

Add a small hook surface beside the existing D-ACCA service:

```text
GET  /board/health
GET  /board?project=alexandria
POST /board/update
POST /board/from-packet
POST /board/layout
GET  /board/event/{event_id}
GET  /board/view/{view_id}
```

`/board/update` accepts one or more board operations and returns:

```json
{
  "ok": true,
  "event_ids": ["board_event_..."],
  "state_version": 42,
  "warnings": [],
  "board": {}
}
```

## MCP Tools

Expose MCP tools only after the HTTP contract is stable:

```text
neurecall_get_board
neurecall_update_board
neurecall_attach_memory
neurecall_expand_from_query
neurecall_layout
neurecall_get_event
```

The MCP layer should enforce allowed operations, argument schemas, and safety constraints. Agents should not receive raw secrets, private paths, or full memory text unless a route packet admits it.

## Renderer Strategy

### v0 Renderer

Use a lightweight HTML/SVG renderer:

- boxes;
- arrows;
- groups;
- labels;
- pan and zoom;
- drag to move;
- click to select;
- tag filters;
- detail levels.

This keeps the board engine honest and avoids prematurely inheriting a heavy editor data model.

### Optional tldraw Adapter

tldraw can be considered later as a premium human interaction layer. If used, it must be an adapter:

```text
graph_state.json -> tldraw shapes
tldraw edits -> NeuRecall board ops
```

No semantic state should live only in a tldraw snapshot.

## AI Interaction Model

Agents interact with the board by calling deterministic tools:

```text
inspect board
select relevant nodes
ask Alexandria for context packet
propose board ops
validate board ops
apply board ops
return event ids and summary
```

AI should be allowed to suggest and apply low-risk structural edits, such as adding nodes and edges. Higher-risk operations, such as deletion, bulk rewrites, or private context exposure, should require explicit confirmation.

## UX Requirements

- The first screen is the board, not a landing page.
- The UI should be calm, local, and fast.
- Controls should be minimal: select, node, connect, group, filter, search, ask AI.
- Detail should be progressive:
  - collapsed node;
  - preview;
  - expanded card;
  - route/proof panel;
  - raw record only on demand.
- Tags and filtering should be first-class.
- The system should support keyboard shortcuts for common operations.
- The board should never become a raw memory browser by default.

## MVP Scope

### MVP 0: Headless Engine

- Define board event schema.
- Define board state schema.
- Implement event append and materialization.
- Implement core operations.
- Add tests for deterministic replay.

### MVP 1: Local Board Hooks

- Add HTTP endpoints.
- Return board view JSON.
- Add route and memory refs.
- Add simple layout command.

### MVP 2: Lightweight UI

- Render board state as SVG.
- Support drag, connect, select, tags, filters, collapse, and expand.
- Call `/board/update` for every meaningful edit.

### MVP 3: AI Board Tools

- Add MCP wrapper.
- Let agents inspect board and apply validated board ops.
- Add route proof references for AI-originated board changes.

### MVP 4: Importers

- GitHub repo summary import.
- Mermaid import/export.
- Alexandria packet-to-board expansion.

## Success Metrics

- A user can create and manipulate a useful board without reading raw JSON.
- An AI agent can add and connect nodes without corrupting board state.
- Every meaningful board change has an event ID and provenance.
- A board can be rebuilt exactly from `graph_events.jsonl`.
- Alexandria memory and route references remain compact; the board does not duplicate the corpus.
- The first UI stays fast with hundreds of nodes.
- The engine remains usable without the frontend.

## Risks

### Risk: Building too much UI too early

Mitigation: Build the headless reducer and JSON view first. Treat rendering as replaceable.

### Risk: Renderer data model takes over

Mitigation: Never make tldraw, SVG, or any UI snapshot canonical.

### Risk: Board becomes a messy memory browser

Mitigation: Use views, subspaces, filters, and packet-driven expansion. Default to context that matters for the next action.

### Risk: AI writes unsafe or confusing changes

Mitigation: Validate every operation, keep event provenance, and require confirmation for destructive edits.

### Risk: Layout becomes nondeterministic

Mitigation: Store explicit layout events. Use simple deterministic layout modes first.

## Open Questions

- Should the board engine live inside the Alexandria service or as a sibling service?
- Should graph events become first-class Alexandria corpus records or remain separate graph artifacts?
- What is the minimum GitHub import that feels useful without becoming a repo analytics product?
- Which operations should agents be able to apply without confirmation?
- Should board views be model-visible, user-visible, or both?
- Should route proof nodes be visible by default or hidden behind an inspection panel?

## Recommendation

Build NeuRecall around a custom board engine:

```text
append-only graph_events.jsonl
+ deterministic reducer
+ materialized graph_state.json
+ simple layout
+ Alexandria memory and route refs
+ HTTP/MCP hooks
+ lightweight SVG renderer
```

This is the best fit because it matches the Alexandria helper-lazy / D-ACCA backend style while preserving the option to add a richer renderer later.

The product should feel like a simple board, but internally it should remain a proofable context graph.
