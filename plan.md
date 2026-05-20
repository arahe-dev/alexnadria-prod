# Alexandria Harness Plan

Status: draft implementation plan  
Target root: `C:\alexandria`  
Goal: build a shippable on-device harness that can be driven by both a human CLI and a website/frontend.

## Product Shape

Alexandria needs one local harness, not separate systems for CLI and frontend.

```text
Human CLI
        \
         -> Alexandria Harness Daemon
        /
Website / Frontend
```

The daemon is the authority. The CLI and website are clients.

The daemon owns:

- local workspace access;
- provider credentials;
- run queue and run state;
- packet attachment;
- process/terminal control;
- event stream;
- approvals;
- audit log;
- artifact capture.

The CLI owns:

- direct human operation;
- daemon lifecycle commands;
- provider/workspace setup;
- run creation and monitoring;
- scripting-friendly output.

The website owns:

- visual control;
- inspectors;
- approvals;
- timeline/event views;
- packet/proof display;
- run dashboards.

## Architecture

```text
C:\alexandria
  apps\
    cli\                  # human endpoint
    daemon\               # local harness service
    web\                  # optional local web UI later
  packages\
    core\                 # shared types, config, event schema
    providers\            # OpenRouter, OpenCode, Codex, local command adapters
    tools\                # terminal, git, filesystem, browser, GitHub adapters
    storage\              # SQLite schema and migrations
    alexandria-client\    # client for existing Alexandria hooks/MCP/core
  data\                   # local dev runtime data, gitignored
  docs\
  tests\
  plan.md
```

Recommended implementation language for the first version: Python 3.11+.

Reason: the current IVY/Alexandria services are Python/stdlib-heavy, Windows-first, and already use local HTTP services. A later Rust or Go rewrite is possible after the protocol stabilizes.

## Runtime Diagram

```text
Frontend / Website
  -> localhost HTTP + SSE/WebSocket
  -> Harness Daemon
      -> SQLite event store
      -> Alexandria core hooks
      -> provider adapters
      -> tool router / policy gate
      -> terminal process manager
      -> artifact store

Human CLI
  -> same daemon API
  -> can start daemon if not already running
```

## Core Principle

Every meaningful action becomes an event.

Examples:

- `workspace.created`
- `provider.added`
- `packet.compile_requested`
- `packet.compiled`
- `run.created`
- `run.started`
- `agent.stdout`
- `agent.stderr`
- `agent.message`
- `tool.requested`
- `tool.approved`
- `tool.denied`
- `tool.result`
- `artifact.created`
- `run.completed`
- `run.failed`
- `run.stopped`

The frontend should not infer state from scattered side effects. It should project state from the daemon's event stream.

## MVP Scope

The first milestone is a local harness that can actually run one provider safely.

Must have:

- CLI command: `alexandria harness start`
- CLI command: `alexandria status`
- CLI command: `alexandria workspace add`
- CLI command: `alexandria provider add`
- CLI command: `alexandria run create`
- CLI command: `alexandria run watch`
- Local daemon on `127.0.0.1`
- SQLite database in `C:\alexandria\data\harness.sqlite3`
- Server-sent events or WebSocket endpoint for run events
- Existing Alexandria hook integration for packet/proof compile
- One real provider adapter
- Process stdout/stderr capture
- Stop run
- Basic audit log

Out of scope for the first milestone:

- cloud sync;
- multi-user accounts;
- remote machine management;
- browser extension;
- fully autonomous ChatGPT send;
- rich graph/board editor;
- broad external tool marketplace;
- multi-agent orchestration beyond one primary run.

## CLI Design

Primary commands:

```powershell
alexandria harness start
alexandria harness stop
alexandria harness status
alexandria status

alexandria workspace add C:\ivy --name ivy
alexandria workspace list
alexandria workspace inspect ivy

alexandria provider add opencode-go
alexandria provider add openrouter
alexandria provider add codex
alexandria provider list
alexandria provider test opencode-go

alexandria packet compile --workspace ivy --task "Summarize current project state"

alexandria run create --workspace ivy --provider opencode-go --task "Review architecture risks"
alexandria run watch <run_id>
alexandria run stop <run_id>
alexandria run inspect <run_id>
alexandria run events <run_id>
```

