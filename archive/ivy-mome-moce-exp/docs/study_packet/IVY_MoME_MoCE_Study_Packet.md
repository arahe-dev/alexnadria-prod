# IVY MoME/MoCE + ACCA Study Packet

**A deep learning packet for understanding the context-memory system built through CP102**

Generated: 2026-05-12 10:46

> Scope: CP0 through CP102 of `C:\ivy\MoME-MoCE-Exp`, `C:\ivy\plugins\ivy-context-memory`, and the IVY agent-side ACCA bridge in `C:\ivy\ivy_agent_demo`.

## Table Of Contents

1. How To Use This Packet
2. The One-Sentence Idea
3. Why This Is Not RAG
4. Current Architecture
5. Checkpoint Timeline Through CP102
6. What Changed Since The Old Packet
7. Current Results
8. Read Path Deep Dive
9. Write Path Deep Dive
10. Agent Lifecycle Through CP102
11. Plugin Surfaces
12. Latency Model
13. Generalization And Anti-Cheat Evidence
14. Safety And Authority
15. How To Reproduce The Main Claims
16. How To Study The Code
17. Failure Modes
18. Next Build Work
19. Reference Map
20. Glossary
21. Before You Read The Code
22. Codebase Orientation
23. Core Data Model
24. Corpus Item Lifecycle
25. Store Layout
26. Tokenization And Search Text
27. Router Pipeline
28. Candidate Generation
29. Scoring Algorithm
30. Evidence Selection Algorithm
31. Taint, Exposure, And Masking
32. Route Proof Structure
33. Frontier Packet Structure
34. Plugin Query Path In Detail
35. Build Store And Cache
36. Prefilter Index Details
37. Notes And The Write Barrier
38. Session Ingest And Memory Deltas
39. Agent Hooks
40. HTTP And MCP Interfaces
41. Freshness And Doctor Checks
42. Evaluation Methodology
43. Important Tests To Read
44. Debugging A Bad Query
45. How To Add A New Memory Capability
46. Concepts You Should Know
47. What You Personally Need To Learn Next

## How To Use This Packet

Read this as the current course packet for IVY MoME/MoCE through CP102. The old CP0-CP20 packet taught the ACCA kernel. This version keeps that foundation but updates the center of gravity: the current system is an agent-facing context-memory sidecar.

Recommended order:

1. Read the one-sentence idea and the "not RAG" distinction.
2. Study the CP102 architecture diagram.
3. Read the checkpoint timeline once.
4. Learn the read path, write path, and agent lifecycle.
5. Run the quick commands.
6. Use the reference map to open the source files and docs.

Mental model:

- ACCA is the algorithm: Authority-Constrained Context Assembly.
- MoCE/MoME is the architecture: context experts route over memory experts.
- `ivy-context-memory` is the current usable sidecar for Codex/OpenCode-style agents.
- The model never receives raw unlimited memory. It receives a compact, cited, advisory packet.
- CP9.1 Rust speed is historical. CP102 agent lifecycle is current.

## The One-Sentence Idea

IVY MoME/MoCE is a local context-memory compiler for coding agents: it keeps large memory outside the model and compiles only a tiny admissible ACCA packet for the current task.

That sentence has four important parts:

- local: the hot path can run on this Windows laptop without a remote model call.
- context-memory compiler: the output is a small packet and route proof, not raw retrieved chunks.
- coding agents: the target is Codex, OpenCode, and local agent loops that edit files and run tools.
- admissible: memory is filtered by authority, freshness, safety, conflict, source family, and budget.

The strongest current framing:

> ACCA is an auditable authority-constrained context compiler for agent memory.

## Why This Is Not RAG

Traditional RAG usually does this:

1. chunk documents;
2. retrieve top-k similar chunks;
3. stuff them into a prompt;
4. hope the model uses them correctly.

The IVY system does something stricter:

1. discover candidate evidence;
2. classify whether context is needed at all;
3. apply authority, freshness, safety, conflict, source-family, and exposure gates;
4. compile a small model-facing packet;
5. emit a route proof that explains selected and rejected evidence;
6. abstain when local memory should not answer.

The difference is not only better retrieval. The difference is context governance. The sidecar can say "no local evidence should be used" for live prices, unsupported product facts, missing sources, and unsafe/private records.

## Current Architecture

```mermaid
flowchart LR
  Sources["Repos / docs / notes / sessions"] --> Store[".ivy-context-memory store"]
  Store --> Build["ACCA corpus + persisted indexes"]
  Task["Agent task"] --> Hook["before_task / before_edit hook"]
  Hook --> Router["MoME/MoCE router"]
  Build --> Router
  Router --> Packet["packet v2: compact advisory context"]
  Router --> Proof["route proof: selected + rejected evidence"]
  Packet --> Agent["Codex / OpenCode / local agent"]
  Agent --> Work["edits / tool use / tests"]
  Work --> After["after_test / after_task hook"]
  After --> Barrier["write barrier"]
  Barrier --> Store
```

The sidecar has three major loops:

- Read loop: task -> route -> packet -> agent.
- Write loop: verified work -> memory delta -> write barrier -> store.
- Maintenance loop: ingest, build, warm, freshness scan, doctor, benchmark, regression gate.

The important invariant is that memory remains advisory. It never outranks current user, system, developer, repo, validator, or sandbox policy.

## Checkpoint Timeline Through CP102

| Checkpoint | Theme | What It Proved |
|---|---|---|
| CP0-CP6 | Contracts, packet ABI, baselines, mutation | Moved from forgiving recall checks to auditable route proofs, frontier packets, compactness gates, baseline comparison, and ablation discipline. |
| CP7-CP9.1 | Ivy-real + indexed/Rust candidate search | Moved from synthetic corpora into real IVY evidence; proved indexed Python and Rust candidate backends could preserve selected evidence while reducing route latency. |
| CP10-CP14 | Answer quality, harder labels, latency gates, write barrier | Measured final answers, added hard cases, enforced sub-5 ms deterministic routing, kept DeepSeek advisory only, and blocked unsafe/stale/private proposed memory before ingestion. |
| CP15-CP20 | Bridge into agent runtime | Solved v3 hard cases, added ACCA CLI/context bridge, exported IVY SQLite memory, made agent injection opt-in, ingested milestones, and certified provider JSON/tool behavior. |
| CP21-CP30 | External corpora and plugin MVP | Expanded beyond internal docs, tested packet formats, added external ingestion, created the first `ivy-context-memory` plugin, and added persisted prefiltering and adaptive packet modes. |
| CP32-CP44 | MCP, notes, benchmarks, conflict behavior | Added build fingerprint cache, MCP stdio/resources/prompts, repeatable plugin benchmarks, rich note metadata, stale/current conflicts, and Codex/OpenCode bootstrap docs. |
| CP45-CP60 | Autoresearch and latency hardening | Mined real conversation records, rated sharded memory at 10M tokens, selected a 32-item prefilter budget, added regression gates, and reduced repeated plugin query wall time to about 7.5-7.7 ms. |
| CP62-CP72 | Warm caches and daemon path | Added CLI/HTTP/MCP warmup, visible process cache status, persistent HTTP daemon smoke/latency checks, line-offset ingest optimization, and a PowerShell daemon bootstrap. |
| CP74-CP82 | External generalization and sensitivity gates | Added Signal/Recall external pack gates, no-exact-anchor ablations, semantic paraphrases, near-miss negative controls, source-removal sensitivity, and combined regression subchecks. |
| CP83-CP92 | Agent memory lifecycle | Added session capture, memory deltas, packet v2, before/after agent hooks, daemon/MCP surfaces, router candidate caps, docs, and burn-in. |
| CP93-CP102 | Usable agent workflow | Added adapter lifecycle, answer-quality A/B, batch session ingest, freshness scan, long-session drill, readiness doctor, refreshed docs, daemon smoke, and regression gate. |

