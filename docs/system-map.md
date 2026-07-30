# Alexandria CLI Harness — System Map

**Status:** active v0 plan-v2 CLI MVP implementation  
**Stack:** Python 3.11, stdlib only (zero runtime dependencies)  
**Last verified:** 2026-05-25

---

## 1. Product Boundary

Alexandria is **not a coding agent**. It is the **context admission and handoff control layer**.

```
memory/source → candidates → admission → briefing → route proof → handoff/run → post-run capture → durable memory/checkpoint
```

Alexandria prepares context, explains why context was admitted, tracks state, and schedules specialist tools (Codex, OpenCode, Pi, ChatGPT, or local commands). Specialist tools own their own coding loops.

**Confirmed behavior (v0):**
- Local daemon on `127.0.0.1:8795`
- SQLite persistence under `data/` (16 tables, schema v4)
- Chat sessions with `/brief`, `/handoff`, `/schedule`, `/runs`, `/tools`, `/status`
- Deterministic local micro provider + configurable OpenAI-compatible provider
- Packet-grounded `@micro` / `@reviewer` model turns calling Alexandria `/packet` before the model call
- Daemon-executed read-only Alexandria model tools: `alexandria_status`, `alexandria_search_memories`, `alexandria_list_memories`, `alexandria_pick_memories`, `alexandria_get_proof`
- Alexandria `/packet` briefing renderer (admitted/supporting/rejected context boundaries)
- Local and ChatGPT handoff records
- Structured specialist runs (`local-command`, `codex_go`, `opencode_go`, `pi`, `codex`)
- Approval-gated specialist scheduling and interrupted-run recovery with `mark_failed` policy
- SSE event streaming, audit events, run artifacts
- Session modes (`chat`/`brief`/`build`) gating specialist initiation
- Launcher secret audit

---

## 2. Repository Layout

```
C:\alexandria/
├── alexandria.cmd / .ps1        # Launcher scripts
├── pyproject.toml               # Package: alexandria-harness v0.1.0, entry=alexandria_harness.cli:main
├── README.md                    # Quick-start guide
├── IMPLEMENTATION_SPEC.md       # Stack-gate decision and v0 scope
├── CLI_SURFACE_AND_AGENT_TOOLS.md  # UX/tooling reference, command catalog, session modes
├── PRE_FRONTEND_PRODUCTION_PLAN.md # Pre-frontend production plan
├── plan.md / plan-v2.md         # Historical plans
├── ARCHIVE_MANIFEST.md          # Manifest for archive/ contents
├── src/alexandria_harness/      # Core Python package (13 files, 5859 lines)
│   ├── __init__.py              # __version__ = "0.1.0"
│   ├── __main__.py              # Entry: from .cli import main
│   ├── cli.py                   # Argument parser, CLI commands, interactive REPL/TUI (1027 lines)
│   ├── server.py                # HTTP daemon, HarnessApp business logic, SSE (2573 lines)
│   ├── client.py                # HarnessClient HTTP wrapper for daemon API (206 lines)
│   ├── db.py                    # SQLite schema (16 tables), migration (v4), CRUD (529 lines)
│   ├── micro_provider.py        # OpenAI-compatible model provider, deterministic fallback (428 lines)
│   ├── runner.py                # ProcessRegistry, specialist process execution (662 lines)
│   ├── alexandria_client.py     # Client for Alexandria core (packet, proof, search) (137 lines)
│   ├── briefing.py              # Briefing rendering from packet response (107 lines)
│   ├── config.py                # HarnessPaths, env-based configuration (83 lines)
│   ├── http.py                  # HTTP helpers, HttpError (63 lines)
│   └── util.py                  # JSON/date utilities (36 lines)
├── apps/
│   ├── cli/alexandria.py        # Thin CLI wrapper (3 lines)
│   ├── daemon/server.py         # Thin daemon wrapper (3 lines)
│   └── tui/                     # Node.js TUI using @earendil-works/pi-tui
│       ├── package.json         # Dependencies: pi-tui, chalk
│       ├── src/index.js         # TUI entry (110 lines)
│       ├── src/daemon-client.js # HTTP+SSE client (160 lines)
│       ├── src/tui-layout.js    # Full-screen AlexandriaTUI container (750 lines)
│       └── launcher scripts     # .cmd/.ps1 for TUI and daemon
├── contracts/                   # JSON Schemas (5) + examples (5)
│   ├── README.md                # Status: draft v1
│   ├── jsonschema/              # chat.view, command, briefing.assessment, feedback.request, event
│   └── examples/                # Matching example instances
├── scripts/
│   ├── audit_launcher_secrets.py   # Scans .cmd/.ps1 for hardcoded secrets
│   └── smoke_minimum_flow.py       # End-to-end smoke test
├── tests/
│   ├── test_minimum_flow.py         # 17 integration tests (HarnessServerCase)
│   └── test_contract_fixtures.py    # 3 schema/contract shape tests
├── data/                          # Runtime data (gitignored)
│   ├── harness.sqlite3            # Main database (WAL mode)
│   ├── config.json                # Active state
│   ├── daemon.pid                 # PID file
│   ├── logs/                      # daemon.out.log, daemon.err.log
│   ├── artifacts/                 # Per-run artifacts (prompt, stdout, stderr, events)
│   └── backups/                   # Created by `harness backup` command
└── archive/                       # Historical experiments (not part of current build)
    ├── alexandria-neuron-map-workbench/
    ├── ivy-agent-memory/
    ├── ivy-core-docs/
    ├── ivy-docs/
    ├── ivy-mome-moce-exp/
    ├── ivy-root-context/
    ├── assets/
    ├── entrypoints/
    ├── frontend-mockups/
    └── runtime/
```

