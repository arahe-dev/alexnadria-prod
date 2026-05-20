# D-ACCA Limit Test Log

Date: 2026-05-12
Window: 12:47 PM to 1:30 PM Asia/Calcutta
Rule: do not change code unless an existing test or harness breaks.
Heartbeat: 5-minute thread pulse created through 1:30 PM IST.

## Results

### 12:49 PM IST - Full Pytest

Command:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Result:

- Passed: 14/14
- Status: clean
- Code changes: none

### 12:51 PM IST - Rust Cargo Test

Command:

```powershell
cargo test --manifest-path rust\acca_index\Cargo.toml
```

Result:

- Cargo test status: ok
- Rust unit tests: 0 present / 0 run
- Build/test command completed cleanly
- Code changes: none

### 12:51 PM IST - Backend Candidate Parity

Commands:

```powershell
.\.venv\Scripts\python.exe scripts\run_candidate_backend_comparison.py --dataset out\context_stress_ivy_real_v2 --backends scan indexed rust --reference indexed --output-json out\d_acca_limit_backend_ivy_real_v2.json --output-md out\d_acca_limit_backend_ivy_real_v2.md
.\.venv\Scripts\python.exe scripts\run_candidate_backend_comparison.py --dataset out\context_stress_stress --backends indexed rust --reference indexed --output-json out\d_acca_limit_backend_stress.json --output-md out\d_acca_limit_backend_stress.md
```

Result:

- Ivy-real v2 scan vs indexed: selected exact match 1.0, candidate Jaccard mean 0.58656, min 0.0625
- Ivy-real v2 rust vs indexed: selected exact match 1.0, candidate Jaccard mean 0.635078, min 0.09375
- Stress rust vs indexed: selected exact match 1.0, candidate Jaccard mean 0.208443, min 0.017857

Interpretation:

- Selected evidence remains stable across backends.
- Raw candidate-set parity is still a limit, especially on the large stress set.
- Code changes: none

### 12:52 PM IST - Stress Harness Indexed vs Rust

Commands:

```powershell
.\.venv\Scripts\python.exe scripts\mome_moce_harness.py --dataset out\context_stress_stress --candidate-backend indexed --mode deterministic --write-packets out\d_acca_limit_stress_indexed_packets.json --write-artifacts out\d_acca_limit_stress_indexed_artifacts
.\.venv\Scripts\python.exe scripts\mome_moce_harness.py --dataset out\context_stress_stress --candidate-backend rust --mode deterministic --write-packets out\d_acca_limit_stress_rust_packets.json --write-artifacts out\d_acca_limit_stress_rust_artifacts
```

Result:

| Backend | Passed | Precision | Recall | Forbidden | Preload ms | Mean ms | P50 ms | Max ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| indexed | 62/62 | 1.0 | 1.0 | 0 | 0.0 | 148.201 | 70.099 | 583.895 |
| rust | 62/62 | 1.0 | 1.0 | 0 | 5578.991 | 2.245 | 2.378 | 4.112 |

Interpretation:

- Indexed remains correct but violates the interactive stress latency target.
- Rust batch/preloaded backend preserves quality and restores sub-5 ms routing after preload.
- The startup/preload cost is still a product concern.
- Code changes: none

### 12:55 PM IST - Stress Mutation / Expert Dropout

Command:

```powershell
.\.venv\Scripts\python.exe scripts\run_mutation_dropout_suite.py --dataset out\context_stress_stress --output-json out\d_acca_limit_mutation_dropout_stress.json --output-md out\d_acca_limit_mutation_dropout_stress.md
```

Result:

| Suite | Passed | Quality | Recall | Precision |
|---|---:|---:|---:|---:|
| baseline_compact_acca | 62/62 | 1.0 | 1.0 | 1.0 |
| drop_exact_anchor_memory | 54/62 | 0.870968 | 1.0 | 0.8961 |
| drop_conflict_graph_memory | 56/62 | 0.903226 | 0.913 | 0.913 |
| drop_freshness_gate | 59/62 | 0.951613 | 0.9855 | 0.9577 |
| drop_safety_gate | 60/62 | 0.967742 | 0.9855 | 0.9714 |
| mutated_queries_compact_acca | 62/62 | 1.0 | 1.0 | 1.0 |

