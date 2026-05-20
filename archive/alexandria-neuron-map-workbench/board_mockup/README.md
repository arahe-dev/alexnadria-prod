# Alexandria Board Mockup

Pure frontend functional mockup of the Kimi design packet — no backend, no harness.

## Run

```bash
# Any of these work:
python -m http.server 8080 --directory .
npx serve .
# Or just open index.html directly in a browser
```

## What's implemented

- **10 real Alexandria memories** as sample data (product thesis, current state, PolarKV, design packet, eval methodology, dashboard UX, workbench build, Mermaid board, agent executor risk, ChatGPT synthesis)
- **Canvas layout** with 3 cluster areas (Project Direction, Design & Product, Implementation)
- **Mouse-first interactions**: drag cards, zoom (ctrl+wheel / slider), pan (wheel / shift+drag / touch), lasso select
- **Detail levels**: Overview → Cluster → Node → Evidence (via dropdown)
- **Left rail**: Boards, Views (filter by cluster), Inbox, Agent Proposals
- **Right inspector**: Full provenance, text, tags, links when a card is selected
- **Bottom drawer**: Pending patches (accept/edit/reject), history, version diff
- **Floating toolbar**: Select, Hand, Add Card, Connect, Area, Summarize, Agent
- **Keyboard shortcuts**: V select, H hand, A add, C connect, G area, Escape deselect, Delete remove
- **Touch**: two-finger zoom, one-finger pan

## Design packet alignment

| Requirement | Status |
|---|---|
| First-look explainability (3s) | ✓ Board title, clusters, status visible |
| Mouse-first | ✓ All interactions via mouse/touch |
| Detail adjustability | ✓ 4 zoom levels |
| Human/agent co-control | ✓ Agent patch queue scaffolded |
| Excalidraw-like manipulation | ✓ Drag, select, lasso, connect |
| Apple-like feel | ✓ Minimal, whitespace, subtle depth |
| Progressive disclosure | ✓ Cards show title/gist/chips; evidence shows full provenance |
| Inspector with provenance | ✓ Right panel shows agent, date, source, text, tags, links |
| Non-goals respected | ✓ No Mermaid primary, no React Flow hairball, no metrics overload |

## What's mocked / not real

- No actual backend — all data is in-memory sample data
- Connect tool draws edges but they're not persisted across reload
- Add Card / Area tools are UI-ready but don't create real nodes yet
- Agent patches are hardcoded sample proposals
- No real agent executor (design packet says avoid this in MVP)
- No actual Alexandria MCP calls
