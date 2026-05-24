from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any

from .config import HarnessPaths, ensure_dirs, load_state
from .util import compact_json, parse_json, utc_now


SCHEMA_VERSION = 4


def connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), timeout=30, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def migrate(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations(
          version INTEGER PRIMARY KEY,
          name TEXT NOT NULL,
          applied_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS workspaces(
          id TEXT PRIMARY KEY,
          name TEXT NOT NULL,
          root_path TEXT NOT NULL,
          status TEXT NOT NULL,
          created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS integrations(
          id TEXT PRIMARY KEY,
          kind TEXT NOT NULL,
          role TEXT NOT NULL,
          label TEXT NOT NULL,
          process_spec_json TEXT NOT NULL,
          auth_ref TEXT,
          default_tier TEXT NOT NULL DEFAULT 'chat_only',
          capabilities_json TEXT NOT NULL,
          weekly_budget INTEGER,
          runs_this_week INTEGER DEFAULT 0,
          status TEXT NOT NULL,
          created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS chats(
          id TEXT PRIMARY KEY,
          workspace_id TEXT NOT NULL,
          title TEXT NOT NULL,
          default_integration_role TEXT NOT NULL DEFAULT 'micro',
          audience TEXT NOT NULL DEFAULT 'local_agent',
          session_mode TEXT NOT NULL DEFAULT 'chat',
          status TEXT NOT NULL DEFAULT 'active',
          created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL,
          archived_at TEXT
        );

        CREATE TABLE IF NOT EXISTS chat_messages(
          id TEXT PRIMARY KEY,
          chat_id TEXT NOT NULL,
          run_id TEXT,
          briefing_id TEXT,
          integration_id TEXT,
          role TEXT NOT NULL,
          actor TEXT NOT NULL,
          content TEXT NOT NULL,
          metadata_json TEXT NOT NULL,
          created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS briefings(
          id TEXT PRIMARY KEY,
          workspace_id TEXT NOT NULL,
          target_integration_id TEXT,
          task TEXT NOT NULL,
          query TEXT NOT NULL,
          audience TEXT NOT NULL DEFAULT 'local_agent',
          strategy TEXT NOT NULL,
          packet_id TEXT,
          route_id TEXT,
          render_policy_json TEXT NOT NULL,
          briefing_json TEXT NOT NULL,
          agent_markdown TEXT NOT NULL,
          created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS handoffs(
          id TEXT PRIMARY KEY,
          chat_id TEXT,
          workspace_id TEXT NOT NULL,
          briefing_id TEXT,
          target_integration_id TEXT NOT NULL,
          task TEXT NOT NULL,
          handoff_markdown TEXT NOT NULL,
          status TEXT NOT NULL,
          requested_tier TEXT NOT NULL,
          effective_tier TEXT,
          metadata_json TEXT NOT NULL,
          created_at TEXT NOT NULL,
          scheduled_at TEXT,
          completed_at TEXT
        );

        CREATE TABLE IF NOT EXISTS chatgpt_handoffs(
          id TEXT PRIMARY KEY,
          chat_id TEXT,
          workspace_id TEXT NOT NULL,
          briefing_id TEXT,
          route_id TEXT,
          title TEXT NOT NULL,
          prompt_text TEXT NOT NULL,
          prompt_sha256 TEXT NOT NULL,
          chatgpt_url TEXT,
          local_open_url TEXT NOT NULL,
          metadata_json TEXT NOT NULL,
          created_at TEXT NOT NULL,
          opened_at TEXT
        );

        CREATE TABLE IF NOT EXISTS runs(
          id TEXT PRIMARY KEY,
          workspace_id TEXT NOT NULL,
          handoff_id TEXT,
          integration_id TEXT NOT NULL,
          task TEXT NOT NULL,
          briefing_id TEXT,
          packet_id TEXT,
          route_id TEXT,
          cwd TEXT,
          status TEXT NOT NULL,
          effective_tier TEXT NOT NULL,
          capability_snapshot_json TEXT NOT NULL,
          pid INTEGER,
          process_group_id INTEGER,
          heartbeat_at TEXT,
          lease_owner TEXT,
          lock_id TEXT,
          failure_reason TEXT,
          recovery_policy TEXT NOT NULL DEFAULT 'mark_failed',
          created_at TEXT NOT NULL,
          started_at TEXT,
          completed_at TEXT
        );

        CREATE TABLE IF NOT EXISTS events(
          seq INTEGER PRIMARY KEY AUTOINCREMENT,
          id TEXT NOT NULL UNIQUE,
          run_id TEXT,
          handoff_id TEXT,
          workspace_id TEXT,
          event_type TEXT NOT NULL,
          actor TEXT NOT NULL,
          command_id TEXT,
          parent_event_id TEXT,
          idempotency_key TEXT,
          payload_json TEXT NOT NULL,
          created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS artifacts(
          id TEXT PRIMARY KEY,
          run_id TEXT,
          kind TEXT NOT NULL,
          path TEXT NOT NULL,
          metadata_json TEXT NOT NULL,
          created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS tool_calls(
          id TEXT PRIMARY KEY,
          chat_id TEXT,
          run_id TEXT,
          tool_name TEXT NOT NULL,
          request_json TEXT NOT NULL,
          status TEXT NOT NULL,
          result_json TEXT,
          created_at TEXT NOT NULL,
          completed_at TEXT
        );

        CREATE TABLE IF NOT EXISTS approvals(
          id TEXT PRIMARY KEY,
          run_id TEXT,
          action_type TEXT NOT NULL,
          request_json TEXT NOT NULL,
          status TEXT NOT NULL,
          decided_by TEXT,
          decided_at TEXT,
          created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS audit_events(
          id TEXT PRIMARY KEY,
          actor TEXT NOT NULL,
          event_type TEXT NOT NULL,
          payload_json TEXT NOT NULL,
          created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS audience_grants(
          id TEXT PRIMARY KEY,
          integration_id TEXT,
          workspace_id TEXT NOT NULL,
          scope TEXT NOT NULL DEFAULT 'briefing_export',
          audience TEXT NOT NULL DEFAULT 'local_agent',
          granted_by TEXT NOT NULL,
          granted_at TEXT NOT NULL,
          expires_at TEXT,
          revoked_at TEXT,
          UNIQUE(integration_id, workspace_id, scope, audience)
        );

        CREATE TABLE IF NOT EXISTS feedback_events(
          id TEXT PRIMARY KEY,
          chat_id TEXT,
          briefing_id TEXT,
          route_id TEXT,
          workspace_id TEXT,
          rating TEXT NOT NULL,
          quality REAL,
          accepted INTEGER NOT NULL,
          reason TEXT NOT NULL,
          note TEXT,
          tags_json TEXT NOT NULL,
          expected_ids_json TEXT NOT NULL,
          actor TEXT NOT NULL DEFAULT 'user',
          created_at TEXT NOT NULL
        );

        CREATE UNIQUE INDEX IF NOT EXISTS uniq_events_idempotency
        ON events(actor, command_id, idempotency_key)
        WHERE idempotency_key IS NOT NULL;

        CREATE INDEX IF NOT EXISTS idx_chat_messages_chat_created
        ON chat_messages(chat_id, created_at);
        CREATE INDEX IF NOT EXISTS idx_handoffs_chat_created
        ON handoffs(chat_id, created_at);
        CREATE INDEX IF NOT EXISTS idx_runs_handoff_created
        ON runs(handoff_id, created_at);
        CREATE INDEX IF NOT EXISTS idx_events_run_seq
        ON events(run_id, seq);
        CREATE INDEX IF NOT EXISTS idx_events_handoff_seq
        ON events(handoff_id, seq);
        CREATE INDEX IF NOT EXISTS idx_artifacts_run_created
        ON artifacts(run_id, created_at);
        CREATE INDEX IF NOT EXISTS idx_feedback_events_route_created
        ON feedback_events(route_id, created_at);
        """
    )
    applied = {
        row["version"]
        for row in conn.execute("SELECT version FROM schema_migrations").fetchall()
    }
    if 1 not in applied:
        conn.execute(
            "INSERT INTO schema_migrations(version, name, applied_at) VALUES (?, ?, ?)",
            (1, "initial_cli_harness", utc_now()),
        )
    if 2 not in applied:
        conn.execute(
            "INSERT INTO schema_migrations(version, name, applied_at) VALUES (?, ?, ?)",
            (2, "plan_v2_control_board_surfaces", utc_now()),
        )
    tool_call_columns = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(tool_calls)").fetchall()
    }
    if "chat_id" not in tool_call_columns:
        conn.execute("ALTER TABLE tool_calls ADD COLUMN chat_id TEXT")
    if 3 not in applied:
        conn.execute(
            "INSERT INTO schema_migrations(version, name, applied_at) VALUES (?, ?, ?)",
            (3, "chat_model_tool_calls", utc_now()),
        )
    chat_columns = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(chats)").fetchall()
    }
    if "session_mode" not in chat_columns:
        conn.execute("ALTER TABLE chats ADD COLUMN session_mode TEXT NOT NULL DEFAULT 'chat'")
    if 4 not in applied:
        conn.execute(
            "INSERT INTO schema_migrations(version, name, applied_at) VALUES (?, ?, ?)",
            (4, "pre_frontend_contract_surfaces", utc_now()),
        )
    conn.commit()


def initialize(paths: HarnessPaths) -> sqlite3.Connection:
    ensure_dirs(paths)
    conn = connect(paths.db_path)
    migrate(conn)
    ensure_default_records(conn, paths)
    return conn


def ensure_default_records(conn: sqlite3.Connection, paths: HarnessPaths) -> None:
    state = load_state(paths)
    now = utc_now()
    workspace_id = state.get("default_workspace_id") or "workspace_default"
    root = str(paths.root)
    conn.execute(
        """
        INSERT OR IGNORE INTO workspaces(id, name, root_path, status, created_at, updated_at)
        VALUES (?, ?, ?, 'active', ?, ?)
        """,
        (workspace_id, "alexandria", root, now, now),
    )
    micro_spec = {
        "base_url": os.environ.get("ALEXANDRIA_MICRO_BASE_URL", "local://deterministic"),
        "chat_path": os.environ.get("ALEXANDRIA_MICRO_CHAT_PATH", "/v1/chat/completions"),
        "model": os.environ.get("ALEXANDRIA_MICRO_MODEL", "deterministic-micro"),
        "api_key_env": os.environ.get("ALEXANDRIA_MICRO_API_KEY_ENV", "ALEXANDRIA_MICRO_API_KEY"),
    }
    conn.execute(
        """
        INSERT OR IGNORE INTO integrations(
          id, kind, role, label, process_spec_json, auth_ref, default_tier,
          capabilities_json, weekly_budget, runs_this_week, status, created_at, updated_at
        ) VALUES (?, 'openai_compatible', 'micro', ?, ?, NULL, 'chat_only', ?, NULL, 0, 'active', ?, ?)
        """,
        (
            state.get("default_micro_integration_id") or "micro_default",
            "Deterministic micro provider",
            compact_json(micro_spec),
            compact_json({"chat": True, "tools": True}),
            now,
            now,
        ),
    )
    local_spec = {
        "executable": "powershell",
        "args": ["-NoProfile", "-Command", "Write-Output hello"],
        "cwd": root,
        "env_allowlist": [],
        "secret_env_refs": {},
        "secret_file_refs": {},
        "timeout_sec": 30,
        "stdin_mode": "none",
        "write_mode": "workspace_only",
        "network_mode": "localhost",
        "approval_required": False,
    }
    conn.execute(
        """
        INSERT OR IGNORE INTO integrations(
          id, kind, role, label, process_spec_json, auth_ref, default_tier,
          capabilities_json, weekly_budget, runs_this_week, status, created_at, updated_at
        ) VALUES (?, 'local_command', 'specialist', ?, ?, NULL, 'dev_agent', ?, NULL, 0, 'active', ?, ?)
        """,
        (
            state.get("default_specialist_integration_id") or "local_command",
            "Local command",
            compact_json(local_spec),
            compact_json({"process": True, "stdout": True, "stderr": True}),
            now,
            now,
        ),
    )
    conn.commit()


def row_to_dict(row: sqlite3.Row | None) -> dict | None:
    if row is None:
        return None
    value = dict(row)
    for key in (
        "metadata_json",
        "capabilities_json",
        "process_spec_json",
        "render_policy_json",
        "briefing_json",
        "capability_snapshot_json",
        "payload_json",
        "request_json",
        "result_json",
        "tags_json",
        "expected_ids_json",
    ):
        if key in value:
            value[key[:-5] if key.endswith("_json") else key] = parse_json(value.pop(key), {})
    return value


def rows_to_dicts(rows: list[sqlite3.Row]) -> list[dict]:
    return [row_to_dict(row) for row in rows]


def next_id(conn: sqlite3.Connection, table: str, prefix: str) -> str:
    count = conn.execute(f"SELECT COUNT(*) AS c FROM {table}").fetchone()["c"]
    return f"{prefix}_{count + 1:03d}"


def append_event(
    conn: sqlite3.Connection,
    event_type: str,
    payload: dict,
    *,
    actor: str = "daemon",
    workspace_id: str | None = None,
    run_id: str | None = None,
    handoff_id: str | None = None,
    command_id: str | None = None,
    parent_event_id: str | None = None,
    idempotency_key: str | None = None,
) -> dict:
    if idempotency_key:
        existing = conn.execute(
            """
            SELECT * FROM events
            WHERE actor = ? AND command_id IS ? AND idempotency_key = ?
            """,
            (actor, command_id, idempotency_key),
        ).fetchone()
        if existing:
            return row_to_dict(existing)
    event_id = next_id(conn, "events", "evt")
    conn.execute(
        """
        INSERT INTO events(
          id, run_id, handoff_id, workspace_id, event_type, actor, command_id,
          parent_event_id, idempotency_key, payload_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            event_id,
            run_id,
            handoff_id,
            workspace_id,
            event_type,
            actor,
            command_id,
            parent_event_id,
            idempotency_key,
            compact_json(payload),
            utc_now(),
        ),
    )
    row = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
    return row_to_dict(row)


def append_audit(
    conn: sqlite3.Connection,
    event_type: str,
    payload: dict,
    *,
    actor: str = "daemon",
) -> dict:
    audit_id = next_id(conn, "audit_events", "aud")
    conn.execute(
        """
        INSERT INTO audit_events(id, actor, event_type, payload_json, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (audit_id, actor, event_type, compact_json(payload), utc_now()),
    )
    row = conn.execute("SELECT * FROM audit_events WHERE id = ?", (audit_id,)).fetchone()
    return row_to_dict(row)


def latest_chat_id(conn: sqlite3.Connection) -> str | None:
    row = conn.execute(
        "SELECT id FROM chats WHERE status = 'active' ORDER BY updated_at DESC LIMIT 1"
    ).fetchone()
    return row["id"] if row else None


def latest_briefing_id_for_chat(conn: sqlite3.Connection, chat_id: str) -> str | None:
    row = conn.execute(
        """
        SELECT briefing_id FROM chat_messages
        WHERE chat_id = ? AND briefing_id IS NOT NULL
        ORDER BY created_at DESC
        LIMIT 1
        """,
        (chat_id,),
    ).fetchone()
    return row["briefing_id"] if row else None


def insert_chat_message(
    conn: sqlite3.Connection,
    *,
    chat_id: str,
    role: str,
    actor: str,
    content: str,
    metadata: dict | None = None,
    run_id: str | None = None,
    briefing_id: str | None = None,
    integration_id: str | None = None,
) -> dict:
    msg_id = next_id(conn, "chat_messages", "msg")
    now = utc_now()
    conn.execute(
        """
        INSERT INTO chat_messages(
          id, chat_id, run_id, briefing_id, integration_id, role, actor,
          content, metadata_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            msg_id,
            chat_id,
            run_id,
            briefing_id,
            integration_id,
            role,
            actor,
            content,
            compact_json(metadata or {}),
            now,
        ),
    )
    conn.execute("UPDATE chats SET updated_at = ? WHERE id = ?", (now, chat_id))
    return row_to_dict(conn.execute("SELECT * FROM chat_messages WHERE id = ?", (msg_id,)).fetchone())