---

## 3. Architecture: Responsibilities & Boundaries

### 3.1 Core Modules

| Module | Responsibility | Boundary |
|--------|---------------|----------|
| `cli.py` | Argument parsing, CLI commands, interactive REPL/TUI | Never starts the daemon inline; uses `HarnessClient` to talk to daemon |
| `server.py` | HTTP daemon (`ThreadingHTTPServer`), all business logic in `HarnessApp` | Single-threaded request handling via `RLock`; SSE streaming via `EventBus` |
| `db.py` | SQLite schema (16 tables), migration (v4), CRUD helpers | No business logic beyond data access; all schema versioning here |
| `micro_provider.py` | OpenAI-compatible chat completions / responses API, tool call loop, deterministic fallback | Talks to external HTTP endpoints only; returns structured dicts |
| `runner.py` | `ProcessRegistry`, specialist subprocess execution, env isolation, run recovery | Manages child processes; captures stdout/stderr/events |
| `alexandria_client.py` | HTTP client for Alexandria core (`/health`, `/packet`, `/proof`, `/search`, `/memories`) | Fixture mode for offline tests (`fixture://local`) |
| `briefing.py` | Renders `/packet` response into structured briefing + agent-safe Markdown | No network access; pure data transformation |
| `config.py` | `HarnessPaths` dataclass, env-based configuration | Determines file system layout; no business logic |
| `client.py` | `HarnessClient` — HTTP wrapper for all daemon API endpoints | Strictly one method per daemon API route |
| `http.py` | `HttpError` exception, `request_json()`, `request_text()` helpers | Low-level HTTP; no URL construction |
| `util.py` | `utc_now()`, JSON read/write/compact/parse | Pure utility; no side effects beyond I/O |

### 3.2 Data Flow

