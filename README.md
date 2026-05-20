# Alexandria CLI Harness

Local CLI-first harness for Alexandria context admission.

This repository currently implements the v0 command-line spine:

- local daemon on `127.0.0.1:8795`
- SQLite persistence under `data/`
- chat sessions and `alexandria --continue`
- deterministic local micro provider with OpenAI-compatible provider support
- Alexandria `/packet` briefing renderer
- handoff records
- structured `local-command` specialist runs
- stdout/stderr event capture and replay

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
```

## OpenAI-Compatible Micro Provider

The default `micro_default` integration is deterministic and local so tests work offline. To use a real cheap OpenAI-compatible endpoint:

```powershell
.\alexandria.cmd integration add openai-compatible --id micro_default --role micro --base-url http://127.0.0.1:11434 --chat-path /v1/chat/completions --model model-name --api-key-env ALEXANDRIA_MICRO_API_KEY
```

## Runtime Data

Runtime data is ignored by git:

```text
data/harness.sqlite3
data/artifacts/
data/logs/
```
