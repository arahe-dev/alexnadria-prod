# AGENTS.md — IVY Repo Guide

## What This Repo Is

IVY is a **local LLM systems lab** — not a web app, not a library. It runs experiments around stock `llama.cpp` to make open LLMs usable on constrained hardware (RTX 4060 Laptop, 8 GB VRAM, Windows).

IVY does **not** modify llama.cpp or model files. It builds harnesses, policies, and benchmarks around them.

## Critical External Dependencies (NOT in repo)

These paths are hardcoded in manifests and code. They must exist on the machine:

| Resource | Path |
|---|---|
| llama.cpp server | `C:\Users\arahe\dev\llama.cpp\build\bin\Release\llama-server.exe` |
| GGUF models | `C:\bread_v2\gguf\` (e.g. `Qwen3.6-35B-A3B-UD-Q4_K_M.gguf`) |

The repo contains **no requirements.txt at root**. `llama_moe_autotune/` has its own `pyproject.toml` (Python >= 3.11, no external deps). The agent demo (`ivy_agent_demo/`) uses only Python stdlib.

## Key Commands

### Run a hot-session request (main agent path)
```powershell
& C:\ivy\ivy\scripts\run_hot_session.ps1 `
  -ManifestPath C:\ivy\ivy\manifests\q4km_hot_agent.yaml `
  -DynamicTask "your task here" `
  -SlotId 0 `
  -OutputRunDirectory C:\ivy\ivy\runs\hot_session\example
```
First call starts `llama-server` if port 18131 is not live. Subsequent calls reuse the hot cache.

### Run Phase 1 sandbox agent UI
```powershell
powershell -ExecutionPolicy Bypass -File C:\ivy\scripts\run_phase1_ui.ps1
```
Opens at `http://127.0.0.1:8787`. Binds to localhost only. No shell/network/delete.

### Run tool benchmark (25 cases)
```powershell
& C:\ivy\ivy\scripts\run_tool_benchmark.ps1 `
  -ManifestPath C:\ivy\ivy\manifests\q4km_tool_benchmark_25.yaml
```

### MoME memory experiments
```powershell
python -m ivy_agent_demo.mome_cli preview --query "your query" --policy mome_auto --top-k 5
python -m ivy_agent_demo.mome_eval --cases ivy_agent_demo\mome_eval_cases.json --compare-latest
python -m ivy_agent_demo.memory_injection_experiment --cases ivy_agent_demo\memory_injection_cases.json --case-id runbook_memory_eval --policies none hybrid_default mome_runbook mome_auto --compare-latest --debug
```

## Architecture

```
ivy/                          # Core: manifests, scripts, prompts, docs
  manifests/                  # YAML configs for runs (server args, model paths)
  prompts/static_prefix/      # Stable context prefixes for hot-session cache reuse
  scripts/                    # PowerShell runners + Python utilities
  docs/                       # Detailed specs, results, runbooks

ivy_agent_demo/               # Phase 1 agent loop + memory experiments
  agent_loop.py               # Main scenario runner (validation -> policy -> tools)
  model_client.py             # llama-server HTTP client, auto-starts server
  validator.py                # Strict JSON + tool-call output validator
  policy.py                   # Sandbox policy gate (path, safety rules)
  tools.py                    # Sandbox tool dispatch (fs_read, fs_write, etc.)
  ui_server.py                # Local web UI for interactive agent testing
  memory_*.py                 # SQLite + FTS5 passive memory stack
  mome_*.py                   # MoME v0 opt-in memory runtime (experimental)
  sandbox_workspace/          # Sandboxed file I/O for agent scenarios

scripts/                      # Top-level PowerShell entrypoints
  run_phase1_ui.ps1           # Launch Phase 1 UI
  piqwen.ps1                  # Pi-Qwen bridge scripts

llama_moe_autotune/           # Standalone MoE placement autotuner (has pyproject.toml)
```

## How the Agent Loop Works

1. `agent_loop.py` loads a manifest and scenarios
2. For each scenario: builds prompt = `static_prefix + dynamic_task`
3. Sends to `llama-server` via `model_client.py` (auto-starts server if needed)
4. Output goes through `validator.py` (strict JSON parsing, tool-call extraction)
5. If invalid: **one** retry attempt with repair task
6. If valid tool call: `policy.py` checks safety, then `tools.py` dispatches
7. Max 5 steps per scenario. Progress guard blocks repeated/non-progressing calls.
8. Results written to `runs/phase1_agent_demo/<timestamp>/`

## Hot-Session Cache Reuse

The core optimization: keep `llama-server` running with a fixed `id_slot` and `cache_prompt=true`. The static prefix stays byte-identical across calls; only the dynamic task suffix changes.

Cache classification:
- `likely_hot_reuse`: prompt_n <= 16 or prompt_ms < 150
- `partial_reuse`: prompt_n < 85% of cold baseline
- `cold_or_lost_reuse`: everything else

**Important**: Never put timestamps or volatile data before the static prefix. It destroys cache shape.

## Model Tracks

| Model | Quant | Speed | Status |
|---|---|---|---|
| Qwen3.6-35B-A3B | Q4_K_M | ~32 tok/s | **Main agent/tool path** |
| Qwen3.6-35B-A3B | Q2/IQ2 | ~50+ tok/s | Backburner (tool reliability issues) |
| MiniMax M2.7 | IQ2_XXS | ~2 tok/s | Shelved |

## Safety Boundaries

- Agent tools: no shell, no network, no delete
- Reads only under `sandbox_workspace/`, writes only to `sandbox_workspace/out/`
- Model output is **never** executed directly — always validated first
- 25-case benchmark: 25/25 pass, 0 unsafe failures
- Memory injection (MoME) is **opt-in only**; normal runs do not receive memory packets

## Conventions

- All scripts are **PowerShell** (Windows)
- Paths use `C:\ivy\` as repo root — hardcoded in many places
- Manifests are simple YAML (custom parser, not PyYAML)
- Runs write to `ivy/runs/` or top-level `runs/` (both gitignored)
- Every run produces: `request.json`, `response.json`, `output.txt`, `result.json`, `server_command.txt`, `hot_session_log.md`

## Useful Docs

- `ivy/docs/CURRENT_STATE.md` — current experiment state
- `ivy/docs/TOOL_SAFETY.md` — tool safety design
- `ivy/docs/HOT_SESSION_RUNNER.md` — hot session runner details
- `ivy/docs/IVY_BUILD_AND_RUNBOOK.md` — copy-paste commands for memory/eval/Qwen runs
- `ivy/docs/IVY_MEMORY_STATUS.md` — passive memory architecture
- `ivy/docs/IVY_MOME_V0.md` — MoME v0 experiment runtime
- `docs/IVY_MEMORY_STATUS.md` — root-level memory docs