```
User (CLI/TUI)
  │
  ▼
cli.py ──HTTP──▶ server.py (HarnessApp)
                     │
                     ├── db.py (SQLite persistence)
                     ├── alexandria_client.py ──HTTP──▶ Alexandria Core (packet, proof, search)
                     ├── micro_provider.py ──HTTP──▶ OpenAI-compatible endpoint (model turns)
                     ├── briefing.py (packet → briefing markdown)
                     └── runner.py (specialist subprocess execution)
                           │
                           └── child process (codex, pi, opencode, local command)
                                 │
                                 └── stdout/stderr/events → artifacts
```

### 3.3 SQLite Schema (16 tables, v4)

| Table | Columns | Purpose |
|-------|---------|---------|
| `workspaces` | 6 | Named workspace roots |
| `integrations` | 13 | Provider/specialist configs with process specs |
| `chats` | 9 | Chat sessions with `session_mode` (chat/brief/build) |
| `chat_messages` | 10 | Per-chat messages (user, assistant, tool, system) |
| `briefings` | 13 | Compiled `/packet` briefings |
| `handoffs` | 14 | Handoff records linking briefings to runs |
| `runs` | 22 | Specialist run records (status, env, artifacts) |
| `events` | 12 | SSE event stream |
| `tool_calls` | 9 | Model tool call records |
| `artifacts` | 6 | Run output artifacts |
| `approvals` | 8 | Approval-gated launch requests |
| `audit_events` | 5 | Audit trail |
| `chatgpt_handoffs` | 13 | ChatGPT handoff artifacts |
| `audience_grants` | 9 | Audience capability grants |
| `feedback_events` | — | Quality feedback events |
| `schema_migrations` | 3 | Migration tracking |

---

## 4. Configuration

### 4.1 Environment Variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `ALEXANDRIA_ROOT` | `c:/alexandria` (project root) | Root directory |
| `ALEXANDRIA_HARNESS_DATA` | `{root}/data` | Data directory |
| `ALEXANDRIA_DAEMON_HOST` | `127.0.0.1` | Daemon bind address |
| `ALEXANDRIA_DAEMON_PORT` | `8795` | Daemon port |
| `ALEXANDRIA_DAEMON_URL` | `http://{host}:{port}` | Override full URL |
| `ALEXANDRIA_CORE_URL` | `http://127.0.0.1:8767` | Alexandria core URL |
| `ALEXANDRIA_MICRO_API_KEY` | — | API key for micro provider |

### 4.2 Data Directory (`data/config.json`)

```json
{
  "active_chat_id": "chat_001",
  "default_workspace_id": "workspace_default",
  "default_micro_integration_id": "micro_default",
  "default_specialist_integration_id": "local_command",
  "core_base_url": "http://127.0.0.1:8767"
}
```

---

## 5. API Surface

### 5.1 Daemon HTTP API (40+ endpoints)

All served by `HarnessApp` via `route_request()` in `server.py`.

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/health` | Daemon + core health |
| POST | `/bootstrap` | Full initial state |
| POST | `/chats` | Create chat |
| POST | `/chats/{id}/messages` | Post message |
| GET | `/chats/{id}/messages/stream` | SSE stream |
| POST | `/briefings` | Compile briefing |
| GET | `/briefings/{id}` | Inspect briefing |
| POST | `/handoffs` | Create handoff |
| GET | `/handoffs` | List handoffs |
| POST | `/handoffs/{id}/schedule` | Schedule handoff → run |
| POST | `/handoffs/{id}/reject` | Reject handoff |
| POST | `/runs` | Create/query runs |
| GET | `/runs/{id}` | Inspect run |
| POST | `/runs/{id}/stop` | Stop running run |
| GET | `/runs/{id}/events` | Run event stream |
| GET | `/runs/{id}/artifacts` | Run artifacts |
| POST | `/approvals` | List/approve |
| POST | `/integrations` | CRUD |
| POST | `/workspaces` | CRUD |
| POST | `/chatgpt/handoffs` | Create ChatGPT artifact |
| POST | `/chatgpt/open` | Open ChatGPT URL |
| POST | `/audit` | Query audit |
| GET | `/tools/{run_id}` | Tool calls for run |
| POST | `/doctor` | Integration diagnostics |
| POST | `/backup` | Backup harness state |

### 5.2 CLI Subcommands

```
alexandria setup|status|harness|workspace|integration|briefing|chat|feedback
          |proof|handoff|schedule|run|approval|chatgpt|audit|artifact|tui