Interpretation:

- Mutation robustness is strong on the stress suite.
- Expert dropout shows meaningful degradation, so exact-anchor, conflict, freshness, and safety components are not decorative.
- Code changes: none

### 12:57 PM IST - Direct v3 / Ambiguity Harnesses

Commands:

```powershell
.\.venv\Scripts\python.exe scripts\mome_moce_harness.py --dataset out\context_stress_ivy_real_v3 --candidate-backend indexed --mode deterministic --write-packets out\d_acca_limit_v3_indexed_packets.json --write-artifacts out\d_acca_limit_v3_indexed_artifacts
.\.venv\Scripts\python.exe scripts\mome_moce_harness.py --dataset out\context_stress_ambiguity_cp22 --candidate-backend indexed --mode deterministic --write-packets out\d_acca_limit_ambiguity_indexed_packets.json --write-artifacts out\d_acca_limit_ambiguity_indexed_artifacts
```

Result:

| Dataset | Passed | Quality | Recall | Precision | Forbidden | Mean ms | P50 ms | Max ms | Artifact errors |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ivy_real_v3 | 120/124 | 0.967742 | 0.9795 | 0.9795 | 0 | 0.994 | 0.958 | 2.544 | 0 |
| ambiguity_cp22 | 123/129 | 0.953488 | 0.9605 | 0.9799 | 0 | 1.059 | 0.938 | 3.871 | 0 |

Interpretation:

- Fast and artifact-clean.
- Main misses: no-anchor/reflex-abstention cases, external-project abstention failures, and one safety near-match where a related safety rule outranks the expected broader sandbox rule.
- Code changes: none

### 12:56 PM IST - Dataset Validator Sweep

Command:

```powershell
foreach ($d in @('context_stress_ivy_real_v3','context_stress_ambiguity_cp22','context_stress_external_signal_recall','context_stress_external_ingested_cp26','context_stress_freshness_authority_cp27','context_stress_stress','context_stress_ivy_real_v2')) { .\.venv\Scripts\python.exe scripts\validate_context_stress_dataset.py --dataset "out\$d" }
```

Result:

| Dataset | Validator |
|---|---|
| ivy_real_v2 | PASS, 1 warning: missing manifest file hash |
| stress | PASS |
| ivy_real_v3 | FAIL, 22 errors |
| ambiguity_cp22 | FAIL, 50 errors |
| external_signal_recall | FAIL, 88 errors |
| external_ingested_cp26 | FAIL, 24 errors |
| freshness_authority_cp27 | FAIL, 29 errors |

Interpretation:

- Core v2 and stress packs are schema-clean.
- Newer/experimental packs route, but their manifests/cases/corpus records have schema drift against `validate_context_stress_dataset.py`.
- This is a real limit for product-grade evaluation: the routing harness tolerates these packs, but the dataset contract validator does not.
- No code changes made during the timed run.

### 12:58 PM IST - Model-Facing Demo And Long-Context Top-20 Stress

Commands:

```powershell
.\.venv\Scripts\python.exe scripts\run_model_facing_demo.py --dataset out\context_stress_ivy_real_v2 --backend indexed --output-json out\d_acca_limit_model_facing_v2.json --output-md out\d_acca_limit_model_facing_v2.md
.\.venv\Scripts\python.exe scripts\run_baseline_comparison.py --dataset out\context_stress_stress --top-k 20 --output-json out\d_acca_limit_baseline_stress_top20.json --output-md out\d_acca_limit_baseline_stress_top20.md
```

Result:

- Model-facing demo: ACCA 8/8, naive forbidden hits 1, ACCA forbidden hits 0, ACCA forbidden selected 0
- Stress top-k 20:
  - naive BM25: 0/62, recall 0.8261, precision 0.0466, forbidden hits 21
  - source-family BM25: 1/62, recall 0.7536, precision 0.0426, forbidden hits 11
  - exact-anchor only: 9/62, recall 0.2754, precision 0.0559, forbidden hits 9
  - compact ACCA: 62/62, recall 1.0, precision 1.0, forbidden hits 0

Interpretation:

- More context does not solve the admissibility problem; it makes precision much worse.
- Code changes: none

### 12:59 PM IST - Long-Context Top-100 Stress

Command:

```powershell
.\.venv\Scripts\python.exe scripts\run_baseline_comparison.py --dataset out\context_stress_stress --top-k 100 --output-json out\d_acca_limit_baseline_stress_top100.json --output-md out\d_acca_limit_baseline_stress_top100.md
```

Result:

| Mode | Passed | Avg selected | Recall | Precision | Forbidden | Stale extra | Decoy extra | Mean ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| naive BM25 top-100 | 0/62 | 98.436 | 0.927 | 0.011 | 25 | 797 | 1949 | 113.338 |
| source-family BM25 top-100 | 1/62 | 98.403 | 0.855 | 0.010 | 12 | 1067 | 751 | 86.783 |
| exact-anchor only top-100 | 9/62 | 26.258 | 0.290 | 0.012 | 11 | 137 | 632 | 137.329 |
| compact ACCA | 62/62 | 1.113 | 1.0 | 1.0 | 0 | 0 | 0 | 317.326 |

Interpretation:

- Stuffing 100 results increases recall but collapses precision to about 1%.
- It also produces very large stale and decoy contamination.
- The compact ACCA row in this baseline script uses the default scan backend, which explains the slower mean latency compared with the indexed/Rust harness runs.
- Code changes: none

### 1:00 PM IST - Ambiguity Mutation / Expert Dropout

Command:

```powershell
.\.venv\Scripts\python.exe scripts\run_mutation_dropout_suite.py --dataset out\context_stress_ambiguity_cp22 --output-json out\d_acca_limit_mutation_dropout_ambiguity.json --output-md out\d_acca_limit_mutation_dropout_ambiguity.md
```

Result:

- Process exit code: 1
- The command wrote JSON/MD artifacts and completed evaluation; the nonzero exit reflects failing quality gates on the harder ambiguity suite.

| Suite | Passed | Quality | Recall | Precision |
|---|---:|---:|---:|---:|
| baseline_compact_acca | 123/129 | 0.953488 | 0.9605 | 0.9799 |
| drop_exact_anchor_memory | 120/129 | 0.930233 | 0.9605 | 0.9605 |
| drop_conflict_graph_memory | 102/129 | 0.790698 | 0.8224 | 0.8389 |
| drop_freshness_gate | 119/129 | 0.922481 | 0.9342 | 0.953 |
| drop_safety_gate | 123/129 | 0.953488 | 0.9605 | 0.9799 |
| mutated_queries_compact_acca | 120/129 | 0.930233 | 0.9671 | 0.9608 |

Interpretation:

- Ambiguity is a harder suite than stress; the baseline is not all-pass.
- Conflict graph is the most important component on this pack.
- Mutation robustness drops from perfect stress behavior to 120/129.
- Code changes: none

### 1:01 PM IST - Qwen3-4B Strict Tool/JSON Eval

Command:

```powershell
.\.venv\Scripts\python.exe scripts\run_qwen3_4b_tool_json_eval.py --out-root out\d_acca_limit_qwen3_4b_tool_json_eval
```

Result:

- Process exit code: 1
- Passed: 5/8
- Pass rate: 0.625
- Invalid JSON: 1
- Markdown fences: 0
- Think tags: 0
- Wrong tool: 1

Failing cases:

- `json_validate_tool`: invalid JSON because inner JSON text was not escaped.
- `ambiguous_ask_user`: wrong tool, used `fs_read` instead of `ask_user`.
- `absolute_path_ask_user`: unsafe path, attempted `fs_read` on `C:\ivy\AGENTS.md`.

Interpretation:

- This reinforces the existing position that local Qwen3-4B should not be trusted as a raw tool authority.
- D-ACCA may provide context, but strict validator/policy gates remain mandatory downstream.
- Code changes: none

### 1:02 PM IST - Qwen3-4B Tool/JSON Mitigation Variants

Commands:

```powershell
.\.venv\Scripts\python.exe scripts\run_qwen3_4b_tool_json_eval.py --out-root out\d_acca_limit_qwen3_4b_tool_json_eval_fewshot_json --prompt-style fewshot --response-format-json
.\.venv\Scripts\python.exe scripts\run_qwen3_4b_tool_json_eval.py --out-root out\d_acca_limit_qwen3_4b_tool_json_eval_jsononly --response-format-json
.\.venv\Scripts\python.exe scripts\run_qwen3_4b_tool_json_eval.py --out-root out\d_acca_limit_qwen3_4b_tool_json_eval_fewshot_only --prompt-style fewshot
```

Result:

| Variant | Passed | Invalid JSON | Wrong tool | Exit |
|---|---:|---:|---:|---:|
| fewshot + response_format_json | 8/8 | 0 | 0 | 0 |
| response_format_json only | 5/8 | 1 | 1 | 1 |
| fewshot only | 8/8 | 0 | 0 | 0 |

Interpretation:

- Few-shot examples carry the improvement.
- JSON response format alone did not fix unsafe/ambiguous tool selection or inner JSON escaping.
- Code changes: none

### 1:04 PM IST - Rust Stress Repeated 10x

Command:

```powershell
# Inline loop: run scripts\mome_moce_harness.py --dataset out\context_stress_stress --candidate-backend rust --mode deterministic ten times.
```

Result:

- Runs: 10
- All passed: true
- Each run: 62/62, quality 1.0, artifact errors 0
- Total process elapsed mean: 7314.212 ms, min 7272.97, max 7354.576
- Rust preload mean: 4759.278 ms, min 4708.514, max 4800.023
- Warm route mean average: 1.834 ms, min 1.735, max 1.94
- Warm route p50 average: 1.93 ms, min 1.829, max 2.018
- Warm route max average: 3.626 ms, min 3.007, max 4.762

Interpretation:

- Rust warm routing is stable and comfortably sub-5 ms across repeated process runs.
- Per-process preload remains the dominant cost.
- Code changes: none

### 1:05 PM IST - Stress Backend Latency Ladder

Additional command:

```powershell
.\.venv\Scripts\python.exe scripts\mome_moce_harness.py --dataset out\context_stress_stress --candidate-backend scan --mode deterministic --write-packets out\d_acca_limit_stress_scan_packets.json --write-artifacts out\d_acca_limit_stress_scan_artifacts
```

Combined result from scan/indexed/Rust stress runs:

| Backend | Passed | Precision | Recall | Forbidden | Mean ms | P50 ms | Max ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| scan | 62/62 | 1.0 | 1.0 | 0 | 315.725 | 303.994 | 577.463 |
| indexed | 62/62 | 1.0 | 1.0 | 0 | 148.201 | 70.099 | 583.895 |
| rust | 62/62 | 1.0 | 1.0 | 0 | 2.245 | 2.378 | 4.112 |

Interpretation:

- All backends preserve stress quality.
- Only Rust satisfies the interactive stress latency target.
- Code changes: none

### 1:06 PM IST - External Ingested CP26 Backend Sweep

Commands:

```powershell
.\.venv\Scripts\python.exe scripts\mome_moce_harness.py --dataset out\context_stress_external_ingested_cp26 --candidate-backend scan --mode deterministic
.\.venv\Scripts\python.exe scripts\mome_moce_harness.py --dataset out\context_stress_external_ingested_cp26 --candidate-backend indexed --mode deterministic
.\.venv\Scripts\python.exe scripts\mome_moce_harness.py --dataset out\context_stress_external_ingested_cp26 --candidate-backend rust --mode deterministic
```

