# Alexandria Mermaid Board QoL Research Notes

Date: 2026-05-14

## Research inputs

Local Recall documentation/source and common board/editor patterns point to a few high-leverage quality-of-life features that do not compromise Mermaid as the canonical language:

- **Undo/redo**: board apps expect reversible local changes, especially before save.
- **Zoom/fit controls**: rendered SVGs get too large quickly; users need fit, reset, and step zoom.
- **Find/jump**: large boards need a quick way to locate a node without scanning lists.
- **Keyboard shortcuts**: save, undo/redo, duplicate, delete, and find are muscle-memory controls.
- **Copy/export current view**: projections should be easy to copy into a prompt, issue, or external frontend prototype.

## Implemented QoL set

Implemented in the web board without introducing a build step or non-Mermaid dependency:

- timestamped Rust-harness snapshots for restore points;
- optional autosave to the Rust harness after graph/source mutations;
- local undo/redo stack for graph/source mutations;
- toolbar buttons for Undo, Redo, Copy view Mermaid, Find, Zoom in/out/reset/fit;
- keyboard shortcuts: Ctrl/Cmd+S, Ctrl/Cmd+Z, Ctrl/Cmd+Shift+Z or Ctrl/Cmd+Y, Ctrl/Cmd+D, Delete/Backspace, Ctrl/Cmd+F;
- browser hook additions for alternate frontends: `undo`, `redo`, `getHistoryState`, `setZoom`, `findNode`;
- view-source copy exports the currently projected Mermaid, while normal source copy remains canonical;
- rendered Mermaid SVG can be exported for reports, visual QA, and handoff;
- focus-canvas mode hides side panels for presentation and large-board inspection;
- external op proposals can be loaded from the Rust harness queue via `GET /api/ops` and previewed before apply.

## Kept out for now

- drag/drop layout because Mermaid/ELK remains layout owner;
- minimap because the SVG projection can be added later after zoom/fit stabilizes;
- raw local file save/open because Rust harness persistence is already available.
