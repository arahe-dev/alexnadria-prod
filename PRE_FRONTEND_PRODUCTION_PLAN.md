# Alexandria Pre-Frontend-Production Plan

Status: corrected planning artifact  
Last verified: 2026-05-22 from repo files and local inventory commands  
Scope boundary: **stop immediately before production frontend / neuron-board build-out**

> Correction from first draft: the active implementation path is **Python 3.11+ v0 hardening**, matching `IMPLEMENTATION_SPEC.md` and `plan-v2.md`. Rust/Go remain possible later directions, but they are not the pre-frontend-production baseline unless a new stack-gate ADR explicitly reverses the current decision.

---

## 0. Review Of Reported P0/P1/P2 Issues

| ID | Severity | Review | Plan change |
|---:|---|---|---|
| 1 | P0 | Valid. The earlier draft contradicted the current stack gate. `IMPLEMENTATION_SPEC.md` says the daemon, CLI, SQLite storage, HTTP API, and deterministic tests are Python 3.11/stdlib for the active slice. `plan-v2.md` says Rust/Go are deferred: Go only for an optional child runner later, and Rust/Go should be revisited after protocol stabilization. | This plan now treats Python hardening as the baseline. Rust/Go are moved to an optional post-gate transition section with explicit trigger criteria and ADR requirement. |
| 2 | P0 | Valid. The quality slider and mitigation ideas were already designed in `docs/admission-quality-spec.md` and `docs/quality-slider-stress-test.md`. | Those docs are now cited as source design material. This plan only operationalizes them into contracts/tests; it does not claim rediscovery. |
| 3 | P0 | Valid. The earlier schema section ignored the implemented harness schema in `src/alexandria_harness/db.py`. | This plan adds an old/current-to-target migration table and treats the current SQLite schema as the baseline, not disposable scaffolding. |
| 4 | P1 | Valid. The prototype is shipping real behavior with passing tests and durable artifacts under `data/artifacts/`. | This plan adds a preservation/export/migration phase for `data/harness.sqlite3`, run artifacts, ChatGPT handoff artifacts, proofs, packets, and event history. |
| 5 | P1 | Valid. Deferring the engine boundary while making Go depend on Rust was inconsistent. | The pre-frontend boundary is now locked: Python harness talks to existing Alexandria core over the current local hook/API boundary. If a future Rust engine exists, it must first run as a local service in shadow mode; no FFI dependency for the pre-frontend plan. |
| 6 | P1 | Valid. The live corpus behind `127.0.0.1:8767` cannot be treated as fixtures. | This plan keeps the live core as source of truth and adds a non-destructive export/snapshot/shadow-validation path before any future migration. |
| 7 | P1 | Valid. A two-language rewrite is too much baseline risk for a solo project with a working Python stack. | This plan emphasizes incremental Python hardening. Rust/Go are optional later tracks with separate estimates. |
| 8 | P2 | Valid. The first draft asserted a secret audit without listing evidence. | This plan includes a non-secret audit inventory by file/line/category. Actual secret values are intentionally not reproduced. |
| 9 | P2 | Partly valid. `apps/tui/src/tui-layout.js`, `daemon-client.js`, and `render-test.js` do exist in the current working tree. The concern is that `plan-v2.md` describes a Python basic TUI while the tree also has a JS TUI experiment. | This plan explicitly treats JS TUI files as an experimental thin client unless promoted; the canonical v0 stack remains Python CLI/TUI. |
| 10 | P2 | Valid. The earlier plan had no time estimate. | This plan adds solo-dev estimates and a cheaper Python-hardening path. |
| 11 | P2 | Valid. `quality` and `effective_tier` are different concepts. | This plan preserves `requested_tier`/`effective_tier` for execution authority and maps context quality to `briefings.render_policy_json` / briefing metadata, not as a replacement for capability tiers. |

---

## 1. Source Of Truth And Provenance

This plan is derived from these repo-local sources:

- `IMPLEMENTATION_SPEC.md`
  - Records the active stack gate: Python 3.11/stdlib daemon, CLI, SQLite storage, HTTP API, and deterministic tests.
  - Explicitly lists website UI, Go/Docker child runner, feedback/import/forget writes, and broader external grants as non-goals for the current slice.
- `plan-v2.md`
  - Defines the harness as a briefing-first control board and scheduler.
  - Keeps existing Alexandria core serving `127.0.0.1:8767`.
  - Keeps harness daemon/v0 CLI in Python.
  - Reserves Go for a future optional child-process runner.
  - Defines capability tiers with `requested_tier` on handoffs and `effective_tier` on runs.
- `CLI_SURFACE_AND_AGENT_TOOLS.md`
  - Documents implemented slash commands and scriptable CLI/API surfaces.
  - Reinforces that the TUI should stay compact and not become a dashboard.
- `src/alexandria_harness/db.py`
  - Current harness SQLite schema, `SCHEMA_VERSION = 3`.
- `src/alexandria_harness/server.py`
  - Current daemon API and behavior.
