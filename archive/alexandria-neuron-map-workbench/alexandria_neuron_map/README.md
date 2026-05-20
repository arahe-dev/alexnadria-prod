# Alexandria Neuron Map

No-build temporary workbench for proving Alexandria's neuron-map workflow before porting the UX into the real frontend.

The app projects existing Alexandria memories into typed graph nodes and keeps graph-only state in the hook service under `C:\ivy-data\alexandria\engine\graph`.
Browser `localStorage` is only a fallback/cache for portable layout and edge edits.
It does not expose destructive forget. Durable data still comes from the D-ACCA hook service under `C:\ivy-data\alexandria`.

## Run

From `MoME-MoCE-Exp`:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_alexandria_neuron_map.ps1
```

Open:

```text
http://127.0.0.1:8789/alexandria_neuron_map/index.html?api=http://127.0.0.1:8767
```

## Portable Hook Surface

The browser exposes:

```js
window.AlexandriaNeuronMapHooks
```

Current hook version:

```text
alexandria.neuron_map.temp_hooks.v0.1
```

Useful methods:

- `refreshAll()`
- `classifyInbox()`
- `admitCandidate()`
- `generateBriefing()`
- `prepareAgentPrompt()`
- `linkSelected()`
- `unlinkSelected()`
- `selectNeighbors()`
- `focusSelection()`
- `saveLayout()`
- `createProject()`
- `startAgentRun()`
- `updateLatestAgentRun(status)`
- `createCheckpoint()`
- `generateResumePacket()`
- `submitFeedback()`
- `exportGraph()`
- `importManualEdges(edges)`
- `setApiBase(url)`

Backend adapter methods live in `hooks.js` and map directly to the existing D-ACCA hook API:

- `GET /health`
- `GET /hooks`
- `GET /memories`
- `GET /search`
- `POST /ingest`
- `POST /packet`
- `GET /proof/{route_id}`
- `GET /graph?project=alexandria`
- `POST /feedback`
- `POST /graph/update`

`POST /forget` is intentionally not used.