```

### 5.3 Chat Slash Commands (Interactive)

```
/brief <task>
/handoff <target> <task>
/handoff chatgpt <task>
/schedule <handoff_id>
/runs
/status
/proof [route_id]
/approve [approval_id]
/tools
/agent @micro|@specialist|@reviewer
/workspace <workspace_id>
/q, /quit, q
```

---

## 6. Session Modes

| Mode | Allowed | Blocked | Default |
|------|---------|---------|---------|
| `chat` | `@micro` conversation, `/brief`, `/proof`, `/status`, `/context`, `/help`, read-only Alexandria tools | `@specialist` routing, `/handoff` (local/specialist), `/schedule`, `/approve`, `/watch`, `/stop`, `/export`, `/copy`, `/fullaccess` | ✓ |
| `brief` | Everything in `chat`, plus `/handoff chatgpt`, `/export`, `/copy`, `/memory`, `/doctor` | `@specialist` routing, `/handoff` (local/specialist), `/schedule`, `/approve`, `/fullaccess` | |
| `build` | Everything — handoffs, scheduling, approvals, specialist runs | Nothing | |

Stored in `chats.session_mode` (default: `'chat'`).

---

## 7. Model Provider Integration

### 7.1 Provider Types

| Kind | Role | Backend |
|------|------|---------|
| `deterministic` | micro | `deterministic_reply()` — local string responses, no real model |
| `openai-compatible` | micro/reviewer | OpenAI Chat Completions or Responses API (`/v1/chat/completions` or `/v1/responses`) |
| `codex-go` | specialist | External subprocess via `runner.py` |
| `opencode_go` | specialist | External subprocess via `runner.py` |
| `pi` | specialist | External subprocess via `runner.py` |
| `codex` | specialist | External subprocess via `runner.py` |
| `local-command` | specialist | Local shell command |

### 7.2 Model Tool Loop

Read-only Alexandria tools exposed to `@micro` / `@reviewer` model turns:

| Tool | Purpose |
|------|---------|
| `alexandria_status` | Check core health and memory count |
| `alexandria_search_memories` | Search stored memories |
| `alexandria_list_memories` | List recent memories |
| `alexandria_pick_memories` | Build context packet |
| `alexandria_get_proof` | Fetch route proof |

Write/destructive tools are deliberately **not** exposed.

---

## 8. Specialist Execution

### 8.1 Process Lifecycle

```
handoff → approval check → ProcessSpec build → subprocess launch → stdout/stderr capture
    → events/artifacts → completion or failure → recovery on daemon restart