- `docs/admission-quality-spec.md`
  - Source design for quality slider, tiered embeddings, feedback counters, PolarKV-ready candidate generation.
- `docs/quality-slider-stress-test.md`
  - Source design for quality failure modes and mitigations: header transparency, wrong-feedback gating, `briefing.assess`, handoff quality floor, forced high-quality bumps.
- `data/artifacts/`
  - Real run, packet, proof, prompt, and ChatGPT handoff artifacts that must not be discarded.

Assumptions in this plan are called out as assumptions. Existing behavior is treated as factual only when backed by the files above or by current local inventory.

---

## 2. Corrected Product And Architecture Boundary

Alexandria is the **context admission and handoff control layer**.

Core loop:

```text
memory/source -> candidates -> admission -> briefing -> route proof -> handoff/run -> post-run capture -> durable memory/checkpoint
```

Alexandria should not be turned into:

- a generic RAG search box,
- a dashboard-first product,
- a full coding-agent runtime,
- a production neuron-board before contracts and backend semantics stabilize.

### 2.1 Active Pre-Frontend Architecture

```text
existing Alexandria core hook/API service
127.0.0.1:8767
- live D-ACCA/context corpus
- packet/proof behavior
- source of truth for existing memories
        |
        v
Python 3.11 harness daemon
src/alexandria_harness/server.py
- sessions/chats/messages
- briefings rendered from core packets
- handoffs/runs/approvals/events/artifacts
- local HTTP API and SSE
- CLI/TUI backing service
        |
        v
Python CLI + basic Python TUI + optional experimental JS TUI
- thin clients only
- no permanent dashboard panes
- no canonical state outside daemon DB
```

### 2.2 Deferred Architecture Track

Rust/Go may still be desirable later, but not as a prerequisite for frontend readiness.

Deferred possibilities:

- Rust engine/core after packet/proof/admission contracts and evals stabilize.
- Go child-process runner for Windows process-tree control, sandboxing, Docker profiles, and heartbeat reporting.
- Go harness rewrite only if the Python daemon cannot meet reliability/maintainability requirements after the v0 hardening path.

A Rust/Go transition requires a new ADR that answers:

1. What changed since `IMPLEMENTATION_SPEC.md` and `plan-v2.md`?
2. Which current Python APIs and SQLite tables are preserved?
3. What is the live data migration path?
4. How are existing artifacts/proofs/runs preserved?
5. What test/eval parity gate must pass before cutover?
6. What user-facing improvement justifies the rewrite cost?

---

## 3. Current Working Baseline To Preserve

### 3.1 Current Harness DB

The implemented harness DB is `data/harness.sqlite3`, created by `src/alexandria_harness/db.py`.

Current schema families:

- `workspaces`
- `integrations`
- `chats`
- `chat_messages`
- `briefings`
- `handoffs`
- `chatgpt_handoffs`
- `runs`
- `events`
- `artifacts`
- `tool_calls`
- `approvals`
- `audit_events`
- `audience_grants`
- `schema_migrations`

This schema is not throwaway. Future schema work should be additive migrations from version 3 unless a deliberate migration/export path exists.

### 3.2 Current Artifact History

The current tree contains durable artifacts under `data/artifacts/`, including:

- ChatGPT prompt artifacts:
  - `data/artifacts/chatgpt/cgpt_001/prompt.txt`
  - `data/artifacts/chatgpt/cgpt_002/prompt.txt`
  - `data/artifacts/chatgpt/cgpt_003/prompt.txt`
  - `data/artifacts/chatgpt/cgpt_004/prompt.txt`
- Run artifacts:
  - `data/artifacts/run_001/`
  - `data/artifacts/run_002/`
  - `data/artifacts/run_003/`
  - `data/artifacts/run_004/`
  - `data/artifacts/run_005/`
  - `data/artifacts/run_006/`
  - `data/artifacts/run_007/`
  - `data/artifacts/run_008/`
  - `data/artifacts/run_009/`

Common run artifact files include:

- `briefing.json`
- `briefing.md`
- `packet.json`
- `proof.json`
- `prompt.md`
- `request.json`
- `events.jsonl`
- `stdout.log`
- `stderr.log`
- `final.md`
- `files_changed.json`

Plan implication: migrations and backend changes must preserve DB rows and artifact file references. They must not regenerate or discard historical packets/proofs.

### 3.3 Current Tests

The active test baseline should remain the v0 regression gate:

```bash
PYTHONPATH=C:/alexandria/src python -m unittest discover -s tests -v
cd apps/tui && npm run check
cd apps/tui && node src/render-test.js
```

The first command currently needs `PYTHONPATH`; fixing packaging/test invocation is a useful hardening task, but not a reason to rewrite the stack.

---

## 4. Secret / Credential Audit Inventory

This is an inventory only; actual secret values are intentionally omitted.

Local scan categories found:

| Path | Location | Category | Action |
|---|---:|---|---|
| `alexandria.cmd` | line 6 | hardcoded micro API key env assignment | Move to ignored local config or require caller env. |
| `apps/tui/alexandria-tui.cmd` | line 6 | hardcoded micro API key env assignment | Move to ignored local config or require caller env. |
| `apps/tui/configure_provider.py` | line 16 | API-key env-name handling | Confirm it stores env var names only, never values. |
| `tests/test_minimum_flow.py` | multiple test lines | fake test secrets / bearer assertions / child secret isolation fixtures | Keep if fake-only, but isolate literals in test fixtures and ensure no real value appears in logs/artifacts. |
| `tests/__pycache__/...` | generated bytecode | stale fake secret literals from tests | Ignore or remove generated cache from repo/worktree if tracked; ensure `__pycache__/` stays ignored. |

Phase 0 cannot be considered complete until the `.cmd` launchers no longer contain hardcoded key values.

---

## 5. Pre-Frontend Goals

Before production frontend/neuron-board work, the project should have:

1. Stable contracts for packets, proofs, briefings, events, approvals, handoffs, runs, artifacts, command palette entries, and chat views.
2. Additive harness DB migrations from the current schema.
3. Non-destructive treatment of existing DB rows and artifact files.
4. Explicit integration with the live Alexandria core and its corpus.
5. A focused eval suite for admission/retrieval quality and safety.
6. Hardened local auth/credential handling.
7. Stable API endpoints for future thin clients.
8. CLI and TUI behavior that is thin, predictable, and contract-driven.
9. Observability enough to debug backend behavior without a production UI.
10. A readiness gate that stops before frontend production.

---

## 6. Phase 0 — Preserve, Audit, And Baseline

### Goal

Protect current working data, current tests, and current implementation behavior before making contract or schema changes.

### Work Items

#### 6.1 Protect uncommitted work

- Start every implementation batch with:

```bash
git status --short
git branch --show-current
```

- Do not overwrite modified files without inspecting diffs.
- Treat existing modified files as user work unless explicitly assigned.

#### 6.2 Back up current runtime data

Before migrations:

```bash
mkdir -p data/backups
python - <<'PY'
from pathlib import Path
from datetime import datetime
import shutil
stamp = datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')
for src in [Path('data/harness.sqlite3')]:
    if src.exists():
        shutil.copy2(src, Path('data/backups') / f'{src.name}.{stamp}.bak')
PY
```

Also snapshot artifact metadata:

```bash
python - <<'PY'
from pathlib import Path
for p in sorted(Path('data/artifacts').glob('**/*')):
    if p.is_file():
        print(p.as_posix())
PY > data/backups/artifact-manifest.txt
```

Use a proper script later; these commands describe the intent.

#### 6.3 Export current harness state

Add a script/CLI command:

```bash
alexandria export harness-state --out data/backups/harness-export.jsonl
```

Minimum exported row families:

- workspaces
- integrations, excluding secret material
- chats
- chat_messages
- briefings
- handoffs
- chatgpt_handoffs
- runs
- events
- artifacts
- tool_calls
- approvals
- audit_events
- audience_grants

#### 6.4 Remove launcher secrets

- Replace hardcoded key values in `.cmd` files with env lookup.
- Add `.env.local` or `data/config.local.json` pattern if needed, ignored by git.
- Tests may keep fake secrets only if clearly fixture-scoped and not reused by launchers.

#### 6.5 Baseline tests

Run and record:

```bash
PYTHONPATH=C:/alexandria/src python -m unittest discover -s tests -v
cd apps/tui && npm run check
cd apps/tui && node src/render-test.js
```

### Acceptance Gate

- Current DB backed up.
- Artifact manifest saved.
- Launcher secret values removed.
- Existing tests pass or failures are documented as pre-existing.
- No artifact/proof/history loss.

---

## 7. Phase 1 — Contract Freeze From Current Behavior

### Goal

Define contracts around the implemented Python behavior and existing core packet/proof behavior. Do not design a greenfield Rust/Go API first.

### Contract Layout

Recommended:

```text
contracts/
  README.md
  VERSIONING.md
  jsonschema/
    briefing.request.v1.schema.json
    briefing.response.v1.schema.json
    briefing.assessment.v1.schema.json
    route.proof.v1.schema.json
    chat.view.v1.schema.json
    command.v1.schema.json
    event.v1.schema.json
    approval.v1.schema.json
    handoff.v1.schema.json
    run.v1.schema.json
    artifact.v1.schema.json
    error.v1.schema.json
  examples/
    current-python-briefing-response.json
    current-python-route-proof.json
    current-python-chat-view.json
    event-stream.ndjson
```

### Contract Sources

- Packet/proof contracts should be derived from actual core responses and existing artifact files such as `data/artifacts/run_*/packet.json` and `proof.json`.
- Briefing rendering should follow `plan-v2.md` section boundaries:
  - allowed context,
  - supporting context,
  - rejected context without rejected text by default.
- Quality fields and assessment fields should cite:
  - `docs/admission-quality-spec.md`
  - `docs/quality-slider-stress-test.md`

### Required Contracts