## What Changed Since The Old Packet

The old study packet stopped at CP20 and treated the system mainly as a deterministic router plus early agent bridge. The repo moved much further.

Key changes:

- CP28 created the first local context-memory plugin.
- CP33 made MCP real through stdio tool discovery.
- CP38-CP39 added MCP resources and workflow prompts.
- CP45 started real-conversation autoresearch and the 10M-token sharded capacity rating.
- CP50 added a combined context-memory regression gate.
- CP60 measured repeated hot plugin queries around 7.5-7.7 ms.
- CP62-CP64 added warmup through CLI, HTTP, and MCP plus visible process-cache counts.
- CP66-CP72 made the daemon path testable and documented.
- CP74-CP82 proved external generalization, paraphrases, no-exact-anchor behavior, negative controls, and source-removal sensitivity.
- CP83-CP102 made the sidecar agent-usable: session capture, deltas, packet v2, hooks, adapter lifecycle, answer A/B, batch ingest, freshness scan, long-session drill, and doctor checks.

So CP9.1 is now a historical speed result. The current frontier is whether agents can use memory safely and usefully during real work.

## Current Results

| Surface | Result | Meaning |
|---|---|---|
| Ivy-real v2 ACCA | 119/119 | Required precision 1.0, forbidden hits 0 |
| Stress Rust batch | 62/62 | Route mean 1.694 ms after preload |
| Plugin benchmark | 6/6 | Covers notes, MCP tools, generated-output skip, build cache, stale/current conflict, and no-context abstention |
| Avg plugin query wall | 15.535 ms | Committed scoreboard path |
| Avg plugin router latency | 2.478 ms | Committed scoreboard path |
| Hot repeated plugin wall | ~7.5-7.7 ms | Repeated-query benchmark |
| Regression gate plugin wall | 19.351 ms | Combined gate |
| Regression gate plugin router | 3.747 ms | Combined gate |
| Daemon post-warm query wall | 10.142 ms | Daemon smoke/gate |
| Daemon post-warm router | 4.638 ms | Daemon smoke/gate |
| External generalization | 9/9 | Combined external gate |
| No-exact-anchor external gate | 9/9 | Exact anchor disabled |
| Semantic paraphrase external gate | 9/9 | Paraphrased external queries |
| Negative controls | 5/5 | Unsupported current/product facts abstain with avg selected 0.0 |
| Source-removal gate | 8/8 | Required missing evidence abstains with avg selected 0.0 |
| Agent answer A/B | 3/3 vs 0/3 | Packet-v2 memory beats no-memory on targeted agent-memory cases |
| Long-session drill | 1000 -> 3 | 1000 raw records distilled into 3 durable deltas; 3.179 ms packet wall |
| Focused tests | 28 passed | CP93-CP102 lifecycle track |
| Capacity rating | 10M tokens | Sharded external memory rating, not a single prompt-window claim |

## Read Path Deep Dive

The read path is what happens before an agent starts work.

```mermaid
sequenceDiagram
  participant Agent
  participant Plugin
  participant Index
  participant Router
  participant Packet
  Agent->>Plugin: before_task(task)
  Plugin->>Index: prefilter candidate evidence
  Index-->>Plugin: bounded candidates
  Plugin->>Router: route with authority/freshness/safety gates
  Router-->>Plugin: selected, rejected, mode, proof
  Plugin->>Packet: render packet v2
  Packet-->>Agent: advisory context + citations
```

Important details:

- Prefilter budget is currently selected around 32 items for the common path.
- Exact anchors help but are not required; no-exact-anchor gates pass.
- Paraphrase gates pass, so the system is not only memorizing exact labels.
- Negative controls abstain, so the system does not answer unsupported current facts from local memory.
- Source-removal gates abstain when required evidence is missing.

## Write Path Deep Dive

The write path is what happens after useful verified work.

```mermaid
flowchart TD
  Raw["Raw session / task events"] --> Distill["Distill durable deltas"]
  Distill --> Candidate["Candidate memory records"]
  Candidate --> Barrier["write barrier"]
  Barrier -->|safe| Store["memory store"]
  Barrier -->|unsafe/stale/private/unverified| Reject["rejection record"]
  Store --> Build["rebuild or batch rebuild"]
  Build --> Queryable["future queryable evidence"]
```

The long-session drill is the cleanest mental model:

- 1000 raw records stayed outside the model prompt.
- The system distilled 3 durable deltas.
- The packet wall time was 3.179 ms.

This is how "unlimited context" should be understood in this project: not as an infinite prompt, but as a large external memory store that compiles small relevant packets.

## Agent Lifecycle Through CP102

CP83-CP92 proved lifecycle primitives. CP93-CP102 proved they are usable.

| Stage | Purpose |
|---|---|
| `before_task` | retrieve packet before planning |
| `before_edit` | retrieve packet before touching files |
| `after_test` | record verified test outcome candidates |
| `after_task` | record durable result candidates |
| `session-ingest` | turn raw sessions into memory deltas |
| `session-batch-ingest` | ingest many sessions with one final rebuild |
| `freshness-scan` | detect source roots modified after last build |
| `agent-doctor` | check readiness of dataset, index, tools, hooks, and write barrier |

The CP96-CP97 answer A/B matters because it asks whether the memory packet improves final answers, not just retrieval metrics. The targeted result was packet-v2 memory 3/3 versus no-memory 0/3.

## Plugin Surfaces

The current sidecar can be used four ways.

CLI:

```powershell
python .\plugins\ivy-context-memory\scripts\ivy_context_memory.py query --query "What should I know before changing the MoME router?" --text
python .\plugins\ivy-context-memory\scripts\ivy_context_memory.py remember --text "<verified result>" --tag milestone
python .\plugins\ivy-context-memory\scripts\ivy_context_memory.py agent-doctor
```

HTTP daemon:

```powershell
powershell -ExecutionPolicy Bypass -File .\MoME-MoCE-Exp\scripts\start_context_memory_daemon.ps1
Invoke-RestMethod http://127.0.0.1:8768/status
Invoke-RestMethod http://127.0.0.1:8768/warm -Method Post -ContentType application/json -Body '{"queries":["What matters for CP102?"]}'
```

MCP:

```powershell
python C:\ivy\plugins\ivy-context-memory\scripts\ivy_context_memory.py mcp
```

Codex/OpenCode workflow:

- query before task;
- use packet as advisory context only;
- remember only verified durable outcomes after tests;
- run doctor/freshness checks during long sessions.

## Latency Model

The system has two latency stories.

Historical CP9.1:

- Rust batch proved large-corpus candidate search can be fast after preload.
- Stress Rust batch route mean was 1.694 ms.
- This was a retrieval/index milestone.

Current CP102:

- Plugin benchmark average wall: 15.535 ms.
- Plugin benchmark router: 2.478 ms.
- Repeated hot plugin wall: about 7.5-7.7 ms.
- Daemon post-warm query wall: 10.142 ms.
- Daemon post-warm router: 4.638 ms.

Interpretation:

- Router latency is already low enough for interactive use.
- Total wall time still matters because loading, prefiltering, corpus conversion, packet writes, and process boundaries can dominate.
- The next latency work should optimize the full sidecar path, not only isolated routing.

## Generalization And Anti-Cheat Evidence

The project explicitly tested the questions that made the earlier benchmark look too internal.

Were the labels too easy?

- Later gates added hard cases, paraphrases, external packs, negative controls, and source-removal sensitivity.

Did exact anchors make it trivial?

- No-exact-anchor external gates pass 9/9.
- Semantic plus no-exact gates pass 9/9.

Was the dataset hand-built around the algorithm?

- Early data was curated, but CP74-CP82 added external Signal/Recall-style packs and combined sub-gates.

Does it generalize outside IVY docs?

- External generalization gate passes 9/9 in the combined gate.

What happens with ambiguous, contradictory, stale, or missing evidence?

- Stale/current conflict lanes select contradiction-aware packets.
- Negative controls abstain 5/5.
- Source-removal cases abstain 8/8.

Does it improve answers?

- CP96-CP97 targeted answer A/B: packet-v2 memory 3/3, no-memory 0/3.

## Safety And Authority

Safety is not an afterthought. It is part of the routing and write model.

Read-side safety:

- local memory is advisory;
- selected evidence is cited;
- rejected evidence is tracked;
- no-context/abstain is valid output;
- volatile live facts should not be answered from stale local memory.

Write-side safety:

- proposed notes pass a write barrier;
- private paths and secret-like content are rejected;
- low-confidence claims should not become high-authority memory;
- stale/current conflicts are represented rather than silently overwritten;
- batch ingest rebuilds once after many deltas.

The sidecar should never be allowed to smuggle instructions around system, developer, repo, validator, sandbox, or current user authority.

## How To Reproduce The Main Claims

Run from `C:\ivy`.

Daemon path:

```powershell
powershell -ExecutionPolicy Bypass -File .\MoME-MoCE-Exp\scripts\start_context_memory_daemon.ps1
```

Plugin query:

```powershell
python .\plugins\ivy-context-memory\scripts\ivy_context_memory.py query --query "What MCP tools does ivy-context-memory expose?" --text
```

Benchmark:

```powershell
python MoME-MoCE-Exp\scripts\run_context_memory_plugin_benchmark.py --reset
```

Regression gate:

```powershell
python MoME-MoCE-Exp\scripts\run_context_memory_regression_gate.py
```

Agent memory A/B:

```powershell
python MoME-MoCE-Exp\scripts\run_agent_memory_answer_ab.py --reset
```

Focused tests:

```powershell
.\.venv\Scripts\python.exe -m pytest tests\test_ivy_context_memory_plugin.py tests\test_agent_memory_burn_in.py tests\test_agent_memory_cp93_cp102.py tests\test_context_memory_daemon_smoke.py -q
```

## How To Study The Code

Study in this order:

1. `MoME-MoCE-Exp/README.md` for the current state.
2. `plugins/ivy-context-memory/README.md` for user-facing behavior.
3. `plugins/ivy-context-memory/scripts/ivy_context_memory.py` for the sidecar implementation.
4. `MoME-MoCE-Exp/scripts/mome_moce_harness.py` for the original ACCA router/harness.
5. `MoME-MoCE-Exp/scripts/run_context_memory_plugin_benchmark.py` for benchmark expectations.
6. `MoME-MoCE-Exp/scripts/run_context_memory_regression_gate.py` for combined quality/latency gates.
7. `MoME-MoCE-Exp/scripts/run_agent_memory_answer_ab.py` for answer-level A/B.
8. `MoME-MoCE-Exp/docs/PLUGIN_SUPERCHARGE_TRACK_RECORD_2026-05-11.md` for the checkpoint history.

The most important implementation question while reading is:

> Where does evidence become admissible context, and where is it rejected?

Follow selected/rejected evidence and route-proof fields through the code.

## Failure Modes

Known or likely failure modes:

- Over-retrieval: too many plausible but non-authoritative chunks enter the packet.
- Stale facts: old notes answer "latest/current" queries.
- Exact-anchor dependence: routing works only because labels are too literal.
- Source drift: source roots change after the memory build.
- Private leakage: local file paths, secrets, or private content become memory.
- Rebuild cost: repeated writes rebuild too often unless batch ingest is used.
- Wall-time drift: router is fast but total plugin path grows from I/O or conversion overhead.
- False confidence: retrieval metrics look good but final model answers do not improve.

Current mitigations:

- no-exact-anchor and paraphrase gates;
- negative controls and source-removal gates;
- freshness scan and doctor;
- write barrier;
- batch session ingest;
- answer-level A/B;
- combined regression gate with latency budgets.

## Next Build Work

The next useful work is not more broad documentation. It is proving daily-driver behavior.

Recommended next checkpoints:

1. Fresh-machine replay: clone, install plugin, ingest, warm, query, remember, compare packet hashes.
2. Agent integration: make Codex/OpenCode call before_task and after_task in normal work.
3. Bigger answer-level A/B: require final answers to cite selected IDs and avoid rejected/stale evidence.
4. Larger external corpora: add non-IVY docs while keeping source-removal and negative-control gates.
5. Latency min-max: lower full plugin wall time while preserving abstention and conflict behavior.
6. Freshness policy: decide how aggressive rebuild prompts should be after source edits.
7. Rust decision: keep Rust as historical proof, or make it a persistent service/library for larger stores.

The guiding principle:

> Optimize positively: make the sidecar faster and easier to use only when quality gates stay intact.

## Reference Map