CLI output modes:

```powershell
alexandria run inspect <run_id> --json
alexandria run events <run_id> --jsonl
```

The CLI should default to readable human output, but every command that matters needs a machine-readable mode.

## Daemon API

Local base URL:

```text
http://127.0.0.1:8795
```

Initial endpoints:

```text
GET  /health
GET  /api/bootstrap

GET  /api/workspaces
POST /api/workspaces
GET  /api/workspaces/{id}

GET  /api/providers
POST /api/providers
POST /api/providers/{id}/test

POST /api/packets/compile
GET  /api/packets/{id}
GET  /api/proofs/{route_id}

POST /api/runs
GET  /api/runs
GET  /api/runs/{id}
POST /api/runs/{id}/stop
GET  /api/runs/{id}/events
GET  /api/events/stream

GET  /api/audit
GET  /api/artifacts/{artifact_id}
```

`/api/events/stream` can be SSE first. WebSocket can come later if bidirectional streaming becomes necessary.

## Pairing Model For Website

The website cannot directly control terminal processes. It must pair with the local daemon.

Default security:

- daemon binds to `127.0.0.1` only;
- frontend origins are allowlisted;
- website gets a scoped pairing token;
- dangerous actions require explicit approval;
- credentials never leave the daemon.

Pairing flow:

```text
1. Website asks to connect local harness.
2. Daemon exposes pairing code through CLI or local browser page.
3. User approves pairing.
4. Website receives short-lived scoped token.
5. Website can create runs, watch events, and request approvals within scope.
```

## SQLite Schema

Use SQLite WAL mode for local durability.

Core tables:

```sql
workspaces(
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  root_path TEXT NOT NULL,
  status TEXT NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

providers(
  id TEXT PRIMARY KEY,
  kind TEXT NOT NULL,
  label TEXT NOT NULL,
  command_template TEXT,
  auth_ref TEXT,
  capabilities_json TEXT NOT NULL,
  status TEXT NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

runs(
  id TEXT PRIMARY KEY,
  workspace_id TEXT NOT NULL,
  provider_id TEXT NOT NULL,
  task TEXT NOT NULL,
  packet_id TEXT,
  route_id TEXT,
  cwd TEXT,
  status TEXT NOT NULL,
  permissions_json TEXT NOT NULL,
  created_at TEXT NOT NULL,
  started_at TEXT,
  completed_at TEXT
);

events(
  id TEXT PRIMARY KEY,
  run_id TEXT,
  event_type TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  created_at TEXT NOT NULL
);

packets(
  id TEXT PRIMARY KEY,
  route_id TEXT NOT NULL,
  workspace_id TEXT,
  query TEXT NOT NULL,
  target TEXT,
  request_json TEXT NOT NULL,
  response_json TEXT NOT NULL,
  model_visible_text TEXT,
  created_at TEXT NOT NULL
);

tool_calls(
  id TEXT PRIMARY KEY,
  run_id TEXT NOT NULL,
  tool_name TEXT NOT NULL,
  request_json TEXT NOT NULL,
  status TEXT NOT NULL,
  result_json TEXT,
  created_at TEXT NOT NULL,
  completed_at TEXT
);

artifacts(
  id TEXT PRIMARY KEY,
  run_id TEXT,
  kind TEXT NOT NULL,
  path TEXT NOT NULL,
  metadata_json TEXT NOT NULL,
  created_at TEXT NOT NULL
);

approvals(
  id TEXT PRIMARY KEY,
  run_id TEXT,
  action_type TEXT NOT NULL,
  request_json TEXT NOT NULL,
  status TEXT NOT NULL,
  decided_by TEXT,
  decided_at TEXT,
  created_at TEXT NOT NULL
);

audit_events(
  id TEXT PRIMARY KEY,
  actor TEXT NOT NULL,
  event_type TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  created_at TEXT NOT NULL
);
```

