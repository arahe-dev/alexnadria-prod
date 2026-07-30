# Alexandria CLI Harness

Local CLI-first harness for Alexandria context admission.

## Documentation

- [System map](docs/system-map.md) - architecture, boundaries, APIs, configuration, and verification
- [Browsable system map](docs/wiki.html) - standalone HTML version of the system map
- [Implementation specification](IMPLEMENTATION_SPEC.md) - v0 scope and stack decisions
- [Pre-frontend production plan](PRE_FRONTEND_PRODUCTION_PLAN.md) - production-hardening roadmap
- [Recovered Ivy worktrees](archive/recovered-worktrees/README.md) - portable snapshots of the original Alexandria and D-ACCA worktrees

This repository implements the plan-v2 CLI MVP spine:

- local daemon on `127.0.0.1:8795`
- plan-v2 SQLite persistence under `data/`
- chat sessions and `alexandria --continue`
- deterministic local micro provider plus configurable OpenAI-compatible provider support
- packet-grounded `@micro` / `@reviewer` model turns that call Alexandria `/packet` before the model call
- daemon-executed read-only Alexandria model tools: status, search, list, packet pick, and proof lookup
- Alexandria `/packet` briefing renderer
- local and ChatGPT handoff records
- structured `local-command`, `codex_go`, `opencode_go`, `pi`, and `codex` specialist runs
- approval-gated specialist scheduling and interrupted-run recovery
- stdout/stderr event capture, SSE replay, audit events, and artifacts

## Quick Start

```powershell
.\alexandria.cmd setup
.\alexandria.cmd
```

Inside the CLI:

```text
what should we build first?
/brief daemon spine
/handoff local "echo hello with this briefing"
/schedule hnd_001
/handoff chatgpt "critique this briefing"
/runs
/tools
/q
```

Then resume:

```powershell
.\alexandria.cmd --continue
```

## Programmatic Checks

```powershell
$env:PYTHONPATH='C:\alexandria\src'
python -m unittest discover -s tests -v
python scripts\smoke_minimum_flow.py
```

## Useful Commands

```powershell
.\alexandria.cmd status
.\alexandria.cmd workspace list
.\alexandria.cmd integration list
.\alexandria.cmd briefing compile --workspace workspace_default --task "daemon spine"
.\alexandria.cmd briefing inspect brf_001
.\alexandria.cmd handoff create --workspace workspace_default --target local_command --task "echo hello"
.\alexandria.cmd schedule hnd_001
.\alexandria.cmd run events run_001
.\alexandria.cmd run inspect run_001
.\alexandria.cmd approval list
.\alexandria.cmd artifact inspect art_001
.\alexandria.cmd audit list
.\alexandria.cmd chatgpt handoff --briefing brf_001 --task "critique this briefing"
.\alexandria.cmd chatgpt copy cgpt_001
.\alexandria.cmd setup chatgpt-mcp
```

## OpenAI-Compatible Micro Provider

The default `micro_default` integration is deterministic and local so tests work offline. To use a real cheap OpenAI-compatible endpoint:

```powershell
.\alexandria.cmd integration add openai-compatible --id micro_default --role micro --base-url http://127.0.0.1:11434 --chat-path /v1/chat/completions --model model-name --api-key-env ALEXANDRIA_MICRO_API_KEY
```

The automated suite includes a fake OpenAI-compatible HTTP server and verifies that both the API and CLI `@micro` chat path call `/v1/chat/completions`. The provider request is also checked for injected Alexandria packet context: admitted evidence, rejected-context metadata boundaries, and route id.

Responses-style providers are supported with daemon-side tool execution. For the local CodexGo proxy:

```powershell
$env:OPENCODE_GO_PROXY_KEY = Get-Content C:\Users\arahe\.codex\tmp\opencode-go-proxy.token -Raw
.\alexandria.cmd integration add openai-compatible --id opencode_go_reviewer --role reviewer --base-url http://127.0.0.1:14531 --chat-path /v1/responses --model minimax-m2.5 --api-key-env OPENCODE_GO_PROXY_KEY
.\alexandria.cmd --print "@reviewer Use alexandria_status and answer with the memory count."
```

Tool calls are stored in SQLite, emitted as events, and visible on resume or with `/tools`.

## Specialist Targets

The harness schedules external specialists through structured ProcessSpec records. It does not own their internal tool loops.

```powershell
.\alexandria.cmd integration add codex-go --id codex_go_specialist --role specialist --executable C:\Users\arahe\bin\codex-go.cmd --model minimax-m2.5 --network full --write-mode workspace_only
.\alexandria.cmd handoff create --target codex_go_specialist --task "Reply exactly OK-ALEXANDRIA-SPECIALIST and do not edit files."
.\alexandria.cmd schedule hnd_001
.\alexandria.cmd run watch run_001
```

Use `--approval-required` on an integration to force `approval.requested` before a run starts:

```powershell
.\alexandria.cmd approval list
.\alexandria.cmd approval approve apv_001
```

## First-Run Setup Flags

```powershell
.\alexandria.cmd setup `
  --workspace-root C:\ivy `
  --workspace-name ivy `
  --micro-base-url http://127.0.0.1:11434 `
  --micro-model model-name `
  --micro-api-key-env ALEXANDRIA_MICRO_API_KEY `
  --specialist-executable powershell `
  --specialist-args -NoProfile -Command "Write-Output hello" `
  --test
```

## Runtime Data

Runtime data is ignored by git:

```text
data/harness.sqlite3
data/artifacts/
data/logs/
```
