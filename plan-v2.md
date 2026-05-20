# Alexandria Harness Plan v2

Status: revised implementation plan  
Target root: `C:\alexandria`  
Goal: build a local context-control and scheduling harness that consumes Alexandria's context-admission engine as its spine. Alexandria does not do heavy coding; it prepares context, tracks state, and schedules specialist tools.

## Identity

This harness is a distinct layer from the existing Alexandria context-admission engine (`127.0.0.1:8767`, D-ACCA, 80 memories). It *consumes* Alexandria briefings and packets — it is not Alexandria itself.

**Naming**: This plan uses "Alexandria Harness" as a working title. The final name should distinguish it from the context-admission engine (candidates: Aegis, Agoge, Pharos — TBD before ship).

## What the Harness Is

```
                          Alexandria Engine
                         (context admission)
                               |
                    briefings / packets / proofs
                               |
                               v
Human Chat CLI ─> Alexandria Harness Daemon <────── Website / Frontend
                         |
            ┌────────────┼────────────┐
            v            v            v
     OpenCode/Pi   Codex/etc.     cheap model chat
    (specialists) (specialists)   (assessment/triage)
```

The harness owns:
- integration registry and scheduling queue;
- chat sessions and decision conversations;
- external tool launch/monitoring when a specialist is scheduled;
- event stream and audit log;
- briefing, handoff, and artifact capture;
- capability profiles for scheduled external work.

Alexandria owns:
- context admission (D-ACCA / helper-lazy);
- memory storage, search, import, feedback;
- packet compilation and route proofs.

The harness does not own memory, packets, proofs, or coding logic — it *attaches* context to decisions and scheduled external runs.

## Key Insight From Existing Alexandria Work

The proven concept is **briefing as a higher-level product primitive built on the existing `/packet` endpoint**. The current live Alexandria hook surface exposes:

```
POST /packet        # accepts query + strategy, returns admitted evidence + route proof
GET  /proof/{id}    # returns full route proof
GET  /search        # lightweight search
POST /feedback      # rate a route
```

**Briefing is not a separate Alexandria endpoint today.** It is a harness-side renderer that calls `POST /packet` with `strategy=helper-lazy` (not strict D-ACCA) and transforms the raw packet response into a structured, agent-safe context block. The harnessing defines the rendering contract; Alexandria provides the admission engine.

### Briefing Response Contract (harness side)

The harness `briefing.compile` calls Alexandria `/packet` and wraps the response into:

```json
{
  "briefing_id": "brf_...",
  "route_id": "route_...",
  "compiled_at": "2026-05-20T...",
  "query": "original task text",
  "strategy": "helper-lazy",
  "audience": "local_agent",
  "render_policy": {
    "include_rejected_text_in_agent_markdown": false,
    "include_rejected_metadata_in_agent_markdown": true
  },
  "sections": {
    "admitted": {
      "label": "Use this context",
      "instruction": "These memories are admitted, current, and authoritative. You may rely on them.",
      "items": [
        {
          "id": "mem_...",
          "text": "...",
          "source": "...",
          "authority": "high",
          "staleness": "current"
        }
      ]
    },
    "supporting": {
      "label": "Additional context (lower confidence)",
      "instruction": "These are broader candidates from helper-lazy search. Use them for background orientation but cross-check against admitted evidence.",
      "items": []
    },
    "rejected": {
      "label": "Do not treat as fact",
      "instruction": "These memories were considered but rejected by admission. They may be stale, conflicting, decoy, or outside scope. Do not use them.",
      "items": [
        {
          "id": "mem_...",
          "reason": "stale",
          "text_available_to": "human_inspector_only"
        }
      ]
    },
    "route_proof_summary": {
      "strategy": "helper-lazy",
      "admitted_count": 3,
      "rejected_count": 1,
      "decision": "context_packet_ready",
      "latency_ms": 42
    },
    "recommended_action": "Use admitted evidence as primary context. Consult supporting items for orientation. Do not reference rejected items."
  },
  "markdown": "# Briefing: original task text\n\n## Use this context\n..."
}
```

The `markdown` field is what gets injected into the agent's context. The structured `sections` object is what the CLI and website render for human inspection. Rejected evidence text is human-inspector data by default, not agent-injected data.

### Rendering Contract (agent context injection)

The Markdown injected into the agent's context uses hard section boundaries that agents cannot reasonably ignore:

```markdown
# BRIEFING: {task}

## ALLOWED CONTEXT — you may rely on these facts
- [mem_abc] The project uses Python 3.11+...
- [mem_def] The database schema is...

## SUPPORTING CONTEXT — orientation only, cross-check against allowed context
- [mem_ghi] Earlier design notes considered...

## REJECTED CONTEXT — do not use
The admission engine rejected 1 candidate memory.
- [mem_xyz] rejected_reason=stale text_hidden=true
```

Rationale: Agents are bad at respecting vague context boundaries. Each section must carry an explicit, imperative instruction label. The rejected section does not include rejected memory text by default; it only exposes count, ids, and rejection reasons so the agent cannot accidentally reuse stale or decoy content. Full rejected text is available in `briefing.inspect --human` and the website inspector, not in normal agent context. A debug-only flag may render rejected text for evaluator work, but it must never be the default for provider runs.

## Architecture

```
C:\alexandria
  apps\
    cli\                  # human endpoint
    daemon\               # local harness service
    web\                  # Phase 0 neuron-map frontend (later)
  packages\
    core\                 # shared types, config, event schema
    providers\            # OpenAI-compatible, OpenCode, Codex, local model adapters
    tools\                # terminal, git, filesystem, browser, GitHub adapters
    storage\              # harness SQLite (runs, events, tool_calls, artifacts)
    alexandria-client\    # client for existing Alexandria hooks/MCP
    runner\               # optional Go/Docker child-process runner later
  data\                   # local dev runtime data, gitignored
  plan.md
  plan-v2.md
```

Stack decision:
- Existing Alexandria core stays Python and keeps serving `127.0.0.1:8767`.
- New harness CLI/daemon starts as a TypeScript/Node hypothesis only because stock Pi is already a TypeScript/Node CLI/TUI package.
- SQLite remains the local operational store.
- Go is reserved for an optional child-process runner when Windows process-tree control, sandboxing, and Docker orchestration need to harden.
- Docker is for child agent execution profiles, not for the parent Alexandria daemon.

Milestone 0 stack gate:
- Run a hard Pi package reuse spike before committing the harness stack.
- Pass condition: Pi parser/session/TUI primitives can be imported or vendored without pulling in Pi's tool loop, provider registry, or write/bash execution ownership.
- If the gate passes, continue with TypeScript/Node and Pi-derived UX primitives.
- If the gate fails, do not keep TypeScript/Node only because Pi is written in TypeScript. Fall back to a Python harness using Textual or prompt_toolkit, matching the existing Alexandria core and avoiding a long-term Pi fork.
- If the gate partially passes, document exactly which Pi pieces are reused and which Alexandria owns before starting Milestone 1.

## Role And Scheduling Model

Per the established division-of-labor model, integrations are not interchangeable. Alexandria is the control board, not the engineering team. It decides what context matters, what task should be sent, which specialist should receive it, and how to track the result.

| Role | Target | Scope | Cost Sensitivity |
|------|----------|-------|-----------------|
| controller | Alexandria-native logic | briefings, proofs, routing, state, scheduling | very low |
| micro | cheap OpenAI-compatible model | chat, triage, summaries, context assessment, visualization explanation | very low |
| specialist | OpenCode / Pi / Codex / other harness | actual coding or tool-heavy execution | varies |
| reviewer | cheap or premium model/tool | critique, risk review, acceptance checks | varies |

The harness should support:
- registering external specialist targets;
- registering cheap OpenAI-compatible model providers for Alexandria's own conversation/assessment lane;
- `chat @micro`, `chat @specialist`, and `chat @reviewer` routing from the same conversation;
- scheduling a specialist run only when the user/Alexandria explicitly turns a conversation into a handoff;
- quota awareness for expensive specialist targets.

