# Alexandria Admission Quality Spec

Status: lean design — no weights, no curation workflows, no model-based decisions  
Target: deterministic admission that scales quality with corpus size via layered embeddings + feedback counters

## Principle

Admission is a **pure function** of the current corpus state. The inputs change (embeddings rebuild, feedback counters increment, PolarKV codecs swap). The admission logic does not change. No learned weights. No LLM in the loop. No human review workflow.

## Architecture

```
corpus (SQLite source of truth)
  |
  ├── Tier 1: content embeddings → PolarKV compressed search
  ├── Tier 2: context + alias embeddings → SQLite vector scan
  ├── Tier 3: FTS5 exact text + tag search
  └── Graph: linked memories project expansion
       |
       v
  candidate merge/dedupe
       |
       v
  D-ACCA admission (deterministic gates: authority, staleness, safety, exposure, feedback)
       |
       v
  briefing + route proof
```

## Tiered Embeddings

Same as the portable embedding DB spec (`archive/ivy-docs/PORTABLE_EMBEDDING_DB.md`). Four vector kinds, not one generic blob:

| Tier | Vector kind | Purpose | Size | Index |
|------|-------------|---------|------|-------|
| 1 | `content` | What the memory says. Semantic match. | Primary corpus | PolarKV compressed |
| 2 | `context` + `alias` | Where/why it was created. How humans ask for it. | Estimated 2-3× fewer than content | SQLite scan |
| 3 | `bundle` | Import/session grouping. Used for batch operations. | Small | SQLite scan |
| — | FTS5 | Exact text, tags, aliases | Already built | SQLite |

Tier 1 does the heavy lifting. Tier 2 catches context/alias matches Tier 1 misses. Tier 3 catches exact text matches vectors miss. Graph expansion catches linked memories regardless of vector proximity.

## Quality/Latency Slider

A single `quality` parameter on `briefing.compile(task, quality=0.0..1.0)`. Deterministic per value — same query + same quality + same corpus = same briefing every time.

| Quality | Tiers active | Candidates returned | Latency profile | Use case |
|---------|-------------|---------------------|-----------------|----------|
| 1.0 | 1 + 2 + 3 + graph | Top-20 per tier, merge to ~12, admit to ~6 | Max context, Max latency | Complex architecture review |
| 0.7 | 1 + 2 + 3 | Top-10 per tier, merge to ~8, admit to ~4 | Balanced | Standard task briefing |
| 0.5 | 1 + 3 | Top-8 content + FTS5, admit to ~3 | Fast | Quick orientation |
| 0.3 | 1 only | Top-5 content, admit to ~2 | Minimal | Fact lookup, simple query |
| 0.0 | Skip admission entirely | No context injected | Zero | Agent already has context |

The slider trades:
- **More quality** = more admitted evidence + supporting evidence + broader candidate pool = higher recall, higher latency
- **Less quality** = fewer admitted items, stricter gates = higher precision, lower latency

The agent chooses the slider position per task. Complex tasks get 0.8-1.0. Simple lookups get 0.3. The agent can call `briefing.compile(task, quality=0.7)` as a tool.

### SLA Targets Per Quality Level

| Quality | p50 latency | p95 latency | Max corpus supported |
|---------|-------------|-------------|---------------------|
| 1.0 | 40ms | 80ms | 100K (with PolarKV) |
| 0.7 | 30ms | 60ms | 100K |
| 0.5 | 25ms | 45ms | 1M |
| 0.3 | 20ms | 35ms | 10M |

These are targets, not guarantees. Measured by eval harness.

## Minimal Feedback Counters

No curation workflow. No human review dashboard. Single counter per memory:

```sql
ALTER TABLE records ADD COLUMN useful_count INTEGER DEFAULT 0;
ALTER TABLE records ADD COLUMN wrong_count INTEGER DEFAULT 0;
```

When a user rates a briefing:
- `useful` → increment `useful_count` on every admitted memory in that briefing
- `wrong` → increment `wrong_count` on every admitted memory in that briefing

D-ACCA admission gate: a memory is admissible only if `useful_count - wrong_count >= 0`. After N wrong ratings (N=2), the memory is demoted — `authority` drops, `staleness` may flip to stale. This is deterministic: given the current counters, the admission decision is always the same.

The harness TUI shows a compact prompt after every run:

```
[useful] [wrong] [skip]
```

One keystroke. No forms. No metadata editing. Feedback is an edge, not a workflow.

## PolarKV

PolarKV is the Tier 1 accelerator. Without it, Tier 1 scans full content vectors in SQLite — fine at 214 items, bottleneck at 10K, dead at 100K. With it:

- Compressed semantic keys for candidate generation (lossy, acceptable)
- Exact values/provenance for admission rerank (lossless, required)
- Codec progression: `fp16_baseline` → `polar_pair_v1` → `polar_block_v2` (only advance when eval harness proves it)

Route proofs record which backend served each tier so you can detect when PolarKV caused a miss that FTS5 or graph expansion recovered.

## What This Eliminates

| Removed | Why |
|---------|-----|
| Authority/staleness/source_family curation workflows | Metadata fields exist but are optional. Counters bootstrap quality without manual metadata work. |
| Hardcoded source family trust multipliers | D-ACCA is deterministic. Multipliers are learned weights in disguise. |
| `authority=high` promotion workflows | `useful_count` increments naturally from user ratings. No curator role. |
| `/memory import` review dashboards | Import is a POST. Feedback is a single counter increment. No dashboard needed. |
| Model-based admission | Kills determinism and latency. Admission stays rule-based. |

## Build Order

| Step | What | Dependency |
|------|------|------------|
| 1 | Add `useful_count` / `wrong_count` to records | None |
| 2 | Add feedback prompt to harness TUI after every run | Step 1 |
| 3 | Wire feedback counters into D-ACCA admission gate | Step 1 |
| 4 | Implement tiered vector kinds (content, context, alias, bundle) | Portable embedding DB spec |
| 5 | Add `quality` parameter to `briefing.compile` | Step 4 |
| 6 | Implement quality slider tier selection logic | Step 4 |
| 7 | Build PolarKV `fp16_baseline` codec | Step 4 |
| 8 | Run eval harness at each quality level | Steps 1-7 |
| 9 | Tune quality-to-tier mapping based on eval results | Step 8 |
