# Alexandria CLI Surface And Agent Tools

This file is the compact UX/tooling reference for the implemented Alexandria harness. It is not a greenfield wish list. The full architecture remains in `plan-v2.md`; the current build decision lives in `IMPLEMENTATION_SPEC.md`.

## Product Boundary

Alexandria is not a coding agent. It is the context admission and handoff control layer.

Core loop:

```text
memory/source -> candidates -> admission -> briefing -> route proof -> handoff/run -> post-run capture -> durable memory/checkpoint
```

Alexandria prepares context, explains why context was admitted, tracks state, and schedules specialist tools such as Codex, OpenCode, Pi, ChatGPT, or other harnesses. Specialist tools own coding loops.

## Current Stack

The v0 implementation is Python 3.11 end to end:
- Python daemon.
- Python CLI.
- SQLite operational store.
- Standard-library HTTP API.
- Basic clear-screen transcript TUI.

Pi remains a UX reference, but v0 does not import Pi internals or `@earendil-works/pi-tui`. That was the stack-gate decision recorded in `IMPLEMENTATION_SPEC.md`. A future TUI can revisit Pi TUI only after the daemon/API surface is stable; it is not a v0 requirement.

## Current TUI Rule

The CLI is a first-class user interface, not a debug shell.

Target feel:
- Compact transcript.
- Small status/state receipts.
- Commands on demand.
- No permanent right-side context/tools wall.
- No admin-console sprawl.
- No multi-agent fan-out from casual chat.

The current Python TUI is intentionally basic: clear screen, print recent chat, print compact state, read input. That is acceptable for v0. “Do not build a terminal dashboard” means do not turn the default interface into a permanent multi-pane admin control center. Inline run watching or compact state receipts are fine when the user asks for them. The status bar shows current mode as `[chat]`, `[brief]`, or `[build]`.

## Implemented Chat Slash Commands

These exist now in `server.py` chat routing:

```text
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
```

The local CLI loop also exits on:

```text
/q
/quit
q
```

Notes:
- `/tools` currently lists recent model tool calls, not the full command catalog.
- `/approve` with no id lists pending approvals.
- `/handoff` creates a handoff; `/schedule` launches it.
- `/handoff chatgpt` creates prompt/open/copy artifacts.

## Implemented Scriptable Surface

The built CLI/API surface includes:
- setup and daemon status/start flows;
- workspace CRUD;
- integration add/list/inspect/test/remove/auth update;
- briefing compile/inspect;
- proof inspect;
- handoff create/list/inspect/reject/schedule;
- ChatGPT handoff/open/prompt/setup guide;
- run list/watch/stop/inspect/events/artifacts;
- approvals;
- doctor diagnostics;
- chat continuation through the TUI/REPL.

Treat this as the v0 baseline. Any new command should map to an implemented daemon API and a test.

## Implemented Agent Tool Loop

The current model tool loop is only for `@micro` / `@reviewer` reasoning lanes. It is not a coding-agent loop.

Implemented read-only Alexandria tools exposed to model turns:

```text
alexandria_status
alexandria_search_memories
alexandria_list_memories
alexandria_pick_memories
alexandria_get_proof
```

This is enough for cheap model lanes to ground answers in Alexandria context. It deliberately does not expose write/destructive tools to the model.

## Deterministic Provider Reality

`deterministic_reply` is a test/local fallback. It cannot perform real strategy selection or deep reasoning. Claims such as “the agent can choose helper-lazy vs d-acca” only apply when a real OpenAI-compatible micro/reviewer provider is configured.

Until then:
- strategy choice should be explicit in code defaults or user command paths;
- deterministic fallback is only for smoke tests and basic local flow.

## What The Agent Can Infer

Do not create dedicated top-level commands for things the agent can infer from current context and available tools.

With a real model provider, the agent can infer:
- when to search memories;
- when to compile a briefing;
- when to inspect proof;
- how to explain admitted/supporting/rejected evidence;
- when to propose a handoff;
- how to summarize run output;
- how to suggest durable memory candidates after a run;
- how to propose feedback when context was wrong.

Rule: if it is just reasoning over already available data, make it agent behavior, not a user command.

## v0.1 Command Candidates

Build only the commands that unlock clear user workflows or resolve current friction.

Priority candidates:

```text
/new
/clear
/exit
/mode <chat|brief|build>
/watch <run_id>
/stop <run_id>
/approvals
/context
/copy
/export
/doctor
```

Why:
- `/new`, `/clear`, `/exit` are basic interface hygiene.
- `/mode` gates specialist handoffs and process launches behind an explicit user choice. Prevents casual chat from consuming expensive specialist quota.
- `/watch` and `/stop` match already implemented run APIs.
- `/approvals` makes existing approval state discoverable.
- `/context` can show the latest briefing/proof/run receipt without creating new backend concepts.
- `/copy` and `/export` wrap existing ChatGPT/run/artifact outputs.
- `/doctor` already exists scriptably and should be reachable from chat.

## v0.2 Command Candidates

These are useful, but should not block v0.1.

```text
/compact
/model
/permissions
/fullaccess
/memory
/review
```

Definitions before implementation:
- `/compact`: summarize the current chat into a durable session summary and optionally start a clean continuation. It is transcript/context compaction, not memory import.
- `/model`: select the configured model within the current role/integration. `/agent` selects role; `/model` selects backing model for that role.
- `/permissions`: inspect or adjust the current capability profile.
- `/fullaccess`: session-scoped override that permits `full_trust_local` operations for this chat/workspace. It must not mutate integration defaults silently.
- `/memory`: user-approved memory search/import/feedback workflow. Import remains explicit.
- `/review`: route a target through the reviewer lane without scheduling external work.