`@micro` is not "a small coding agent." It is the cheap conversational/default reasoning lane for Alexandria itself. DeepSeek Flash / OpenRouter cheap models / local OpenAI-compatible endpoints are good fits because deterministic context admission and retrieval do the hard grounding work. If real coding is required, Alexandria should produce a well-constructed handoff/run for OpenCode, Codex, Pi, or another specialized coding harness.

## ProcessSpec

Every external specialist launch emits a `ProcessSpec`, not a shell string. This is a launch contract for scheduled tools, not a claim that Alexandria is implementing their coding loop.

```python
@dataclass
class ProcessSpec:
    executable: str              # absolute path or PATH-resolved binary
    args: list[str]              # argv[1..], no shell interpolation
    cwd: str | None              # resolved workspace path
    env_allowlist: list[str]     # env vars to forward; everything else stripped
    secret_env_refs: dict[str, str]   # env var name -> credential ref, resolved by daemon
    secret_file_refs: dict[str, str]  # temp file name -> credential ref, resolved by daemon
    timeout_sec: int             # wall-clock timeout, 0 = no limit
    stdin_mode: str              # "none" | "pipe" | "file:<path>"
    write_mode: str              # "read_only" | "workspace_only" | "full"
    network_mode: str            # "none" | "localhost" | "full"
    approval_required: bool      # if True, daemon gates start on user approval
```

Fields are validated at the daemon. The target adapter proposes; the daemon records/enforces the selected capability profile and then lets the specialist tool do its job.

Local smoke tests use `local_command` as a structured test target that receives a ProcessSpec, not a shell template. The `--command` CLI flag for smoke-test targets is gone — every launched target is configured through structured fields.

The harness should avoid fake ceilings. Capability profiles are not moral policy; they are editable execution presets that make run behavior explicit and reproducible. The user can choose a more powerful profile when they want it.

Baseline profiles:
- `chat_only`: no tools, no process launch, model/chat only.
- `read_only`: workspace read/search/list only.
- `workspace_write`: read/write inside selected workspace.
- `dev_agent`: workspace write + terminal/git/network as needed.
- `full_trust_local`: unrestricted local process profile for the user's own machine.
- `containerized`: child process runs in Docker or another sandbox backend.

Capability tiers are the authority for local execution. Audience grants are separate and only govern data export to ChatGPT, websites, or external AI providers.

Tier to ProcessSpec mapping:

| Tier | write_mode | network_mode | approval_required | Notes |
|------|------------|--------------|-------------------|-------|
| `chat_only` | `read_only` | `full` or `localhost` | false | model/chat request only; no child process |
| `read_only` | `read_only` | `full` or `localhost` | false | workspace inspection |
| `workspace_write` | `workspace_only` | `full` | false | normal trusted edit handoff |
| `dev_agent` | `workspace_only` | `full` | false | trusted coding harness/specialist |
| `full_trust_local` | `full` | `full` | true | explicit local override |
| `containerized` | runner-defined | runner-defined | true | Docker/Go runner profile |

Each integration has a default tier. Each handoff records the requested tier. Each run stores the effective tier snapshot used at launch.

The harness must still never:
- pass a shell command line to `subprocess(shell=True)`;
- interpolate user task text into a shell string;
- forward arbitrary environment variables;
- hide which profile was used for a run;
- leak credentials into logs/events/artifacts.

### Credential Binding

Integration credentials are resolved by the daemon at process start. Adapters may reference secrets by stable handles, but they never receive plaintext at configuration time.

Implementation lead:
1. `alexandria integration auth <integration_id>` stores OAuth/API-key material in Windows Credential Manager or an encrypted local secret store.
2. The integration record stores only `auth_ref` plus non-secret configuration.
3. `build_command` returns `secret_env_refs` / `secret_file_refs` that map process-visible names to credential refs.
4. The daemon resolves refs just before launch, injects only the requested env vars/files, and redacts them from logs/events.
5. On process exit, temp secret files are deleted and never copied into artifacts.

This is required for Codex OAuth, OpenCode tokens, GitHub tokens, and any future OpenRouter model loop. Smoke tests may use env-only secrets, but real providers should use `auth_ref`.

### Network Mode Enforcement

`network_mode` is a profile declaration unless a runner backend can actually enforce it. For trusted local usage, do not overbuild network policy; record the selected profile and let the user/provider use normal network access. For hardened child runs, use a runner backend.

Implementation lead:
- `network_mode="full"` is normal for external model providers and scheduled specialist tools.
- `network_mode="localhost"` is useful for local model/Alexandria-only runs.
- `network_mode="none"` should be used only when enforced by Docker/Go runner or another sandbox.
- The UI labels non-enforced modes honestly as "profile declaration, not sandbox."

### Child Runner Direction

The parent daemon should stay a normal host process. The child runner can harden later:
- Node daemon creates run records and requests process launch.
- Go runner starts/stops child processes, captures stdout/stderr, tracks process groups, and reports heartbeats.
- Docker mode is a runner profile for untrusted/experimental child runs, not a requirement for ordinary local runs.
- For v0, direct host child processes are acceptable; design the runner interface so Go/Docker can replace the direct launcher without changing chat or provider APIs.

## Event Model (Refined)

Every meaningful action becomes an event. Same principle, but the harness events are scoped to *run lifecycle and tool operations*, not memory operations:

```
handoff.created       handoff.scheduled    handoff.rejected
run.created           run.started          run.completed
run.stopped           run.failed           artifact.created
agent.stdout          agent.stderr         packet.attached
integration.selected  briefing.attached    workspace.validated
chat.created          chat.message.sent    chat.agent.reply
chat.handoff.proposed chat.handoff.launched approval.requested
```

Alexandria events (memory imports, packet compilations, feedback) live in the Alexandria engine's own event log and are *referenced* by the harness, not duplicated.

## MVP Scope (Revised)

The first milestone builds the control-board spine with briefing-first handoffs.

### Must Have

- `alexandria harness start` / `stop` / `status`
- `alexandria workspace add` / `list` / `inspect`
- `alexandria integration add` / `list` / `test` (with `--role`, `--tier`, and ProcessSpec fields)
- `alexandria handoff create` / `schedule`
- `alexandria run watch` / `stop` / `inspect` / `events`
- Local daemon on `127.0.0.1:8795`
- Harness SQLite in `C:\alexandria\data\harness.sqlite3` (runs, events, artifacts only — not memories)
- SSE event stream with monotonic `seq` as the SSE `id` field for replay-safe resume
- Alexandria briefing integration (harness-side renderer over `/packet`)
- Chat-first TUI with mentions and handoff scheduling from conversation
- One real specialist integration target (start with easiest OpenCode/Pi/Codex/local-command path)
- Pi-style chat CLI/TUI as the main human interface
- Process stdout/stderr capture
- Basic audit log
- CLI JSON output modes
- **Pi-style chat CLI**: `alexandria` opens a persistent human interface so the user does not have to retype full commands for normal work.
- **Briefing-first handoff creation**: `alexandria handoff create` compiles a briefing (calls `/packet` + renders structured sections + generates agent-safe Markdown) and attaches it to the handoff before scheduling.
- **Integration role field**: integration registration includes `--role micro|specialist|reviewer` for automatic routing.
- **Quota awareness**: expensive specialist targets track a weekly run budget; warn when near limit.

### Out of Scope

Multi-user, cloud sync, remote management, browser extension, autonomous ChatGPT send, broad tool marketplace, multi-agent orchestration.

## Briefing-First Handoff Flow

```
1. User: alexandria handoff create --workspace ivy --target opencode-go --task "Review architecture risks"
2. Daemon validates workspace and integration target.
3. Daemon calls Alexandria POST /packet {query: task, strategy: "helper-lazy", audience: "local_agent"}.
4. Daemon receives raw packet response (admitted evidence + route_id).
5. Daemon's briefing renderer builds the structured response contract:
   - admitted (use this), supporting (orientation), rejected metadata (do not use)
   - route proof summary
   - agent-safe Markdown with hard section boundaries
6. Daemon stores packet refs + route_id + rendered briefing snapshot in harness SQLite.
7. Daemon creates a handoff record with briefing, target, task, and requested tier.
8. User schedules the handoff explicitly.
9. Daemon creates run record and starts the specialist target via ProcessSpec.
10. Daemon streams stdout/stderr/events via SSE.
11. On completion: daemon writes artifacts, final status, handoff link, and briefing reference.
```