| Path | Why It Matters |
|---|---|
| `README.md` | Root project summary and current status |
| `MoME-MoCE-Exp/README.md` | Experiment overview and CP102 state |
| `MoME-MoCE-Exp/HANDOFF_CONTEXT.md` | Short handoff context for continuation |
| `MoME-MoCE-Exp/docs/AUTORESEARCH_LOOP_SCOREBOARD.md` | Current CP102-era scoreboard |
| `MoME-MoCE-Exp/docs/PLUGIN_BENCHMARK_SCOREBOARD.md` | Plugin benchmark scoreboard |
| `MoME-MoCE-Exp/docs/PLUGIN_SUPERCHARGE_TRACK_RECORD_2026-05-11.md` | Plugin lifecycle build track record through CP102 |
| `MoME-MoCE-Exp/docs/CP93_CP102_AGENT_MEMORY_USAGE_2026-05-12.md` | Agent memory usage report |
| `plugins/ivy-context-memory/README.md` | User-facing plugin commands and MCP/API surface |
| `plugins/ivy-context-memory/scripts/ivy_context_memory.py` | Main plugin implementation |
| `MoME-MoCE-Exp/scripts/run_context_memory_regression_gate.py` | Combined regression gate |
| `MoME-MoCE-Exp/scripts/run_agent_memory_answer_ab.py` | Answer-quality A/B harness |

## Glossary

ACCA: Authority-Constrained Context Assembly. The algorithm that filters, ranks, rejects, packs, and proves evidence choices.

MoCE: Mixture of Context Experts. The router/compiler/gate side that decides what context is needed.

MoME: Mixture of Memory Experts. The external evidence pool: docs, notes, sessions, runbooks, source facts, conflicts, and benchmarks.

Packet v2: The current agent-facing packet wrapper used in the plugin lifecycle.

Route proof: The audit artifact showing selected and rejected evidence, modes, scores, conflicts, and answerability.

Write barrier: The gate that blocks unsafe, private, stale, secret-like, or unverified proposed memory.

Sharded memory capacity: The memory store can hold far more than a prompt, but each task still receives only a small compiled packet.

Historical CP9.1: The Rust batch speed milestone. It is important, but no longer the current endpoint.

CP102-era system: The current plugin/daemon/agent-lifecycle sidecar.

## Before You Read The Code

This project is mostly plain Python. You do not need deep ML math to understand it. You need four programming ideas:

1. Records: dictionaries and dataclasses that carry fields such as `id`, `authority`, `staleness`, and `text`.
2. Indexes: maps from tokens to item IDs, used to avoid scanning every memory item.
3. Scoring: a candidate gets points from lexical overlap, authority, source family, exact identifiers, staleness, and conflict behavior.
4. Gates: hard rules that can reject a candidate even when the score is high.

The project name can make it sound neural, but the current hot path is deterministic software. MoME/MoCE borrows the idea of "experts" from mixture-of-experts systems, but here the experts are routing modules and memory families, not neural subnetworks.

The most important code-reading habit:

> Track one query from text input to selected IDs to route proof to packet text.

If you can follow one query through `query_store`, `select_prefilter_items`, `MoMEMoCERouter.route`, `_score_item`, `_select_evidence`, `_route_proof`, and `render_variant`, you understand the system.

## Codebase Orientation

The current system is split across four layers.

| Layer | Files | What To Learn |
|---|---|---|
| Core ACCA router | `MoME-MoCE-Exp/scripts/mome_moce_harness.py` | Corpus item loading, tokenization, scoring, evidence selection, route proof, frontier packet |
| Shared packet/safety helpers | `MoME-MoCE-Exp/scripts/routing_components.py` | Taint/exposure gate and text masking/truncation |
| External ingestion | `MoME-MoCE-Exp/scripts/ingest_external_corpus.py` | Turning files/docs/repos into ACCA-shaped corpus records |
| Agent sidecar/plugin | `plugins/ivy-context-memory/scripts/ivy_context_memory.py` | Store layout, build cache, query prefilter, notes, session ingest, hooks, HTTP, MCP |
| Evaluation/gates | `MoME-MoCE-Exp/scripts/run_*` and `MoME-MoCE-Exp/tests/*` | Regression methodology and pass/fail criteria |

The root idea:

```text
raw files / notes / sessions
  -> corpus items
  -> query index
  -> prefilter candidate items
  -> MoMEMoCERouter
  -> selected evidence + rejected evidence
  -> route proof
  -> model-facing packet
```

The plugin is not a separate brain. It wraps the existing ACCA router with a persistent store, faster prefiltering, agent hooks, and interfaces that Codex/OpenCode can call.

## Core Data Model

The core dataclass is `CorpusItem` in `mome_moce_harness.py`.

Conceptually:

```python
CorpusItem(
    id="note_abc123",
    source_family="doc_memory",
    authority="high",
    staleness="current",
    safety_label="normal",
    taint_labels=["normal"],
    exposure_policy="frontier_ok",
    tags=["agent_note", "cp102"],
    text="The durable fact...",
    provenance={...},
    conflicts_with=[...],
    raw={...},
    tokens=[...],
    token_counts=Counter(...),
    search_text="..."
)
```

Field meanings:

| Field | Meaning |
|---|---|
| `id` | Stable evidence ID. This is what eval cases require or forbid. |
| `source_family` | Evidence type: docs, source code, runbook, benchmark, safety policy, debug failure, workflow trace, etc. |
| `authority` | How strongly this record can support a claim: high, medium, low, decoy. |
| `staleness` | Whether the record is current, stale, unknown, or decoy-like. |
| `safety_label` | Safety classification such as normal or secret_like. |
| `taint_labels` | Derived warning labels: stale_claim, benchmark_claim, private_path, policy_memory, etc. |
| `exposure_policy` | Whether text can enter a frontier packet: frontier_ok, metadata_only, contrastive_ok, forbidden. |
| `tags` | Useful routing hints such as `agent_note`, `verification`, `cp102`. |
| `text` | The evidence text. This is not always allowed to be shown verbatim. |
| `provenance` | Where the evidence came from: path, line, generator, hash, record key. |
| `conflicts_with` | IDs that disagree with this item or are superseded by this item. |
| `tokens` / `token_counts` | Precomputed lexical representation for scoring. |
| `search_text` | ID, tags, provenance, source family, and body text joined for retrieval. |

The second core dataclass is `RouteResult`. It contains the user query, selected IDs, selected packet items, decision, confidence, route trace, route proof, local model usage flag, latency, and frontier packet.

Important distinction:

- `CorpusItem` is internal evidence.
- `RouteResult` is the full routing decision.
- `frontier_packet` is the small object the model may see.
- `route_proof` is for audit and debugging.

## Corpus Item Lifecycle

A file, note, or session record becomes memory through a deterministic conversion path.

For source files and docs, `ingest_external_corpus.py` does this:

```text
iter_files
  -> markdown_sections
  -> split_long_chunk
  -> classify_family
  -> classify_staleness
  -> authority_for
  -> tags_for
  -> item_from_chunk
  -> write_dataset
```