```

### 8.2 Approval Gating

- Set `--approval-required` on integration to force `approval.requested` before run starts
- Commands: `approval list`, `approval approve apv_001`
- Budget: `weekly_budget` + `runs_this_week` counter on integrations

### 8.3 Environment Isolation

Child processes receive a minimal environment (allowlist of `PATH`, `SystemRoot`, `TEMP`, `TMP`, `COMSPEC`, `PATHEXT`, `WINDIR`). Secret references are resolved from env vars at launch time.

### 8.4 Run Recovery

On daemon start, `recover_interrupted_runs()` marks any `running` runs as `failed` with event emission.

---

## 9. Contracts (Draft v1)

5 JSON Schemas in `contracts/jsonschema/`:

| Schema | Validates |
|--------|-----------|
| `chat.view.v1.schema.json` | `{chat, messages, mode, available_commands}` |
| `command.v1.schema.json` | `{id, label, description, category, enabled}` |
| `briefing.assessment.v1.schema.json` | `{complete, recommend_quality, reason_codes, counts}` |
| `feedback.request.v1.schema.json` | `{rating, route_id OR briefing_id}` |
| `event.v1.schema.json` | `{seq, id, event_type, actor, payload, created_at}` |

---

## 10. Confirmed vs Planned Behavior

### 10.1 Confirmed (v0, tested)

- [x] Daemon startup, health, bootstrap
- [x] Chat creation, message posting, streaming
- [x] Briefing compilation from Alexandria `/packet`
- [x] Handoff creation (local, specialist, ChatGPT)
- [x] Handoff scheduling and run execution
- [x] Approval-gated specialist launches
- [x] Deterministic micro provider + custom OpenAI-compatible
- [x] Tool calls via Responses API
- [x] Run artifacts, SSE resume
- [x] Interrupted run recovery
- [x] Child environment isolation
- [x] Integration doctor (missing executable, smoke)
- [x] Session modes (chat/brief/build)
- [x] Launcher secret audit

### 10.2 Planned (v0.1)

- [ ] `/new`, `/clear`, `/exit` commands
- [ ] `/mode chat|brief|build` with gating
- [ ] `/watch`, `/stop`, `/approvals`, `/context`
- [ ] `/copy`, `/export`, `/doctor` in chat
- [ ] `/compact`, `/model`, `/permissions`, `/fullaccess`, `/memory`, `/review`

### 10.3 Deferred (v0.2+)

- Website UI
- Go or Docker child runner
- Autonomous ChatGPT send
- External audience grants beyond fail-closed local-agent briefing
- Write/destructive Alexandria tools (import, feedback, forget)
- Pi TUI integration
- Generic memory browser UX
- Skills and recipes surface

---

## 11. Verification

All commands below pass as of 2026-05-25.

```powershell
# Full test suite (21 tests)
$env:PYTHONPATH='C:\alexandria\src'
python -m unittest discover -s tests -v

# Launcher secret audit
python scripts/audit_launcher_secrets.py

# End-to-end smoke test
python scripts/smoke_minimum_flow.py

# Backup and export
python -m alexandria_harness harness backup --out-dir data/backups
python -m alexandria_harness harness export-state --out data/backups/export.jsonl

# CLI help
python -m alexandria_harness --help
python -m alexandria_harness status
```

---

## 12. Open Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| No zero-dependency Python test for real OpenAI-compatible flow in CI | Regression in provider adapter | Smoke test with fake HTTP server covers API shape; manual real-model test per release |
| SQLite WAL mode can grow unbounded | Disk pressure | Document `PRAGMA wal_checkpoint(TRUNCATE)` maintenance step |
| No authentication on daemon | Local attacker on 127.0.0.1 could read/write data | Document that daemon binds only to 127.0.0.1; future: optional token auth |
| Child process resource limits not configured | Runaway specialist | Future: add timeout/cgroup/resource limits to ProcessSpec |
| `deterministic_reply` used as default micro provider | Users see unrealistic responses | Strongly document as test fallback; setup wizard should configure real provider |

---

## 13. Quality Admission Spec Reference

The admission pipeline (not in this harness; runs in Alexandria core) uses deterministic gates:

```
corpus → Tier 1 (PolarKV content embeddings) → Tier 2 (SQLite vector scan)
  → Tier 3 (FTS5) → Graph expansion → candidate merge/dedupe → D-ACCA gates
  → briefing + route proof
```

See `docs/admission-quality-spec.md` for full details. The quality floor for handoffs is `0.7` (`HANDOFF_QUALITY_FLOOR` in `server.py`). Wrong feedback below `0.5` (`WRONG_FEEDBACK_MIN_QUALITY`) is flagged.

---

*Last verified: 2026-05-25 — `python -m unittest discover -s tests -v` (21/21 pass), `python scripts/audit_launcher_secrets.py` (ok)*