## Daemon API

Local base URL: `http://127.0.0.1:8795`

```
GET  /health
GET  /api/bootstrap

GET  /api/workspaces
POST /api/workspaces
GET  /api/workspaces/{id}

GET  /api/integrations
POST /api/integrations
POST /api/integrations/{id}/test

GET  /api/chats
POST /api/chats
GET  /api/chats/{id}
POST /api/chats/{id}/messages
POST /api/chats/{id}/attach-briefing
POST /api/chats/{id}/handoffs

POST /api/briefings/compile
GET  /api/briefings/{id}
GET  /api/proofs/{route_id}

GET  /api/handoffs
POST /api/handoffs
GET  /api/handoffs/{id}
POST /api/handoffs/{id}/schedule
POST /api/handoffs/{id}/reject

POST /api/handoffs/chatgpt
GET  /api/handoffs/chatgpt/{id}
GET  /api/handoffs/chatgpt/{id}/prompt.txt
GET  /api/handoffs/chatgpt/{id}/open
GET  /api/setup/chatgpt-mcp-guide

POST /api/runs
GET  /api/runs
GET  /api/runs/{id}
POST /api/runs/{id}/stop
GET  /api/runs/{id}/events
GET  /api/events/stream

GET  /api/audit
GET  /api/artifacts/{artifact_id}
```

`/api/events/stream` uses SSE. Each event carries `id: {seq}` from the events table for replay-safe resume. WebSocket later if bidirectional streaming becomes necessary.

`POST /api/briefings/compile` requires `workspace_id`, `task`, `strategy`, and `audience`. `audience` defaults to `local_agent`. Any non-local audience must pass the fail-closed filter checks described in Access Policy Enforcement before a briefing row is created.

`POST /api/chats/{id}/messages` is the conversational endpoint. It persists the user message, resolves the target mention, optionally compiles/attaches a briefing, routes cheap model turns to the selected model provider, stores the reply, and emits chat/handoff events. A chat message can propose a specialist handoff without launching it; launching is an explicit scheduling action.

`POST /api/handoffs/chatgpt` builds a ChatGPT-ready prompt from the current chat, briefing, route proof summary, and selected artifacts. It returns:
- a prompt text artifact;
- a copy-to-clipboard friendly plain text body;
- a best-effort ChatGPT open link;
- a fallback local page with the prompt and one-click copy.

The link handoff is a convenience path, not a security boundary. If ChatGPT does not support prompt prefill on the user's current client, the local page still gives a one-click copy flow.

## Chat-First CLI Design

There are two CLI layers:

1. Scriptable commands for automation and tests.
2. A chat-first TUI for daily human use.

The interactive mode is the default user endpoint:

```powershell
alexandria
```

Startup behavior:
- checks whether the daemon is running;
- starts the daemon if configured to auto-start;
- checks Alexandria core health;
- loads last-used workspace, provider role, and audience;
- opens the last active chat or starts a new one;
- shows active runs, pending approvals, recent briefings, and selected agent roster;
- keeps the session open until the user exits.

The CLI should feel like a local agent desk, not a terminal menu.

```
┌─ Alexandria ─────────────────────────────────────────────────────────────┐
│ workspace: ivy        agent: @micro                    core: healthy       │
├─ chat ───────────────────────────────────────────────────────────────────┤
│ you        review the harness plan and tell me what to build first        │
│ @micro     I would start with daemon + chat shell + briefing compile...   │
│ system     suggested action: schedule @specialist with current briefing   │
│ @specialist handoff queued: run_123                                       │
├─ run run_123 ─────────────────────────────────────────────────────────────┤
│ stdout/stderr/events stream here when a run is active                     │
├─ composer ────────────────────────────────────────────────────────────────┤
│ > @specialist turn this into implementation steps                          │
└───────────────────────────────────────────────────────────────────────────┘
```

Primary surfaces:

```
Chat
  default surface; talk to @micro, @specialist, @reviewer, or @alexandria

New Run
  can be opened explicitly, but usually launched from chat suggestions

Runs
  active/history list, watch logs, stop, inspect, open artifacts, inspect proof

Briefings
  compile, inspect admitted/supporting/rejected metadata, open route proof

Providers
  add/test/auth providers, set role, budget, network/write policy

Approvals
  approve/deny queued tool or process actions

Settings
  default workspace, default role, auto-start daemon, output verbosity
```

Mentions:
- `@alexandria` routes to the harness assistant: explain state, compile briefings, inspect proofs, suggest actions.
- `@micro` routes to the configured micro provider for quick chat, triage, summaries, and cheap reasoning.
- `@specialist` prepares or schedules a handoff to OpenCode, Pi, Codex, or another external coding harness.
- `@reviewer` critiques context quality, task framing, run outputs, and acceptance risks.

Slash commands:
- `/brief <task>` compiles an Alexandria briefing into the chat.
- `/handoff @specialist <task>` prepares a specialist handoff from the current chat context.
- `/handoff chatgpt <task>` creates a ChatGPT-ready prompt/link/copy page.
- `/schedule <handoff_id>` launches the selected external specialist tool.
- `/proof` opens the latest route proof.
- `/runs` shows active and recent runs.
- `/approve` opens pending approvals.
- `/agent @micro|@specialist|@reviewer` switches default target.
- `/workspace ivy` switches workspace.

Keyboard model:
- `Enter` send message
- `Shift+Enter` newline
- `Tab` complete agent mention or slash command
- `n` new run from current chat
- `r` runs
- `b` briefings
- `p` providers
- `a` approvals
- `/` fuzzy command/search
- `?` help
- `q` quit

The command center should use remembered defaults aggressively. After the first setup, the normal flow should be:

```text
alexandria
type a message
Enter
accept suggested run or keep chatting
```

Implementation lead:
- Phase A: Textual or prompt_toolkit chat TUI if dependency setup is acceptable; fallback to a simple REPL only if packaging blocks progress.
- Phase A must still persist chats, messages, briefings, and run links through the daemon API.
- Phase B: richer panes, fuzzy search, transcript folding, agent badges, inline approvals, and proof/artifact drawers.
- All interactive actions call the same local HTTP API as scriptable commands; no duplicated business logic in the CLI.

### Pi Packages As CLI Basis

Stock `pi` is both an interaction reference and a package-reuse target. The installed package is MIT licensed and exposes a TypeScript/Node CLI/TUI stack, session machinery, extensions, skills, prompt templates, themes, tools, JSON/RPC modes, and provider/model ergonomics. The fastest path is to import useful Pi packages where possible and imitate/fork only the parts that are not cleanly reusable.

Reuse order:
1. Import Pi packages and reuse parser/session/TUI primitives directly.
2. If internals are too coupled, vendor/fork only the CLI/TUI/session layer.
3. If both fight the architecture, mimic the UX and keep Alexandria's own implementation.

Alexandria should borrow these Pi CLI ideas:
- `alexandria` opens an interactive chat session.
- `alexandria "message"` starts chat with an initial message.
- `alexandria @file.md "use this"` attaches files to the first message.
- `alexandria --print "message"` runs one non-interactive turn and exits.
- `alexandria --mode text|json|rpc` controls output shape for humans, scripts, and future integrations.
- `alexandria --continue`, `--resume`, `--session <id>`, `--fork <id>`, and `--session-dir <dir>` manage chat/session state.
- `alexandria --provider <name>` and `--role micro|specialist|reviewer` select the backing model or specialist target.
- `alexandria --tools read,grep,find,ls` and `--no-tools` express tool policy, but the daemon still enforces it.