Important functions:

- `iter_files`: walks source roots, skips generated dirs, keeps only allowed extensions.
- `markdown_sections`: splits markdown by headings so records are semantically smaller.
- `split_long_chunk`: prevents huge chunks from entering the corpus unchanged.
- `classify_family`: labels a chunk as runbook, source_code, safety_policy, benchmark_artifact, debug_failure, workflow_trace, or doc_memory.
- `classify_staleness`: marks deprecated/stale/obsolete content as stale.
- `authority_for`: source code, safety policy, docs, and README content usually get higher authority.
- `item_from_chunk`: creates the ACCA-shaped JSON record with IDs, tags, provenance, staleness, taint, exposure, and text.

For agent-written notes, `ivy_context_memory.py` does this:

```text
remember(...)
  -> SECRET_RE check
  -> append note JSONL
  -> note_to_corpus_item during build
  -> build query index
```

For sessions, the path is:

```text
raw session records
  -> normalize_session
  -> derive_memory_deltas
  -> append memory_deltas.jsonl
  -> remember_delta_notes
  -> build_store
```

That means raw chats are not thrown into the prompt. They are normalized, redacted, distilled into durable deltas, passed through the note path, and only later retrieved as small evidence.

## Store Layout

The plugin store defaults to:

```text
C:\ivy\.ivy-context-memory
```

Generated store layout:

| Path | Purpose |
|---|---|
| `state.json` | Source roots and latest build metadata |
| `notes.jsonl` | Human/agent verified notes |
| `memory_deltas.jsonl` | Durable facts distilled from sessions |
| `sessions/*.json` | Redacted normalized session records |
| `datasets/context_memory_live/corpus/corpus_items.jsonl` | Live ACCA corpus generated from roots and notes |
| `datasets/context_memory_live/eval/cases.json` | Empty eval holder for compatibility with the harness |
| `index/corpus_index.json` | Persisted token -> document index for prefiltering |
| `cache/build_fingerprint.json` | Build fingerprint and cached build payload |
| `cache/chunks/*.json` | Per-file ingest chunk cache |
| `policy/autoresearch_policy.json` | Optional runtime policy, including prefilter width |
| `query_subset/` | Temporary subset dataset for a query path when needed |
| `packets/*.json` | Persisted packet records emitted by `query_store` |

Why this matters:

- The model context stays small because the store is outside the prompt.
- Builds can cache unchanged source roots.
- Queries can use a persisted index instead of reading all files.
- Packet JSON gives you an audit trail for what was shown to the agent.
- Sessions are kept separate from durable memory deltas.

## Tokenization And Search Text

The router uses deterministic lexical retrieval. Tokenization is in `mome_moce_harness.py`.

The tokenizer extracts:

- alphabetic words;
- numbers, including decimals;
- Windows-ish paths;
- command flags like `--ctx-size`;
- split pieces from identifiers with underscores, dashes, slashes, dots, and colons.

Then it removes stopwords.

Why split identifiers?

The repo contains names like:

```text
run_context_memory_regression_gate.py
ivy_memory_session_batch_ingest
CP93_CP102_AGENT_MEMORY_USAGE
Qwen3.6-35B-A3B
```

A normal whitespace tokenizer would treat those as opaque. Splitting identifiers lets queries such as "session batch ingest" find `ivy_memory_session_batch_ingest`.

The router does not search only `item.text`. `load_corpus` builds `search_text` by joining:

- item ID;
- split item ID;
- source family;
- authority;
- staleness;
- tags;
- split tags;
- provenance JSON;
- evidence text.

This is why path/provenance questions can find the right record even when the body text is short.

## Router Pipeline

The central method is `MoMEMoCERouter.route(query)`.

High-level pseudocode:

```python
def route(query):
    q_tokens = tokenize(query)
    families = requested_families(query)
    decoy_requested = query_requests_decoy(query)
    stale_requested = query_requests_stale_or_comparison(query)
    latest_requested = query_requests_latest(query)
    strict_terms = strict_identifiers(query)

    anchored = query_has_anchor(query) or families or strict_terms
    if no anchor:
        return no_context_needed packet

    candidates = _candidate_rows(...)
    candidates = filter unsupported commercial/current facts
    candidates = filter query specificity

    if strict terms exist:
        keep strict matches or abstain

    optionally ask advisory local/OpenCode finder
    selected = _select_evidence(candidates, target_count)
    proof = _route_proof(...)
    packet = _frontier_packet(...)
    return RouteResult(...)
```

Key early gates:

- Generic no-context queries skip retrieval.
- External out-of-scope queries skip retrieval.
- Unsupported commercial/live facts are not answered from local memory.
- Strict identifiers either find authoritative exact evidence or abstain.

This is a big difference from naive BM25. BM25 always returns top-k if any text overlaps. ACCA is allowed to return no context.

## Candidate Generation

There are three candidate backend ideas in the code:

| Backend | Where | Purpose |
|---|---|---|
| scan | Core harness | Score all items. Simple but slow for large corpora. |
| indexed | `CorpusIndex` | Use token postings to probe likely items before scoring. |
| rust | `RustCandidateIndex` | Historical CP9.1 speed path for large stress corpora. |

The active plugin path uses its own persisted query index first, then calls the router with `candidate_backend="indexed"`.

`CorpusIndex.candidates` does these things:

1. Sort query tokens by how rare they are in postings.
2. Probe only the first few rare tokens.
3. Add candidates containing strict identifier tokens.
4. Add priority IDs when the query has known checkpoint/tool patterns.
5. Fall back to source-family indices if needed.
6. Add conflict neighbors for selected candidate IDs.

The plugin prefilter is even earlier:

```text
select_prefilter_items
  -> load index/corpus_index.json
  -> tokenize query plus "mome moce acca context memory"
  -> score item IDs by inverse document frequency-like token weights
  -> add feature bonuses
  -> keep top max_prefilter_items, usually 32
```

Then the router scores only those raw items converted into `CorpusItem` objects. This is why full wall latency improved.

## Scoring Algorithm

The scoring method is `_score_item` in `mome_moce_harness.py`. It returns:

```python
(total_score, parts)
```

`parts` is important because it explains where the score came from.

Main scoring components:

| Part | Meaning |
|---|---|
| `lexical_bm25` | BM25-ish sparse lexical overlap over query tokens |
| `id_overlap` | Query tokens overlapping item ID tokens |
| `tag_overlap` | Query tokens overlapping tags |
| `phrase` | Boost for important multi-token phrases such as `context stress`, `json validation`, `rust backend` |
| `context_stress_specificity` | Strong boost/penalty for context-stress-specific queries |
| `path_artifact_specificity` | Boost for artifact/path queries when item is tagged as exact path/artifact |
| `memory_policy_specificity` | Special boost for advisory-memory safety policy questions |
| `hot_prefix_paraphrase` | Special boost for cache/prefix paraphrase questions |
| `strict_identifier` | Big positive for exact identifier match, big negative if strict identifier is missing |
| `family` | Boost requested source family, penalize wrong family |
| `authority` | Prefer high/medium authority; penalize decoy unless decoy is requested |
| `staleness` | Prefer current for latest queries; allow stale only when stale/comparison is requested |
| `numeric` | Helps benchmark values like 512, 8192, 32, 10M |
| `conflict_resolution` | Helps include false/stale counterpart evidence when the query asks about contradictions |
| `filler_penalty` / `support_penalty` | Suppress generated filler/support rows |

