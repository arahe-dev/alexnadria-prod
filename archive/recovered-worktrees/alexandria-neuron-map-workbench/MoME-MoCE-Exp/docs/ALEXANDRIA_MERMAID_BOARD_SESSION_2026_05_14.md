# Alexandria Mermaid Board Session Log

Date: 2026-05-14
Working window: started around 14:08 IST, continued through the requested long-form build/test loop.

## Commit chain

- `c901a2c` Add Alexandria Mermaid control board
- `b9d9938` Add Mermaid board projection modes
- `cdd96ef` Add human manipulation controls to Mermaid board
- `78cd394` Add Mermaid board QoL controls
- `341d74d` Add graph ops preview diff
- `900e198` Add Alexandria proof and ingest actions
- `f92f8d3` Expose external ops queue in board harness
- `cbb9d6e` Add focus projection mode
- `e77572e` Add board settings controls
- `cb08334` Add optional autosave for board changes
- `cd7d46c` Add board snapshot restore points
- `bc3b872` Add SVG export for board views
- `fa16d08` Add selection neighbor inspector
- `cfe23b4` Add focus canvas mode
- `07e0a2e` Add recent Alexandria memory loader
- `5cfe75c` Constrain AI proxy to loopback

## Feature summary

### Multiple board views

Canonical state remains the full Mermaid/BoardDocument graph. Views are derived projections:

- `advanced` / `raw`
- `simplified` / `clustered`
- `packets`
- `agent_runs`
- `stale_conflict`
- `focus` / `selection`

Frontend hook surface now includes `getViewModes`, `getViewMode`, `setViewMode`, `projectDocument`, `getViewDocument`, and `getViewMermaidSource`.

### Human manipulation

Humans can now use UI controls for:

- board rename and Mermaid direction;
- add memory/neuron nodes with type/status/summary/tags/group;
- edit selected canonical nodes and edges;
- duplicate selected canonical nodes;
- delete selected canonical nodes/edges with confirmation;
- quick status changes;
- group selected nodes;
- inspect and jump to visible neighbors.

Projection-only cluster nodes remain read-only.

### Alexandria tools

- Load recent memories from `/memories`.
- Search and import memories.
- Generate briefing + route-proof nodes via `/packet`.
- Fetch proof summaries via `/proof/{route_id}`.
- Human-confirmed ingest of selected canonical nodes via `/ingest` as `board_memory`.
- No `/forget` UI was exposed.

### Agent / ops flow

- DeepSeek v4 Flash remains board-side through the Rust harness proxy.
- The browser never sees API keys/tokens.
- The Rust harness now refuses non-loopback AI proxy URLs before attaching a bearer token.
- Ops can be previewed as node/edge diffs before Apply.
- External agents can append to `POST /api/ops`; humans can load the queue through `GET /api/ops` and preview/apply.

### QoL

- Undo/redo.
- Optional autosave.
- Harness snapshots with save/list/load.
- Node find.
- Projected Mermaid copy.
- Rendered SVG export.
- Zoom out/in/reset/fit.
- Focus-canvas mode.
- Keyboard shortcuts.

## Verification performed

Repeatedly ran:

```text
node --check alexandria_mermaid_board/app.js
node --test alexandria_mermaid_board/tests/board-model.test.mjs
cargo check --manifest-path rust/mermaid_board_harness/Cargo.toml
curl http://127.0.0.1:8791/api/health
curl http://127.0.0.1:8791/api/ops
curl http://127.0.0.1:8791/api/snapshots
curl http://127.0.0.1:8791/api/ai/health
```

Visual screenshots captured:

- `C:\Users\arahe\AppData\Local\Temp\alexandria_board_full_after_qol.png`
- `C:\Users\arahe\AppData\Local\Temp\alexandria_board_latest.png`

## Known non-board dirty files left untouched

These pre-existing/unrelated files were not committed or reverted:

```text
M scripts/d_acca_dogfood_service.py
M tests/test_d_acca_dogfood_service.py
?? alexandria-neuron-map.cmd
?? alexandria_neuron_map/
?? scripts/run_alexandria_neuron_map.ps1
```