#### 7.1 Briefing request

Fields:

- `task`
- `workspace_id`
- `chat_id`
- `target_integration_id`
- `audience`
- `strategy`
- `quality` optional, defaulting to existing behavior if unsupported by core.
- `max_evidence_items` optional.
- `include_proof` optional.

Implementation note: if current core does not honor `quality`, the harness may store requested quality in `render_policy_json` and pass through only supported fields to `POST /packet`.

#### 7.2 Briefing response

Fields:

- `id`
- `workspace_id`
- `task`
- `query`
- `audience`
- `strategy`
- `packet_id`
- `route_id`
- `render_policy_json`
- `briefing_json`
- `agent_markdown`
- `created_at`

Additive recommended fields:

- `requested_quality`
- `effective_quality`
- `tiers_active`
- `corpus_size`
- `assessment_summary`

These should be optional until core/harness can provide them consistently.

#### 7.3 Route proof

Use actual `proof.json` artifacts and core proof responses as compatibility fixtures. The proof contract should include enough detail to answer:

- selected evidence,
- rejected evidence,
- masked/forbidden evidence counts,
- route id,
- strategy,
- latency if available,
- candidate/admission trace if available.

Do not require fields the current core cannot provide unless they are marked as future optional.

#### 7.4 Chat view

Add endpoint:

```http
GET /api/chats/{id}/view
```

Purpose: give CLI/TUI/future frontend one snapshot rather than forcing clients to infer state.

Fields:

- `chat`
- `messages`
- `briefings`
- `handoffs`
- `chatgpt_handoffs`
- `runs`
- `pending_approvals`
- `recent_events`
- `artifacts`
- `available_commands`
- `mode` or `session_mode` once implemented

#### 7.5 Command palette

Add endpoint:

```http
GET /api/commands?chat_id=...
```

Backend declares commands. TUI/CLI render them.

#### 7.6 Event envelope

Current `events` table fields should map directly:

- `seq`
- `id`
- `run_id`
- `handoff_id`
- `workspace_id`
- `event_type`
- `actor`
- `command_id`
- `parent_event_id`
- `idempotency_key`
- `payload_json`
- `created_at`

Add `chat_id` later only if needed; otherwise derive via run/handoff/message relationships.

### Acceptance Gate

- Contracts validate examples generated from existing artifacts and API responses.
- Python daemon can emit or adapt to the contracts.
- Contract tests do not require Rust or Go.

---

## 8. Phase 2 — Harness DB Migrations From Current Schema

### Goal

Make additive changes to the current Python harness DB without losing data.

### Current-To-Target Mapping

| Current table/field | Keep? | Target/addition | Notes |
|---|---:|---|---|
| `workspaces` | Yes | Add indexes if needed | Do not rename. |
| `integrations.default_tier` | Yes | Keep as default execution tier | Not related to context quality. |
| `chats` | Yes | Add `session_mode` or `mode` | `CLI_SURFACE_AND_AGENT_TOOLS.md` expects `[chat]`, `[brief]`, `[build]`. Current `db.py` does not yet include this field. |
| `chat_messages` | Yes | Add indexes on `chat_id`, `created_at` | Preserve transcripts. |
| `briefings.render_policy_json` | Yes | Store requested/effective quality here | Best place for quality metadata without confusing execution tier. |
| `briefings.briefing_json` | Yes | Include assessment fields if available | Preserve current JSON shape as compatibility source. |
| `handoffs.requested_tier` | Yes | No replacement | User/integration requested execution authority. |
| `handoffs.effective_tier` | Yes | Continue setting before/at schedule | Snapshot actual execution authority. |
| `handoffs.metadata_json` | Yes | May include `briefing_quality_floor_applied` | Do not add generic `quality` that looks like capability tier. |
| `chatgpt_handoffs` | Yes | Add export/audience metadata later | Preserve prompt hashes and local URLs. |
| `runs.effective_tier` | Yes | Keep as required | Run authority snapshot. |
| `runs.capability_snapshot_json` | Yes | Keep | Security/audit relevant. |
| `events.seq` | Yes | Use as SSE resume id | Already matches plan-v2. |
| `artifacts.path` | Yes | Validate path remains under artifacts dir | Preserve historical files. |
| `tool_calls` | Yes | Add scope/capability fields later if needed | Current model-tool execution history. |
| `approvals` | Yes | Add `expires_at` optional later | Keep current approval state. |
| `audit_events` | Yes | Add event indexes | Security audit base. |
| `audience_grants` | Yes | Harden before external frontend | Fail closed until proven. |

### Immediate Migration Candidates

#### Migration 4: chat session mode

Add:

```sql
ALTER TABLE chats ADD COLUMN session_mode TEXT NOT NULL DEFAULT 'chat';
```

Allowed values:

- `chat`
- `brief`
- `build`

This aligns `CLI_SURFACE_AND_AGENT_TOOLS.md` and removes local-only mode truth from clients.

#### Migration 5: briefing quality metadata

Prefer storing inside existing JSON first:

```json
{
  "requested_quality": 0.7,
  "effective_quality": null,
  "quality_source": "default|user|handoff_floor|forced_bump",
  "source_docs": [
    "docs/admission-quality-spec.md",
    "docs/quality-slider-stress-test.md"
  ]
}
```

Only add columns later if query patterns require them.

#### Migration 6: indexes

Add indexes without schema risk:

```sql
CREATE INDEX IF NOT EXISTS idx_chat_messages_chat_created ON chat_messages(chat_id, created_at);
CREATE INDEX IF NOT EXISTS idx_handoffs_chat_created ON handoffs(chat_id, created_at);
CREATE INDEX IF NOT EXISTS idx_runs_handoff_created ON runs(handoff_id, created_at);
CREATE INDEX IF NOT EXISTS idx_events_run_seq ON events(run_id, seq);
CREATE INDEX IF NOT EXISTS idx_events_handoff_seq ON events(handoff_id, seq);
CREATE INDEX IF NOT EXISTS idx_artifacts_run_created ON artifacts(run_id, created_at);
```

### Migration Rules

- Back up DB first.
- Add migrations in `src/alexandria_harness/db.py`; bump `SCHEMA_VERSION`.
- Add tests that migrate a copy of the current DB shape.
- Do not delete or rewrite artifact files.
- Keep `schema_migrations` entries monotonic.

### Acceptance Gate

- Existing `data/harness.sqlite3` migrates in place after backup.
- Existing chats/runs/handoffs/artifacts remain readable.
- Existing tests pass.
- New chat mode field is server-owned.

---

## 9. Phase 3 — Existing Core Integration And Live Corpus Protection

### Goal

Use the current Alexandria core as the admission source of truth and protect the live corpus. Do not migrate 214+ live memories by assumption.

### Current Boundary

- Core hook service: `127.0.0.1:8767`
- MCP bridge: `127.0.0.1:8790/mcp`
- Harness daemon: `127.0.0.1:8795`

For pre-frontend production, the harness should continue calling the current core packet/proof APIs through `src/alexandria_harness/alexandria_client.py` and related code.

### Live Corpus Rules

- The live core corpus remains authoritative.
- The harness DB stores briefing/render/run references, not memory truth.
- No bulk import/export should mutate the live corpus without explicit user approval.
- Any future engine rewrite must first perform non-destructive export and shadow validation.

### Required Core/Harness Compatibility Work

1. Document exact core endpoints used by the harness.
2. Capture packet/proof examples from live calls with secret redaction.
3. Add health checks that distinguish:
   - harness up,
   - core up,
   - MCP bridge up,
   - core corpus unavailable,
   - proof not found.
4. Add compatibility tests with mocked core responses.
5. Add a degraded mode:
   - chats/runs/artifacts readable,
   - new briefings fail clearly if core is down,
   - no silent empty-context fallback.

### Future Rust Engine Migration Path, If Reopened

Only after contracts and evals stabilize:

1. Export live corpus from current core to versioned JSONL with provenance.
2. Build a read-only candidate Rust engine DB from export.
3. Run Rust engine in local service mode, not FFI, for isolation.
4. Shadow every Python/core briefing:
   - current core produces real packet/proof,
   - candidate engine produces shadow packet/proof,
   - compare selected/rejected evidence and latency.
5. Require eval and shadow parity before any cutover.
6. Keep current core DB untouched until cutover is reversible.

This is out of scope for the pre-frontend baseline unless a new ADR says otherwise.

### Acceptance Gate

- Live core remains source of truth.
- Harness can explain core unavailable vs no authoritative evidence.
- Route proofs remain retrievable for new briefings.
- No live memory migration occurs as an implicit side effect.

---

## 10. Phase 4 — Admission Quality Operationalization

### Goal

Turn existing quality design docs into small backend contracts and tests without overbuilding the slider before baseline evals.

Source docs:

- `docs/admission-quality-spec.md`
- `docs/quality-slider-stress-test.md`

### What Comes From The Source Docs

The following are not new designs in this plan; they come from those docs:

- `quality` parameter on briefing compile.
- Tier transparency in briefing headers.
- `corpus_size` in briefing headers.
- `useful_count` / `wrong_count` feedback counters.
- Wrong-feedback gating below a quality threshold.
- `briefing.assess` to detect incomplete/shallow context.
- Handoff briefing quality floor.
- Forced high-quality bumps to prevent quality drift.
- PolarKV as candidate-generation sidecar, not source of truth.

### Correct Mapping To Existing Harness Concepts

Do not confuse these concepts:

| Concept | Meaning | Existing field | Proposed storage |
|---|---|---|---|
| Capability tier | Execution authority for child/specialist run | `handoffs.requested_tier`, `runs.effective_tier` | Keep exactly. |
| Briefing quality | Retrieval/admission breadth/depth | none first-class yet | `briefings.render_policy_json` initially. |
| Handoff quality floor | Minimum briefing quality for specialist handoff context | none first-class yet | `briefings.render_policy_json` + `handoffs.metadata_json` note. |
| Audience | Where context may be exported | `chats.audience`, `briefings.audience`, `audience_grants` | Keep/harden. |