## Explicitly Defer

These are real concepts but should not be top-level v0 commands:

```text
/admission
/route-compare
/stale
/conflicts
/audience
/export-check
/operating-packet
/postrun
/capture-result
/eval
/polarkv
/overlay
/node
/proposal
/ledger
/clients
/oauth
/mcp
/skill
/recipe
/web
/test
/login
/logout
/whoami
/update
```

Most should surface through `/brief`, `/context`, `/proof`, `/memory`, `/runs`, `/export`, or `/doctor` first.

Example:

```text
This briefing has 2 stale candidates and 1 rejected conflict.
Open details with /context.
```

```text
I found 3 durable outcomes from the run.
Use /memory import when you want to save them.
```

## Tool Policy

Current model tools should stay read-only for `@micro` / `@reviewer`.

Future terminal tools are allowed only when tied to explicit capability state:
- `chat_only`: no terminal.
- `read_only`: no terminal execution.
- `dev_agent`: structured process launch for trusted specialist runs.
- `full_trust_local`: explicit local override for shell-profile commands.

If `/fullaccess` is implemented, it should be a session/workspace override with an audit event. It should not silently rewrite `integrations.default_tier`.

## Session Modes

A simple question should not spin up a specialist harness. Modes gate what the session can initiate regardless of mentions or default integration role.

Three modes:

| Mode | Allowed | Blocked | Default |
|------|---------|---------|---------|
| `chat` | `@micro` conversation, `/brief`, `/proof`, `/status`, `/context`, `/help`, read-only Alexandria tools | `@specialist` routing, `/handoff` (local/specialist), `/schedule`, `/approve`, `/watch`, `/stop`, `/export`, `/copy`, `/fullaccess` | ✓ |
| `brief` | Everything in `chat`, plus `/handoff chatgpt`, `/export`, `/copy`, `/memory`, `/doctor` | `@specialist` routing, `/handoff` (local/specialist), `/schedule`, `/approve`, `/fullaccess` | |
| `build` | Everything — handoffs, scheduling, approvals, specialist runs | Nothing (user's explicit choice) | |

Mode transitions produce an audit event. Mode is session-scoped and written to `chats.session_mode` on creation with default `chat`.

Behavior rules:
- `@specialist` in `chat` mode replies: *"Specialist handoffs require build mode. Switch with /mode build."*
- `@specialist` in `brief` mode replies: same gate. Briefing + export is allowed; process launch is not.
- `/handoff local ...` and `/handoff @specialist ...` are gated behind `build`.
- `/handoff chatgpt ...` is allowed in `brief` and `build` — it exports context without launching a local process.
- `/schedule` is only reachable in `build`.
- `/mode` with no argument shows the current mode.
- `/mode build` transitions to build mode. If the session has pending approvals or running specialists, the transition is allowed (mode gates initiation, not observation).
- `/mode chat` or `/mode brief` does not stop already-running specialist runs. It gates future launches.
- The TUI status bar shows current mode: `[chat]`, `[brief]`, `[build]`.
- `alexandria --mode build "review the plan"` starts a session in build mode directly for power users.

Schema change: `chats.session_mode TEXT NOT NULL DEFAULT 'chat'`.

Implementation order: mode system goes in before `/watch`, `/stop`, and `/approvals` (v0.1 step 3.5). It is simpler than those commands and prevents accidental specialist consumption from casual chat.

## Skills And Recipes

Skills and recipes are useful later, but not a v0 surface.

Keep them deferred until:
- the chat command surface is stable;
- the real micro/reviewer provider is configured;
- there is a concrete recurring workflow worth packaging.

Good future skill examples:
- `summarize-run`
- `review-handoff`
- `extract-durable-memory`
- `brief-for-codex`
- `brief-for-chatgpt`
- `route-proof-review`

## Alexandria-Native Future Concepts

Alexandria MCP memory points to important future product primitives:
- context packet cockpit;
- route proof timeline;
- memory inbox;
- source governance;
- project operating packet;
- transcript importers;
- post-run capture;
- admission evals;
- PolarKV sidecar;
- neuron board / graph patch proposals;
- context ledger;
- OAuth and scoped clients.

These belong in future UX once the minimal control-board loop is stable.

## Do Not Build

Avoid:
- a terminal admin dashboard;
- permanent tool/context panels;
- generic memory browser UX;
- separate coding-agent loop inside Alexandria;
- top-level commands for every internal operation;
- auto-running specialists from casual chat — default mode is `chat`; specialist launches require `/mode build`;
- hidden trust decisions.

## Near Build Order

1. Keep v0 command surface stable and tested.
2. Improve the Python transcript TUI without changing architecture.
3. Add `/new`, `/clear`, `/exit`.
4. Add `/mode chat|brief|build` with gating on `@specialist`, `/handoff`, and `/schedule`. Schema migration for `chats.session_mode`.
5. Add `/watch`, `/stop`, `/approvals`, `/context`.
6. Add `/copy`, `/export`, `/doctor` in chat.
7. Define and then implement `/compact`, `/model`, `/permissions`, `/fullaccess`, `/memory`, `/review`.
8. Only then revisit richer TUI rendering or Pi TUI.

