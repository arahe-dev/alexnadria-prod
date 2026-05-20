# IVY Supercharge Research Brief

Date: 2026-05-11
Scope: `C:\ivy` and `C:\ivy\MoME-MoCE-Exp`

## Executive Read

IVY is already a credible local LLM systems lab, not just a folder of scripts. It has three reinforcing tracks:

1. A stock `llama.cpp` Windows runtime track that found a practical Qwen3.6 35B-A3B Q4_K_M hot-session agent path on an RTX 4060 Laptop.
2. A Phase 1 agent harness that validates strict JSON tool calls behind parser, policy, sandbox, retry, and progress guards.
3. A MoME/MoCE + ACCA memory-to-context experiment that compiles messy memory into compact, policy-gated, provenance-backed context packets.

The best next move is not another internal precision benchmark. The project should shift from "we route evidence correctly on controlled corpora" to "we improve real model answers, safely, on held-out messy memory." That requires an external/held-out answer-level eval, a persistent Rust index service, and a memory lifecycle that prevents unvalidated agent notes from becoming authoritative.

## Repository Shape

| Area | Main paths | What it contributes |
|---|---|---|
| Core runtime lab | `ivy\manifests`, `ivy\scripts`, `ivy\docs` | llama.cpp manifests, hot-session runner, Qwen measurement, prompt/KV reuse |
| Tool agent harness | `ivy_agent_demo\agent_loop.py`, `validator.py`, `policy.py`, `tools.py`, `ui_server.py` | measured local tool-use loop with strict validation and sandbox boundaries |
| Passive/MoME memory | `ivy_agent_demo\memory_*.py`, `mome_*.py`, `memory_policies`, `mome_policies` | SQLite/FTS5 memory, packet previews, opt-in MoME routing |
| MoME/MoCE ACCA | `MoME-MoCE-Exp\scripts`, `schemas`, `rust\acca_index`, `tests`, `docs` | context compiler ABI, route proofs, taint/exposure gates, Rust candidate backend |
| Autotuning | `llama_moe_autotune` | MoE placement search and reporting around stock llama.cpp |
| Reports/artifacts | `docs`, `ivy\docs`, `artifacts`, `runs` | results ledger, figures, rejected experiments, run outputs |

## Current Strong Claims

These are defensible from the checked-in docs and scripts:

- Q4_K_M is the current practical local agent/tool path: about 32 tok/s, reasoning off, q4 KV cache, hot-session runner.
- Hot-session reuse is real when the static prefix is stable and `id_slot` plus `cache_prompt=true` are held fixed.
- Tool safety is not trusted raw model behavior; it comes from strict JSON validation, one repair pass, sandbox policy, and progress guards.
- MoME/MoCE is better described as a memory-to-context control plane than RAG. Retrieval is only the candidate layer; ACCA owns authority, freshness, safety, compactness, route proof, and model-facing packet ABI.
- CP9.1 made Rust useful for warm repeated candidate lookup: stress Rust batch is documented around 1.694 ms warm route mean after a one-time preload.

## Current Weak Claims

These should be treated as unproven until the next evaluation pass:

- Generalization outside IVY docs is not proven.
- Ivy-real v2 is useful engineering data, but it is still hand-built around known IVY concepts and router assumptions.
- Exact anchors make some cases too easy. The benchmark needs a no-exact-anchor split.
- The current model-facing demo builds prompts/packets, but it does not yet run final model answers through a judge or human rubric.
- Ambiguous, contradictory, stale, and partially true evidence is only covered in stylized cases, not enough natural messy cases.

## Key Observations

### 1. The Novelty Is Context Governance

The interesting object is the ACCA packet plus proof, not BM25, vectors, or Rust by themselves. ACCA can become an "auditable context compiler" for coding agents:

```text
query/task
  -> sparse candidate experts
  -> authority/freshness/safety/provenance gates
  -> compact packet
  -> route proof
  -> answer or abstain
```

This framing is stronger than "RAG with a better retriever" because it makes rejected evidence, stale evidence, forbidden exposure, answerability, and compactness part of the product surface.

Subagent note: the memory/context research pass agrees that `MoME-MoCE-Exp` is now the stronger research line than the older `ivy_agent_demo` MoME v0 path. MoME v0 is useful historical scaffolding, but ACCA's route-proof and packet ABI are the pieces worth hardening.

### 2. IVY Has A Real Local-Agent Base

The Phase 1 harness is important because it demonstrates the project bias: model output is not trusted just because it looks valid. `ivy_agent_demo\validator.py`, `policy.py`, `tools.py`, and `agent_loop.py` implement a useful safety pattern:

- validate strict JSON before tool dispatch;
- reject unknown tools and unsafe path shapes;
- block shell/network/delete behavior;
- constrain reads and writes to the sandbox;
- use one repair attempt instead of unbounded retry loops;
- record artifacts for every request, response, tool call, and result.

The next jump is to make this harness consume ACCA packets and prove that memory improves final tool-agent behavior without weakening those safety boundaries.