What Alexandria must not copy blindly:
- Pi's CLI can own its own tool loop; Alexandria's daemon owns tool routing, approvals, artifacts, events, and briefing/proof attachment.
- Pi's `bash`, `edit`, and `write` style capabilities map to Alexandria capability profiles and run records, not invisible direct execution.
- Pi-like flags are frontend ergonomics. They compile into daemon API calls and ProcessSpec/tool policies.

The result should feel Pi-native from the terminal, while still being Alexandria-native under the hood.

Other lightweight harnesses to steal from:
- Aider: repo map + git-native editing/commit ergonomics.
- Continue: provider/model config, IDE/CLI split, MCP/rules model.
- Goose: session/config/extension commands and agent-client-protocol style separation.
- OpenCode: let specialized coding harnesses own coding loops; Alexandria schedules and observes them.

Scriptable commands remain available:

```powershell
alexandria harness start
alexandria harness stop
alexandria harness status
alexandria status

alexandria workspace add C:\ivy --name ivy
alexandria workspace list
alexandria workspace inspect ivy

alexandria integration add opencode-go --role specialist --executable opencode --cwd-workspace --network full
alexandria integration add codex --role specialist --executable codex --budget 20 --network full
alexandria integration auth codex
alexandria integration list
alexandria integration test opencode-go

alexandria briefing compile --workspace ivy --task "Summarize current project state" --audience local_agent
alexandria briefing inspect <briefing_id>
alexandria briefing inspect <briefing_id> --human --show-rejected-text

alexandria handoff create --workspace ivy --target opencode-go --task "Review architecture risks"
alexandria schedule <handoff_id>
alexandria chatgpt handoff --chat <chat_id> --briefing <briefing_id> --task "Critique this plan"
alexandria chatgpt open <handoff_id>
alexandria setup chatgpt-mcp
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

The CLI defaults to readable human output, but every command that matters needs a machine-readable mode.

## Pairing Model For Website

The website cannot directly control terminal processes. It must pair with the local daemon.

Default security:
- daemon binds to `127.0.0.1` only;
- frontend origins are allowlisted;
- website gets a scoped pairing token;
- dangerous actions require explicit approval;
- credentials never leave the daemon.

Pairing flow:
1. Website asks to connect local harness.
2. Daemon exposes pairing code through CLI or local browser page.
3. User approves pairing.
4. Website receives short-lived scoped token.
5. Website can create runs, watch events, and request approvals within scope.

## SQLite Schema

Harness owns only run/operational tables. Alexandria owns memory/packet tables.

```sql
schema_migrations(
  version INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  applied_at TEXT NOT NULL
);

