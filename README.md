# Alexandria CLI Harness

Local CLI-first harness for Alexandria context admission.

This repository implements the plan-v2 CLI MVP spine:

- local daemon on `127.0.0.1:8795`
- plan-v2 SQLite persistence under `data/`
- chat sessions and `alexandria --continue`
- deterministic local micro provider plus configurable OpenAI-compatible provider support
- packet-grounded `@micro` / `@reviewer` model turns that call Alexandria `/packet` before the model call
- Alexandria `/packet` briefing renderer
- local and ChatGPT handoff records
- structured `local-command` specialist runs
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