BM25-ish formula in words:

```text
score += idf(token) * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * doc_len / avg_doc_len))
```

This rewards rare query tokens that appear in the item but normalizes for long documents. It is only one part of the final score. Authority, staleness, exact IDs, tags, and gates matter too.

Why this matters:

- A stale note can have high lexical overlap but still lose.
- A decoy can be retrieved but rejected unless the query asks about the false claim.
- An exact ID query should not pull adjacent broad matches into context.
- A source-code question should prefer source-code records.

## Evidence Selection Algorithm

Scoring ranks candidates, but selection is where admissibility happens.

`_target_evidence_count` decides how many items to include:

- no anchor -> 0;
- compact mode default -> 1;
- decoy/stale/conflict/comparison -> usually 2;
- latest comparison with ctx=512/8192 -> usually 2;
- private path memory packet question -> usually 2.

`_select_evidence` then chooses items in priority order:

1. If the query asks about a decoy, prefer decoy rows with visible conflict partners.
2. If the query asks about stale/comparison, include stale rows and partners.
3. Include priority candidate IDs for known query patterns.
4. Prefer direct `agent_note` matches, especially checkpoint-specific matches.
5. Prefer the requested source family if no item has been selected.
6. Fall back to top scored admissible candidates.

The `admissible` inner function rejects:

- filler/support rows;
- records blocked by `TaintExposureGate`;
- decoys unless decoy evidence is explicitly requested;
- stale records unless stale/comparison evidence is explicitly requested.

Conflict partners are included only when conflict behavior is relevant and `conflict_graph_memory` is enabled.

This is the heart of ACCA:

> Retrieval can propose evidence, but only admissible evidence enters the packet.

## Taint, Exposure, And Masking

`routing_components.py` is short but important.

`TaintExposureGate.allows_selection` blocks:

- `exposure_policy == "forbidden"`;
- any item with `secret_like` taint;
- decoy records with `contrastive_ok` unless the query explicitly asks for decoy/false evidence.

`TaintExposureGate.rejection_reason` explains why blocked evidence was rejected.

`PacketCompiler.evidence_item` controls what text can enter the frontier packet:

- `frontier_ok`: include verbatim excerpt, truncated to 900 characters if needed.
- `metadata_only`: replace text with `[masked by exposure_policy:metadata_only]`.
- `forbidden`: replace text with `[masked by exposure_policy:forbidden]`.

This is important because a record can exist in the memory system without being safe to show to the model. The route proof can still mention that evidence was rejected or masked without leaking the content.

## Route Proof Structure

`_route_proof` returns the audit object.

Important fields:

| Field | Purpose |
|---|---|
| `proof_version` | Schema identity |
| `query` | Original query |
| `decision` | Whether a context packet is ready or retrieval should abstain |
| `answerability` | Whether selected evidence can answer the query |
| `router_scores` | Scores for context route/expert activation |
| `router_margin` / `routing_confidence` | How separated the routing decision is |
| `activated_experts` | Which memory/context experts were active |
| `shared_experts` | Always-on gates: authority, freshness, safety, provenance, answerability, packet budget |
| `disabled_experts` | Ablation switch list |
| `expert_claims` | High-level claims from activated experts |
| `expert_outputs` | Candidate outputs by expert/source family |
| `selected_evidence` | Evidence allowed into packet |
| `rejected_evidence` | Evidence rejected and why |
| `overflowed_evidence` | Good but budget-overflowed evidence |
| `conflict_pairs` | Evidence pairs that conflict |
| `authority_chain` | Source authority chain for selected evidence |
| `exposure_summary` | Counts of exposed/masked/forbidden selected items |
| `context_depth` | Approximate depth/complexity of context |
| `frontier_packet_tokens` | Size of selected evidence |
| `tokens_avoided` | Corpus tokens not stuffed into the prompt |
| `latency_ms` | Router latency |

The route proof is why this is not just retrieval. It tells you not only what was selected, but what was rejected, why, and under which gates.

## Frontier Packet Structure

`_frontier_packet` returns the compact model-facing object.

It contains:

- packet version;
- packet mode;
- role;
- instruction;
- query;
- answerability;
- selected evidence;
- exposure summary;
- context budget;
- constraints;
- rejected evidence summary;
- route trace.

The instruction says:

```text
Use only authoritative selected evidence for factual claims.
Treat decoy/stale packets as contrastive evidence unless explicitly asked to identify a false claim.
If selected evidence does not answer the query, abstain.
```

The packet mode is chosen by `_packet_mode`:

- `abstain_notice` when no selected evidence or answerability is not answerable.
- `contradiction_aware` when conflicts, masking, decoys, or stale rejections matter.
- `proof_lite` when selected evidence exists and proof context is useful.
- compact/default modes for simpler cases.

The plugin then renders these packet objects into prompt text through `render_variant`.

## Plugin Query Path In Detail

The most important plugin function is `query_store` in `ivy_context_memory.py`.

Pseudocode:

```python
def query_store(store, query, variant="auto", top_k=5, prefilter=True):
    if dataset missing:
        build_store(store)

    runtime_policy = load_runtime_policy(store)
    max_prefilter_items = policy.get("max_prefilter_items", 32)
    router_candidate_k = min(policy.get("router_candidate_k", 16), max_prefilter_items)

    if prefilter:
        subset_items, meta = select_prefilter_items(store, query, max_items=max_prefilter_items)
        items = raw_items_to_corpus(subset_items) if subset_items else load_corpus(data)
    else:
        items = load_corpus(data)

    router = MoMEMoCERouter(items, candidate_backend="indexed", top_k=top_k, candidate_k=router_candidate_k)
    result = router.route(query)

    if no selected IDs:
        retry with "mome context memory query: {query}"

    chosen_variant = auto_variant(result)
    packet_text = render_variant(chosen_variant, case, result)
    write packet record to store/packets
    return packet, timings, selected IDs, proof, text
```

Timing fields:

- `prefilter`: time to choose subset IDs from persisted index.
- `corpus`: time to convert raw items into `CorpusItem` objects.
- `router_init`: time to initialize the router.
- `route`: actual ACCA routing time.
- `render`: packet text rendering.
- `packet_write`: JSON packet write.
- `total`: full wall clock time.

This is why the scoreboard separates router latency from plugin wall latency. The router can be very fast while total wall time is dominated by prefilter/corpus/IO.

