# Alexandria Archive Manifest

This repository is a copy-only Alexandria working archive. The files below were copied into `C:\alexandria`; originals were not moved, ported, rewritten, or deleted.

## Copied Sources

- `C:\ivy\MoME-MoCE-Exp` -> `archive\ivy-mome-moce-exp`
  - D-ACCA/MoME/MoCE experiment code, docs, schemas, tests, Rust/Python helpers, templates, and evaluation assets.
- `C:\ivy-worktrees\alexandria-neuron-map-workbench\MoME-MoCE-Exp` -> `archive\alexandria-neuron-map-workbench`
  - Alexandria MCP server, dogfood hook service, neuron-map workbench, mermaid board, harness experiments, setup docs, and related tests.
- `C:\ivy\ivy_agent_demo` -> `archive\ivy-agent-memory`
  - Local agent loop memory experiments, SQLite/FTS memory code, MoME runtime, injection experiments, packet helpers, policies, and eval cases.
- `C:\ivy\docs` -> `archive\ivy-docs`
  - Alexandria decision/spec docs and portable embedding database notes.
- `C:\ivy\ivy\docs` -> `archive\ivy-core-docs`
  - IVY memory, hot-session, safety, build, and runbook docs relevant to Alexandria planning.
- `C:\ivy\artifacts\alexandria_mock_frontend` -> `archive\frontend-mockups\alexandria_mock_frontend`
  - Existing Alexandria frontend mockup assets.
- `C:\ivy\alexandria*.png` -> `archive\frontend-mockups\root-screenshots`
  - Root-level Alexandria screenshot/mockup images.
- `C:\ivy\scripts` selected Alexandria/Pi bridge entrypoints -> `archive\entrypoints`
  - Existing local scripts that may inform the CLI/daemon harness.
- `C:\ivy\assets` selected Alexandria/MoME/MoCE assets -> `archive\assets`
  - Relevant diagrams and visual assets.
- `C:\ivy-data\alexandria\engine` -> `archive\runtime\ivy-data-alexandria\engine`
  - Current local Alexandria engine data snapshot.
- `C:\ivy-data\alexandria\exports`, `mermaid-board`, `qa`, and `bin` -> `archive\runtime\ivy-data-alexandria`
  - Non-secret runtime artifacts and support binaries where present.

## Exclusions

The archive intentionally excludes live or generated state:

- `.git`
- `.venv`
- `node_modules`
- `.pytest_cache`
- `__pycache__`
- `out`
- `logs`
- `pids`
- `secrets`
- Python bytecode and local log files

This keeps `C:\alexandria` suitable for git control while preserving the important Alexandria/D-ACCA/memory/design material needed for the next build phase.