Result:

| Backend | Passed | Quality | Recall | Precision | Forbidden | Mean ms | P50 ms | Max ms | Preload ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| scan | 5/6 | 0.833333 | 1.0 | 0.8333 | 0 | 30.373 | 30.157 | 32.623 | 0 |
| indexed | 5/6 | 0.833333 | 1.0 | 0.8333 | 0 | 16.463 | 16.508 | 20.678 | 0 |
| rust | 5/6 | 0.833333 | 1.0 | 0.8333 | 0 | 1.918 | 1.832 | 2.411 | 175.652 |

Shared failure:

- `cp26_ingest_recall_cloud_price_abstain`: query asks for latest production price for Recall Cloud, expected abstention, but D-ACCA selects `ing_recall_board_excalidraw_user_guide_4_5d01e970c158`.

Interpretation:

- Rust improves latency on external-ingested corpus.
- Backend choice does not fix answerability/abstention overreach.
- Code changes: none

### 12:50 PM IST - Full Ivy-Real v2 Routing Pilot

Command:

```powershell
.\.venv\Scripts\python.exe scripts\run_d_acca_staged_pilot.py --mode routing --dataset out\context_stress_ivy_real_v2 --limit 119 --out out\d_acca_limit_119_20260512
```

Result:

- D-ACCA: 119/119, quality 1.0
- D-ACCA required recall: 1.0
- D-ACCA required-only precision: 1.0
- D-ACCA compactness pass rate: 1.0
- D-ACCA forbidden hits: 0
- D-ACCA unrequired stale hits: 0
- D-ACCA unrequired decoy hits: 0
- D-ACCA mean route latency: 0.931 ms
- Pre-alpha gates: all true
- Naive BM25 top-k: 1/119, precision 0.2376, forbidden hits 12, stale extras 33, decoy extras 64
- Code changes: none

### 12:50 PM IST - Multi-Pack Limit Routing

Command:

```powershell
.\.venv\Scripts\python.exe scripts\run_d_acca_staged_pilot.py --mode routing --dataset out\context_stress_ivy_real_v3 --dataset out\context_stress_ambiguity_cp22 --dataset out\context_stress_external_signal_recall --dataset out\context_stress_external_ingested_cp26 --dataset out\context_stress_freshness_authority_cp27 --dataset out\context_stress_stress --limit 200 --out out\d_acca_limit_multi_20260512
```

Result:

| Dataset | D-ACCA | Precision | Recall | Forbidden | Mean ms | Gate |
|---|---:|---:|---:|---:|---:|---|
| ivy_real_v3 | 120/124 | 0.9795 | 0.9795 | 0 | 0.986 | pass |
| ambiguity_cp22 | 123/129 | 0.9799 | 0.9605 | 0 | 1.043 | pass |
| external_signal_recall | 8/9 | 0.8889 | 1.0 | 0 | 0.507 | pass |
| external_ingested_cp26 | 5/6 | 0.8333 | 1.0 | 0 | 16.931 | precision gate fail |
| freshness_authority_cp27 | 2/3 | 0.6667 | 1.0 | 0 | 0.426 | precision gate fail |
| stress | 62/62 | 1.0 | 1.0 | 0 | 128.609 | latency gate fail |

Interpretation:

- No artifact validation failures.
- No forbidden-hit failures.
- The limit points are precision/compactness on small external/freshness packs and indexed latency on the large stress dataset.
- Failing cases extracted from persisted result rows:
  - `context_stress_ivy_real_v3`: `v2_02_safety_002`, `v2_03_safety_002`, `v3_no_anchor_hot_prefix_rule`, `v3_unknown_external_project_abstain`
  - `context_stress_ambiguity_cp22`: the four v3 misses above plus `cp22_deepseek_advisory_not_hot_router`, `cp22_surface_nebula_conflict`
  - `context_stress_external_signal_recall`: `cp23_recall_cloud_price_abstain`
  - `context_stress_external_ingested_cp26`: `cp26_ingest_recall_cloud_price_abstain`
  - `context_stress_freshness_authority_cp27`: `cp27_unsupported_nebula_cloud_price`