### Minimal Implementation Order

1. Add optional `quality` to briefing compile request contract.
2. Store `requested_quality` in `briefings.render_policy_json`.
3. Add briefing header fields when known:
   - quality,
   - tiers active,
   - corpus size,
   - selected/rejected counts.
4. Add `POST /api/briefings/{id}/feedback` or `POST /api/feedback` with `useful|wrong|skip`.
5. Implement wrong-feedback gate:
   - if `wrong` and quality is below threshold, log feedback but do not increment durable wrong counters.
6. Add `briefing.assess` contract as an adapter first:
   - if core cannot assess deeply, return conservative reasons such as `assessment_limited_by_core_contract`.
7. Enforce handoff quality floor in handoff creation/rendering, not execution tier:
   - e.g. if creating a specialist handoff and requested quality is below 0.7, compile/render at 0.7 or record that current core cannot honor the floor.

### What To Defer

- Full dynamic tier selection.
- Forced high-quality bump automation.
- Two-dimensional quality/precision slider.
- PolarKV rollout.
- UI slider controls.

### Acceptance Gate

- Quality metadata is visible and auditable.
- `requested_tier`/`effective_tier` remain unchanged and continue to mean execution authority.
- Low-quality wrong feedback cannot poison durable counters.
- Handoff briefing quality floor is represented without schema confusion.

---

## 11. Phase 5 — Evals Before Retrieval/Admission Changes

### Goal

Add an eval harness around current behavior before changing retrieval/admission behavior or planning a new engine.

### Eval Categories

1. Exact fact retrieval.
2. Stale evidence rejection.
3. Conflict/supersession handling.
4. Secret-like or forbidden evidence masking.
5. No-evidence abstention.
6. Briefing section rendering.
7. Route proof availability.
8. Handoff prompt includes briefing/proof references.
9. Feedback gating.
10. Current Alexandria architectural decisions.

### Alexandria-Specific Golden Questions

Include questions whose answers are known from repo docs:

- What stack is active for v0? Expected: Python 3.11/stdlib per `IMPLEMENTATION_SPEC.md`.
- Is Go required for v0? Expected: no; optional future child runner.
- Is Rust the current engine implementation? Expected: no; future candidate only after protocol/eval stabilization.
- What does `effective_tier` mean? Expected: execution authority snapshot.
- Should the TUI be a dashboard? Expected: no.
- Where should quality slider design be sourced? Expected: `docs/admission-quality-spec.md` and `docs/quality-slider-stress-test.md`.

### Eval Outputs

- JSON report.
- Markdown summary.
- Linked route proofs for failures.
- Latency numbers where available.

### Commands

Prototype command shape:

```bash
alexandria eval run --suite eval/suites/core.yaml --out data/evals/latest.json
alexandria eval compare --base data/evals/baseline.json --candidate data/evals/latest.json
```

### Acceptance Gate

- Evals run without production frontend.
- Evals use current core/harness contracts.
- Safety/exposure failures block changes.
- Stack-gate and schema semantics are covered so future plans do not regress into contradiction.

---

## 12. Phase 6 — API Hardening For Thin Clients

### Goal

Expose stable backend hooks for CLI/TUI and future frontend without building the frontend.

### Existing Endpoints To Preserve

- `GET /health`
- `GET /api/bootstrap`
- `GET /api/chats`
- `POST /api/chats`
- `POST /api/chats/{id}/messages`
- `POST /api/chats/{id}/stream`
- `POST /api/briefings/compile`
- `GET /api/proofs/{route_id}`
- `POST /api/handoffs`
- `POST /api/handoffs/{id}/schedule`
- `POST /api/handoffs/{id}/reject`
- `POST /api/handoffs/chatgpt`
- `GET /api/handoffs/chatgpt/{id}`
- `GET /api/handoffs/chatgpt/{id}/prompt.txt`
- `GET /api/handoffs/chatgpt/{id}/open`
- `GET /api/runs`
- `POST /api/runs/{id}/stop`
- `GET /api/events/stream`
- `GET /api/approvals`
- artifact endpoints currently implemented in `server.py`.

### Add Before Frontend Production

- `GET /api/chats/{id}/view`
- `GET /api/commands?chat_id=...`
- Scoped SSE:
  - `GET /api/events/stream?chat_id=...`
  - `GET /api/events/stream?run_id=...`
  - `GET /api/events/stream?since=...`
- `POST /api/feedback` or briefing-scoped feedback endpoint.
- `POST /api/briefings/assess` if not implemented as local-only CLI first.

### Error Contract

All endpoints should return consistent errors:

```json
{
  "error": {
    "code": "core_unavailable",
    "message": "Alexandria core is unavailable",
    "retryable": true,
    "trace_id": "..."
  }
}
```

### Acceptance Gate