Provider credentials should not be stored in plaintext in these tables. Store credential references, and use OS key storage or encrypted local secret files.

## Provider Adapter Contract

Every provider adapter implements the same shape:

```text
detect() -> ProviderStatus
configure(input) -> ProviderConfig
build_command(run, packet) -> ProcessSpec
parse_stdout(line) -> ProviderEvent[]
parse_stderr(line) -> ProviderEvent[]
stop(process) -> StopResult
```

Initial provider kinds:

- `local_command`: runs a configured command template, useful for smoke tests.
- `opencode_go`: runs OpenCode Go CLI with selected model/provider.
- `openrouter`: model API adapter, initially for non-tool assistant runs.
- `codex`: CLI/OAuth adapter once command behavior is stable.
- `local_llama`: calls existing local OpenAI-compatible bridge.

Start with `local_command` and one real coding-agent provider. Do not build five incomplete adapters at once.

## Tool Router

The daemon needs a tool router separate from provider adapters.

Initial tools:

- `terminal.run`: controlled process execution;
- `terminal.stop`: stop process by run id;
- `fs.read`: workspace-scoped read;
- `fs.write`: gated workspace-scoped write;
- `git.status`;
- `git.diff`;
- `git.log`;
- `packet.compile`;
- `proof.get`;
- `artifact.write`.

Later tools:

- `github.pr.read`;
- `github.issue.read`;
- `browser.open`;
- `browser.screenshot`;
- `chatgpt.handoff`;
- `signal.notify`.

Policy rule: providers and agents may request tools, but the daemon approves, denies, or asks the user. The frontend and CLI show the approval request.

## Alexandria Core Integration

Use the existing Alexandria hook service first:

```text
GET  http://127.0.0.1:8767/health
GET  http://127.0.0.1:8767/memories
GET  http://127.0.0.1:8767/search
POST http://127.0.0.1:8767/packet
GET  http://127.0.0.1:8767/proof/{route_id}
POST http://127.0.0.1:8767/feedback
```

The harness should wrap these calls and store packet records locally.

Run creation flow:

```text
1. User creates run from CLI or website.
2. Daemon validates workspace and provider.
3. Daemon compiles Alexandria packet for the task.
4. Daemon stores packet and proof refs.
5. Daemon creates run.
6. Daemon starts provider process with task + packet.
7. Daemon streams stdout/stderr/events.
8. Daemon writes artifacts and final status.
```

## Data And Scale Plan

Do not make embeddings the source of truth.

Source of truth:

- event log;
- records;
- provenance;
- access policy;
- route proofs;
- packet history.

Indexes:

- FTS5 for exact text and lexical search;
- fielded embeddings for candidate generation;
- optional compressed semantic sidecar later.

Two-level embeddings are useful, but not enough by themselves. The scalable shape is:

```text
records/provenance/access
  -> lexical index
  -> fielded vector indexes
  -> candidate merge/dedupe
  -> D-ACCA admission
  -> packet + route proof
```

Fielded vectors should include:

- `content`: what the memory says;
- `context`: where/why it came from;
- `alias`: how users refer to it;
- `bundle`: import/session grouping.

Future scale path:

- SQLite scan vectors for hundreds to low thousands of records;
- SQLite FTS5 + cached top-k for thousands;
- LanceDB/Qdrant/pgvector/PolarKV sidecar for larger corpora;
- keep exact records and proofs in SQL/JSONL even if vectors move.

## Permissions

Permission scopes:

- read workspace;
- write workspace;
- run terminal;
- network access;
- external provider access;
- git write;
- memory read;
- memory write;
- packet export;
- destructive actions.

Default rules:

- one write-capable run per workspace;
- helper runs are read-only;
- packet compiles are immutable snapshots;
- access changes affect future packets, not already-launched packets;
- external AI packets exclude external-blocked memories by default;
- dangerous actions create approval events.

## Artifacts

