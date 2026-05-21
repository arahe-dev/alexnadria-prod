# Alexandria Admission Eval Methodology

Status: design spec  
Target: prove "extends context to near-infinite with minimal quality loss" by measuring admission quality, compaction, and downstream task performance at scale.

## The Claim

Alexandria admits 2-8 items from an arbitrary-sized corpus using D-ACCA/helper-lazy admission. The model sees the briefing, not the corpus. Context window stays bounded; token count stays constant; latency stays constant. Quality is preserved because admission gates on authority, staleness, safety, and exposure policy — not just semantic similarity.

## What To Measure

Six dimensions, descending priority:

| # | Dimension | What it proves | Existing code |
|---|-----------|----------------|--------------|
| C1 | **Admission precision** | Wrong memories are excluded | No |
| C2 | **Admission recall** | Right memories are admitted | Partial (term hits only) |
| C3 | **Compaction ratio** | Corpus compressed to 2-8 items regardless of size | Yes (compression_ratio) |
| C4 | **Scale degradation** | Quality holds at 100, 1K, 10K, 100K items | No |
| C5 | **Downstream task quality** | Admitted context improves model output vs no context vs RAG top-k | No |
| C6 | **Latency stability** | p50/p95 stay sub-50ms regardless of corpus size | Yes (latency_ms) |

## Layer 1: Admission Precision And Recall

### Case Format

```json
{
  "id": "case_001",
  "query": "what is the pi-tui fork decision",
  "expected_admitted_ids": ["chatgpt_conversation_2e3fc40ce1bf"],
  "expected_not_admitted_ids": ["uploaded_pasted_text_file_bfb3da27ccfe"],
  "must_not_contain_term": null,
  "strategy": "helper-lazy",
  "notes": "Recent architecture decision should be admitted. Old product direction should not."
}
```

### Metrics Per Case