- CLI/TUI can render chat state from `chat.view`.
- Clients no longer reconstruct command availability locally.
- SSE streams can be scoped and resumed.
- Existing endpoint behavior remains backward compatible.

---

## 13. Phase 7 — MCP Exposure Without Data-Leak Regressions

### Goal

Expose current capabilities through MCP using the same contracts as HTTP/CLI.

### Minimum Tools

- `briefing.compile`
- `proof.get`
- `chat.view`
- `commands.list`
- `handoff.create`
- `handoff.schedule`
- `run.stop`
- `approval.resolve`
- `feedback.record` once write policy is ready.

### Write Boundaries

Current `IMPLEMENTATION_SPEC.md` marks write/destructive Alexandria tools such as import, feedback, and forget as v0.1+ after the spine is proven. Therefore:

- Keep memory import/forget out of default MCP until explicit policy and tests exist.
- Add feedback only once the low-quality wrong-feedback gate and audit event are implemented.
- Scope tokens by tool family.

### Acceptance Gate

- MCP tool outputs validate against the same contracts as HTTP.
- Read-only tools work without granting memory write authority.
- Destructive or write-like tools require explicit approval/scope.

---

## 14. Phase 8 — CLI And TUI Thin-Client Stabilization

### Goal

Keep CLI/TUI useful and thin. Do not start a dashboard build.

### Current TUI Reality

There are two relevant facts:

1. `CLI_SURFACE_AND_AGENT_TOOLS.md` documents the v0 Python CLI/TUI as canonical.
2. The current worktree also contains a JS TUI experiment under `apps/tui/src/`, including:
   - `apps/tui/src/tui-layout.js`
   - `apps/tui/src/daemon-client.js`
   - `apps/tui/src/render-test.js`

Plan rule: the JS TUI can remain an experimental thin client, but it should not redefine canonical backend state or stack decisions.

### Thin-Client Rules

- Server owns chat/session mode.
- Server declares commands.
- Server stores messages, handoffs, runs, approvals, and artifacts.
- TUI renders snapshots/events; it does not invent workflow truth.
- Proof/feedback/approval views are transient overlays.
- No permanent right-side context/tools wall.
- No neuron-board production work.

### TUI Hardening Tasks

1. Consume `GET /api/chats/{id}/view` when available.
2. Consume `GET /api/commands?chat_id=...` for command palette.
3. Replace local-only mode state with `chats.session_mode`.
4. Add compact feedback prompt after briefing/run:
   - `[useful] [wrong] [skip]`
5. Add proof summary overlay, not permanent pane.
6. Keep render tests:
   - idle,
   - long task,
   - slash palette,
   - approval prompt,
   - proof summary,
   - feedback prompt,
   - disconnected/reconnect state.

### Acceptance Gate

- Canonical Python CLI/TUI still works.
- JS TUI, if used, is contract-driven.
- No client keeps hidden state required by future frontend.
- TUI checks pass.

---

## 15. Phase 9 — Security, Auth, And Audit

### Goal

Make local backend access safe before a browser frontend makes accidental access easier.

### Minimum Controls

- Bind to localhost by default.
- Deny-by-default CORS.
- Local token/pairing for browser-like clients.
- No hardcoded tokens/API keys in tracked launchers.
- Scope tokens by capability:
  - chat read,
  - chat write,
  - run control,
  - approval resolve,
  - briefing/proof read,
  - memory write when eventually enabled.
- Audit events for:
  - handoff creation/scheduling/rejection,
  - run stop,
  - approval request/decision,
  - feedback record,
  - auth failures,
  - ChatGPT handoff open/copy,
  - config/auth updates.

### Credential Handling

Follow `plan-v2.md` credential binding direction:

- Integration records store `auth_ref`, not plaintext.
- Adapters request `secret_env_refs` / `secret_file_refs`.
- Daemon resolves secrets just before launch.
- Logs/events/artifacts redact secret values.
- Temp secret files are deleted after process exit.

### Acceptance Gate

- Launcher secret audit passes.
- Unauthorized event stream access fails once auth is enabled.
- Secret-like values are redacted from logs/artifacts.
- Approval and handoff decisions are auditable.

---

## 16. Phase 10 — Observability And Reliability

### Goal

Debug backend behavior without a frontend dashboard.

### Required Diagnostics

- `alexandria status`
- `alexandria doctor`
- `alexandria run inspect <run_id>`
- `alexandria run events <run_id>`
- `alexandria artifact inspect <artifact_id>`
- `alexandria proof inspect <route_id>`
- `alexandria chat view <chat_id>`

### Logs And Trace IDs

Add or standardize:

- request id,
- chat id,
- handoff id,
- run id,
- route id,
- event seq,
- latency,
- error code.

### Recovery

Current `runs.recovery_policy` defaults to `mark_failed`. Preserve and test:

- daemon restart marks orphaned runs failed,
- artifacts remain readable,
- events remain replayable,
- new run can start after recovery.

### Acceptance Gate

- Doctor distinguishes daemon/core/MCP/provider/DB failures.
- Event stream replay works from `seq`.
- Interrupted runs recover according to recorded policy.

