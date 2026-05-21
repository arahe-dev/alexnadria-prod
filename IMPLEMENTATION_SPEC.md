# Alexandria CLI Harness Implementation Spec

Status: active plan-v2 CLI MVP implementation

## Stack Gate Decision

The current build uses Python 3.11 and the standard library for the daemon, CLI, SQLite storage, HTTP API, and deterministic tests.

Pi is present on the machine and remains the CLI interaction reference, but the v0 implementation does not import Pi internals. The reason is practical: the minimum product slice needs deterministic local API and CLI behavior first, while the planned Pi reuse requires separating UI/session pieces from Pi's tool loop. That can be revisited after the daemon spine is stable.

## Target Slice

This implementation targets the CLI-first control-board loop in `plan-v2.md`:

1. `alexandria setup`
2. `alexandria`
3. Persist chat messages.
4. Compile an Alexandria `/packet` briefing.
5. Create one handoff object.
6. Schedule one structured `local-command` specialist run.
7. Capture stdout/stderr, events, run state, and artifacts.
8. `alexandria --continue` shows the same chat, briefing, handoff, and run.
9. Configure and test an OpenAI-compatible `@micro` provider.
10. Ground `@micro` / `@reviewer` model turns by compiling an Alexandria `/packet` briefing before the model call and injecting the agent-safe Markdown into the OpenAI-compatible request.
11. Create ChatGPT handoff prompt artifacts and print the MCP setup guide.
12. Let OpenAI-compatible model turns request read-only Alexandria tools, execute those tools inside the daemon, persist `tool_calls`, emit `tool.call` / `tool.result` events, and feed results back to the model.
13. Register real external specialist adapter kinds (`codex_go`, `opencode_go`, `pi`, `codex`) that build ProcessSpec launches from handoffs and briefing prompts.
14. Gate risky specialist launches through approvals when `approval_required` is set.
15. Recover interrupted `running` runs on daemon start with the default `mark_failed` policy.
16. Expose the same surfaces through programmatic daemon APIs.

## Non-Goals For This Slice

- Website UI.
- Go or Docker child runner.
- Autonomous ChatGPT send.
- External audience grants beyond fail-closed local-agent briefing behavior.
- Write/destructive Alexandria tools such as import, feedback, and forget.

These are v0.1+ once the CLI harness spine is proven.