| Metric | Formula |
|--------|---------|
| `precision` | `expected_admitted ∩ actual_admitted / actual_admitted` |
| `recall` | `expected_admitted ∩ actual_admitted / expected_admitted` |
| `false_positive_rate` | `expected_not_admitted ∩ actual_admitted / actual_admitted` |
| `stale_admitted` | count of admitted items with `staleness != "current"` |
| `useful_under_admitted` | `expected_admitted − actual_admitted` (items that should have been admitted but weren't) |

### Route Gate Debugging

For each wrong decision, identify the failing gate:

```
query → candidate retrieval → entity matching → routing → admission → packet
                                         ↑
                                    "failed here: stale gate rejected mem_abc"
```

Store `rejection_gate` per rejected item so regressions are traceable.

### Minimum Case Set

| Scale | # Cases | Purpose |
|-------|---------|---------|
| Baseline | 20 | Core precision/recall with known-answer queries |
| Adversarial | 10 | Queries designed to trigger stale/decoy/conflicting admission |
| Ambiguous | 10 | Queries matching multiple items; test that the best one is admitted |
| Empty | 5 | Queries with no matching memory; test empty-packet behavior |

Total: 45 labeled cases minimum.

## Layer 2: Compaction Ratio At Scale

### Synthetic Corpus Scaling

Take the existing 214-item Alexandria corpus. Clone and salt it at each scale tier:

| Tier | Items | Method |
|------|-------|--------|
| 100 | 214 | Live corpus (baseline) |
| 1,000 | 1,000 | Clone 5× with salted IDs/titles |
| 10,000 | 10,000 | Clone 50× with randomized metadata |
| 100,000 | 100,000 | Requires PolarKV or external index |

For each tier, run the 45 labeled cases. Measure:

| Metric | Expected behavior |
|--------|-------------------|
| `precision@tier` | Should not degrade (admission is exact rerank, not top-k) |
| `recall@tier` | May degrade at 10K+ without PolarKV (candidate generation becomes noisy) |
| `compression_ratio` | Should be consistent: 214→3 vs 10K→3 vs 100K→3 |
| `p50/p95 latency_ms` | Should stay sub-50ms at 1K, may rise at 10K without compressed indices |

### Scale Degradation Score

```
degradation_score = (precision_base − precision_tier) + (recall_base − recall_tier)
```

Score < 0.05 at 1K, < 0.15 at 10K is acceptable without compressed indices. PolarKV should bring 10K back to < 0.05.

## Layer 3: Downstream Task Quality

### Setup

Three context conditions per query:

| Condition | What the model sees |
|-----------|---------------------|
| `no_context` | Task only, no memory |
| `rag_top5` | Top-5 vector similarity results dumped into context |
| `alexandria_briefing` | Admitted + supporting + rejected-metadata from helper-lazy |

### Task Types

| Type | Example | Score |
|------|---------|-------|
| Fact retrieval | "What was the pi-tui fork decision?" | Exact match or semantic equivalence |
| Architecture reasoning | "Why was Python chosen over TypeScript?" | Human or LLM-as-judge (1-5 scale) |
| Conflict resolution | "Compare the TUI direction in plan-v2 vs the stack gate decision" | Human or LLM-as-judge (1-5 scale) |
| Generation | "Write a setup guide for a new Alexandria user" | Human or LLM-as-judge (1-5 scale) |

### Quality Metrics

| Metric | Formula |
|--------|---------|
| `fact_accuracy` | % correct fact retrieval answers |
| `reasoning_quality` | Mean judge score for reasoning tasks |
| `hallucination_rate` | % responses containing claims unsupported by context |
| `context_utilization` | % of admitted items referenced in response |

### Expected Results

```
no_context:     fact_accuracy=0.3  reasoning=2.1  hallucination=high
rag_top5:       fact_accuracy=0.7  reasoning=3.2  hallucination=medium
alexandria:     fact_accuracy=0.9  reasoning=4.1  hallucination=low
```

Alexandria should beat RAG top-5 on factuality (admission filters stale/decoy) and hallucination (rejected-section boundaries tell the model what NOT to use).

## Layer 4: Latency Stability

Measure across corpus sizes and strategies:

| Strategy | 100 items | 1K items | 10K items |
|----------|-----------|----------|-----------|
| `d-acca` | baseline | baseline | baseline |
| `helper-lazy` | baseline | baseline | baseline |

Report p50, p95, p99. Alexandria's architecture should keep p95 < 100ms at all tiers because admission is deterministic and SQLite-local.

## Regression Harness

### Gate

Every admission change must pass a regression run against the full 45-case set before merge.

### History

Store every eval run as a JSONL record:

```json
{
  "eval_run_id": "eval_20260521_001",
  "corpus_size": 214,
  "strategy": "helper-lazy",
  "precision": 0.92,
  "recall": 0.88,
  "stale_admission_rate": 0.02,
  "p50_latency_ms": 23,
  "p95_latency_ms": 45,
  "regressions_vs_previous": [],
  "improvements_vs_previous": ["case_007", "case_012"]
}
```

### Commands

```powershell
alexandria eval run --cases eval_cases.json
alexandria eval scale --cases eval_cases.json --tiers 100,1000,10000
alexandria eval explain route_1779369313878_6f8cac8704
alexandria eval regressions --since eval_20260520_001
```

## Minimum Viable Eval

What proves the claim with the least work:

1. **Write 20 labeled cases** targeting the existing 214 memories. Each case lists expected_admitted_ids.
2. **Run against live `/packet`** with `strategy=helper-lazy`. Compute precision, recall, stale admission.
3. **Clone corpus to 1K** with salted duplicates. Re-run same 20 cases. Verify precision holds.
4. **Pick 5 reasoning tasks**, run no-context vs briefing through a cheap model, score with LLM-as-judge.
5. **Publish the first eval run** as a baseline. Gate future changes on no regressions.

Total effort: ~2 days for a credible first measurement. Full 45-case + 4-tier scale + downstream quality suite: ~1 week.

## What The Claim Becomes After Evaluation

| Without evals | With evals |
|---------------|------------|
| "near-infinite context" | "precision=0.92 recall=0.88 at 1K items, compression_ratio=71:1" |
| "zero quality drop" | "stale admission rate < 2%, downstream fact accuracy 2.6× no-context baseline" |
| "pure output latency" | "p50=23ms p95=45ms at 214 items, stable to 1K" |

Replace the hand-wavy claim with measured numbers. The admission architecture is the moat; the numbers make it provable.