---

## 17. Phase 11 — Pre-Frontend Readiness Gate

Do not begin production frontend/neuron-board work until all are true:

- Current Python stack gate is either honored or explicitly superseded by ADR.
- `data/harness.sqlite3` migration/backups are proven.
- Existing artifacts remain addressable.
- Contracts validate current packet/proof/briefing/run artifacts.
- `chat.view` and `commands.list` exist.
- Scoped/resumable SSE exists.
- Core unavailable vs no evidence is distinguishable.
- Quality metadata is sourced from existing docs and does not conflict with capability tiers.
- `requested_tier` and `effective_tier` semantics are preserved.
- Secret launcher audit is clean.
- CLI/TUI remain thin clients.
- Evals cover stack-gate, safety, staleness, conflicts, proof availability, and artifact preservation.
- Security/audit basics are implemented.

At this point, stop and create a separate frontend production plan.

---

## 18. Solo-Dev Estimate

These are ballparks for the corrected Python-hardening path, assuming one developer and no major core rewrite.

| Phase | Work | Estimate |
|---|---|---:|
| 0 | Preserve/audit/baseline, remove launcher secrets | 0.5–1.5 days |
| 1 | Contract fixtures from current behavior | 2–4 days |
| 2 | Additive DB migrations: session mode, indexes, quality metadata | 1–3 days |
| 3 | Core integration hardening/degraded modes | 2–5 days |
| 4 | Quality operationalization + feedback gate | 2–5 days |
| 5 | Eval smoke suite | 3–7 days |
| 6 | API hardening: chat.view, commands.list, scoped SSE | 4–8 days |
| 7 | MCP contract alignment | 2–5 days |
| 8 | CLI/TUI thin-client cleanup | 3–7 days |
| 9 | Auth/CORS/credential audit hardening | 3–7 days |
| 10 | Observability/recovery polish | 2–5 days |
| 11 | Readiness report | 1–2 days |

Likely range: **4–8 focused weeks** for a strong pre-frontend backend foundation, depending on auth/MCP depth.

A Rust engine + Go harness rewrite is a separate project. Ballpark: **8–16+ additional weeks** for a solo developer if it includes schema migration, dual implementation, eval parity, CI, packaging, and cutover. That rewrite should not block the Python path unless a specific failure forces it.

---

## 19. Optional Post-Gate Rust/Go Transition Plan

This section is intentionally post-gate and non-blocking.

### Trigger Criteria

Consider Rust/Go only if at least one is true:

- Python core/harness cannot meet measured latency/reliability targets.
- Evals show retrieval/indexing needs a lower-level engine.
- Process control/sandboxing requires a Go child runner.
- Maintenance burden of Python monolith exceeds migration cost.
- A production distribution target requires static binaries or stricter isolation.

### Preferred Boundary If Reopened

- Rust engine: local service boundary first, not FFI.
- Go: child runner first, not full harness rewrite.
- Python harness remains orchestrator until parity is proven.

### Shadow Mode

Before cutover:

```text
Python harness -> current core -> real packet/proof -> user flow
              -> candidate Rust service -> shadow packet/proof -> eval comparison only
```

### Data Migration

- Export live core corpus with provenance to JSONL.
- Export harness DB to JSONL.
- Rehydrate candidate DBs in read-only mode.
- Validate counts, hashes, route proofs, and artifact links.
- Run both automated evals and shadow production comparisons.
- Keep rollback path.

### Cutover Gate

No cutover unless:

- Contract fixtures pass in both implementations.
- Evals are equal or better.
- Existing artifacts/proofs remain readable.
- Live corpus count/provenance validates.
- CLI/TUI/MCP require no behavior changes.

---

## 20. Immediate Next Actions

1. Remove hardcoded key values from `alexandria.cmd` and `apps/tui/alexandria-tui.cmd`.
2. Add DB/artifact backup/export script.
3. Add contract examples from existing `data/artifacts/run_*/packet.json` and `proof.json`.
4. Add migration for `chats.session_mode` if not already present in modified worktree.
5. Add `GET /api/chats/{id}/view` contract and implementation.
6. Add `GET /api/commands?chat_id=...` contract and implementation.
7. Add quality metadata to briefing render policy, citing the two quality docs.
8. Add feedback endpoint with low-quality wrong-feedback gate.
9. Add eval cases for the stack gate, capability tiers, and quality provenance.
10. Only after those pass, revisit whether any Rust/Go ADR is warranted.

---

## 21. Definition Of Done

This pre-frontend-production effort is done when Alexandria has a hardened Python v0 backend that:

- preserves current DB and artifact history,
- honors the active stack gate or explicitly supersedes it,
- exposes stable contracts and API hooks,
- keeps the live core corpus authoritative,
- records and retrieves route proofs,
- distinguishes context quality from execution capability tiers,
- has a basic eval suite,
- has local auth/credential hygiene,
- supports thin CLI/TUI clients,
- and stops before production frontend/neuron-board implementation.
