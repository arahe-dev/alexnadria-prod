# Alexandria CLI Harness Implementation Spec

Status: active v0 implementation

## Stack Gate Decision

The current build uses Python 3.11 and the standard library for the daemon, CLI, SQLite storage, HTTP API, and deterministic tests.

Pi is present on the machine and remains the CLI interaction reference, but the v0 implementation does not import Pi internals. The reason is practical: the minimum product slice needs deterministic local API and CLI behavior first, while the planned Pi reuse requires separating UI/session pieces from Pi's tool loop. That can be revisited after the daemon spine is stable.

## Target Slice

This implementation targets the minimum useful product loop:

1. `alexandria setup`
2. `alexandria`
3. Persist chat messages.
4. Compile an Alexandria `/packet` briefing.
5. Create one handoff object.
6. Schedule one structured `local-command` specialist run.
7. Capture stdout/stderr, events, run state, and artifacts.
8. `alexandria --continue` shows the same chat, briefing, handoff, and run.

## Non-Goals For This Slice

- Website UI.
- Go or Docker child runner.
- Real OpenCode/Codex adapter.
- ChatGPT handoff.
- Approval workflow.
- External audience grants.
- Tool router.

These are v0.1+ once the CLI harness spine is proven.
