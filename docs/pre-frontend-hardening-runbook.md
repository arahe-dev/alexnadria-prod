# Pre-Frontend Hardening Runbook

Last verified: 2026-05-22 with fixture tests.

This runbook covers safe operations for the Python v0 pre-frontend backend hardening path. It deliberately avoids Rust/Go rewrite steps and production frontend work.

## 1. Review current worktree

```bash
git status --short
git diff --stat
```

Do not overwrite unrelated dirty files.

## 2. Run tests before touching live data

```bash
PYTHONPATH=C:/alexandria/src python -m unittest discover -s tests -v
cd apps/tui && npm run check
cd apps/tui && node src/render-test.js
```

## 3. Audit launcher secrets

```bash
python scripts/audit_launcher_secrets.py
```

The audit prints variable names only and redacts values.

## 4. Back up live harness state

This command does not start the daemon and does not run migrations. It creates:

- a SQLite backup using the SQLite backup API;
- raw copies of `harness.sqlite3`, `harness.sqlite3-wal`, and `harness.sqlite3-shm` if present;
- an artifact manifest JSONL;
- a backup manifest JSON.

```bash
python -m alexandria_harness harness backup --out-dir data/backups
```

## 5. Export live harness rows

After backup, export rows for migration/review:

```bash
python -m alexandria_harness harness export-state --out data/backups/harness-export.jsonl
```

## 6. Migration note

Starting the daemon or importing `HarnessApp` initializes/migrates the DB via `src/alexandria_harness/db.py`. Schema v4 adds:

- `chats.session_mode`, default `chat`;
- `feedback_events`;
- supporting indexes.

Run backup before starting a newer daemon against live `data/harness.sqlite3`.

## 7. Post-migration checks

```bash
python -m alexandria_harness status
python -m alexandria_harness chat commands
python -m alexandria_harness harness export-state --out data/backups/harness-export.post-v4.jsonl
PYTHONPATH=C:/alexandria/src python -m unittest discover -s tests -v
```

## 8. Rollback shape

If migration breaks live use:

1. Stop the daemon.
2. Preserve the failed DB copy for inspection.
3. Restore the latest `harness.sqlite3.*.bak` from `data/backups` to `data/harness.sqlite3`.
4. Restore raw sidecars only if explicitly needed and the daemon is stopped.

Do not delete artifact directories; DB rows reference files under `data/artifacts/`.