workspaces(
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  root_path TEXT NOT NULL,
  status TEXT NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

integrations(
  id TEXT PRIMARY KEY,
  kind TEXT NOT NULL,
  role TEXT NOT NULL,                 -- "micro" | "specialist" | "reviewer"
  label TEXT NOT NULL,
  process_spec_json TEXT NOT NULL,    -- ProcessSpec fields (no shell template)
  auth_ref TEXT,
  default_tier TEXT NOT NULL DEFAULT 'chat_only',
  capabilities_json TEXT NOT NULL,
  weekly_budget INTEGER,
  runs_this_week INTEGER DEFAULT 0,
  status TEXT NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

briefings(
  id TEXT PRIMARY KEY,
  workspace_id TEXT NOT NULL,
  target_integration_id TEXT,
  task TEXT NOT NULL,
  query TEXT NOT NULL,
  audience TEXT NOT NULL DEFAULT 'local_agent',
  strategy TEXT NOT NULL,
  packet_id TEXT,
  route_id TEXT,
  render_policy_json TEXT NOT NULL,
  briefing_json TEXT NOT NULL,
  agent_markdown TEXT NOT NULL,
  created_at TEXT NOT NULL
);

chats(
  id TEXT PRIMARY KEY,
  workspace_id TEXT NOT NULL,
  title TEXT NOT NULL,
  default_integration_role TEXT NOT NULL DEFAULT 'micro',
  audience TEXT NOT NULL DEFAULT 'local_agent',
  status TEXT NOT NULL DEFAULT 'active',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  archived_at TEXT
);

chat_messages(
  id TEXT PRIMARY KEY,
  chat_id TEXT NOT NULL,
  run_id TEXT,
  briefing_id TEXT,
  integration_id TEXT,
  role TEXT NOT NULL,              -- "user" | "assistant" | "system" | "agent" | "tool"
  actor TEXT NOT NULL,             -- "user", "@micro", "@specialist", "@reviewer", "@alexandria"
  content TEXT NOT NULL,
  metadata_json TEXT NOT NULL,
  created_at TEXT NOT NULL
);

handoffs(
  id TEXT PRIMARY KEY,
  chat_id TEXT,
  workspace_id TEXT NOT NULL,
  briefing_id TEXT,
  target_integration_id TEXT NOT NULL,
  task TEXT NOT NULL,
  handoff_markdown TEXT NOT NULL,
  status TEXT NOT NULL,             -- proposed | scheduled | launched | completed | rejected | failed
  requested_tier TEXT NOT NULL,
  effective_tier TEXT,
  metadata_json TEXT NOT NULL,
  created_at TEXT NOT NULL,
  scheduled_at TEXT,
  completed_at TEXT
);

chatgpt_handoffs(
  id TEXT PRIMARY KEY,
  chat_id TEXT,
  workspace_id TEXT NOT NULL,
  briefing_id TEXT,
  route_id TEXT,
  title TEXT NOT NULL,
  prompt_text TEXT NOT NULL,
  prompt_sha256 TEXT NOT NULL,
  chatgpt_url TEXT,
  local_open_url TEXT NOT NULL,
  metadata_json TEXT NOT NULL,
  created_at TEXT NOT NULL,
  opened_at TEXT
);

runs(
  id TEXT PRIMARY KEY,
  workspace_id TEXT NOT NULL,
  handoff_id TEXT,
  integration_id TEXT NOT NULL,
  task TEXT NOT NULL,
  briefing_id TEXT,
  packet_id TEXT,
  route_id TEXT,
  cwd TEXT,
  status TEXT NOT NULL,             -- queued | running | completed | stopped | failed
  effective_tier TEXT NOT NULL,
  capability_snapshot_json TEXT NOT NULL,

  -- process ownership and crash recovery
  pid INTEGER,
  process_group_id INTEGER,
  heartbeat_at TEXT,
  lease_owner TEXT,                   -- daemon instance id that owns this run
  lock_id TEXT,                       -- external lock/lease id if using a lock service
  failure_reason TEXT,                -- set when status = failed
  recovery_policy TEXT NOT NULL DEFAULT 'mark_failed',  -- mark_failed | reattach | restart

  created_at TEXT NOT NULL,
  started_at TEXT,
  completed_at TEXT
);

events(
  seq INTEGER PRIMARY KEY AUTOINCREMENT,  -- monotonic, used as SSE event id
  id TEXT NOT NULL UNIQUE,                -- logical uuid, stable across replays
  run_id TEXT,
  handoff_id TEXT,
  workspace_id TEXT,
  event_type TEXT NOT NULL,
  actor TEXT NOT NULL,                    -- "daemon", "integration:<id>", "user", "website:<token>"
  command_id TEXT,                        -- id of the command/request that produced this event
  parent_event_id TEXT,                   -- for causal chains (e.g. tool.approved -> tool.result)
  idempotency_key TEXT,                   -- client-supplied key; daemon skips duplicate inserts
  payload_json TEXT NOT NULL,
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

-- Audience grants are for data export only. Local execution is controlled
-- by capability tiers recorded on integrations, handoffs, and runs.
audience_grants(
  id TEXT PRIMARY KEY,
  integration_id TEXT,
  workspace_id TEXT NOT NULL,
  scope TEXT NOT NULL DEFAULT 'briefing_export',
  audience TEXT NOT NULL DEFAULT 'local_agent',
  granted_by TEXT NOT NULL,
  granted_at TEXT NOT NULL,
  expires_at TEXT,
  revoked_at TEXT,
  UNIQUE(integration_id, workspace_id, scope, audience)
);

CREATE UNIQUE INDEX uniq_events_idempotency
ON events(actor, command_id, idempotency_key)
WHERE idempotency_key IS NOT NULL;
```

Integration credentials should not be stored in plaintext. Use Windows Credential Manager or encrypted local secret files.

### Event Replay

The `seq` column is the authoritative ordering for SSE and audit. The client stores `Last-Event-ID: {last_seq}` on reconnect; the daemon replays from `seq > last_seq`. The partial unique index on `(actor, command_id, idempotency_key)` prevents duplicate insertion if a client retries an event submission. The `actor` and `workspace_id` columns allow the frontend and TUI to filter events without joins.

The chat TUI is an SSE client. It does not read process output directly. It subscribes to `/api/events/stream`, resumes with `Last-Event-ID`, and renders chat/run/handoff panes from events plus API snapshots.

Event retention:
- keep all events for 30 days by default;
- keep summary events and artifact metadata indefinitely unless the user prunes them;
- add `alexandria db prune --older-than <duration>` after v0;
- never prune route proofs or briefing artifacts while a run/handoff references them.

### Crash Recovery

When the daemon restarts, it queries runs with `status = 'running'` and `recovery_policy`:
- `mark_failed`: set status to `failed`, write `failure_reason = 'daemon_restart'`, close artifacts.
- `reattach`: attempt to reconnect to `pid` / `process_group_id`. If the process is still alive, resume heartbeat and event streaming. If dead, fall back to `mark_failed`.
- `restart`: kill the old process group if alive, re-execute the ProcessSpec with the same run id, link new pid.

Default recovery policy is `mark_failed`. `reattach` and `restart` require explicit opt-in at provider registration.

### Audience Export Enforcement

Capability tiers control local execution. `audience_grants` control data export. When a website session or external-AI handoff attempts to export a briefing, the daemon checks:

1. Does a non-expired, non-revoked grant exist for `(integration_id OR null, workspace_id, scope='briefing_export', audience)`?
2. Does the rendered briefing audience match the requested destination?
3. Default deny for non-local audiences: no grant = no export.

This does not apply to local specialist execution on the user's machine. It applies to sending Alexandria-admitted content outside the local trust boundary.

The "external AI briefings exclude external-blocked memories" rule cannot be hand-waved. The current live hook contract documents `/packet`, but not a proven `audience` parameter. Therefore external export has an explicit gate:

1. The harness accepts `audience` on `briefing.compile` immediately.
2. For `audience="local_agent"`, the harness may use the current `/packet` behavior.
3. For `audience="external_ai"` or `audience="website"`, the harness must either:
   - call an Alexandria `/packet` implementation that accepts `audience` and returns proof of effective filtering; or
   - perform harness-side filtering from source/memory permission metadata before rendering.
4. Until one of those exists, external audience briefing export fails closed with a clear error.

This keeps the plan honest: audience-aware filtering is a required implementation lead, not an assumed existing feature.

## Integration Adapter Contract

Every external specialist integration implements the minimum needed for scheduling and observation. Alexandria does not reimplement the specialist's internal coding loop.

```
detect() -> ProviderStatus
configure(input) -> ProviderConfig
build_command(handoff, briefing) -> ProcessSpec    # structured launch, not a shell string
parse_stdout(line) -> ProviderEvent[]
parse_stderr(line) -> ProviderEvent[]
stop(process) -> StopResult
```

`build_command` receives a handoff plus briefing (the structured response contract, not raw packet) and returns a validated ProcessSpec. The adapter never produces a shell string. The specialist owns the actual coding/tool loop after launch.

Initial integration kinds:
- `local_command`: structured test target that receives a pre-configured ProcessSpec. Used for smoke tests. Not a shell-string echo provider.
- `openai_compatible`: default micro/strategist adapter for any OpenAI-style `/chat/completions` endpoint: DeepSeek, OpenRouter, OpenAI, local llama/vLLM/Ollama-compatible bridges.
- `opencode_go`: schedules OpenCode CLI as an external specialist. OpenCode handles coding.
- `codex`: schedules Codex CLI/OAuth as an external specialist once command behavior is stable. Codex handles coding.
- `local_llama`: calls existing local OpenAI-compatible bridge. Model API — for non-tool, single-turn assistant calls only.

`openai_compatible` config:

```json
{
  "kind": "openai_compatible",
  "role": "micro",
  "label": "deepseek-flash",
  "base_url": "https://api.deepseek.com",
  "chat_path": "/chat/completions",
  "model": "deepseek-chat",
  "api_key_ref": "secret:deepseek",
  "default_temperature": 0.2
}
```

Some providers use `base_url=https://api.example.com/v1` plus `chat_path=/chat/completions`; others use `base_url=https://openrouter.ai/api/v1`. Store both fields so adapters can normalize without hardcoding every provider.

OpenRouter is a valid `openai_compatible` model provider for Alexandria's chat/assessment lane. Alexandria should not turn model APIs into a new coding-agent loop. If tool-heavy coding is needed, schedule a specialist harness that already owns that problem.

Start with `openai_compatible` for Alexandria chat/assessment, `local_command` for scheduling smoke tests, and one external specialist target such as OpenCode/Pi/Codex. Do not build a new coding harness inside Alexandria.

### Chat Provider Routing

Chat turns are not identical to scheduled specialist runs.

Routing rules:
- `@micro` is immediate chat. It uses the configured micro provider and returns directly into the transcript. Default mode is no-tools or read-only tools, with no workspace writes.
- `@alexandria` is harness-native. It can explain current state, compile briefings, inspect proofs, and propose runs.
- `@specialist` is a handoff proposal by default. The chat can prepare work for OpenCode/Pi/Codex, but the daemon should show a schedule preview before starting a process.
- expensive specialist targets are budget visible. They should not auto-launch from casual chat.

This keeps the CLI conversational without pretending every message should spawn an engineer.

## Integration Router

The daemon needs an integration router separate from model providers and specialist adapters.

Initial integration actions:
- `handoff.create` — build a specialist task packet from chat + briefing
- `handoff.chatgpt` — build a ChatGPT-ready prompt/link from chat + briefing + proof summary
- `schedule.run` — launch an external specialist via ProcessSpec
- `schedule.stop` — stop a scheduled external process by run id
- `fs.read` — workspace-scoped read
- `fs.write` — gated workspace-scoped write
- `git.status` / `git.diff` / `git.log`
- `chat.message` — persist and route a chat turn
- `chat.attach_briefing` — attach briefing snapshot to a chat
- `chat.schedule_handoff` — schedule an external specialist from a chat proposal
- `briefing.compile` — calls Alexandria /packet + renders briefing contract
- `briefing.inspect` — shows admitted/supporting/rejected sections; full rejected text only for human/debug views
- `proof.get` — retrieves route proof
- `artifact.write`
- `setup.chatgpt_mcp_guide` — generates a local setup guide for exposing Alexandria MCP to ChatGPT

Later tools:
- `github.pr.read` / `github.issue.read`
- `browser.open` / `browser.screenshot`
- `signal.notify`

Rule: Alexandria can prepare and schedule external work, but specialist harnesses own their own internal tools. The daemon records the schedule decision, launch profile, stdout/stderr/events, artifacts, and result links.

## Alexandria Core Integration

Use the existing Alexandria hook service:

```
GET  http://127.0.0.1:8767/health
GET  http://127.0.0.1:8767/memories
GET  http://127.0.0.1:8767/search
POST http://127.0.0.1:8767/packet
GET  http://127.0.0.1:8767/proof/{route_id}
POST http://127.0.0.1:8767/feedback
```

The harness wraps these calls via the `alexandria-client` package. The briefing renderer lives in the harness, not in Alexandria. This is intentional: Alexandria provides the admission engine; the harness defines the agent-safe rendering contract.

Core availability behavior:
- The daemon may start when Alexandria core is down, but enters `core_unavailable` degraded mode.
- In degraded mode, chats, stored runs, artifacts, and settings remain readable.
- New briefing compilation, proof lookup, and audience-export handoffs fail with clear errors until core health returns.
- The TUI shows core status continuously and retries `/health` in the background.
- `alexandria status` reports both daemon status and core status.

TypeScript/Python contract sync:
- Add fixture-based contract tests for `/health`, `/packet`, `/proof/{route_id}`, `/search`, and `/feedback`.
- Store representative Python hook responses as JSON fixtures in `packages/alexandria-client/fixtures`.
- The TypeScript client must parse fixtures before it is allowed to call the live service in tests.

Required client request shape for briefing compilation:

```json
{
  "query": "task text",
  "strategy": "helper-lazy",
  "workspace_id": "wrk_...",
  "audience": "local_agent"
}
```

`audience` is a harness contract first. The Alexandria client must detect whether the live `/packet` implementation supports it. If not, `audience != "local_agent"` must fail closed until Alexandria exposes audience-aware admission or the harness has enough permission metadata to filter safely before rendering.

## ChatGPT Handoff

ChatGPT handoff is a lightweight export path for when the user wants to continue in ChatGPT without wiring the full MCP app first.

User-facing flow:

```text
/handoff chatgpt "ask ChatGPT to critique this plan"
Alexandria creates handoff cgpt_123
Open: http://127.0.0.1:8795/api/handoffs/chatgpt/cgpt_123/open
```

The open page shows:
- handoff title;
- target prompt;
- included briefing id and route id;
- "Open ChatGPT" button;
- "Copy prompt" button;
- warning if the prompt contains local/private context;
- link to `/api/setup/chatgpt-mcp-guide`.

Prompt content:

```text
You are ChatGPT helping with Alexandria.

Task:
...

Context admitted by Alexandria:
...

Supporting context:
...

Rejected context metadata:
...

Route proof summary:
route_id=...

Requested output:
...
```

Best-effort link behavior:
- Prefer a ChatGPT URL that opens a new chat with the prompt prefilled if the current ChatGPT client supports it.
- Always provide a local fallback page with one-click copy because prompt-prefill URL behavior is not part of the documented OpenAI MCP/App contract.
- Do not generate a public ChatGPT shared link from Alexandria; shared links are snapshots created inside ChatGPT by the user.

CLI:

```powershell
alexandria chatgpt handoff --chat <chat_id> --briefing <briefing_id> --task "critique this architecture"
alexandria chatgpt open <handoff_id>
alexandria chatgpt copy <handoff_id>
```

Events:
- `chatgpt.handoff.created`
- `chatgpt.handoff.opened`
- `chatgpt.handoff.copied`

## Artifacts

Artifacts live under:

```
C:\alexandria\data\artifacts\<run_id>\
```

Expected files:
```
request.json
briefing.json
packet.json
proof.json
events.jsonl
stdout.log
stderr.log
final.md
files_changed.json
```

The daemon stores artifact metadata in SQLite and provides download/read endpoints for the frontend.

## Website Integration

The website should start as the Phase 0 neuron map from the existing Alexandria platform plan — a thin visual projection over existing memories and route artifacts, not a full run dashboard.

Phase 0 neuron map MVP:
- nodes from existing Alexandria memories;
- side panel with source/provenance/staleness/authority;
- manual link/unlink;
- briefing generation from selected nodes;
- create-memory-from-note.

The harness run dashboard comes later, as a client of the daemon's SSE stream.

## ChatGPT MCP Setup Guide

Alexandria should ship a generated local guide at:

```text
GET /api/setup/chatgpt-mcp-guide
alexandria setup chatgpt-mcp
```

Purpose: help the user expose Alexandria to ChatGPT as a remote MCP server / ChatGPT app when they want direct ChatGPT access to Alexandria tools.

Official-docs baseline:
- OpenAI documents remote MCP servers for ChatGPT Apps, deep research, and API integrations.
- Current docs use "apps" terminology; older "connectors" language may still appear.
- For ChatGPT setup, the docs point users to Apps SDK flows: quickstart, build MCP server, connect from ChatGPT, and authentication.
- ChatGPT connection uses a remote MCP server URL; local-only `127.0.0.1` is not enough for ChatGPT web. The guide should support a tunnel/dev URL for dogfood and a proper HTTPS URL for production.

Guide sections:
1. **Check local Alexandria**
   - verify core `/health`;
   - verify harness `/health`;
   - verify MCP endpoint path;
   - show current tunnel/public URL if configured.
2. **Choose exposure mode**
   - local dogfood tunnel: ngrok or equivalent;
   - production HTTPS: hosted endpoint with OAuth;
   - copy-only handoff: no MCP exposure.
3. **Configure ChatGPT App / MCP**
   - open ChatGPT settings/apps developer flow;
   - add remote MCP server URL;
   - configure auth if enabled;
   - test with a read-only Alexandria tool.
4. **Authentication**
   - dogfood: bearer token acceptable for private testing;
   - production: OAuth recommended;
   - never expose raw local secrets in tool JSON.
5. **Tools to expose first**
   - read-only: health, search, packet/briefing, proof;
   - feedback write: optional;
   - memory import/forget: not exposed until user explicitly enables.
6. **Verification prompts**
   - "Search Alexandria for current project state."
   - "Build a briefing for this task."
   - "Show the route proof summary."
7. **Troubleshooting**
   - tunnel down;
   - wrong token/OAuth callback;
   - ChatGPT cannot reach localhost;
   - tool schema too broad;
   - audience/export refusal.

Do not treat MCP setup as required for v0. ChatGPT handoff link/copy is the fast path; MCP app setup is the deeper integration path.

## Permissions

Permissions should be simple editable tiers, not a maze of fake ceilings.

Capability tiers:

| Tier | Default Use | Capabilities |
|------|-------------|--------------|
| `chat_only` | `@micro`, cheap model chat | no tools, no filesystem, no terminal |
| `read_only` | review, planning, repo inspection | read/search/list workspace |
| `workspace_write` | scheduled specialist handoffs that need edits | read/write selected workspace |
| `dev_agent` | trusted OpenCode/Codex/Pi-style specialist runs | workspace write + terminal + git + network |
| `full_trust_local` | user's explicit local override | all local capabilities, audited |
| `containerized` | experiments/untrusted child runs | capabilities defined by Docker/runner config |

Default stance:
- trusted local specialist targets can use `dev_agent` when the user selects them;
- Alexandria should be a better scheduler/control surface than "generic coding agent + Alexandria MCP", not a weaker coding clone;
- every run records the tier and effective capabilities;
- secrets are still daemon-owned and redacted;
- external AI briefing export still needs audience filtering because that is data-governance, not local tool policy.

## Data And Scale Plan

Source of truth:
- event log;
- records;
- provenance;
- capability profile history;
- route proofs;
- briefing history.

Indexes:
- FTS5 for exact text and lexical search;
- fielded embeddings for candidate generation (PolarKV sidecar per existing spec in Alexandria memory);
- optional compressed semantic sidecar later.

Two-level embeddings are useful, but not enough by themselves. The scalable shape is:

```
records/provenance/access
  -> lexical index
  -> fielded vector indexes
  -> candidate merge/dedupe
  -> D-ACCA admission
  -> briefing + route proof
```

The existing PolarKV spec (in Alexandria memory `cdb6e00c9f67`) defines the full sidecar plan: compressed semantic keys for candidate generation, lossless values/provenance for admission, codec roadmap, and harness metrics. Reference that spec rather than duplicating it here.

Scalability hooks for future experiments:
- Treat source data as immutable/read-only by default.
- Allow derived overlays: annotations, normalized records, links, user labels, generated summaries, and copy-on-write transforms live in harness/Alexandria overlay tables instead of rewriting original sources.
- Keep overlays addressable by source id + transform id so lh-D-ACCA or future engines can build management layers on top of read-only corpora.
- The harness should store run/chat/briefing operations; Alexandria core should own memory/provenance/admission overlays.

## Development Milestones

### Milestone 0: Skeleton
- Create repo layout under `C:\alexandria`.
- Add TypeScript/Node CLI entrypoint.
- Add TypeScript/Node daemon entrypoint.
- Spike Pi package imports for CLI args, sessions, and TUI primitives.
- Apply the Milestone 0 stack gate: continue with TypeScript/Node only if Pi UX/session pieces can be separated cleanly from Pi tool-loop ownership; otherwise switch to Python Textual/prompt_toolkit before Milestone 1.
- Add shared config loader (including ProcessSpec validator).
- Add SQLite initialization with full schema (including `integrations`, `handoffs`, `briefings`, `seq`, crash recovery fields, `audience_grants`, capability tiers, and event idempotency index).
- Add `GET /health`.
- Add `alexandria status`.
- Add `alexandria` chat TUI stub that shows daemon/core status, opens a composer, and exits cleanly.

Done when:
- Stack gate decision is recorded in `IMPLEMENTATION_SPEC.md`.
- `alexandria harness start` starts localhost daemon.
- `alexandria status` reports daemon and Alexandria core status.
- Running `alexandria` opens the chat-first TUI instead of printing help.
- SQLite schema passes migration tests.

### Milestone 1: Workspaces And Integrations
- Add workspace CRUD.
- Add integration registry with role field, default tier, and ProcessSpec fields (no command_template).
- Add provider auth refs and secret binding validation (`secret_env_refs`, `secret_file_refs`).
- Add `openai_compatible` provider with base_url/chat_path/model/api_key_ref.
- Add `local_command` as a structured test adapter (ProcessSpec-based).
- Add integration test command.
- Add interactive setup flow: choose workspace, add model provider, add specialist target, test integrations, save defaults.

Done when:
- `alexandria workspace add C:\ivy --name ivy` persists.
- `alexandria integration add openai-compatible --role micro --base-url ... --model ...` persists and test-calls the endpoint.
- `alexandria integration add local-command --role specialist --tier dev_agent --executable ...` persists with ProcessSpec and default tier.
- `alexandria integration test local-command` emits events.
- A first-time user can configure workspace + integrations from the chat TUI without copying long commands.
- `@micro` can answer one chat message through the configured micro provider.

### Milestone 1.5: Chat Spine
- Add `chats` and `chat_messages` migrations.
- Add chat API endpoints.
- Add chat events (`chat.created`, `chat.message.sent`, `chat.agent.reply`, `chat.handoff.proposed`).
- Add agent mention parsing and slash command parsing.
- Persist transcripts and link messages to briefings/runs.

Done when:
- `alexandria` opens a chat, accepts a message, persists it, gets a `@micro` reply, and can reload the transcript.
- `/brief`, `/proof`, and `/runs` work inside the chat shell.

### Milestone 2: Alexandria Briefing Integration
- Add Alexandria core client (`alexandria-client` package).
- Implement briefing renderer: calls `POST /packet` (strategy=helper-lazy), transforms response into the structured contract defined above.
- Add `audience` handling: `local_agent` works first; `external_ai` and `website` fail closed until filtering is proven.
- Render agent-safe Markdown with hard section boundaries (ALLOWED / SUPPORTING / REJECTED METADATA).
- Exclude rejected memory text from normal agent Markdown; expose full rejected text only in human/debug inspection.
- Add `briefing.compile` and `briefing.inspect` CLI commands.
- Store rendered briefing JSON + agent Markdown in harness SQLite.
- Expose route proof retrieval.

Done when:
- CLI can compile a briefing for a workspace task.
- The briefing JSON shows admitted, supporting, and rejected sections with correct labels.
- The rendered Markdown includes explicit section boundaries and no rejected raw text by default.
- `briefing compile --audience external_ai` fails closed until audience filtering is implemented.
- The route proof can be inspected later.

### Milestone 3: Handoff And Run Lifecycle
- Add handoff create with briefing attachment.
- Add handoff table/API lifecycle: proposed -> scheduled -> launched -> completed/rejected/failed.
- Add process manager that validates ProcessSpec and never shells out.
- Add policy checks for `write_mode`, `network_mode`, and secret binding before launch.
- Add specialist target selection.
- Attach briefing to handoff/run.
- Capture stdout/stderr.
- Write events with monotonic `seq`, actor, workspace_id, idempotency_key.
- Implement SSE event stream using `seq` as event id for replay-safe resume.
- Implement run watch / stop / inspect.
- Add chat-driven handoff proposals and inline run watch pane.
- Implement crash recovery: on daemon restart, scan for running runs, apply recovery_policy.

Done when:
- A local command specialist run can execute with a briefing attached, stream events via SSE, stop cleanly, and leave artifacts.
- From `alexandria`, the user can type `@specialist do X`, review the handoff preview, schedule the run, and watch it without retyping command flags.
- Killing the daemon mid-run and restarting correctly marks the run failed (or reattaches if policy permits).

### Milestone 4: First Real Specialist Adapter
- Add `opencode_go` or Pi/Codex specialist target.
- Configure via ProcessSpec fields (executable, args, cwd, network mode, etc.).
- Use credential refs for any auth material; no plaintext provider secrets in config or events.
- Inject task and rendered briefing Markdown.
- Capture transcript.
- Store final output.

Done when:
- A real specialist harness can be scheduled from CLI with an Alexandria briefing attached, and Alexandria observes the run without owning its coding loop.

### Milestone 5: ChatGPT Handoff And MCP Guide
- Add ChatGPT handoff renderer.
- Add `chatgpt_handoffs` persistence.
- Add local handoff open page with prompt preview, copy, and ChatGPT-open button.
- Add `alexandria chatgpt handoff/open/copy`.
- Add generated ChatGPT MCP setup guide.
- Add setup checks for local health, public URL/tunnel, auth mode, and exposed tool list.

Done when:
- From chat, `/handoff chatgpt ...` creates a prompt artifact and local open page.
- The user can click/copy into ChatGPT even if URL prompt prefill is unsupported.
- `alexandria setup chatgpt-mcp` prints a current setup guide and verifies local health/tunnel prerequisites.

### Milestone 6: Website / Neuron Map
- Implement Phase 0 neuron projection over Alexandria memories.
- Add SSE event stream endpoint with `Last-Event-ID` resume.
- Add CORS allowlist.
- Add pairing token flow.
- Add approval endpoints.
- Basic run event viewer as daemon client.

Done when:
- A website can pair with the daemon, view the neuron map, and create a run.

### Milestone 7: External Tools
- Add git tools.
- Add workspace fs tools.
- Add GitHub read-only adapter.

Done when:
- Tool requests are visible, policy-checked, logged, and replayable.

## Test Plan

Minimum automated tests:
- database migrations (full schema including integrations, handoffs, briefings, seq, crash recovery, audience_grants, tiers, idempotency index);
- stack gate test result recorded before Milestone 1;
- schema naming consistency (`integrations`, not mixed `providers`);
- handoff lifecycle persistence and API transitions;
- event append and projection with monotonic seq;
- event idempotency (duplicate idempotency_key skipped);
- SSE resume from Last-Event-ID;
- TUI SSE client resumes from `Last-Event-ID` and renders run/handoff panes;
- Alexandria core degraded mode: daemon starts, read-only surfaces work, briefing compile fails clearly;
- TypeScript Alexandria client parses Python hook fixtures;
- event retention/prune policy preserves referenced artifacts/proofs;
- workspace path validation;
- chat TUI starts, renders status, opens composer, and handles quit without daemon duplication;
- interactive setup saves default workspace/provider/audience;
- chat persistence creates and reloads `chats` / `chat_messages`;
- mention routing (`@micro`, `@specialist`, `@reviewer`, `@alexandria`);
- slash command parsing (`/brief`, `/handoff`, `/schedule`, `/handoff chatgpt`, `/proof`, `/runs`, `/approve`);
- ChatGPT handoff prompt renderer with fixture briefing/proof input;
- ChatGPT handoff local open page includes prompt preview, copy fallback, and ChatGPT-open link;
- ChatGPT MCP setup guide renders local health, URL/tunnel, auth mode, and tool exposure checklist;
- micro provider health check and one-turn chat response;
- ProcessSpec field validation (reject shell templates, validate network_mode, write_mode);
- ProcessSpec secret binding validation and log redaction;
- network_mode profile behavior (full is normal for trusted runs; none is enforceable only with runner backend);
- integration registry validation (including role, default tier, ProcessSpec fields);
- capability tier mapping to ProcessSpec fields and run tier snapshots;
- briefing compile wrapper with fixture packet response (mock Alexandria /packet);
- briefing rendering contract (all sections present, labels correct, Markdown boundaries present);
- briefing persistence in `briefings` table;
- rejected evidence handling (raw rejected text absent from agent Markdown by default);
- audience gate behavior (`external_ai` fails closed until filtering support is detected);
- local command run lifecycle with briefing attachment;
- stop run;
- crash recovery: simulate daemon death, verify run marked failed;
- artifact creation;
- SSE/event stream ordering;
- CLI JSON output stability;
- quota budget tracking;
- audience grant enforcement (default deny for non-local export, audience-specific briefing_export).

Manual smoke tests:

```powershell
alexandria harness start
alexandria status
alexandria
alexandria workspace add C:\ivy --name ivy
alexandria integration add local-command --role specialist --executable powershell --args "-NoProfile","-Command","Write-Output hello" --cwd-workspace --network none
alexandria briefing compile --workspace ivy --task "hello world" --audience local_agent
alexandria handoff create --workspace ivy --target local-command --task "hello"
alexandria schedule <handoff_id>
alexandria chatgpt handoff --briefing <briefing_id> --task "critique this briefing"
alexandria setup chatgpt-mcp
alexandria run watch <run_id>
alexandria run inspect <run_id>
```

## Open Decisions

| Decision | v1 Default | v2 Recommendation |
|----------|-----------|-------------------|
| First real specialist target | TBD | OpenCode, Pi, or Codex CLI as scheduled external specialist; low-risk target first |
| Event stream | SSE first | SSE first; `seq` as event id for replay-safe resume |
| Secret storage | TBD | Windows Credential Manager for auth_ref; env-only for smoke tests |
| Alexandria strategy | packet compile only | helper-lazy briefing as default; strict D-ACCA as opt-in |
| Integration naming | interchangeable providers | model providers vs specialist targets, role-mapped with quota awareness |
| Website scope | run dashboard | Phase 0 neuron map first; run viewer second |
| CLI daily UX | command-only | chat-first TUI with scriptable commands underneath |
| Pi CLI relationship | unclear | Pi is the CLI UX basis, not the Alexandria runtime or provider by default |
| ChatGPT integration | later handoff idea | two paths: prompt/link/copy handoff first; remote MCP/App setup guide second |
| Harness stack | Python stdlib/uv | gated decision: TypeScript/Node only if Pi UX/session reuse is clean; otherwise Python Textual/prompt_toolkit |
| Repo location | `C:\alexandria` new or inside `C:\ivy` | New `C:\alexandria` repo; Alexandria engine stays at `C:\ivy-data\alexandria` |
| Process model | shell command_template strings | structured ProcessSpec; never `shell=True` |
| Crash recovery | unspecified | runs table has pid, heartbeat, lease, recovery_policy; default mark_failed |
| Capability enforcement | asserted but not modeled | capability tiers are local execution authority and are snapshotted on handoffs/runs |
| Audience export enforcement | mixed with local execution | `audience_grants` only govern non-local briefing export |
| Secret binding | unclear | provider `auth_ref` plus ProcessSpec `secret_env_refs` / `secret_file_refs`; daemon resolves and redacts |
| Network isolation | implied by `network_mode` | normal trusted runs can use full network; true isolation is optional Go/Docker runner work |
| OpenRouter | listed as provider adapter | model API for Alexandria chat/assessment, not a specialist execution harness |
| Briefing endpoint | assumed to exist | explicit: harness-side renderer over existing `/packet` |

## What Changed From v1

| Area | v1 | v2 |
|------|----|----|
| Core primitive | packet compile | briefing renderer over /packet (harness-side, not a new endpoint) |
| Integration model | generic, interchangeable providers | model providers for chat/assessment; specialist targets for actual coding/tool execution |
| Process security | command_template shell string | structured ProcessSpec; never shell=True |
| Alexandria role | side integration | spine — briefings rendered from /packet, attached to every run |
| Packet storage | harness SQLite owns packets table | Alexandria owns packets; harness stores refs + rendered briefing |
| Event replay | no monotonic ordering | seq INTEGER PRIMARY KEY AUTOINCREMENT as SSE event id |
| Event safety | no idempotency, no actor | idempotency_key, actor, workspace_id, parent_event_id, command_id, unique idempotency index |
| Crash recovery | not modeled | pid, process_group_id, heartbeat, lease_owner, recovery_policy |
| Access policy | asserted but no mechanism | capability tiers for local execution; audience_grants for external export |
| Briefing rendering | no contract | structured sections with agent-safe Markdown boundaries; rejected raw text excluded from agent context |
| Briefing persistence | only refs | `briefings` table stores rendered contract and agent Markdown snapshot |
| Credential handling | plaintext risk | daemon-owned secret refs with redaction and temp-file cleanup |
| OpenRouter | listed as provider adapter | removed; requires harness-side tool loop (future work) |
| Website | blank-slate run dashboard | Phase 0 neuron map over existing memories first |
| CLI UX | repeated terminal commands | `alexandria` opens persistent Pi-style chat TUI with agent mentions and run watch |
| Chat data | absent | `chats` and `chat_messages` tables linked to briefings and runs |
| Harness stack | Python-only | hard Pi reuse gate before committing to TypeScript/Node |
| Policy model | restrictive grants | editable capability tiers, audited; trusted local runs can be powerful |
| Cheap model path | unclear | OpenAI-compatible provider first for DeepSeek/OpenRouter/local endpoints |
| Child isolation | implied parent concern | optional Go/Docker runner for child processes, not parent daemon |
| ChatGPT handoff | absent | local prompt artifact + ChatGPT-open/copy page; no public shared link generated by Alexandria |
| ChatGPT MCP setup | absent | generated setup guide for remote MCP/App connection, tunnel/OAuth/read-only tools first |
| Admission strategy | not specified | helper-lazy default; strict D-ACCA opt-in |
| Scale/vector plan | described inline | references existing PolarKV spec in Alexandria memory |
| Identity | harness = Alexandria | harness consumes Alexandria; distinct layer, rename TBD |
| First specialist target | undecided | OpenCode/Pi/Codex target, chosen for easiest scheduling and observation |

## Recommendation

Build the harness as a briefing-first control board and scheduler. Alexandria provides the admission engine via `/packet`; the harness provides the chat/control surface, rendering contract, handoff packet, scheduling, observation, and audit trail. Specialist tools provide coding/execution. The naming should change before ship to avoid identity collision with the context-admission layer. The first successful demo should be:

```
1. Start daemon.
2. Register C:\ivy as a workspace.
3. Build/import the Pi-style CLI surface: interactive chat, initial-message args, `@file` attachments, `--print`, `--mode`, and session controls.
4. Register one `openai_compatible` micro provider and one specialist target with ProcessSpec (no shell strings).
5. Open `alexandria` and chat with `@micro` through the configured micro provider.
6. Compile an Alexandria briefing from chat (`/brief`) and store the briefing snapshot.
7. Create a ChatGPT handoff from that briefing and open/copy it into ChatGPT.
8. Ask `@specialist` to do a task; show a handoff/schedule preview instead of auto-spawning a process.
9. Schedule the specialist run with that briefing's Markdown injected.
10. Stream run output into the CLI chat/run pane via SSE with replay-safe seq.
11. Store chat messages, events (with idempotency keys), logs, briefing, packet, proof, ChatGPT handoff, and final artifact.
12. Kill daemon mid-run, restart, verify run marked failed via recovery policy.
13. Verify rejected raw text is absent from agent Markdown by default.
14. Verify `--audience external_ai` fails closed until audience filtering is implemented.
15. Inspect the run after completion.
```

That proves the control-board spine. Everything else can become integrations.