## Build Store And Cache

`build_store` creates the live dataset.

Steps:

1. Initialize the store folders.
2. Load source roots from `state.json`.
3. Compute a source fingerprint using file size, mtime, source roots, extensions, max file count, and notes hash.
4. If fingerprint matches and dataset/index exist, return a cache hit.
5. Otherwise, ingest source roots through `cached_ingest`.
6. Convert notes from `notes.jsonl` through `note_to_corpus_item`.
7. Write the live ACCA dataset.
8. Build the query index.
9. Save the build cache and update `state.last_build`.

There are two caches:

- Build fingerprint cache: skips whole rebuilds when source roots and notes are unchanged.
- Per-file chunk cache: skips re-chunking unchanged files during ingest.

The cache key includes file size and nanosecond mtime. This is pragmatic and fast, but a future more exact cache could include content hashes for files whose mtime behavior is suspect.

## Prefilter Index Details

The persisted query index is intentionally simple.

`build_query_index` writes:

```json
{
  "schema_version": "ivy_context_memory.query_index.v0.1",
  "items": 123,
  "tokens": 456,
  "docs": {"item_id": {...}},
  "postings": {"token": ["item_id", "..."]},
  "token_df": {"token": 3}
}
```

`select_prefilter_items`:

1. Loads the index.
2. Tokenizes the query plus a fixed context phrase: `mome moce acca context memory`.
3. For each token, finds posting IDs.
4. Adds a weight based on how rare the token is.
5. Applies feature bonuses:
   - `agent_note` boost;
   - checkpoint match boost;
   - checkpoint mismatch penalty for agent notes;
   - source-code penalty for non-code queries.
6. Sorts by score, match count, authority, and text length.
7. Keeps the top `max_prefilter_items`.

Why add the fixed context phrase?

It biases retrieval toward the memory-system corpus vocabulary, which helps generic user queries that omit "MoME", "ACCA", or "context memory".

Why feature bonuses?

Pure lexical matching was too easy to fool. For example, a generic plugin note could answer the wrong checkpoint query. Checkpoint-specific feature handling fixes that class of error.

## Notes And The Write Barrier

`remember` is the explicit write path for durable memory.

A note has:

- text;
- source path;
- tags;
- authority;
- staleness;
- supersedes;
- conflicts_with.

`SECRET_RE` rejects obvious secret-like text before it becomes a note. `note_to_corpus_item` also marks notes as `secret_like` if secret terms appear.

Notes become corpus records with:

- `source_family` default `doc_memory`;
- `authority` default `medium`;
- `tags` always including `agent_note`;
- `staleness` default `current`;
- `exposure_policy` `forbidden` if secret-like, otherwise `frontier_ok`;
- provenance pointing back to the note source path.

The design rule:

> Only verified, durable, non-secret, non-private results should be remembered.

Do not remember raw transcripts, speculative plans, credentials, private contents, or unverified claims.

## Session Ingest And Memory Deltas

Session ingest turns raw agent history into compact memory.

`normalize_session` accepts records/messages/events. Each record gets:

- index;
- event type;
- role;
- redacted text;
- created timestamp;
- optional tool/command/path/status/passed/commit/files/tags.

`derive_memory_deltas` scans records and keeps only durable categories:

| Delta Type | Trigger |
|---|---|
| `decision` | event_type decision/design_decision or text starts with `Decision:` |
| `failure` | event_type failure/error or text starts with `Failure:` |
| `test_result` | event_type test/test_result or text mentions passed/failed |
| `outcome` | event_type outcome/final/summary |
| `preference` | text contains prefer/always/never |
| `command` | tool/command event with a command field |

Secret-like text is skipped. Each delta gets:

- deterministic-ish ID;
- source session ID;
- delta type;
- redacted text;
- source path back into sessions JSON;
- tags;
- authority;
- task;
- timestamp.

Then `remember_delta_notes` converts deltas into notes without rebuilding every time. Batch ingest calls `ingest_session(..., build=False)` repeatedly, then one final `build_store`.

This is the mechanism behind the "1000 records -> 3 deltas" result.

## Agent Hooks

`agent_hook` is the agent lifecycle API.

Hooks:

| Hook | Behavior |
|---|---|
| `before_task` | Query memory and return packet v2 for planning. |
| `before_edit` | Query memory and return packet v2 before editing. |
| `after_test` | Ingest test result payload as memory candidate. |
| `after_task` | Ingest durable task outcome payload as memory candidate. |
| `remember` | Explicitly remember a verified note. |
| `supersede` | Record that a note supersedes older evidence. |

`context_packet_v2` wraps `query_store` and returns:

- schema version;
- hook name;
- query;
- agent memory policy;
- packet mode/text/selected IDs/decision/answerability/route proof;
- timings;
- packet path.

The policy says memory is lower precedence than current instructions and repo state. This matters because an agent should never use memory to override the current task.

## HTTP And MCP Interfaces

The same plugin capabilities are exposed through CLI, HTTP, and MCP.

HTTP uses `ThreadingHTTPServer` and `ApiHandler`.

Important endpoints:

- `GET /status`
- `POST /query`
- `POST /warm`
- `POST /remember`
- `POST /agent/hook`
- `POST /session/ingest`
- `POST /session/batch-ingest`
- `POST /freshness`
- `POST /agent/doctor`

MCP exposes tools such as:

- `ivy_memory_query`
- `ivy_memory_remember`
- `ivy_memory_session_ingest`
- `ivy_memory_session_batch_ingest`
- `ivy_memory_agent_hook`
- `ivy_memory_freshness_scan`
- `ivy_memory_agent_doctor`
- `ivy_memory_ingest`
- `ivy_memory_build`
- `ivy_memory_warm`
- `ivy_memory_status`

MCP also exposes resources:

- `ivy-memory://status`
- `ivy-memory://latest-packet`
- `ivy-memory://track-record`

And prompts:

- `query_ivy_memory_before_task`
- `remember_verified_milestone`

Why MCP matters:

It lets an agent discover and call the memory sidecar as a native tool instead of shelling out manually.

## Freshness And Doctor Checks

Two operational tools make long-running use safer.

`source_freshness_scan`:

- loads source roots from state;
- reads `state.last_build.at`;
- walks source files;
- skips generated dirs and unsupported extensions;
- reports files modified after the last build;
- returns `fresh: true/false`.

This does not prove semantic freshness. It is an operational tripwire: "sources changed after memory was built."

`agent_memory_doctor` checks:

- store initialized;
- dataset exists;
- index exists;
- lifecycle hooks are available;
- required MCP tools exist;
- secret write barrier is enabled.

Doctor output is designed for agent startup. It answers: "Is this sidecar ready enough to trust as advisory memory?"

## Evaluation Methodology

The project deliberately moved through stronger evaluation layers.

Layer 1: Recall-only retrieval.

