# Alexandria Mermaid Board Human Manipulation Research

Date: 2026-05-14

## Local research notes

Looked at the existing Recall prototype and the current Mermaid board reducer before extending the UI. Useful patterns to carry over without taking the Excalidraw dependency:

- whiteboard apps keep destructive actions explicit and confirmed;
- duplicate/delete affordances are common board-level quality-of-life controls;
- graph editors need the same mutation path for humans and agents;
- selection should drive inspector edits, quick status changes, grouping, and linking;
- projected/clustered nodes should be treated as read-only unless they map to canonical IDs.

## Implemented manipulation model

The board keeps graph ops as the single mutation ABI. The human UI now emits the same ops agents use:

- `add_node` for memories, tasks, agent runs, checkpoints, notes, decisions, etc.;
- `update_node` for inspector edits and quick status changes;
- `delete_node` with browser confirmation;
- `add_edge` for relation creation;
- `update_edge` from the inspector;
- `delete_edge` with browser confirmation;
- `add_group` plus `update_node.group` for grouping selected canonical nodes;
- `/ingest` for human-confirmed write-back of selected board nodes as Alexandria `board_memory` records;
- `/proof/{route_id}` for dashboard-side route proof inspection.

## UX decisions

- Projection-only cluster nodes are read-only. Users must switch to Advanced/raw or select a canonical node before editing/deleting.
- Quick status buttons update either the selected node or selected edge.
- The add-node panel is phrased as **Add memory / neuron** so humans can create semantic memories as well as execution neurons.
- Tags are plain comma/hash/newline-separated text and stay Mermaid/JSON friendly.
- Hooks were extended for alternate frontends: `updateNode`, `deleteNode`, `updateEdge`, `deleteEdge`, `addGroup`, `fetchSelectedProof`, and `ingestSelectedToAlexandria`.
- `/forget` remains intentionally absent from the UI; destructive Alexandria memory deletion needs a stronger auth/confirmation story.

## Next manipulation ideas

- multi-select and bulk ops;
- undo/redo op stack;
- a source diff preview before applying AI ops;
- drag/drop layout hints stored as metadata while still rendering Mermaid;
- route-proof inspector with direct Alexandria proof fetch.