Artifacts live under:

```text
C:\alexandria\data\artifacts\<run_id>\
```

Expected files:

```text
request.json
packet.json
proof.json
events.jsonl
stdout.log
stderr.log
final.md
files_changed.json
```

The daemon stores artifact metadata in SQLite and provides download/read endpoints for the frontend.

## Development Milestones

### Milestone 0: Skeleton

- Create repo layout under `C:\alexandria`.
- Add CLI entrypoint.
- Add daemon entrypoint.
- Add shared config loader.
- Add SQLite initialization.
- Add `GET /health`.
- Add `alexandria status`.

Done when:

- `alexandria harness start` starts localhost daemon.
- `alexandria status` reports daemon and Alexandria core status.

### Milestone 1: Workspaces And Providers

- Add workspace CRUD.
- Add provider registry.
- Add local command provider.
- Add provider test command.

Done when:

- `alexandria workspace add C:\ivy --name ivy` persists.
- `alexandria provider add local-command` persists.
- `alexandria provider test local-command` emits events.

### Milestone 2: Packet Compile Integration

- Add Alexandria core client.
- Add packet compile route.
- Store packets in SQLite.
- Store route id/proof reference.

Done when:

- CLI can compile a packet for a workspace task.
- The packet and route proof can be inspected later.

### Milestone 3: Run Lifecycle

- Add run create.
- Add process manager.
- Attach packet to run.
- Capture stdout/stderr.
- Write events.
- Implement run watch.
- Implement stop.

Done when:

- A local command run can execute, stream events, stop, and leave artifacts.

### Milestone 4: First Real Agent Adapter

- Add `opencode_go` or preferred first real provider.
- Support configured command template.
- Inject task and packet.
- Capture transcript.
- Store final output.

Done when:

- A real agent can be launched from CLI with an Alexandria packet attached.

### Milestone 5: Website API Readiness

- Add CORS allowlist.
- Add pairing token flow.
- Add SSE event stream.
- Add frontend-safe bootstrap endpoint.
- Add approval endpoints.

Done when:

- A website can pair with the daemon, create a run, and watch events.

### Milestone 6: External Tools

- Add git tools.
- Add workspace fs tools.
- Add GitHub read-only adapter.
- Add ChatGPT handoff renderer.

Done when:

- Tool requests are visible, policy-checked, logged, and replayable.

## Test Plan

Minimum automated tests:

- database migrations;
- event append and projection;
- workspace path validation;
- provider registry validation;
- packet compile wrapper with fixture mode;
- local command run lifecycle;
- stop run;
- artifact creation;
- SSE/event stream ordering;
- CLI JSON output stability.

Manual smoke tests:

```powershell
alexandria harness start
alexandria status
alexandria workspace add C:\ivy --name ivy
alexandria provider add local-command --command "powershell -NoProfile -Command Write-Output hello"
alexandria run create --workspace ivy --provider local-command --task "hello"
alexandria run watch <run_id>
alexandria run inspect <run_id>
```

## Open Decisions

- First real provider: `opencode-go`, Codex CLI, or local llama bridge.
- Python package manager: stdlib-only first, `uv`, or normal venv.
- Secret storage: Windows Credential Manager, encrypted JSON, or environment-only first.
- Event stream: SSE first or WebSocket first.
- Frontend pairing: local token file, CLI approval prompt, or browser callback.
- Whether `C:\alexandria` is a new repo or staged as a package inside `C:\ivy` first.

## Recommendation

Start with a CLI-first Python daemon in `C:\alexandria`.

Build the daemon API and CLI together from day one. The website should become a client of the daemon, not a replacement for it.

The first successful demo should be:

```text
1. Start daemon.
2. Register C:\ivy as a workspace.
3. Register one local/agent provider.
4. Compile Alexandria packet for a task.
5. Launch a run with that packet attached.
6. Stream run output to CLI.
7. Store events, logs, packet, proof, and final artifact.
8. Inspect the run after completion.
```

That proves the harness spine. Everything else can become adapters.