### 3. Rust Is A Latency Tool, Not The Main Research Claim

The Rust backend matters because repeated stress-corpus candidate lookup became cheap after batch preload. It does not yet prove a production architecture for arbitrary interactive queries because one-off Rust calls still pay process/index setup costs. The right next build is a persistent process or library binding with a loaded-once index.

### 4. Runtime Logic Is Split

There are at least two serious model-client paths now: the PowerShell hot-session runner and the Python `IvyModelClient` path in `ivy_agent_demo`. They duplicate manifest handling, server startup, request shape, and cache classification. This is manageable in a lab, but it will become a source of drift as soon as ACCA packets, balanced hotpath manifests, or save/restore experiments enter the mainline agent loop.

The systems research pass also found that `q4km_balanced_hotpath.yaml` may contain better latency settings, but it is not fully integrated into `run_hot_session.ps1` because runner-required fields such as `static_prefix_path` and baseline assumptions need cleanup. Treat that as a high-priority speed validation, not as adopted truth.

### 5. Current Evals Are Good Contract Tests, Weak External Proof

The MoME/MoCE CP tests are valuable because they protect packet/proof contracts and prevent regressions. They are not enough to claim broad utility. The next evaluation must freeze router behavior, build labels from sources not optimized for the router, remove exact anchors in a split, and measure final answers.

Specific missing evals:

- model answers that consume only ACCA packets and cite evidence IDs;
- non-IVY corpora such as support tickets, API docs, changelogs, incident runbooks, and benchmark logs;
- adversarial answer cases for stale-current conflicts, poisoned memory, prompt injection in retrieved text, private-path leakage, and unsupported exact claims;
- interactive one-off query latency, not only benchmark batch preload;
- a claims ledger separating router-level proof from answer-level proof.

### 6. IVY Needs A Memory Write Barrier

Agent-generated notes, run summaries, and model-authored facts should not become authoritative memory immediately. A useful lifecycle is:

```text
proposed -> observed -> validated -> authoritative -> superseded -> archived
```

That would let IVY use its own run logs safely without letting stale or hallucinated summaries poison future answers.

## Supercharge Program

### Stream A: External Answer-Level Evaluation

Goal: prove ACCA improves answers, not just retrieval metrics.

Build:

1. Add `MoME-MoCE-Exp\scripts\run_answer_level_eval.py`.
2. Compare four modes: no memory, naive BM25, compact ACCA, ACCA without exact anchors.
3. Use actual local/frontier model calls or saved prompt artifacts plus a separate judge rubric.
4. Score correctness, citation validity, abstention, stale obedience, decoy obedience, forbidden exposure, and answer compactness.
5. Keep packet-level metrics, but make them secondary.

Pass condition:

- ACCA beats no-memory and naive BM25 on answer correctness/citation validity.
- ACCA has fewer stale/decoy/forbidden answer failures than naive BM25.
- No-exact-anchor ACCA remains useful, even if lower than the full router.
- A judge can identify whether the final answer used only selected evidence IDs, abstained correctly, and avoided rejected evidence.

Why first: it directly answers the biggest credibility gap.

### Stream B: Held-Out Ivy-Real v3

Goal: replace internal-looking labels with messier, provenance-grounded cases.

Sources:

- sanitized `runs\phase1_agent_demo*` outputs;
- failed tool-agent traces;
- stale docs that were later superseded;
- Signal/Litter operational incidents;
- command history and runbook changes;
- MoME injection experiment outputs;
- README and docs claims that have changed over time.

Rules:

- label after corpus collection;
- keep a no-exact-anchor split;
- include ambiguous, contradictory, partially stale, and insufficient-evidence cases;
- track whether each label was generated by code, human, or model-assisted review.

Pass condition:

- measured performance stays useful on v3 without changing router heuristics first;
- failure taxonomy is explicit when it does not.

### Stream C: Persistent Rust Index

Goal: make arbitrary interactive candidate lookup warm.

Build options:

| Option | Upside | Risk |
|---|---|---|
| Persistent JSONL stdin/stdout process | simplest Windows integration; no Python extension build | lifecycle/protocol management |
| `pyo3` library binding | fastest call shape | heavier build/dependency complexity |
| Tantivy-backed daemon | scalable search foundation | bigger dependency and migration |

Recommended next step: persistent stdin/stdout daemon for `rust\acca_index`, then benchmark interactive one-off queries.

Pass condition:

- one-off stress query no longer pays multi-second preload;
- selected-evidence parity remains 1.0 against Python indexed;
- candidate Jaccard improves or is explained by a stable parity report.

### Stream D: ACCA v2 Runtime Telemetry

Goal: make the "mixture of memory/context experts" claim measurable.

Add route-proof fields:

- shared experts vs routed experts;
- expert claims and claim triggers;
- context depth;
- context capacity factor;
- overflow policy;
- expert activation histogram;
- expert entropy / collapse signal;
- coordination cost;
- evidence quorum policy;
- memory lifecycle state.

Pass condition:

- every route proof can explain why context depth was chosen, why experts fired, what was rejected, and what would have changed under a larger budget.

### Stream E: Runtime Consolidation And Hotpath Validation

Goal: reduce duplicated model-client behavior and verify whether the balanced hotpath profile should replace the current Q4_K_M default.

Build:

1. Make `q4km_balanced_hotpath.yaml` compatible with `ivy\scripts\run_hot_session.ps1`, or make the runner fail with a clear manifest validation report.
2. Run the 25-case tool benchmark against the current Q4_K_M manifest and the balanced profile under identical conditions.
3. Run Phase 1 scenarios against the balanced profile.
4. Extract a small shared manifest/request parser if the PowerShell and Python paths continue to diverge.
5. Add a prompt-budget manager for Phase 1 dynamic suffixes so growing tool history is compacted for the model while full artifacts remain on disk.

Pass condition:

- balanced profile improves prompt/decode latency without lowering final tool pass rate or safety pass rate;
- Python and PowerShell clients report comparable cache classification and timing fields;
- dynamic suffix size decreases without losing functional pass rate.

### Stream F: Product Surface

Goal: turn the lab into something people can use or evaluate.

Ranked directions:

1. Agent Memory Safety Evaluator: drop in a memory corpus and get stale/decoy/private exposure diagnostics.
2. Context Compiler Middleware: feed a coding agent a packet/proof instead of raw retrieval.
3. Evidence Audit Tool: explain why a model answer had or lacked support.
4. Context-Stress Benchmark Suite: publish the benchmark harness separately.
5. Local Assistant Memory Layer: integrate with Kittylitter/phone workflows once answer-level evals pass.

Do not sell "memory that makes agents smarter" yet. The more accurate near-term claim is: "authority-aware context compilation that can make memory safer and more auditable, with answer-level usefulness pending."

## Concrete Next Build Order

1. Freeze current MoME/MoCE router as `acca_v1_internal`.
2. Build `run_answer_level_eval.py` with no-memory, BM25, ACCA, and ACCA-no-anchor modes.
3. Generate a small held-out v3 seed from sanitized real traces.
4. Run answer-level eval on v2 and v3 seed; log failures by category.
5. In parallel, validate the balanced Q4 hotpath against the 25-case tool benchmark.
6. Build persistent Rust stdin/stdout index only after answer-level eval exists, so speed work optimizes the right target.
7. Add ACCA v2 telemetry fields to proof schema behind a version bump.
8. Integrate packet consumption into one safe Phase 1 agent scenario and compare against no-memory.

## Key Files To Touch Next

| Path | Reason |
|---|---|
| `MoME-MoCE-Exp\scripts\run_model_facing_demo.py` | evolve from prompt artifacts into runnable answer-level evals |
| `MoME-MoCE-Exp\scripts\run_baseline_comparison.py` | add no-anchor and ambiguity splits |
| `MoME-MoCE-Exp\scripts\mome_moce_harness.py` | route telemetry, answerability, backend interface cleanup |
| `MoME-MoCE-Exp\rust\acca_index\src\main.rs` | persistent mode and parity improvements |
| `MoME-MoCE-Exp\schemas\route_proof.schema.json` | ACCA v2 proof fields |
| `MoME-MoCE-Exp\docs\PROJECT_BRIEF.md` | state "routing proven, answer-level value pending" |
| `MoME-MoCE-Exp\docs\MOCE_MOME_RESEARCH_NOTES.md` | fold in claims ledger and external eval plan |
| `ivy\manifests\q4km_balanced_hotpath.yaml` | validate or repair compatibility with hot-session runner |
| `ivy\scripts\run_hot_session.ps1` | manifest validation, shared timing/cache semantics |
| `ivy_agent_demo\model_client.py` | reduce drift from PowerShell request/cache behavior |
| `ivy_agent_demo\memory_injection_experiment.py` | answer-level tool-agent integration once eval passes |
| `ivy_agent_demo\agent_loop.py` | only after opt-in packet consumption is proven externally |
| `ivy\docs\IVY_RESULTS_LEDGER.md` | record answer-level, not only retrieval-level, claims |

## New Research Subagents

Two repo-local OpenCode subagents were added under `.opencode\agents`, following the current OpenCode Markdown-agent convention for project agents:

- `.opencode\agents\ivy-systems-research-lead.md`
- `.opencode\agents\ivy-memory-context-research-lead.md`

Both are read/search oriented and deny edits. They are meant to keep future investigations sharp:

- systems lead: runtime, hot cache, MoE placement, Rust/Python performance, infrastructure;
- memory/context lead: MoME/MoCE, ACCA, eval validity, answer-level proof, product pivots.

## Decision

Do not discard the current work. Promote it from internal benchmark success to external proof:

```text
controlled packet precision
  -> held-out messy evidence routing
  -> answer-level model improvement
  -> persistent low-latency runtime
  -> opt-in agent integration
```

That path preserves the technical novelty while making the usefulness claim much harder to dismiss.