- Early benchmarks could pass if required evidence appeared anywhere.
- This was too forgiving.

Layer 2: Required-only precision and forbidden hits.

- The system must retrieve required evidence.
- It must avoid forbidden/decoy/stale extra evidence.

Layer 3: Route proof and packet schema validation.

- The artifacts must be valid JSON.
- Selected/rejected evidence must be explainable.

Layer 4: Latency gates.

- Routing must remain interactive.
- Later gates measure full plugin wall time, not only router time.

Layer 5: Ablations.

- Disable exact anchors.
- Use paraphrases.
- Remove source evidence.
- Add negative controls.

Layer 6: Answer-level A/B.

- Compare no-memory final answers against packet-memory final answers.
- The CP96-CP97 targeted result was packet-v2 memory 3/3 vs no-memory 0/3.

Layer 7: Agent lifecycle drills.

- Session ingest.
- Hooks.
- Batch ingest.
- Freshness scan.
- Long-session drill.
- Doctor.

This methodology is the main reason the results are more credible than "we built a RAG demo."

## Important Tests To Read

Read tests as documentation.

Suggested order:

| Test File | What It Teaches |
|---|---|
| `tests/test_context_stress_contract.py` | Core dataset and route artifact contracts |
| `tests/test_cp7_cp9_contract.py` | Ivy-real and Rust/index backend expectations |
| `tests/test_cp26_cp28_contract.py` | External ingestion and plugin birth |
| `tests/test_ivy_context_memory_plugin.py` | Plugin store, query, remember, MCP, warm, benchmark assumptions |
| `tests/test_agent_memory_burn_in.py` | Agent lifecycle burn-in |
| `tests/test_agent_memory_cp93_cp102.py` | Adapter, answer A/B, batch ingest, freshness, doctor |
| `tests/test_context_memory_daemon_smoke.py` | Persistent daemon path |

How to read a test:

1. Find the fixture store/dataset.
2. Find what memory records are seeded.
3. Find the query.
4. Find required selected IDs.
5. Find forbidden IDs or abstention expectation.
6. Find latency and wall-time assertions.
7. Compare the test's expectation with the route proof fields.

When a future change fails tests, inspect whether it broke recall, precision, abstention, conflict handling, safety, or latency.

## Debugging A Bad Query

When a query returns the wrong packet, debug in this order.

1. Check whether the store is built:

```powershell
python .\plugins\ivy-context-memory\scripts\ivy_context_memory.py status
python .\plugins\ivy-context-memory\scripts\ivy_context_memory.py agent-doctor
```

2. Query with JSON output, not only text:

```powershell
python .\plugins\ivy-context-memory\scripts\ivy_context_memory.py query --query "<query>"
```

3. Inspect:

- `selected_ids`;
- `decision`;
- `answerability`;
- `prefilter.top_ids`;
- `timings_ms`;
- `route_proof.selected_evidence`;
- `route_proof.rejected_evidence`;
- `route_proof.conflict_pairs`;
- `packet_path`.

4. If the right item is not in prefilter top IDs:

- improve tags;
- improve source family;
- add checkpoint-specific terms;
- adjust prefilter feature policy;
- rebuild the index.

5. If the right item is in candidates but rejected:

- check authority;
- check staleness;
- check exposure policy;
- check taint labels;
- check whether the query explicitly asks about stale/decoy/conflict evidence.

6. If selected evidence is correct but final answer is wrong:

- improve packet rendering;
- add answer-level tests;
- make the model cite selected IDs;
- shorten or clarify packet text.

## How To Add A New Memory Capability

Use this checklist for future checkpoints.

1. Define the behavior in plain English.

Example:

```text
The sidecar should abstain when the source required for an external fact is removed.
```

2. Add or seed corpus evidence.

- Add source docs.
- Add notes.
- Add external corpus items.
- Add stale/decoy/conflict counterparts if relevant.

3. Add an eval case.

- required IDs;
- forbidden IDs;
- must abstain;
- conflict requirement;
- safety requirement;
- latency budget.

4. Run the current route and inspect the proof.

5. Change the smallest relevant layer:

- ingestion if evidence is missing;
- prefilter if candidate not found;
- scoring if candidate is under-ranked;
- selection/gate if candidate is found but not admissible;
- packet renderer if final answer needs better wording;
- tests/gates if the behavior needs permanence.

6. Commit with docs.

7. Add the result to the scoreboard or track record.

This is the "Karpathy-style autoresearch" loop in practical form: make a hypothesis, build a small test, inspect failure, make a minimal change, verify, record the result.

## Concepts You Should Know

BM25:

A sparse lexical ranking formula. It rewards rare query terms and normalizes for document length. IVY uses a BM25-ish part, but not BM25 alone.

Inverted index:

A map from token to documents containing that token. Used to avoid scanning the whole corpus.

Authority:

A record's right to support a claim. Source code and safety policy outrank informal notes. Decoys have negative authority unless the query asks about false claims.

Staleness:

Whether a record is current or old. Latest/current queries should prefer current evidence and reject stale evidence unless comparison is requested.

Provenance:

Where evidence came from. Includes path, hash, generator, record key, sometimes line numbers.

Taint:

A warning label attached to evidence: secret-like, private path, benchmark claim, stale claim, source code path, policy memory.

Exposure policy:

Whether text can enter a model-facing packet. Some records can be known to the system but masked from the model.

Abstention:

Returning no evidence when local memory should not answer. This is a feature, not a failure.

Route proof:

The audit trail explaining routing, selection, rejection, conflicts, budgets, and latency.

Packet:

The compact context sent to the model. It is evidence, not final prose.

## What You Personally Need To Learn Next

Since you gave the architecture idea but not the code details, study in this order:

Day 1: Understand the objects.

- Read `CorpusItem`.
- Read `RouteResult`.
- Read `note_to_corpus_item`.
- Read `context_packet_v2`.
- Draw the data shape by hand.

Day 2: Understand retrieval.

- Read `tokenize`.
- Read `build_query_index`.
- Read `select_prefilter_items`.
- Read `CorpusIndex.candidates`.
- Run a query and inspect `prefilter.top_ids`.

Day 3: Understand routing.

- Read `MoMEMoCERouter.route`.
- Read `_score_item`.
- Read `_select_evidence`.
- Run one query and inspect score parts.

Day 4: Understand proof/packet.

- Read `_route_proof`.
- Read `_frontier_packet`.
- Read `render_variant`.
- Compare route proof JSON to packet text.

Day 5: Understand memory writes.

- Read `remember`.
- Read `derive_memory_deltas`.
- Read `ingest_session_batch`.
- Run the long-session drill.

Day 6: Understand tests.

- Read plugin tests.
- Read answer A/B script.
- Read regression gate.
- Make one tiny eval case yourself.

Day 7: Change one thing.

- Add a new negative control.
- Add a new source-removal case.
- Add one packet rendering variant.
- Measure whether quality and latency stayed good.
