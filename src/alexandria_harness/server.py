from __future__ import annotations

import argparse
import json
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from .alexandria_client import AlexandriaClient, packet_route_id
from .briefing import render_briefing
from .config import core_url, daemon_host, daemon_port, load_state, paths_from_env, save_state
from .db import (
    append_event,
    initialize,
    insert_chat_message,
    latest_briefing_id_for_chat,
    latest_chat_id,
    next_id,
    row_to_dict,
    rows_to_dicts,
)
from .micro_provider import chat_with_micro
from .runner import schedule_local_run
from .util import compact_json, utc_now


class ApiError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


class HarnessApp:
    def __init__(self, paths=None):
        self.paths = paths or paths_from_env()
        self.conn = initialize(self.paths)
        self.state = load_state(self.paths)
        self.core = AlexandriaClient(self.state.get("core_base_url") or core_url())
        self.lock = threading.RLock()
        self.shutdown_callback = None

    def health(self) -> dict:
        core = {}
        try:
            core = self.core.health()
            core_ok = bool(core.get("ok", True))
        except Exception as exc:  # noqa: BLE001 - health reports errors
            core_ok = False
            core = {"ok": False, "error": str(exc)}
        return {
            "ok": True,
            "service": "alexandria-harness",
            "version": "0.1.0",
            "data_dir": str(self.paths.data_dir),
            "db_path": str(self.paths.db_path),
            "core_ok": core_ok,
            "core": core,
        }

    def bootstrap(self) -> dict:
        with self.lock:
            active_chat_id = self.state.get("active_chat_id") or latest_chat_id(self.conn)
            return {
                "health": self.health(),
                "state": {**self.state, "active_chat_id": active_chat_id},
                "workspaces": rows_to_dicts(self.conn.execute("SELECT * FROM workspaces ORDER BY name").fetchall()),
                "integrations": rows_to_dicts(self.conn.execute("SELECT * FROM integrations ORDER BY role, label").fetchall()),
                "recent_runs": rows_to_dicts(self.conn.execute("SELECT * FROM runs ORDER BY created_at DESC LIMIT 10").fetchall()),
                "recent_briefings": rows_to_dicts(self.conn.execute("SELECT * FROM briefings ORDER BY created_at DESC LIMIT 10").fetchall()),
            }

    def create_chat(self, body: dict) -> dict:
        with self.lock:
            chat_id = next_id(self.conn, "chats", "chat")
            workspace_id = body.get("workspace_id") or self.state.get("default_workspace_id") or "workspace_default"
            title = body.get("title") or "Alexandria chat"
            now = utc_now()
            self.conn.execute(
                """
                INSERT INTO chats(id, workspace_id, title, default_integration_role, audience, status, created_at, updated_at)
                VALUES (?, ?, ?, 'micro', 'local_agent', 'active', ?, ?)
                """,
                (chat_id, workspace_id, title, now, now),
            )
            append_event(self.conn, "chat.created", {"chat_id": chat_id}, workspace_id=workspace_id)
            self.state["active_chat_id"] = chat_id
            save_state(self.paths, self.state)
            self.conn.commit()
            return self.get_chat(chat_id)

    def get_chat(self, chat_id: str) -> dict:
        chat = row_to_dict(self.conn.execute("SELECT * FROM chats WHERE id = ?", (chat_id,)).fetchone())
        if not chat:
            raise ApiError(404, f"chat not found: {chat_id}")
        messages = rows_to_dicts(
            self.conn.execute("SELECT * FROM chat_messages WHERE chat_id = ? ORDER BY created_at, id", (chat_id,)).fetchall()
        )
        briefings = rows_to_dicts(
            self.conn.execute(
                """
                SELECT DISTINCT b.* FROM briefings b
                JOIN chat_messages m ON m.briefing_id = b.id
                WHERE m.chat_id = ?
                ORDER BY b.created_at
                """,
                (chat_id,),
            ).fetchall()
        )
        handoffs = rows_to_dicts(self.conn.execute("SELECT * FROM handoffs WHERE chat_id = ? ORDER BY created_at", (chat_id,)).fetchall())
        runs = rows_to_dicts(
            self.conn.execute(
                """
                SELECT r.* FROM runs r
                JOIN handoffs h ON h.id = r.handoff_id
                WHERE h.chat_id = ?
                ORDER BY r.created_at
                """,
                (chat_id,),
            ).fetchall()
        )
        return {"chat": chat, "messages": messages, "briefings": briefings, "handoffs": handoffs, "runs": runs}

    def post_message(self, chat_id: str, body: dict) -> dict:
        content = (body.get("content") or "").strip().lstrip("\ufeff")
        if not content:
            raise ApiError(400, "content is required")
        with self.lock:
            chat = row_to_dict(self.conn.execute("SELECT * FROM chats WHERE id = ?", (chat_id,)).fetchone())
            if not chat:
                raise ApiError(404, f"chat not found: {chat_id}")
            user_message = insert_chat_message(
                self.conn, chat_id=chat_id, role="user", actor="user", content=content
            )
            append_event(self.conn, "chat.message.sent", {"chat_id": chat_id, "message_id": user_message["id"]}, workspace_id=chat["workspace_id"])
            if content.startswith("/brief"):
                task = content.removeprefix("/brief").strip() or chat["title"]
                briefing = self.compile_briefing({"chat_id": chat_id, "workspace_id": chat["workspace_id"], "task": task})
                reply = f"Created briefing {briefing['id']} from route {briefing.get('route_id') or 'route_unknown'}."
                assistant = insert_chat_message(
                    self.conn,
                    chat_id=chat_id,
                    role="assistant",
                    actor="@alexandria",
                    content=reply,
                    briefing_id=briefing["id"],
                    metadata={"action": "briefing.created"},
                )
            elif content.startswith("/handoff"):
                handoff = self._message_handoff(chat, chat_id, content)
                reply = (
                    f"Created handoff {handoff['id']}.\n"
                    f"Target: {handoff['target_integration_id']}\n"
                    f"Tier: {handoff['requested_tier']}"
                )
                assistant = insert_chat_message(
                    self.conn,
                    chat_id=chat_id,
                    role="assistant",
                    actor="@alexandria",
                    content=reply,
                    briefing_id=handoff.get("briefing_id"),
                    metadata={"action": "handoff.created", "handoff_id": handoff["id"]},
                )
            elif content.startswith("/schedule"):
                parts = content.split(maxsplit=1)
                if len(parts) < 2:
                    raise ApiError(400, "usage: /schedule <handoff_id>")
                run = self.schedule_handoff(parts[1].strip())
                reply = f"Run {run['id']} started.\nRun {run['status']}."
                assistant = insert_chat_message(
                    self.conn,
                    chat_id=chat_id,
                    role="assistant",
                    actor="@alexandria",
                    content=reply,
                    run_id=run["id"],
                    metadata={"action": "run.scheduled", "run_id": run["id"]},
                )
            elif content.startswith("/runs"):
                runs = rows_to_dicts(self.conn.execute("SELECT * FROM runs ORDER BY created_at DESC LIMIT 10").fetchall())
                reply = "No runs yet." if not runs else "\n".join(f"{run['id']} {run['status']} {run['task']}" for run in runs)
                assistant = insert_chat_message(self.conn, chat_id=chat_id, role="assistant", actor="@alexandria", content=reply)
            elif content.startswith("/status"):
                health = self.health()
                reply = f"daemon: ok\ncore: {'ok' if health['core_ok'] else 'down'}"
                assistant = insert_chat_message(self.conn, chat_id=chat_id, role="assistant", actor="@alexandria", content=reply)
            elif content.startswith("/proof"):
                route_id = content.removeprefix("/proof").strip()
                if not route_id:
                    route_id = self._latest_route_id_for_chat(chat_id)
                if not route_id:
                    reply = "No route proof is available for this chat yet."
                else:
                    proof = self.get_proof(route_id)
                    decision = proof.get("decision") or proof.get("route_proof", {}).get("decision") or "unknown"
                    reply = f"Proof {route_id}: {decision}"
                assistant = insert_chat_message(self.conn, chat_id=chat_id, role="assistant", actor="@alexandria", content=reply)
            else:
                actor, prompt = self._route_chat_content(content)
                integration = self._integration_for_role("micro")
                history = self._openai_messages(chat_id, prompt)
                reply = chat_with_micro(integration, history)
                assistant = insert_chat_message(
                    self.conn,
                    chat_id=chat_id,
                    role="assistant",
                    actor=actor,
                    content=reply,
                    integration_id=integration["id"] if integration else None,
                )
                append_event(self.conn, "chat.agent.reply", {"chat_id": chat_id, "message_id": assistant["id"], "actor": actor}, workspace_id=chat["workspace_id"])
            self.conn.commit()
            return {"user_message": user_message, "assistant_message": assistant, "chat": self.get_chat(chat_id)}

    def _route_chat_content(self, content: str) -> tuple[str, str]:
        if content.startswith("@micro"):
            return "@micro", content.removeprefix("@micro").strip()
        if content.startswith("@alexandria"):
            return "@alexandria", content.removeprefix("@alexandria").strip()
        return "@alexandria", content

    def _openai_messages(self, chat_id: str, prompt: str) -> list[dict[str, str]]:
        rows = self.conn.execute(
            "SELECT role, content FROM chat_messages WHERE chat_id = ? ORDER BY created_at DESC LIMIT 12",
            (chat_id,),
        ).fetchall()
        messages = [
            {
                "role": "system",
                "content": "You are Alexandria's local CLI assistant. Be concise and suggest briefings, handoffs, or runs.",
            }
        ]
        for row in reversed(rows):
            role = "assistant" if row["role"] != "user" else "user"
            messages.append({"role": role, "content": row["content"]})
        if not rows or rows[-1]["content"] != prompt:
            messages.append({"role": "user", "content": prompt})
        return messages

    def _message_handoff(self, chat: dict, chat_id: str, content: str) -> dict:
        tail = content.removeprefix("/handoff").strip()
        if not tail:
            raise ApiError(400, "usage: /handoff local <task>")
        if tail.startswith("local"):
            target = "local_command"
            task = tail.removeprefix("local").strip()
        else:
            parts = tail.split(maxsplit=1)
            target = parts[0]
            task = parts[1] if len(parts) > 1 else ""
        task = task.strip().strip('"')
        if not task:
            raise ApiError(400, "handoff task is required")
        briefing_id = latest_briefing_id_for_chat(self.conn, chat_id)
        return self.create_handoff(
            {
                "chat_id": chat_id,
                "workspace_id": chat["workspace_id"],
                "target": target,
                "task": task,
                "briefing_id": briefing_id,
            }
        )

    def _latest_route_id_for_chat(self, chat_id: str) -> str | None:
        row = self.conn.execute(
            """
            SELECT b.route_id FROM briefings b
            JOIN chat_messages m ON m.briefing_id = b.id
            WHERE m.chat_id = ? AND b.route_id IS NOT NULL
            ORDER BY b.created_at DESC
            LIMIT 1
            """,
            (chat_id,),
        ).fetchone()
        return row["route_id"] if row else None

    def compile_briefing(self, body: dict) -> dict:
        workspace_id = body.get("workspace_id") or self.state.get("default_workspace_id") or "workspace_default"
        task = body.get("task") or body.get("query")
        if not task:
            raise ApiError(400, "task is required")
        audience = body.get("audience") or "local_agent"
        if audience != "local_agent":
            raise ApiError(400, "external audience briefing export is not implemented; local_agent only")
        strategy = body.get("strategy") or "helper-lazy"
        briefing_id = next_id(self.conn, "briefings", "brf")
        packet_response = self.core.packet(task, strategy=strategy, audience=audience)
        briefing, markdown = render_briefing(
            briefing_id=briefing_id,
            task=task,
            audience=audience,
            strategy=strategy,
            packet_response=packet_response,
        )
        route_id = briefing["route_id"]
        created_at = utc_now()
        self.conn.execute(
            """
            INSERT INTO briefings(
              id, workspace_id, target_integration_id, task, query, audience, strategy,
              packet_id, route_id, render_policy_json, briefing_json, agent_markdown, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                briefing_id,
                workspace_id,
                body.get("target_integration_id"),
                task,
                task,
                audience,
                strategy,
                packet_response.get("packet_id"),
                route_id,
                compact_json(briefing["render_policy"]),
                compact_json(briefing),
                markdown,
                created_at,
            ),
        )
        append_event(self.conn, "briefing.compiled", {"briefing_id": briefing_id, "route_id": route_id}, workspace_id=workspace_id)
        if body.get("chat_id"):
            append_event(self.conn, "briefing.attached", {"briefing_id": briefing_id, "chat_id": body["chat_id"]}, workspace_id=workspace_id)
        self.conn.commit()
        return self.get_briefing(briefing_id)

    def get_briefing(self, briefing_id: str) -> dict:
        row = self.conn.execute("SELECT * FROM briefings WHERE id = ?", (briefing_id,)).fetchone()
        value = row_to_dict(row)
        if not value:
            raise ApiError(404, f"briefing not found: {briefing_id}")
        return value

    def get_proof(self, route_id: str) -> dict:
        return self.core.proof(route_id)

    def create_handoff(self, body: dict) -> dict:
        workspace_id = body.get("workspace_id") or self.state.get("default_workspace_id") or "workspace_default"
        target = body.get("target") or body.get("target_integration_id") or "local_command"
        if target == "local":
            target = "local_command"
        integration = row_to_dict(self.conn.execute("SELECT * FROM integrations WHERE id = ?", (target,)).fetchone())
        if not integration:
            raise ApiError(404, f"integration not found: {target}")
        task = body.get("task")
        if not task:
            raise ApiError(400, "task is required")
        briefing_id = body.get("briefing_id")
        briefing = self.get_briefing(briefing_id) if briefing_id else None
        if not briefing:
            briefing = self.compile_briefing({"workspace_id": workspace_id, "task": task, "target_integration_id": target})
            briefing_id = briefing["id"]
        handoff_id = next_id(self.conn, "handoffs", "hnd")
        handoff_markdown = build_handoff_markdown(handoff_id, task, briefing, integration)
        now = utc_now()
        requested_tier = body.get("requested_tier") or integration.get("default_tier") or "dev_agent"
        self.conn.execute(
            """
            INSERT INTO handoffs(
              id, chat_id, workspace_id, briefing_id, target_integration_id, task,
              handoff_markdown, status, requested_tier, metadata_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'proposed', ?, ?, ?)
            """,
            (
                handoff_id,
                body.get("chat_id"),
                workspace_id,
                briefing_id,
                target,
                task,
                handoff_markdown,
                requested_tier,
                compact_json({}),
                now,
            ),
        )
        append_event(self.conn, "handoff.created", {"handoff_id": handoff_id, "target": target}, handoff_id=handoff_id, workspace_id=workspace_id)
        self.conn.commit()
        return row_to_dict(self.conn.execute("SELECT * FROM handoffs WHERE id = ?", (handoff_id,)).fetchone())

    def get_handoff(self, handoff_id: str) -> dict:
        handoff = row_to_dict(self.conn.execute("SELECT * FROM handoffs WHERE id = ?", (handoff_id,)).fetchone())
        if not handoff:
            raise ApiError(404, f"handoff not found: {handoff_id}")
        return handoff

    def schedule_handoff(self, handoff_id: str) -> dict:
        with self.lock:
            handoff = self.get_handoff(handoff_id)
            integration = row_to_dict(
                self.conn.execute("SELECT * FROM integrations WHERE id = ?", (handoff["target_integration_id"],)).fetchone()
            )
            if not integration:
                raise ApiError(404, f"integration not found: {handoff['target_integration_id']}")
            briefing = self.get_briefing(handoff["briefing_id"]) if handoff.get("briefing_id") else None
            now = utc_now()
            self.conn.execute("UPDATE handoffs SET status = 'scheduled', scheduled_at = ? WHERE id = ?", (now, handoff_id))
            append_event(self.conn, "handoff.scheduled", {"handoff_id": handoff_id}, handoff_id=handoff_id, workspace_id=handoff["workspace_id"])
            self.conn.commit()
            if integration["kind"] != "local_command":
                raise ApiError(400, "only local_command scheduling is implemented in this slice")
            return schedule_local_run(self.conn, self.paths, handoff, integration, briefing)

    def get_run(self, run_id: str) -> dict:
        run = row_to_dict(self.conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone())
        if not run:
            raise ApiError(404, f"run not found: {run_id}")
        artifacts = rows_to_dicts(self.conn.execute("SELECT * FROM artifacts WHERE run_id = ? ORDER BY created_at", (run_id,)).fetchall())
        events = rows_to_dicts(self.conn.execute("SELECT * FROM events WHERE run_id = ? ORDER BY seq", (run_id,)).fetchall())
        return {"run": run, "artifacts": artifacts, "events": events}

    def stop_run(self, run_id: str) -> dict:
        run = row_to_dict(self.conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone())
        if not run:
            raise ApiError(404, f"run not found: {run_id}")
        if run["status"] in {"completed", "failed", "stopped"}:
            return self.get_run(run_id)
        now = utc_now()
        self.conn.execute("UPDATE runs SET status = 'stopped', completed_at = ? WHERE id = ?", (now, run_id))
        append_event(
            self.conn,
            "run.stopped",
            {"run_id": run_id},
            run_id=run_id,
            handoff_id=run.get("handoff_id"),
            workspace_id=run.get("workspace_id"),
        )
        self.conn.commit()
        return self.get_run(run_id)

    def create_workspace(self, body: dict) -> dict:
        name = body.get("name")
        root_path = body.get("root_path")
        if not name or not root_path:
            raise ApiError(400, "name and root_path are required")
        workspace_id = body.get("id") or safe_id("workspace", name)
        now = utc_now()
        self.conn.execute(
            """
            INSERT INTO workspaces(id, name, root_path, status, created_at, updated_at)
            VALUES (?, ?, ?, 'active', ?, ?)
            ON CONFLICT(id) DO UPDATE SET
              name = excluded.name,
              root_path = excluded.root_path,
              status = 'active',
              updated_at = excluded.updated_at
            """,
            (workspace_id, name, root_path, now, now),
        )
        append_event(self.conn, "workspace.saved", {"workspace_id": workspace_id}, workspace_id=workspace_id)
        self.conn.commit()
        return row_to_dict(self.conn.execute("SELECT * FROM workspaces WHERE id = ?", (workspace_id,)).fetchone())

    def get_workspace(self, workspace_id: str) -> dict:
        workspace = row_to_dict(self.conn.execute("SELECT * FROM workspaces WHERE id = ?", (workspace_id,)).fetchone())
        if not workspace:
            raise ApiError(404, f"workspace not found: {workspace_id}")
        return workspace

    def create_integration(self, body: dict) -> dict:
        kind = body.get("kind")
        role = body.get("role")
        integration_id = body.get("id")
        if not kind or not role:
            raise ApiError(400, "kind and role are required")
        if kind == "openai_compatible":
            integration_id = integration_id or "micro_default"
            spec = {
                "base_url": body.get("base_url") or "local://deterministic",
                "chat_path": body.get("chat_path") or "/v1/chat/completions",
                "model": body.get("model") or "deterministic-micro",
                "api_key_env": body.get("api_key_env") or "ALEXANDRIA_MICRO_API_KEY",
            }
            default_tier = "chat_only"
            capabilities = {"chat": True, "tools": False}
            label = body.get("label") or "OpenAI-compatible micro provider"
        elif kind == "local_command":
            integration_id = integration_id or "local_command"
            spec = {
                "executable": body.get("executable") or "powershell",
                "args": body.get("args") or ["-NoProfile", "-Command", "Write-Output hello"],
                "cwd": body.get("cwd") or str(self.paths.root),
                "env_allowlist": body.get("env_allowlist") or [],
                "secret_env_refs": {},
                "secret_file_refs": {},
                "timeout_sec": int(body.get("timeout_sec") or 30),
                "stdin_mode": "none",
                "write_mode": body.get("write_mode") or "workspace_only",
                "network_mode": body.get("network_mode") or "localhost",
                "approval_required": False,
            }
            default_tier = body.get("tier") or "dev_agent"
            capabilities = {"process": True, "stdout": True, "stderr": True}
            label = body.get("label") or "Local command"
        else:
            raise ApiError(400, f"unsupported integration kind: {kind}")
        now = utc_now()
        self.conn.execute(
            """
            INSERT INTO integrations(
              id, kind, role, label, process_spec_json, auth_ref, default_tier,
              capabilities_json, weekly_budget, runs_this_week, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 'active', ?, ?)
            ON CONFLICT(id) DO UPDATE SET
              kind = excluded.kind,
              role = excluded.role,
              label = excluded.label,
              process_spec_json = excluded.process_spec_json,
              auth_ref = excluded.auth_ref,
              default_tier = excluded.default_tier,
              capabilities_json = excluded.capabilities_json,
              weekly_budget = excluded.weekly_budget,
              status = 'active',
              updated_at = excluded.updated_at
            """,
            (
                integration_id,
                kind,
                role,
                label,
                compact_json(spec),
                body.get("auth_ref"),
                default_tier,
                compact_json(capabilities),
                body.get("weekly_budget"),
                now,
                now,
            ),
        )
        append_event(self.conn, "integration.saved", {"integration_id": integration_id, "kind": kind, "role": role})
        self.conn.commit()
        return self.get_integration(integration_id)

    def get_integration(self, integration_id: str) -> dict:
        integration = row_to_dict(self.conn.execute("SELECT * FROM integrations WHERE id = ?", (integration_id,)).fetchone())
        if not integration:
            raise ApiError(404, f"integration not found: {integration_id}")
        return integration

    def test_integration(self, integration_id: str) -> dict:
        integration = self.get_integration(integration_id)
        if integration["kind"] == "openai_compatible":
            reply = chat_with_micro(integration, [{"role": "user", "content": "status"}])
            return {"ok": True, "integration_id": integration_id, "reply": reply}
        if integration["kind"] == "local_command":
            return {"ok": True, "integration_id": integration_id, "process_spec": integration["process_spec"]}
        raise ApiError(400, f"unsupported integration kind: {integration['kind']}")

    def _integration_for_role(self, role: str) -> dict | None:
        return row_to_dict(
            self.conn.execute(
                "SELECT * FROM integrations WHERE role = ? AND status = 'active' ORDER BY id LIMIT 1",
                (role,),
            ).fetchone()
        )


def build_handoff_markdown(handoff_id: str, task: str, briefing: dict, integration: dict) -> str:
    return "\n".join(
        [
            f"# HANDOFF {handoff_id}",
            "",
            f"Target: {integration['id']}",
            f"Tier: {integration.get('default_tier', 'dev_agent')}",
            "",
            "## Task",
            task,
            "",
            "## Briefing",
            briefing.get("agent_markdown", ""),
        ]
    )


def safe_id(prefix: str, value: str) -> str:
    cleaned = "".join(ch.lower() if ch.isalnum() else "_" for ch in value).strip("_")
    while "__" in cleaned:
        cleaned = cleaned.replace("__", "_")
    return f"{prefix}_{cleaned or 'default'}"


def make_handler(app: HarnessApp):
    class Handler(BaseHTTPRequestHandler):
        server_version = "AlexandriaHarness/0.1"

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def do_GET(self) -> None:
            self._dispatch("GET")

        def do_POST(self) -> None:
            self._dispatch("POST")

        def _dispatch(self, method: str) -> None:
            try:
                parsed = urllib.parse.urlparse(self.path)
                path = parsed.path.rstrip("/") or "/"
                query = urllib.parse.parse_qs(parsed.query)
                body = self._read_body()
                result = route_request(app, method, path, query, body, self)
                if result is not _SENT:
                    self._send_json(200, result)
            except ApiError as exc:
                self._send_json(exc.status, {"error": exc.message})
            except Exception as exc:  # noqa: BLE001 - API reports failures as JSON
                self._send_json(500, {"error": str(exc)})

        def _read_body(self) -> dict:
            length = int(self.headers.get("Content-Length") or "0")
            if length == 0:
                return {}
            raw = self.rfile.read(length).decode("utf-8")
            if not raw:
                return {}
            return json.loads(raw)

        def _send_json(self, status: int, body: Any) -> None:
            payload = json.dumps(body, ensure_ascii=False, indent=2).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    return Handler


_SENT = object()


def route_request(app: HarnessApp, method: str, path: str, query: dict, body: dict, handler) -> Any:
    if method == "GET" and path == "/health":
        return app.health()
    if method == "GET" and path == "/api/bootstrap":
        return app.bootstrap()
    if method == "POST" and path == "/api/chats":
        return app.create_chat(body)
    if method == "GET" and path.startswith("/api/chats/"):
        return app.get_chat(path.rsplit("/", 1)[-1])
    if method == "POST" and path.startswith("/api/chats/") and path.endswith("/messages"):
        chat_id = path.split("/")[3]
        return app.post_message(chat_id, body)
    if method == "POST" and path == "/api/briefings/compile":
        return app.compile_briefing(body)
    if method == "GET" and path.startswith("/api/briefings/"):
        return app.get_briefing(path.rsplit("/", 1)[-1])
    if method == "GET" and path.startswith("/api/proofs/"):
        return app.get_proof(path.rsplit("/", 1)[-1])
    if method == "POST" and path == "/api/handoffs":
        return app.create_handoff(body)
    if method == "GET" and path.startswith("/api/handoffs/"):
        return app.get_handoff(path.rsplit("/", 1)[-1])
    if method == "POST" and path.startswith("/api/handoffs/") and path.endswith("/schedule"):
        handoff_id = path.split("/")[3]
        return app.schedule_handoff(handoff_id)
    if method == "GET" and path.startswith("/api/runs/") and path.endswith("/events"):
        run_id = path.split("/")[3]
        return {"events": rows_to_dicts(app.conn.execute("SELECT * FROM events WHERE run_id = ? ORDER BY seq", (run_id,)).fetchall())}
    if method == "POST" and path.startswith("/api/runs/") and path.endswith("/stop"):
        run_id = path.split("/")[3]
        return app.stop_run(run_id)
    if method == "GET" and path.startswith("/api/runs/"):
        return app.get_run(path.rsplit("/", 1)[-1])
    if method == "GET" and path == "/api/runs":
        return {"runs": rows_to_dicts(app.conn.execute("SELECT * FROM runs ORDER BY created_at DESC").fetchall())}
    if method == "GET" and path == "/api/events/stream":
        send_sse(app, handler, query)
        return _SENT
    if method == "GET" and path == "/api/workspaces":
        return {"workspaces": rows_to_dicts(app.conn.execute("SELECT * FROM workspaces ORDER BY name").fetchall())}
    if method == "POST" and path == "/api/workspaces":
        return app.create_workspace(body)
    if method == "GET" and path.startswith("/api/workspaces/"):
        return app.get_workspace(path.rsplit("/", 1)[-1])
    if method == "GET" and path == "/api/integrations":
        return {"integrations": rows_to_dicts(app.conn.execute("SELECT * FROM integrations ORDER BY role, id").fetchall())}
    if method == "POST" and path == "/api/integrations":
        return app.create_integration(body)
    if method == "GET" and path.startswith("/api/integrations/") and path.endswith("/test"):
        integration_id = path.split("/")[3]
        return app.test_integration(integration_id)
    if method == "POST" and path.startswith("/api/integrations/") and path.endswith("/test"):
        integration_id = path.split("/")[3]
        return app.test_integration(integration_id)
    if method == "GET" and path.startswith("/api/integrations/"):
        return app.get_integration(path.rsplit("/", 1)[-1])
    if method == "POST" and path == "/api/shutdown":
        if app.shutdown_callback:
            threading.Thread(target=app.shutdown_callback, daemon=True).start()
        return {"ok": True}
    raise ApiError(404, f"not found: {method} {path}")


def send_sse(app: HarnessApp, handler, query: dict) -> None:
    after = int((query.get("after") or ["0"])[0])
    rows = app.conn.execute("SELECT * FROM events WHERE seq > ? ORDER BY seq", (after,)).fetchall()
    payload = "".join(
        f"id: {row['seq']}\nevent: {row['event_type']}\ndata: {json.dumps(row_to_dict(row), ensure_ascii=False)}\n\n"
        for row in rows
    ).encode("utf-8")
    handler.send_response(200)
    handler.send_header("Content-Type", "text/event-stream; charset=utf-8")
    handler.send_header("Cache-Control", "no-cache")
    handler.send_header("Content-Length", str(len(payload)))
    handler.end_headers()
    handler.wfile.write(payload)


def serve(host: str, port: int, paths=None) -> None:
    app = HarnessApp(paths)
    handler = make_handler(app)
    server = ThreadingHTTPServer((host, port), handler)
    app.shutdown_callback = server.shutdown
    print(f"Alexandria harness daemon listening on http://{host}:{server.server_port}", flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="alexandria daemon")
    parser.add_argument("command", choices=["serve"], nargs="?", default="serve")
    parser.add_argument("--host", default=daemon_host())
    parser.add_argument("--port", type=int, default=daemon_port())
    args = parser.parse_args(argv)
    serve(args.host, args.port)
    return 0