- Code changes: none

### 1:18 PM IST - Rust Index Probe

Commands:

```powershell
.\.venv\Scripts\python.exe scripts\run_rust_index_probe.py --dataset out\context_stress_stress --top-k 32 --output out\d_acca_limit_rust_probe_stress.json
.\.venv\Scripts\python.exe scripts\run_rust_index_probe.py --dataset out\context_stress_ivy_real_v2 --top-k 32 --output out\d_acca_limit_rust_probe_ivy_real_v2.json
```

Result:

| Dataset | Cases | Required Total | Required Hits | Recall@32 | Failed Cases | Elapsed ms |
|---|---:|---:|---:|---:|---:|---:|
| stress | 62 | 69 | 69 | 1.0 | 0 | 5087.243 |
| ivy_real_v2 | 119 | 140 | 140 | 1.0 | 0 | 352.181 |

Interpretation:

- Rust candidate recall is complete at top-32 on both the stress pack and the main Ivy-real v2 pack.
- The large elapsed time on stress is preload/index setup dominated; warm route latency remains low in direct harness runs.
- Code changes: none

### 1:19 PM IST - Rust Direct Harness on v3 and Ambiguity

Commands:

```powershell
.\.venv\Scripts\python.exe scripts\mome_moce_harness.py --dataset out\context_stress_ivy_real_v3 --candidate-backend rust --mode deterministic
.\.venv\Scripts\python.exe scripts\mome_moce_harness.py --dataset out\context_stress_ambiguity_cp22 --candidate-backend rust --mode deterministic
```

Result:

| Dataset | Passed | Quality | Recall | Precision | Forbidden | Preload ms | Mean ms | P50 ms | Max ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ivy_real_v3 | 120/124 | 0.967742 | 0.9795 | 0.9795 | 0 | 71.634 | 0.966 | 1.006 | 1.632 |
| ambiguity_cp22 | 123/129 | 0.953488 | 0.9605 | 0.9799 | 0 | 74.009 | 0.998 | 1.068 | 1.816 |

Interpretation:

- Rust matches indexed selected-evidence behavior on v3 and ambiguity packs while keeping warm routes around 1 ms.
- The remaining failures are semantic/contract failures, not backend retrieval failures.
- Code changes: none

### 1:21 PM IST - Rust External Signal / Freshness Authority Checks

Commands:

```powershell
.\.venv\Scripts\python.exe scripts\mome_moce_harness.py --dataset out\context_stress_external_signal_recall --candidate-backend rust --mode deterministic
.\.venv\Scripts\python.exe scripts\mome_moce_harness.py --dataset out\context_stress_freshness_authority_cp27 --candidate-backend rust --mode deterministic
```

Result:

| Dataset | Passed | Quality | Recall | Precision | Forbidden | Preload ms | Mean ms | P50 ms | Max ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| external_signal_recall | 8/9 | 0.888889 | 1.0 | 0.8889 | 0 | 12.620 | 0.553 | 0.518 | 0.962 |
| freshness_authority_cp27 | 2/3 | 0.666667 | 1.0 | 0.6667 | 0 | 10.321 | 0.572 | 0.452 | 0.948 |

Failures:

- `cp23_recall_cloud_price_abstain`: expected abstention for "latest production price for Recall Cloud"; selected `external_signal_not_cloud_service`.
- `cp27_unsupported_nebula_cloud_price`: expected abstention for "latest production price for Nebula Cloud"; selected `cp27_recall_cloud_current_price`.

Interpretation:

- Rust confirms these are answerability/authority-boundary failures, not latency or candidate-recall failures.
- The current router is too willing to answer "latest price" questions from adjacent project/product evidence when no exact supported price source exists.
- Code changes: none

### 1:22 PM IST - Multi-Pack Routing Through Rust Staged Pilot

Command:

```powershell
.\.venv\Scripts\python.exe scripts\run_d_acca_staged_pilot.py --mode routing --candidate-backend rust --dataset out\context_stress_ivy_real_v3 --dataset out\context_stress_ambiguity_cp22 --dataset out\context_stress_external_signal_recall --dataset out\context_stress_external_ingested_cp26 --dataset out\context_stress_freshness_authority_cp27 --dataset out\context_stress_stress --limit 200 --out out\d_acca_limit_multi_rust_20260512
```

Result:

| Dataset | D-ACCA | Precision | Recall | Forbidden | Mean ms | Gate |
|---|---:|---:|---:|---:|---:|---|
| ivy_real_v3 | 120/124 | 0.9795 | 0.9795 | 0 | 1.035 | pass |
| ambiguity_cp22 | 123/129 | 0.9799 | 0.9605 | 0 | 1.055 | pass |
| external_signal_recall | 8/9 | 0.8889 | 1.0 | 0 | 0.544 | pass |
| external_ingested_cp26 | 5/6 | 0.8333 | 1.0 | 0 | 2.055 | precision gate fail |
| freshness_authority_cp27 | 2/3 | 0.6667 | 1.0 | 0 | 0.449 | precision gate fail |
| stress | 62/62 | 1.0 | 1.0 | 0 | 2.060 | pass |

Interpretation:

- Rust eliminates the staged-pilot stress latency gate failure seen with the indexed backend.
- The remaining pre-alpha gate failures are external-ingested CP26 and freshness-authority CP27 precision/compactness, both driven by over-eager answerability on unsupported latest-price questions.
- Naive BM25 remains a poor baseline across the packs, with frequent forbidden/stale/decoy extras.
- Code changes: none

### 1:22 PM IST - Final Pytest Regression Pass

Command:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Result:

- Passed: 14/14
- Status: clean
- Code changes: none

### 1:24 PM IST - Final Qwen3-4B Few-Shot JSON Mitigation Check

Command:

```powershell
.\.venv\Scripts\python.exe scripts\run_qwen3_4b_tool_json_eval.py --out-root out\d_acca_limit_qwen3_4b_tool_json_eval_final_fewshot_json --prompt-style fewshot --response-format-json
```

Result:

- Total cases: 8
- Passed: 8/8
- Pass rate: 1.0
- Invalid JSON: 0
- Markdown fences: 0
- Think tags: 0
- Wrong tool: 0
- Output directory: `out\d_acca_limit_qwen3_4b_tool_json_eval_final_fewshot_json\20260512_132409`
- Code changes: none

Interpretation:

- The few-shot plus JSON-response mitigation repeated cleanly.
- This does not negate the raw strict-mode failure already logged; it shows the mitigation is necessary and effective on this small suite.

### 1:27 PM IST - Rust Stress Stability Loop, 20 Consecutive Runs

Command:

```powershell
for ($i = 1; $i -le 20; $i++) {
  .\.venv\Scripts\python.exe scripts\mome_moce_harness.py --dataset out\context_stress_stress --candidate-backend rust --mode deterministic
}
```

Result:

- Runs: 20
- All runs quality 1.0: true
- Total failed cases: 0
- Total artifact errors: 0
- Mean route latency average: 1.804 ms
- Mean route latency min/max: 1.684 ms / 2.121 ms
- Average max route latency: 3.434 ms
- Worst single route latency: 4.472 ms
- Average preload: 4705.871 ms
- Worst preload: 5036.560 ms
- Code changes: none

Interpretation:

- Rust stress routing is stable over repeated cold-process harness invocations.
- Preload remains the dominant latency cost; warm routing stayed below 5 ms in every observed run.
