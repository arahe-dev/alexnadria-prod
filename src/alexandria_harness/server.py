from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import shutil
import subprocess
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from .alexandria_client import AlexandriaClient, packet_route_id
from .briefing import render_briefing
from .config import core_url, daemon_host, daemon_port, daemon_url, load_state, paths_from_env, save_state
from .db import (
    append_audit,
    append_event,
    initialize,
    insert_chat_message,
    latest_briefing_id_for_chat,
    latest_chat_id,
    next_id,
    row_to_dict,
    rows_to_dicts,
)
from .micro_provider import chat_with_micro, chat_with_micro_tools, stream_chat_with_micro_tools
from .runner import ProcessRegistry, process_alive, recover_interrupted_runs, schedule_local_run
from .util import compact_json, utc_now


class ApiError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


QUALITY_SOURCE_DOCS = [
    "docs/admission-quality-spec.md",
    "docs/quality-slider-stress-test.md",
]
HANDOFF_QUALITY_FLOOR = 0.7
WRONG_FEEDBACK_MIN_QUALITY = 0.5
SESSION_MODES = {"chat", "brief", "build"}


class EventBus:
    def __init__(self) -> None:
        self.condition = threading.Condition()

    def notify(self) -> None:
        with self.condition:
            self.condition.notify_all()

    def wait(self, timeout: float) -> None:
        with self.condition:
            self.condition.wait(timeout=timeout)


class HarnessApp:
    def __init__(self, paths=None):
        self.paths = paths or paths_from_env()
        self.conn = initialize(self.paths)
        self.state = load_state(self.paths)
        self.core = AlexandriaClient(self.state.get("core_base_url") or core_url())
        self.lock = threading.RLock()
        self.event_bus = EventBus()
        self.process_registry = ProcessRegistry()
        self.shutdown_callback = None
        recover_interrupted_runs(self.conn)

    def emit_event(self, event_type: str, payload: dict, **kwargs) -> dict:
        row = append_event(self.conn, event_type, payload, **kwargs)
        self.event_bus.notify()
        return row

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
                "pending_approvals": rows_to_dicts(self.conn.execute("SELECT * FROM approvals WHERE status = 'pending' ORDER BY created_at").fetchall()),
                "recent_chatgpt_handoffs": rows_to_dicts(self.conn.execute("SELECT * FROM chatgpt_handoffs ORDER BY created_at DESC LIMIT 10").fetchall()),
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
            append_audit(self.conn, "chat.created", {"chat_id": chat_id, "workspace_id": workspace_id})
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
        chatgpt_handoffs = rows_to_dicts(self.conn.execute("SELECT * FROM chatgpt_handoffs WHERE chat_id = ? ORDER BY created_at", (chat_id,)).fetchall())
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
        tool_calls = rows_to_dicts(
            self.conn.execute("SELECT * FROM tool_calls WHERE chat_id = ? ORDER BY created_at", (chat_id,)).fetchall()
        )
        return {
            "chat": chat,
            "messages": messages,
            "briefings": briefings,
            "handoffs": handoffs,
            "chatgpt_handoffs": chatgpt_handoffs,
            "runs": runs,
            "tool_calls": tool_calls,
        }

    def get_chat_view(self, chat_id: str) -> dict:
        chat_state = self.get_chat(chat_id)
        chat = chat_state["chat"]
        run_ids = [item["id"] for item in chat_state.get("runs", [])]
        artifacts: list[dict] = []
        if run_ids:
            placeholders = ",".join("?" for _ in run_ids)
            artifacts = rows_to_dicts(
                self.conn.execute(
                    f"SELECT * FROM artifacts WHERE run_id IN ({placeholders}) ORDER BY created_at",
                    tuple(run_ids),
                ).fetchall()
            )
        for handoff in chat_state.get("chatgpt_handoffs", []):
            artifact = row_to_dict(
                self.conn.execute(
                    "SELECT * FROM artifacts WHERE kind = 'chatgpt_prompt' AND metadata_json LIKE ? ORDER BY created_at DESC LIMIT 1",
                    (f"%{handoff['id']}%",),
                ).fetchone()
            )
            if artifact:
                artifacts.append(artifact)
        pending_approvals = [
            approval
            for approval in self.list_approvals(status="pending", limit=100).get("approvals", [])
            if not approval.get("request", {}).get("handoff_id")
            or approval.get("request", {}).get("handoff_id") in {item["id"] for item in chat_state.get("handoffs", [])}
        ]
        recent_events = self._events_for_chat(chat_id, limit=50)
        active_run = next((run for run in reversed(chat_state.get("runs", [])) if run.get("status") in {"queued", "running", "stopping"}), None)
        latest_briefing = (chat_state.get("briefings") or [None])[-1]
        return {
            **chat_state,
            "mode": chat.get("session_mode") or "chat",
            "active_run": active_run,
            "latest_briefing": latest_briefing,
            "pending_approvals": pending_approvals,
            "recent_events": recent_events,
            "artifacts": artifacts,
            "available_commands": self.list_commands(chat_id).get("commands", []),
        }

    def list_commands(self, chat_id: str | None = None) -> dict:
        chat = None
        mode = "chat"
        if chat_id:
            chat = self.get_chat(chat_id)["chat"]
            mode = chat.get("session_mode") or "chat"
        command_specs = [
            ("/brief", "Compile briefing", "Build an Alexandria briefing for a task.", "context", ["chat", "brief", "build"]),
            ("/proof", "Inspect proof", "Show the latest or specified route proof summary.", "context", ["chat", "brief", "build"]),
            ("/runs", "List runs", "List recent specialist runs.", "runs", ["chat", "brief", "build"]),
            ("/tools", "List tool calls", "Show recent model tool calls for this chat.", "tools", ["chat", "brief", "build"]),
            ("/approve", "Approvals", "List or approve pending approval requests.", "approvals", ["chat", "brief", "build"]),
            ("/handoff", "Create handoff", "Prepare a specialist or local handoff.", "handoffs", ["build"]),
            ("/handoff chatgpt", "Create ChatGPT handoff", "Create a copy/open prompt artifact for ChatGPT.", "handoffs", ["brief", "build"]),
            ("/schedule", "Schedule handoff", "Launch an approved handoff as a run.", "runs", ["build"]),
            ("/agent", "Select agent", "Set default @micro, @reviewer, or @specialist routing.", "chat", ["chat", "brief", "build"]),
            ("/workspace", "Select workspace", "Switch this chat to a workspace.", "chat", ["chat", "brief", "build"]),
            ("/mode", "Set mode", "Set session mode: chat, brief, or build.", "chat", ["chat", "brief", "build"]),
            ("/status", "Status", "Show daemon/core status.", "system", ["chat", "brief", "build"]),
        ]
        commands = []
        for command_id, label, description, category, modes in command_specs:
            enabled = mode in modes or command_id in {"/mode", "/status"}
            commands.append(
                {
                    "id": command_id,
                    "label": label,
                    "description": description,
                    "category": category,
                    "enabled": enabled,
                    "disabled_reason": None if enabled else f"requires mode: {'|'.join(modes)}",
                    "modes": modes,
                    "current_mode": mode,
                    "arguments_schema": {"type": "string"},
                    "preview_effect": description,
                }
            )
        return {"chat_id": chat_id, "mode": mode, "commands": commands}

    def _events_for_chat(self, chat_id: str, limit: int = 50) -> list[dict]:
        scope = build_event_scope(self, chat_id=chat_id)
        rows = self.conn.execute("SELECT * FROM events ORDER BY seq DESC LIMIT ?", (max(limit * 5, limit),)).fetchall()
        events = []
        for row in rows:
            item = row_to_dict(row)
            if event_matches_scope(item, scope):
                events.append(item)
            if len(events) >= limit:
                break
        return list(reversed(events))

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
            append_audit(self.conn, "chat.message.sent", {"chat_id": chat_id, "message_id": user_message["id"]}, actor="user")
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
            elif content.startswith("/handoff chatgpt"):
                task = content.removeprefix("/handoff chatgpt").strip().strip('"') or chat["title"]
                handoff = self.create_chatgpt_handoff(
                    {
                        "chat_id": chat_id,
                        "workspace_id": chat["workspace_id"],
                        "task": task,
                        "briefing_id": latest_briefing_id_for_chat(self.conn, chat_id),
                    }
                )
                prompt_url = handoff["local_open_url"].removesuffix("/open") + "/prompt.txt"
                reply = f"Created ChatGPT handoff {handoff['id']}.\nOpen: {handoff['local_open_url']}\nCopy: {prompt_url}"
                assistant = insert_chat_message(
                    self.conn,
                    chat_id=chat_id,
                    role="assistant",
                    actor="@alexandria",
                    content=reply,
                    briefing_id=handoff.get("briefing_id"),
                    metadata={"action": "chatgpt.handoff.created", "handoff_id": handoff["id"]},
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
                result = self.schedule_handoff(parts[1].strip())
                if result.get("kind") == "approval_required":
                    approval = result["approval"]
                    reply = f"Approval required: {approval['id']}.\nApprove with /approve {approval['id']}."
                    assistant = insert_chat_message(
                        self.conn,
                        chat_id=chat_id,
                        role="assistant",
                        actor="@alexandria",
                        content=reply,
                        metadata={"action": "approval.required", "approval_id": approval["id"]},
                    )
                    self.conn.commit()
                    return {"user_message": user_message, "assistant_message": assistant, "chat": self.get_chat(chat_id)}
                run = result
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
                default_agent = chat.get("default_integration_role") or "micro"
                reply = f"daemon: ok\ncore: {'ok' if health['core_ok'] else 'down'}\nworkspace: {chat['workspace_id']}\nagent: @{default_agent}"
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
            elif content.startswith("/approve"):
                approval_id = content.removeprefix("/approve").strip()
                if approval_id:
                    decision = self.decide_approval(approval_id, "approved", actor="user")
                    if decision.get("run"):
                        run = decision["run"]
                        reply = f"Approved {approval_id}.\nRun {run['id']} started.\nRun {run['status']}."
                    else:
                        reply = f"Approved {approval_id}."
                else:
                    approvals = self.list_approvals(status="pending")["approvals"]
                    reply = "No pending approvals." if not approvals else "\n".join(f"{item['id']} {item['action_type']} handoff={item['request'].get('handoff_id')}" for item in approvals)
                assistant = insert_chat_message(self.conn, chat_id=chat_id, role="assistant", actor="@alexandria", content=reply)
            elif content.startswith("/tools"):
                tool_calls = rows_to_dicts(
                    self.conn.execute(
                        "SELECT * FROM tool_calls WHERE chat_id = ? ORDER BY created_at DESC LIMIT 10",
                        (chat_id,),
                    ).fetchall()
                )
                if not tool_calls:
                    reply = "No tool calls yet."
                else:
                    reply = "\n".join(
                        f"{item['id']} {item['status']} {item['tool_name']}"
                        for item in reversed(tool_calls)
                    )
                assistant = insert_chat_message(self.conn, chat_id=chat_id, role="assistant", actor="@alexandria", content=reply)
            elif content == "/mode" or content.startswith("/mode "):
                session_mode = content.removeprefix("/mode").strip()
                if not session_mode:
                    reply = f"Current mode: {chat.get('session_mode') or 'chat'}. Set with /mode chat|brief|build."
                else:
                    if session_mode not in SESSION_MODES:
                        raise ApiError(400, "usage: /mode chat|brief|build")
                    self.conn.execute("UPDATE chats SET session_mode = ?, updated_at = ? WHERE id = ?", (session_mode, utc_now(), chat_id))
                    append_event(self.conn, "chat.mode.changed", {"chat_id": chat_id, "session_mode": session_mode}, workspace_id=chat["workspace_id"])
                    append_audit(self.conn, "chat.mode.changed", {"chat_id": chat_id, "session_mode": session_mode})
                    reply = f"Mode set to {session_mode}."
                assistant = insert_chat_message(self.conn, chat_id=chat_id, role="assistant", actor="@alexandria", content=reply)
            elif content.startswith("/agent"):
                agent = content.removeprefix("/agent").strip().lstrip("@")
                if agent not in {"micro", "specialist", "reviewer"}:
                    raise ApiError(400, "usage: /agent @micro|@specialist|@reviewer")
                self.conn.execute("UPDATE chats SET default_integration_role = ?, updated_at = ? WHERE id = ?", (agent, utc_now(), chat_id))
                append_event(self.conn, "integration.selected", {"chat_id": chat_id, "role": agent}, workspace_id=chat["workspace_id"])
                append_audit(self.conn, "chat.agent.selected", {"chat_id": chat_id, "role": agent})
                reply = f"Default agent set to @{agent}."
                assistant = insert_chat_message(self.conn, chat_id=chat_id, role="assistant", actor="@alexandria", content=reply)
            elif content.startswith("/workspace"):
                workspace_id = content.removeprefix("/workspace").strip()
                if not workspace_id:
                    raise ApiError(400, "usage: /workspace <workspace_id>")
                workspace = self.get_workspace(workspace_id)
                now = utc_now()
                self.conn.execute("UPDATE chats SET workspace_id = ?, updated_at = ? WHERE id = ?", (workspace["id"], now, chat_id))
                self.state["default_workspace_id"] = workspace["id"]
                save_state(self.paths, self.state)
                append_event(self.conn, "workspace.selected", {"chat_id": chat_id, "workspace_id": workspace["id"]}, workspace_id=workspace["id"])
                append_audit(self.conn, "workspace.selected", {"chat_id": chat_id, "workspace_id": workspace["id"]})
                reply = f"Workspace set to {workspace['id']}."
                assistant = insert_chat_message(self.conn, chat_id=chat_id, role="assistant", actor="@alexandria", content=reply)
            elif content.startswith("@specialist"):
                task = content.removeprefix("@specialist").strip().strip('"')
                if not task:
                    raise ApiError(400, "usage: @specialist <task>")
                handoff = self._create_specialist_handoff(chat, chat_id, task)
                reply = (
                    f"Specialist handoff proposed: {handoff['id']}.\n"
                    f"Target: {handoff['target_integration_id']}\n"
                    f"Schedule with /schedule {handoff['id']}."
                )
                assistant = insert_chat_message(
                    self.conn,
                    chat_id=chat_id,
                    role="assistant",
                    actor="@alexandria",
                    content=reply,
                    briefing_id=handoff.get("briefing_id"),
                    metadata={"action": "chat.handoff.proposed", "handoff_id": handoff["id"]},
                )
            else:
                actor, prompt, role = self._route_chat_content(content, chat)
                if role == "specialist":
                    handoff = self._create_specialist_handoff(chat, chat_id, prompt)
                    reply = (
                        f"Specialist handoff proposed: {handoff['id']}.\n"
                        f"Target: {handoff['target_integration_id']}\n"
                        f"Schedule with /schedule {handoff['id']}."
                    )
                    assistant = insert_chat_message(
                        self.conn,
                        chat_id=chat_id,
                        role="assistant",
                        actor="@alexandria",
                        content=reply,
                        briefing_id=handoff.get("briefing_id"),
                        metadata={"action": "chat.handoff.proposed", "handoff_id": handoff["id"]},
                    )
                else:
                    integration = self._integration_for_role(role) or self._integration_for_role("micro")
                    briefing = self._compile_model_turn_briefing(chat, chat_id, prompt, actor, integration)
                    history = self._openai_messages(chat_id, prompt, briefing)
                    model_result = chat_with_micro_tools(
                        integration,
                        history,
                        tools=self._alexandria_tool_specs(),
                        execute_tool=lambda name, args: self._execute_alexandria_tool(chat, chat_id, name, args),
                    )
                    reply = model_result["content"]
                    tool_calls = model_result.get("tool_calls") or []
                    assistant = insert_chat_message(
                        self.conn,
                        chat_id=chat_id,
                        role="assistant",
                        actor=actor,
                        content=reply,
                        briefing_id=briefing["id"],
                        integration_id=integration["id"] if integration else None,
                        metadata={
                            "tool_call_ids": [record.get("tool_call_id") for record in tool_calls if record.get("tool_call_id")],
                            "tool_call_count": len(tool_calls),
                        },
                    )
                    append_event(
                        self.conn,
                        "chat.agent.reply",
                        {
                            "chat_id": chat_id,
                            "message_id": assistant["id"],
                            "actor": actor,
                            "briefing_id": briefing["id"],
                            "route_id": briefing.get("route_id"),
                            "tool_call_count": len(tool_calls),
                        },
                        workspace_id=chat["workspace_id"],
                    )
            self.conn.commit()
            return {"user_message": user_message, "assistant_message": assistant, "chat": self.get_chat(chat_id)}

    def stream_message(self, chat_id: str, body: dict) -> Any:  # generator
        """Stream a chat message through the model, yielding SSE events."""
        content = (body.get("content") or "").strip().lstrip("\ufeff")
        if not content:
            yield {"type": "done", "content": "", "error": "content is required"}
            return

        with self.lock:
            chat = row_to_dict(self.conn.execute("SELECT * FROM chats WHERE id = ?", (chat_id,)).fetchone())
            if not chat:
                yield {"type": "done", "content": "", "error": f"chat not found: {chat_id}"}
                return
            user_message = insert_chat_message(self.conn, chat_id=chat_id, role="user", actor="user", content=content)
            append_event(self.conn, "chat.message.sent", {"chat_id": chat_id, "message_id": user_message["id"]}, workspace_id=chat["workspace_id"])
            append_audit(self.conn, "chat.message.sent", {"chat_id": chat_id, "message_id": user_message["id"]}, actor="user")
            self.conn.commit()

        # Route: only plain chat and mentions get streamed; slash commands go through post_message
        actor, prompt, role = self._route_chat_content(content, chat)
        if role == "specialist":
            with self.lock:
                handoff = self._create_specialist_handoff(chat, chat_id, prompt)
                self.conn.commit()
            yield {"type": "done", "content": f"Specialist handoff proposed: {handoff['id']}. Schedule with /schedule {handoff['id']}.", "tool_calls": []}
            return

        integration = self._integration_for_role(role) or self._integration_for_role("micro")
        briefing = self._compile_model_turn_briefing(chat, chat_id, prompt, actor, integration)
        history = self._openai_messages(chat_id, prompt, briefing)

        import time as _time_module
        start_ts = _time_module.time()
        full_text = ""
        tool_calls = []

        for event in stream_chat_with_micro_tools(
            integration,
            history,
            tools=self._alexandria_tool_specs(),
            execute_tool=lambda name, args: self._execute_alexandria_tool(chat, chat_id, name, args),
        ):
            if event["type"] == "chunk":
                full_text += event["text"]
            elif event["type"] == "tool_call":
                pass
            elif event["type"] == "tool_result":
                tool_calls.append(event)
            elif event["type"] == "done":
                full_text = event.get("content", full_text)
                if event.get("tool_calls"):
                    tool_calls = event["tool_calls"]
            yield event

        elapsed_ms = int((_time_module.time() - start_ts) * 1000)

        with self.lock:
            assistant = insert_chat_message(
                self.conn,
                chat_id=chat_id,
                role="assistant",
                actor=actor,
                content=full_text,
                briefing_id=briefing["id"],
                integration_id=integration["id"] if integration else None,
                metadata={
                    "tool_call_ids": [tc.get("tool_call_id") or tc.get("call_id") for tc in tool_calls if tc.get("tool_call_id") or tc.get("call_id")],
                    "tool_call_count": len(tool_calls),
                    "elapsed_ms": elapsed_ms,
                },
            )
            append_event(
                self.conn,
                "chat.agent.reply",
                {
                    "chat_id": chat_id,
                    "message_id": assistant["id"],
                    "actor": actor,
                    "briefing_id": briefing["id"],
                    "route_id": briefing.get("route_id"),
                    "tool_call_count": len(tool_calls),
                    "elapsed_ms": elapsed_ms,
                },
                workspace_id=chat["workspace_id"],
            )
            self.conn.commit()

        yield {"type": "done", "content": full_text, "tool_calls": tool_calls, "message_id": assistant["id"], "briefing_id": briefing["id"], "route_id": briefing.get("route_id"), "elapsed_ms": elapsed_ms}

    def _route_chat_content(self, content: str, chat: dict) -> tuple[str, str, str]:
        if content.startswith("@micro"):
            return "@micro", content.removeprefix("@micro").strip(), "micro"
        if content.startswith("@reviewer"):
            return "@reviewer", content.removeprefix("@reviewer").strip(), "reviewer"
        if content.startswith("@alexandria"):
            return "@alexandria", content.removeprefix("@alexandria").strip(), "micro"
        role = chat.get("default_integration_role") or "micro"
        actor = f"@{role}" if role in {"micro", "specialist", "reviewer"} else "@alexandria"
        return actor, content, role

    def _compile_model_turn_briefing(self, chat: dict, chat_id: str, prompt: str, actor: str, integration: dict | None) -> dict:
        task = prompt or chat["title"]
        briefing = self.compile_briefing(
            {
                "chat_id": chat_id,
                "workspace_id": chat["workspace_id"],
                "task": task,
                "target_integration_id": integration["id"] if integration else None,
            }
        )
        append_event(
            self.conn,
            "packet.attached",
            {"chat_id": chat_id, "briefing_id": briefing["id"], "route_id": briefing.get("route_id"), "actor": actor},
            workspace_id=chat["workspace_id"],
        )
        append_audit(
            self.conn,
            "chat.packet.attached",
            {"chat_id": chat_id, "briefing_id": briefing["id"], "route_id": briefing.get("route_id"), "actor": actor},
        )
        return briefing

    def _openai_messages(self, chat_id: str, prompt: str, briefing: dict | None = None) -> list[dict[str, str]]:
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
        if briefing:
            messages.append(
                {
                    "role": "system",
                    "content": (
                        "Alexandria packet briefing for this turn follows. Use admitted context for project-memory "
                        "claims, treat supporting context as orientation, and do not use rejected context as facts.\n\n"
                        f"briefing_id: {briefing['id']}\n"
                        f"route_id: {briefing.get('route_id')}\n\n"
                        f"{briefing.get('agent_markdown', '')}"
                    ),
                }
            )
        ordered = list(reversed(rows))
        for row in ordered:
            role = "assistant" if row["role"] != "user" else "user"
            messages.append({"role": role, "content": row["content"]})
        if not ordered or ordered[-1]["content"] != prompt:
            messages.append({"role": "user", "content": prompt})
        return messages

    def _alexandria_tool_specs(self) -> list[dict[str, Any]]:
        return [
            {
                "name": "alexandria_status",
                "description": "Check Alexandria core health and memory count.",
                "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
            },
            {
                "name": "alexandria_search_memories",
                "description": "Search Alexandria durable memory by query. Use this for targeted memory lookup.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "limit": {"type": "integer", "minimum": 1, "maximum": 25},
                        "include_text": {"type": "boolean"},
                    },
                    "required": ["query"],
                    "additionalProperties": False,
                },
            },
            {
                "name": "alexandria_list_memories",
                "description": "List recent Alexandria memories by metadata, optionally including text.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "limit": {"type": "integer", "minimum": 1, "maximum": 25},
                        "offset": {"type": "integer", "minimum": 0},
                        "include_text": {"type": "boolean"},
                    },
                    "additionalProperties": False,
                },
            },
            {
                "name": "alexandria_pick_memories",
                "description": "Build an Alexandria context packet for a task using helper-lazy or D-ACCA routing.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "strategy": {"type": "string", "enum": ["helper-lazy", "d-acca"]},
                        "top_k": {"type": "integer", "minimum": 1, "maximum": 10},
                        "include_proof": {"type": "boolean"},
                    },
                    "required": ["query"],
                    "additionalProperties": False,
                },
            },
            {
                "name": "alexandria_get_proof",
                "description": "Fetch route proof metadata for a prior Alexandria route_id.",
                "parameters": {
                    "type": "object",
                    "properties": {"route_id": {"type": "string"}},
                    "required": ["route_id"],
                    "additionalProperties": False,
                },
            },
            {
                "name": "alexandria_compile_briefing",
                "description": "Compile an Alexandria briefing for a task and return the briefing id, route id, and agent markdown.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "task": {"type": "string"},
                        "audience": {"type": "string", "enum": ["local_agent"]},
                    },
                    "required": ["task"],
                    "additionalProperties": False,
                },
            },
            {
                "name": "alexandria_get_briefing",
                "description": "Fetch a previously compiled Alexandria briefing by briefing_id.",
                "parameters": {
                    "type": "object",
                    "properties": {"briefing_id": {"type": "string"}},
                    "required": ["briefing_id"],
                    "additionalProperties": False,
                },
            },
            {
                "name": "alexandria_list_workspaces",
                "description": "List configured Alexandria workspaces.",
                "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
            },
            {
                "name": "alexandria_list_integrations",
                "description": "List configured Alexandria model and specialist integrations.",
                "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
            },
            {
                "name": "alexandria_list_runs",
                "description": "List recent Alexandria specialist runs and their statuses.",
                "parameters": {
                    "type": "object",
                    "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 25}},
                    "additionalProperties": False,
                },
            },
            {
                "name": "alexandria_list_handoffs",
                "description": "List recent Alexandria handoffs and their statuses.",
                "parameters": {
                    "type": "object",
                    "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 25}},
                    "additionalProperties": False,
                },
            },
            {
                "name": "alexandria_list_approvals",
                "description": "List Alexandria approval requests, optionally filtered by status.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "status": {"type": "string", "enum": ["pending", "approved", "rejected"]},
                        "limit": {"type": "integer", "minimum": 1, "maximum": 25},
                    },
                    "additionalProperties": False,
                },
            },
        ]

    def _execute_alexandria_tool(self, chat: dict, chat_id: str, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        args = arguments if isinstance(arguments, dict) else {}
        tool_call_id = next_id(self.conn, "tool_calls", "tool")
        now = utc_now()
        self.conn.execute(
            """
            INSERT INTO tool_calls(id, chat_id, run_id, tool_name, request_json, status, result_json, created_at)
            VALUES (?, ?, ?, ?, ?, 'started', ?, ?)
            """,
            (tool_call_id, chat_id, "", name, compact_json(args), compact_json({}), now),
        )
        append_event(
            self.conn,
            "tool.call",
            {"chat_id": chat_id, "tool_call_id": tool_call_id, "tool_name": name},
            workspace_id=chat["workspace_id"],
        )
        try:
            result = self._run_alexandria_tool(chat, chat_id, name, args)
            status = "completed"
        except Exception as exc:  # noqa: BLE001 - tool failures are returned to the model and persisted
            result = {"ok": False, "error": str(exc)}
            status = "failed"
        result = result if isinstance(result, dict) else {"value": result}
        completed_at = utc_now()
        self.conn.execute(
            "UPDATE tool_calls SET status = ?, result_json = ?, completed_at = ? WHERE id = ?",
            (status, compact_json(result), completed_at, tool_call_id),
        )
        event_type = "tool.result" if status == "completed" else "tool.failed"
        append_event(
            self.conn,
            event_type,
            {
                "chat_id": chat_id,
                "tool_call_id": tool_call_id,
                "tool_name": name,
                "status": status,
                "summary": self._tool_result_summary(name, result),
            },
            workspace_id=chat["workspace_id"],
        )
        append_audit(
            self.conn,
            event_type,
            {"chat_id": chat_id, "tool_call_id": tool_call_id, "tool_name": name, "status": status},
        )
        return {"tool_call_id": tool_call_id, "status": status, **result}

    def _run_alexandria_tool(self, chat: dict, chat_id: str, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name == "alexandria_status":
            return self.core.health()
        if name == "alexandria_search_memories":
            query = str(args.get("query") or "").strip()
            if not query:
                raise ApiError(400, "alexandria_search_memories requires query")
            return self.core.search(
                query,
                limit=self._bounded_int(args.get("limit"), default=5, minimum=1, maximum=25),
                include_text=self._truthy(args.get("include_text")),
            )
        if name == "alexandria_list_memories":
            return self.core.memories(
                limit=self._bounded_int(args.get("limit"), default=10, minimum=1, maximum=25),
                offset=self._bounded_int(args.get("offset"), default=0, minimum=0, maximum=10_000),
                include_text=self._truthy(args.get("include_text")),
            )
        if name == "alexandria_pick_memories":
            query = str(args.get("query") or "").strip()
            if not query:
                raise ApiError(400, "alexandria_pick_memories requires query")
            strategy = args.get("strategy") or "helper-lazy"
            if strategy not in {"helper-lazy", "d-acca"}:
                raise ApiError(400, "strategy must be helper-lazy or d-acca")
            packet = self.core.packet(query, strategy=strategy, audience=chat.get("audience") or "local_agent")
            return {
                "route_id": packet_route_id(packet),
                "selected_ids": packet.get("selected_ids") or packet.get("route_summary", {}).get("selected_ids") or [],
                "decision": packet.get("decision") or packet.get("route_summary", {}).get("decision"),
                "model_visible_packet": packet.get("model_visible_packet") or packet.get("packet") or {},
                "route_summary": packet.get("route_summary") or {},
            }
        if name == "alexandria_get_proof":
            route_id = str(args.get("route_id") or "").strip()
            if not route_id:
                raise ApiError(400, "alexandria_get_proof requires route_id")
            return self.get_proof(route_id)
        if name == "alexandria_compile_briefing":
            task = str(args.get("task") or "").strip()
            if not task:
                raise ApiError(400, "alexandria_compile_briefing requires task")
            briefing = self.compile_briefing(
                {
                    "chat_id": chat_id,
                    "workspace_id": chat.get("workspace_id") or "workspace_default",
                    "task": task,
                    "audience": args.get("audience") or chat.get("audience") or "local_agent",
                }
            )
            return {
                "briefing_id": briefing["id"],
                "route_id": briefing.get("route_id"),
                "agent_markdown": briefing.get("agent_markdown"),
                "briefing": briefing.get("briefing"),
            }
        if name == "alexandria_get_briefing":
            briefing_id = str(args.get("briefing_id") or "").strip()
            if not briefing_id:
                raise ApiError(400, "alexandria_get_briefing requires briefing_id")
            return self.get_briefing(briefing_id)
        if name == "alexandria_list_workspaces":
            return {"workspaces": rows_to_dicts(self.conn.execute("SELECT * FROM workspaces ORDER BY name").fetchall())}
        if name == "alexandria_list_integrations":
            return {"integrations": rows_to_dicts(self.conn.execute("SELECT * FROM integrations ORDER BY role, id").fetchall())}
        if name == "alexandria_list_runs":
            limit = self._bounded_int(args.get("limit"), default=10, minimum=1, maximum=25)
            return {"runs": rows_to_dicts(self.conn.execute("SELECT * FROM runs ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall())}
        if name == "alexandria_list_handoffs":
            limit = self._bounded_int(args.get("limit"), default=10, minimum=1, maximum=25)
            return {"handoffs": rows_to_dicts(self.conn.execute("SELECT * FROM handoffs ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall())}
        if name == "alexandria_list_approvals":
            limit = self._bounded_int(args.get("limit"), default=10, minimum=1, maximum=25)
            status = str(args.get("status") or "").strip()
            if status:
                return {
                    "approvals": rows_to_dicts(
                        self.conn.execute(
                            "SELECT * FROM approvals WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                            (status, limit),
                        ).fetchall()
                    )
                }
            return {"approvals": rows_to_dicts(self.conn.execute("SELECT * FROM approvals ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall())}
        raise ApiError(400, f"unsupported Alexandria tool: {name}")

    def _tool_result_summary(self, name: str, result: dict[str, Any]) -> dict[str, Any]:
        if name == "alexandria_status":
            return {"ok": result.get("ok"), "memory_count": result.get("memory_count")}
        if name in {"alexandria_search_memories", "alexandria_list_memories"}:
            items = result.get("items") or result.get("memories") or []
            return {"count": result.get("count") or len(items), "ids": [item.get("id") for item in items[:5] if isinstance(item, dict)]}
        if name == "alexandria_pick_memories":
            return {"route_id": result.get("route_id"), "selected_ids": result.get("selected_ids"), "decision": result.get("decision")}
        if name == "alexandria_get_proof":
            return {"route_id": result.get("route_id"), "decision": result.get("decision") or result.get("route_proof", {}).get("decision")}
        if name in {"alexandria_compile_briefing", "alexandria_get_briefing"}:
            return {"briefing_id": result.get("briefing_id") or result.get("id"), "route_id": result.get("route_id")}
        if name == "alexandria_list_workspaces":
            return {"count": len(result.get("workspaces") or [])}
        if name == "alexandria_list_integrations":
            return {"count": len(result.get("integrations") or [])}
        if name == "alexandria_list_runs":
            return {"count": len(result.get("runs") or [])}
        if name == "alexandria_list_handoffs":
            return {"count": len(result.get("handoffs") or [])}
        if name == "alexandria_list_approvals":
            return {"count": len(result.get("approvals") or [])}
        return {"ok": result.get("ok", True)}

    @staticmethod
    def _bounded_int(value: Any, *, default: int, minimum: int, maximum: int) -> int:
        try:
            number = int(value)
        except (TypeError, ValueError):
            number = default
        return max(minimum, min(maximum, number))

    @staticmethod
    def _truthy(value: Any) -> bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.strip().lower() in {"1", "true", "yes", "on"}
        return bool(value)

    def _create_specialist_handoff(self, chat: dict, chat_id: str, task: str) -> dict:
        integration = self._integration_for_role("specialist")
        if not integration:
            raise ApiError(404, "no active specialist integration is configured")
        handoff = self.create_handoff(
            {
                "chat_id": chat_id,
                "workspace_id": chat["workspace_id"],
                "target": integration["id"],
                "task": task,
                "briefing_id": latest_briefing_id_for_chat(self.conn, chat_id),
            }
        )
        append_event(
            self.conn,
            "chat.handoff.proposed",
            {"chat_id": chat_id, "handoff_id": handoff["id"], "target": handoff["target_integration_id"]},
            handoff_id=handoff["id"],
            workspace_id=chat["workspace_id"],
        )
        return handoff

    def _message_handoff(self, chat: dict, chat_id: str, content: str) -> dict:
        tail = content.removeprefix("/handoff").strip()
        if not tail:
            raise ApiError(400, "usage: /handoff local|@specialist|<integration_id> <task>")
        if tail.startswith("@specialist"):
            integration = self._integration_for_role("specialist")
            if not integration:
                raise ApiError(404, "no active specialist integration is configured")
            target = integration["id"]
            task = tail.removeprefix("@specialist").strip()
        elif tail.startswith("local"):
            target = "local_command"
            task = tail.removeprefix("local").strip()
        elif tail.startswith("@"):
            role, _, rest = tail.partition(" ")
            integration = self._integration_for_role(role.lstrip("@"))
            if not integration:
                raise ApiError(404, f"no active integration is configured for {role}")
            target = integration["id"]
            task = rest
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
        quality_metadata = quality_metadata_from_body(body, source=body.get("quality_source") or "request")
        briefing_id = next_id(self.conn, "briefings", "brf")
        packet_response = self.core.packet(task, strategy=strategy, audience=audience)
        briefing, markdown = render_briefing(
            briefing_id=briefing_id,
            task=task,
            audience=audience,
            strategy=strategy,
            packet_response=packet_response,
            quality_metadata=quality_metadata,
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
        append_audit(self.conn, "briefing.compiled", {"briefing_id": briefing_id, "route_id": route_id, "workspace_id": workspace_id})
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

    def assess_briefing(self, body: dict) -> dict:
        briefing_id = body.get("briefing_id")
        route_id = body.get("route_id")
        briefing = self.get_briefing(briefing_id) if briefing_id else None
        if not route_id and briefing:
            route_id = briefing.get("route_id")
        reasons: list[str] = []
        admitted_count = 0
        rejected_count = 0
        quality = None
        tiers_active: list[str] = []
        corpus_size = None
        if briefing:
            briefing_json = briefing.get("briefing") or {}
            sections = briefing_json.get("sections") or {}
            admitted_count = len((sections.get("admitted") or {}).get("items") or [])
            rejected_count = len((sections.get("rejected") or {}).get("items") or [])
            quality_info = briefing_json.get("quality") or (briefing.get("render_policy") or {}).get("quality") or {}
            quality = quality_info.get("effective_quality") or quality_info.get("requested_quality")
            packet = (briefing_json.get("packet_response") or {}).get("packet") or {}
            tiers_active = packet.get("tiers_active") or (briefing_json.get("packet_response") or {}).get("tiers_active") or []
            corpus_size = packet.get("corpus_size") or (briefing_json.get("packet_response") or {}).get("corpus_size")
        else:
            reasons.append("assessment_limited_by_missing_briefing")
        if admitted_count == 0:
            reasons.append("no_admitted_evidence")
        if quality is not None and quality < 0.5:
            reasons.append("low_quality_briefing")
        if not tiers_active:
            reasons.append("assessment_limited_by_core_contract")
        complete = admitted_count > 0 and "low_quality_briefing" not in reasons
        recommend_quality = 0.7 if not complete else quality
        return {
            "route_id": route_id,
            "briefing_id": briefing_id,
            "complete": complete,
            "recommend_quality": recommend_quality,
            "reason_codes": reasons,
            "candidate_pool_size": admitted_count + rejected_count,
            "admitted_count": admitted_count,
            "rejected_count": rejected_count,
            "overflowed_count": 0,
            "masked_count": 0,
            "tiers_active": tiers_active,
            "tiers_available": tiers_active,
            "corpus_size": corpus_size,
            "confidence": "limited" if "assessment_limited_by_core_contract" in reasons else "medium",
        }

    def record_feedback(self, body: dict) -> dict:
        rating = str(body.get("rating") or "").strip().lower()
        if rating not in {"useful", "wrong", "skip"}:
            raise ApiError(400, "rating must be useful, wrong, or skip")
        briefing_id = body.get("briefing_id")
        route_id = body.get("route_id")
        briefing = self.get_briefing(briefing_id) if briefing_id else None
        if not route_id and briefing:
            route_id = briefing.get("route_id")
        if not route_id and not briefing_id:
            raise ApiError(400, "route_id or briefing_id is required")
        quality = parse_optional_quality(body.get("quality")) if body.get("quality") is not None else None
        if quality is None and briefing:
            quality_info = (briefing.get("briefing") or {}).get("quality") or (briefing.get("render_policy") or {}).get("quality") or {}
            quality = quality_info.get("effective_quality") or quality_info.get("requested_quality")
        accepted = rating != "skip"
        reason = "accepted"
        if rating == "skip":
            reason = "skipped"
        elif rating == "wrong" and quality is not None and quality < WRONG_FEEDBACK_MIN_QUALITY:
            accepted = False
            reason = f"wrong_feedback_ignored_below_quality_{WRONG_FEEDBACK_MIN_QUALITY}"
        feedback_id = next_id(self.conn, "feedback_events", "fbk")
        workspace_id = body.get("workspace_id") or (briefing or {}).get("workspace_id")
        chat_id = body.get("chat_id")
        now = utc_now()
        self.conn.execute(
            """
            INSERT INTO feedback_events(
              id, chat_id, briefing_id, route_id, workspace_id, rating, quality,
              accepted, reason, note, tags_json, expected_ids_json, actor, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                feedback_id,
                chat_id,
                briefing_id,
                route_id,
                workspace_id,
                rating,
                quality,
                1 if accepted else 0,
                reason,
                body.get("note"),
                compact_json(body.get("tags") or []),
                compact_json(body.get("expected_ids") or []),
                body.get("actor") or "user",
                now,
            ),
        )
        append_event(
            self.conn,
            "feedback.recorded",
            {"feedback_id": feedback_id, "briefing_id": briefing_id, "route_id": route_id, "rating": rating, "accepted": accepted, "reason": reason},
            workspace_id=workspace_id,
        )
        append_audit(
            self.conn,
            "feedback.recorded",
            {"feedback_id": feedback_id, "briefing_id": briefing_id, "route_id": route_id, "rating": rating, "accepted": accepted, "reason": reason},
            actor=body.get("actor") or "user",
        )
        self.conn.commit()
        return row_to_dict(self.conn.execute("SELECT * FROM feedback_events WHERE id = ?", (feedback_id,)).fetchone())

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
        quality_floor_applied = False
        requested_quality = parse_optional_quality(body.get("quality")) if body.get("quality") is not None else None
        is_execution_handoff = integration.get("role") == "specialist" or integration.get("kind") in {"local_command", "opencode_go", "codex_go", "pi", "codex"}
        if not briefing:
            compile_body = {"workspace_id": workspace_id, "task": task, "target_integration_id": target}
            if is_execution_handoff:
                effective_quality = requested_quality if requested_quality is not None else HANDOFF_QUALITY_FLOOR
                if effective_quality < HANDOFF_QUALITY_FLOOR:
                    effective_quality = HANDOFF_QUALITY_FLOOR
                quality_floor_applied = requested_quality is None or effective_quality != requested_quality
                compile_body["quality"] = effective_quality
                compile_body["quality_source"] = "handoff_floor" if quality_floor_applied else "handoff_request"
            elif requested_quality is not None:
                compile_body["quality"] = requested_quality
            briefing = self.compile_briefing(compile_body)
            briefing_id = briefing["id"]
        elif is_execution_handoff:
            current_quality = briefing_effective_quality(briefing)
            if current_quality is not None and current_quality < HANDOFF_QUALITY_FLOOR:
                briefing = self.compile_briefing(
                    {
                        "workspace_id": workspace_id,
                        "task": task,
                        "target_integration_id": target,
                        "quality": HANDOFF_QUALITY_FLOOR,
                        "quality_source": "handoff_floor",
                    }
                )
                briefing_id = briefing["id"]
                quality_floor_applied = True
        handoff_id = next_id(self.conn, "handoffs", "hnd")
        handoff_markdown = build_handoff_markdown(handoff_id, task, briefing, integration)
        now = utc_now()
        requested_tier = body.get("requested_tier") or integration.get("default_tier") or "dev_agent"
        metadata = {
            "context_quality_floor": HANDOFF_QUALITY_FLOOR,
            "context_quality_floor_applied": quality_floor_applied,
            "requested_quality": requested_quality,
            "briefing_quality": (briefing.get("render_policy") or {}).get("quality") or (briefing.get("briefing") or {}).get("quality") or {},
        }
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
                compact_json(metadata),
                now,
            ),
        )
        append_event(self.conn, "handoff.created", {"handoff_id": handoff_id, "target": target}, handoff_id=handoff_id, workspace_id=workspace_id)
        append_audit(self.conn, "handoff.created", {"handoff_id": handoff_id, "target": target, "workspace_id": workspace_id})
        self.conn.commit()
        return row_to_dict(self.conn.execute("SELECT * FROM handoffs WHERE id = ?", (handoff_id,)).fetchone())

    def get_handoff(self, handoff_id: str) -> dict:
        handoff = row_to_dict(self.conn.execute("SELECT * FROM handoffs WHERE id = ?", (handoff_id,)).fetchone())
        if not handoff:
            raise ApiError(404, f"handoff not found: {handoff_id}")
        return handoff

    def reject_handoff(self, handoff_id: str, reason: str | None = None) -> dict:
        handoff = self.get_handoff(handoff_id)
        now = utc_now()
        self.conn.execute("UPDATE handoffs SET status = 'rejected', completed_at = ? WHERE id = ?", (now, handoff_id))
        append_event(
            self.conn,
            "handoff.rejected",
            {"handoff_id": handoff_id, "reason": reason or "user_rejected"},
            handoff_id=handoff_id,
            workspace_id=handoff["workspace_id"],
        )
        append_audit(self.conn, "handoff.rejected", {"handoff_id": handoff_id, "reason": reason or "user_rejected"})
        self.conn.commit()
        return self.get_handoff(handoff_id)

    def create_chatgpt_handoff(self, body: dict) -> dict:
        workspace_id = body.get("workspace_id") or self.state.get("default_workspace_id") or "workspace_default"
        task = body.get("task")
        if not task:
            raise ApiError(400, "task is required")
        chat_id = body.get("chat_id")
        briefing_id = body.get("briefing_id")
        if not briefing_id and chat_id:
            briefing_id = latest_briefing_id_for_chat(self.conn, chat_id)
        briefing = self.get_briefing(briefing_id) if briefing_id else None
        if not briefing:
            briefing = self.compile_briefing({"workspace_id": workspace_id, "task": task})
            briefing_id = briefing["id"]
        route_id = briefing.get("route_id")
        try:
            proof = self.get_proof(route_id) if route_id else {}
        except Exception as exc:  # noqa: BLE001 - prompt remains useful with a degraded proof lookup
            proof = {"route_id": route_id, "error": str(exc)}
        prompt_text = render_chatgpt_prompt(task, briefing, proof)
        handoff_id = next_id(self.conn, "chatgpt_handoffs", "cgpt")
        base_url = (body.get("base_url") or daemon_url()).rstrip("/")
        local_open_url = f"{base_url}/api/handoffs/chatgpt/{handoff_id}/open"
        chatgpt_url = "https://chatgpt.com/"
        prompt_sha256 = hashlib.sha256(prompt_text.encode("utf-8")).hexdigest()
        now = utc_now()
        self.conn.execute(
            """
            INSERT INTO chatgpt_handoffs(
              id, chat_id, workspace_id, briefing_id, route_id, title, prompt_text,
              prompt_sha256, chatgpt_url, local_open_url, metadata_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                handoff_id,
                chat_id,
                workspace_id,
                briefing_id,
                route_id,
                body.get("title") or task[:80],
                prompt_text,
                prompt_sha256,
                chatgpt_url,
                local_open_url,
                compact_json({"warning": "Prompt may include local/private Alexandria context. Review before pasting into external AI."}),
                now,
            ),
        )
        prompt_dir = self.paths.artifacts_dir / "chatgpt" / handoff_id
        prompt_dir.mkdir(parents=True, exist_ok=True)
        prompt_path = prompt_dir / "prompt.txt"
        prompt_path.write_text(prompt_text, encoding="utf-8")
        artifact_id = next_id(self.conn, "artifacts", "art")
        self.conn.execute(
            """
            INSERT INTO artifacts(id, run_id, kind, path, metadata_json, created_at)
            VALUES (?, NULL, 'chatgpt_prompt', ?, ?, ?)
            """,
            (artifact_id, str(prompt_path), compact_json({"chatgpt_handoff_id": handoff_id}), now),
        )
        append_event(
            self.conn,
            "chatgpt.handoff.created",
            {"handoff_id": handoff_id, "briefing_id": briefing_id, "artifact_id": artifact_id},
            workspace_id=workspace_id,
        )
        append_event(self.conn, "artifact.created", {"artifact_id": artifact_id, "kind": "chatgpt_prompt"}, workspace_id=workspace_id)
        append_audit(self.conn, "chatgpt.handoff.created", {"handoff_id": handoff_id, "briefing_id": briefing_id, "artifact_id": artifact_id})
        self.conn.commit()
        return self.get_chatgpt_handoff(handoff_id)

    def get_chatgpt_handoff(self, handoff_id: str) -> dict:
        handoff = row_to_dict(self.conn.execute("SELECT * FROM chatgpt_handoffs WHERE id = ?", (handoff_id,)).fetchone())
        if not handoff:
            raise ApiError(404, f"ChatGPT handoff not found: {handoff_id}")
        artifact = row_to_dict(
            self.conn.execute(
                "SELECT * FROM artifacts WHERE kind = 'chatgpt_prompt' AND metadata_json LIKE ? ORDER BY created_at DESC LIMIT 1",
                (f"%{handoff_id}%",),
            ).fetchone()
        )
        if artifact:
            handoff["artifact"] = artifact
        return handoff

    def mark_chatgpt_handoff_opened(self, handoff_id: str, event_type: str) -> dict:
        handoff = self.get_chatgpt_handoff(handoff_id)
        now = utc_now()
        if event_type == "chatgpt.handoff.opened":
            self.conn.execute("UPDATE chatgpt_handoffs SET opened_at = ? WHERE id = ?", (now, handoff_id))
        append_event(self.conn, event_type, {"handoff_id": handoff_id}, workspace_id=handoff["workspace_id"])
        append_audit(self.conn, event_type, {"handoff_id": handoff_id})
        self.conn.commit()
        return self.get_chatgpt_handoff(handoff_id)

    def chatgpt_open_page(self, handoff_id: str) -> str:
        handoff = self.mark_chatgpt_handoff_opened(handoff_id, "chatgpt.handoff.opened")
        prompt = html.escape(handoff["prompt_text"])
        title = html.escape(handoff["title"])
        chatgpt_url = html.escape(handoff.get("chatgpt_url") or "https://chatgpt.com/")
        briefing_id = html.escape(handoff.get("briefing_id") or "")
        route_id = html.escape(handoff.get("route_id") or "")
        guide_url = "/api/setup/chatgpt-mcp-guide"
        return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>
body {{ font-family: ui-sans-serif, system-ui, sans-serif; margin: 32px; line-height: 1.4; }}
textarea {{ width: 100%; min-height: 420px; font-family: ui-monospace, Consolas, monospace; }}
button, a.button {{ display: inline-block; margin: 8px 8px 8px 0; padding: 8px 12px; border: 1px solid #222; background: #fff; color: #111; text-decoration: none; cursor: pointer; }}
.warning {{ border-left: 4px solid #a66a00; padding-left: 12px; color: #5c3b00; }}
</style>
</head>
<body>
<h1>{title}</h1>
<p>Briefing: {briefing_id} Route: {route_id}</p>
<p class="warning">Review this prompt before pasting it into external AI. It may include local/private context admitted by Alexandria.</p>
<a class="button" href="{chatgpt_url}" target="_blank" rel="noreferrer">Open ChatGPT</a>
<button onclick="navigator.clipboard.writeText(document.getElementById('prompt').value)">Copy prompt</button>
<a class="button" href="{guide_url}">MCP setup guide</a>
<textarea id="prompt" spellcheck="false">{prompt}</textarea>
</body>
</html>"""

    def setup_chatgpt_mcp_guide(self) -> dict:
        health = self.health()
        public_url = self.state.get("public_url") or ""
        mcp_url = self.state.get("mcp_url") or "http://127.0.0.1:8790/mcp"
        markdown = "\n".join(
            [
                "# Alexandria ChatGPT MCP Setup Guide",
                "",
                "## Check local Alexandria",
                f"- Harness: {'ok' if health.get('ok') else 'down'} ({daemon_url()})",
                f"- Core: {'ok' if health.get('core_ok') else 'down'} ({self.core.base_url})",
                f"- Local MCP bridge: {mcp_url}",
                f"- Public/tunnel URL: {public_url or 'not configured'}",
                "",
                "## Choose exposure mode",
                "- Copy-only handoff: use `alexandria chatgpt handoff` and paste manually.",
                "- Local dogfood tunnel: expose the MCP bridge through a private HTTPS tunnel.",
                "- Production HTTPS: use OAuth and a hosted endpoint before sharing outside this machine.",
                "",
                "## Configure ChatGPT App / MCP",
                "- Add a remote MCP server URL that ChatGPT can reach; localhost is not reachable from ChatGPT web.",
                "- Start with read-only Alexandria tools: health, packet/briefing, proof, and search.",
                "- Keep memory import/forget disabled until explicitly enabled.",
                "",
                "## Verification prompts",
                "- Search Alexandria for current project state.",
                "- Build a briefing for this task.",
                "- Show the route proof summary.",
                "",
                "## Troubleshooting",
                "- If ChatGPT cannot connect, verify the tunnel/public URL and auth callback.",
                "- If a briefing export is refused, keep using copy-only handoffs until audience filtering is configured.",
                "- Never expose raw local secrets in tool JSON or prompt artifacts.",
            ]
        )
        return {"markdown": markdown, "health": health, "mcp_url": mcp_url, "public_url": public_url}

    def schedule_handoff(self, handoff_id: str, approval_id: str | None = None) -> dict:
        with self.lock:
            handoff = self.get_handoff(handoff_id)
            integration = row_to_dict(
                self.conn.execute("SELECT * FROM integrations WHERE id = ?", (handoff["target_integration_id"],)).fetchone()
            )
            if not integration:
                raise ApiError(404, f"integration not found: {handoff['target_integration_id']}")
            weekly_budget = integration.get("weekly_budget")
            runs_this_week = integration.get("runs_this_week") or 0
            if weekly_budget is not None and runs_this_week >= weekly_budget:
                self.emit_event("handoff.rejected", {"handoff_id": handoff_id, "reason": "weekly_budget_exhausted"}, handoff_id=handoff_id, workspace_id=handoff["workspace_id"])
                append_audit(self.conn, "handoff.rejected", {"handoff_id": handoff_id, "reason": "weekly_budget_exhausted"})
                self.conn.commit()
                raise ApiError(403, f"integration budget exhausted: {integration['id']}")
            briefing = self.get_briefing(handoff["briefing_id"]) if handoff.get("briefing_id") else None
            process_spec = integration.get("process_spec") or {}
            if process_spec.get("approval_required") and not self._has_schedule_approval(handoff_id, approval_id):
                approval = self._request_schedule_approval(handoff, integration, process_spec)
                return {"kind": "approval_required", "approval": approval, "handoff": self.get_handoff(handoff_id)}
            if integration["kind"] not in {"local_command", "opencode_go", "codex_go", "pi", "codex"}:
                raise ApiError(400, f"integration kind cannot be scheduled: {integration['kind']}")
            now = utc_now()
            self.conn.execute("UPDATE handoffs SET status = 'scheduled', scheduled_at = ? WHERE id = ?", (now, handoff_id))
            self.emit_event("handoff.scheduled", {"handoff_id": handoff_id}, handoff_id=handoff_id, workspace_id=handoff["workspace_id"])
            append_audit(self.conn, "handoff.scheduled", {"handoff_id": handoff_id, "integration_id": integration["id"]})
            self.conn.commit()
        run = schedule_local_run(
            self.conn,
            self.paths,
            handoff,
            integration,
            briefing,
            registry=self.process_registry,
            emit_event=self.emit_event,
            db_lock=self.lock,
            wait=not bool(process_spec.get("async_run")),
        )
        with self.lock:
            self.conn.execute("UPDATE integrations SET runs_this_week = COALESCE(runs_this_week, 0) + 1, updated_at = ? WHERE id = ?", (utc_now(), integration["id"]))
            self.conn.commit()
        return run

    def _has_schedule_approval(self, handoff_id: str, approval_id: str | None = None) -> bool:
        if approval_id:
            row = self.conn.execute(
                """
                SELECT * FROM approvals
                WHERE id = ? AND status = 'approved'
                """,
                (approval_id,),
            ).fetchone()
            approval = row_to_dict(row)
            return bool(approval and (approval.get("request") or {}).get("handoff_id") == handoff_id)
        row = self.conn.execute(
            """
            SELECT * FROM approvals
            WHERE action_type = 'schedule_handoff' AND status = 'approved'
            ORDER BY decided_at DESC LIMIT 1
            """
        ).fetchone()
        approval = row_to_dict(row)
        return bool(approval and (approval.get("request") or {}).get("handoff_id") == handoff_id)

    def _request_schedule_approval(self, handoff: dict, integration: dict, process_spec: dict) -> dict:
        existing = row_to_dict(
            self.conn.execute(
                """
                SELECT * FROM approvals
                WHERE action_type = 'schedule_handoff' AND status = 'pending' AND request_json LIKE ?
                ORDER BY created_at DESC LIMIT 1
                """,
                (f"%{handoff['id']}%",),
            ).fetchone()
        )
        if existing:
            return existing
        approval_id = next_id(self.conn, "approvals", "apv")
        request = {
            "handoff_id": handoff["id"],
            "workspace_id": handoff["workspace_id"],
            "integration_id": integration["id"],
            "target_kind": integration["kind"],
            "task": handoff["task"],
            "process_spec": {
                "executable": process_spec.get("executable"),
                "args": process_spec.get("args") or [],
                "cwd": process_spec.get("cwd"),
                "write_mode": process_spec.get("write_mode"),
                "network_mode": process_spec.get("network_mode"),
                "prompt_mode": process_spec.get("prompt_mode"),
            },
        }
        self.conn.execute(
            """
            INSERT INTO approvals(id, run_id, action_type, request_json, status, created_at)
            VALUES (?, NULL, 'schedule_handoff', ?, 'pending', ?)
            """,
            (approval_id, compact_json(request), utc_now()),
        )
        self.conn.execute("UPDATE handoffs SET status = 'approval_required' WHERE id = ?", (handoff["id"],))
        append_event(
            self.conn,
            "approval.requested",
            {"approval_id": approval_id, "handoff_id": handoff["id"], "integration_id": integration["id"]},
            handoff_id=handoff["id"],
            workspace_id=handoff["workspace_id"],
        )
        append_audit(self.conn, "approval.requested", {"approval_id": approval_id, "handoff_id": handoff["id"], "integration_id": integration["id"]})
        self.conn.commit()
        return row_to_dict(self.conn.execute("SELECT * FROM approvals WHERE id = ?", (approval_id,)).fetchone())

    def list_approvals(self, status: str | None = None, limit: int = 100) -> dict:
        if status:
            rows = self.conn.execute(
                "SELECT * FROM approvals WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                (status, limit),
            ).fetchall()
        else:
            rows = self.conn.execute("SELECT * FROM approvals ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
        return {"approvals": rows_to_dicts(rows)}

    def decide_approval(self, approval_id: str, decision: str, actor: str = "user") -> dict:
        if decision not in {"approved", "rejected"}:
            raise ApiError(400, "decision must be approved or rejected")
        approval = row_to_dict(self.conn.execute("SELECT * FROM approvals WHERE id = ?", (approval_id,)).fetchone())
        if not approval:
            raise ApiError(404, f"approval not found: {approval_id}")
        if approval["status"] != "pending":
            result = {"approval": approval}
            if approval["status"] == "approved":
                request = approval.get("request") or {}
                run_row = self.conn.execute(
                    "SELECT * FROM runs WHERE handoff_id = ? ORDER BY created_at DESC LIMIT 1",
                    (request.get("handoff_id"),),
                ).fetchone()
                if run_row:
                    result["run"] = row_to_dict(run_row)
            return result
        self.conn.execute(
            "UPDATE approvals SET status = ?, decided_by = ?, decided_at = ? WHERE id = ?",
            (decision, actor, utc_now(), approval_id),
        )
        request = approval.get("request") or {}
        append_event(self.conn, f"approval.{decision}", {"approval_id": approval_id, "request": request}, handoff_id=request.get("handoff_id"), workspace_id=request.get("workspace_id"))
        append_audit(self.conn, f"approval.{decision}", {"approval_id": approval_id, "request": request}, actor=actor)
        self.conn.commit()
        updated = row_to_dict(self.conn.execute("SELECT * FROM approvals WHERE id = ?", (approval_id,)).fetchone())
        result = {"approval": updated}
        if decision == "approved" and approval["action_type"] == "schedule_handoff" and request.get("handoff_id"):
            result["run"] = self.schedule_handoff(request["handoff_id"], approval_id=approval_id)
        elif decision == "rejected" and request.get("handoff_id"):
            self.conn.execute("UPDATE handoffs SET status = 'rejected', completed_at = ? WHERE id = ?", (utc_now(), request["handoff_id"]))
            self.conn.commit()
        return result

    def get_run(self, run_id: str) -> dict:
        run = row_to_dict(self.conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone())
        if not run:
            raise ApiError(404, f"run not found: {run_id}")
        artifacts = rows_to_dicts(self.conn.execute("SELECT * FROM artifacts WHERE run_id = ? ORDER BY created_at", (run_id,)).fetchall())
        events = rows_to_dicts(self.conn.execute("SELECT * FROM events WHERE run_id = ? ORDER BY seq", (run_id,)).fetchall())
        return {"run": run, "artifacts": artifacts, "events": events}

    def stop_run(self, run_id: str) -> dict:
        with self.lock:
            run = row_to_dict(self.conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone())
            if not run:
                raise ApiError(404, f"run not found: {run_id}")
            if run["status"] in {"completed", "failed", "stopped"}:
                return self.get_run(run_id)
            self.conn.execute("UPDATE runs SET status = 'stopping', heartbeat_at = ? WHERE id = ?", (utc_now(), run_id))
            self.emit_event(
                "run.stopping",
                {"run_id": run_id},
                run_id=run_id,
                handoff_id=run.get("handoff_id"),
                workspace_id=run.get("workspace_id"),
            )
            self.conn.commit()
        registered = self.process_registry.get(run_id) is not None
        killed = self.process_registry.terminate(run_id)
        if not killed and run.get("pid") and process_alive(run.get("pid")):
            if os.name == "nt" and shutil.which("taskkill"):
                subprocess.run(["taskkill", "/PID", str(run["pid"]), "/T", "/F"], text=True, capture_output=True, timeout=10)
            elif os.name != "nt":
                os.kill(int(run["pid"]), 15)
            killed = True
        with self.lock:
            now = utc_now()
            self.conn.execute("UPDATE runs SET status = 'stopped', failure_reason = 'stopped', completed_at = ? WHERE id = ?", (now, run_id))
            if not registered:
                self.emit_event(
                    "run.stopped",
                    {"run_id": run_id, "killed": killed},
                    run_id=run_id,
                    handoff_id=run.get("handoff_id"),
                    workspace_id=run.get("workspace_id"),
                )
            self.conn.commit()
        return self.get_run(run_id)

    def get_artifact(self, artifact_id: str) -> dict:
        artifact = row_to_dict(self.conn.execute("SELECT * FROM artifacts WHERE id = ?", (artifact_id,)).fetchone())
        if not artifact:
            raise ApiError(404, f"artifact not found: {artifact_id}")
        try:
            artifact_path = Path(artifact["path"]).resolve()
        except Exception as exc:  # noqa: BLE001
            raise ApiError(500, f"invalid artifact path: {exc}") from exc
        artifact["exists"] = artifact_path.exists()
        artifact["size"] = artifact_path.stat().st_size if artifact_path.exists() else 0
        artifact["content"] = None
        if artifact_path.exists() and artifact["size"] <= 1024 * 1024 and artifact_path.suffix.lower() in {".txt", ".log", ".md", ".json", ".jsonl"}:
            artifact["content"] = artifact_path.read_text(encoding="utf-8", errors="replace")
        return artifact

    def list_audit(self, limit: int = 100) -> dict:
        limit = max(1, min(limit, 500))
        return {
            "audit_events": rows_to_dicts(
                self.conn.execute("SELECT * FROM audit_events ORDER BY created_at DESC, id DESC LIMIT ?", (limit,)).fetchall()
            )
        }

    def update_integration_auth(self, integration_id: str, body: dict) -> dict:
        integration = self.get_integration(integration_id)
        spec = integration.get("process_spec") or {}
        api_key_env = body.get("api_key_env")
        auth_ref = body.get("auth_ref") or (f"env:{api_key_env}" if api_key_env else integration.get("auth_ref"))
        if api_key_env:
            spec["api_key_env"] = api_key_env
            spec["api_key_ref"] = f"env:{api_key_env}"
        self.conn.execute(
            """
            UPDATE integrations
            SET process_spec_json = ?, auth_ref = ?, updated_at = ?
            WHERE id = ?
            """,
            (compact_json(spec), auth_ref, utc_now(), integration_id),
        )
        append_event(self.conn, "integration.auth.updated", {"integration_id": integration_id})
        append_audit(self.conn, "integration.auth.updated", {"integration_id": integration_id, "auth_ref": auth_ref})
        self.conn.commit()
        return self.get_integration(integration_id)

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
        if body.get("make_default"):
            self.state["default_workspace_id"] = workspace_id
            save_state(self.paths, self.state)
        append_event(self.conn, "workspace.saved", {"workspace_id": workspace_id}, workspace_id=workspace_id)
        append_audit(self.conn, "workspace.saved", {"workspace_id": workspace_id, "root_path": root_path})
        self.conn.commit()
        return row_to_dict(self.conn.execute("SELECT * FROM workspaces WHERE id = ?", (workspace_id,)).fetchone())

    def get_workspace(self, workspace_id: str) -> dict:
        workspace = row_to_dict(self.conn.execute("SELECT * FROM workspaces WHERE id = ?", (workspace_id,)).fetchone())
        if not workspace:
            raise ApiError(404, f"workspace not found: {workspace_id}")
        return workspace

    def _specialist_process_spec(self, kind: str, body: dict, cwd: str) -> dict:
        network_mode = body.get("network_mode") or "full"
        write_mode = body.get("write_mode") or "workspace_only"
        if network_mode not in {"none", "localhost", "full"}:
            raise ApiError(400, "network_mode must be none, localhost, or full")
        if write_mode not in {"read_only", "workspace_only", "full"}:
            raise ApiError(400, "write_mode must be read_only, workspace_only, or full")
        model = body.get("model")
        provider = body.get("provider")
        executable = body.get("executable")
        args = body.get("args")
        if kind == "opencode_go":
            executable = executable or "opencode"
            args = args or ["run", "--format", "json", "--dir", "{workspace}"]
            if model and "--model" not in args and "-m" not in args:
                args.extend(["--model", model if "/" in model else f"opencode-go/{model}"])
        elif kind == "codex_go":
            executable = executable or "codex-go"
            if args is None:
                args = ["exec", "--workspace", "{workspace}"]
                if model:
                    args.extend(["--model", model])
                if body.get("reasoning_effort"):
                    args.extend(["--reasoning-effort", body["reasoning_effort"]])
                args.append("Use the handoff from stdin.")
            else:
                if model and "--model" not in args and "-m" not in args:
                    args.extend(["--model", model])
                if body.get("reasoning_effort") and "--reasoning-effort" not in args:
                    args.extend(["--reasoning-effort", body["reasoning_effort"]])
        elif kind == "pi":
            executable = executable or "pi"
            args = args or ["--print", "--no-session"]
            if provider and "--provider" not in args:
                args.extend(["--provider", provider])
            if model and "--model" not in args:
                args.extend(["--model", model])
        elif kind == "codex":
            executable = executable or "codex"
            args = args or ["exec"]
            if model and "--model" not in args and "-m" not in args:
                args.extend(["--model", model])
        else:
            raise ApiError(400, f"unsupported specialist kind: {kind}")
        prompt_mode = body.get("prompt_mode") or ("stdin" if kind == "codex_go" else "append_arg")
        setup_commands = {
            "opencode_go": "opencode --version",
            "codex_go": "codex-go --version",
            "pi": "pi --version",
            "codex": "codex --version",
        }
        health_commands = {
            "opencode_go": [executable, "--version"],
            "codex_go": [executable, "--version"],
            "pi": [executable, "--version"],
            "codex": [executable, "--version"],
        }
        return {
            "adapter": kind,
            "executable": executable,
            "args": args,
            "cwd": cwd,
            "env_allowlist": body.get("env_allowlist") or [],
            "secret_env_refs": body.get("secret_env_refs") or {},
            "secret_file_refs": body.get("secret_file_refs") or {},
            "timeout_sec": int(body.get("timeout_sec") or 120),
            "stdin_mode": "none",
            "prompt_mode": prompt_mode,
            "prompt_delivery_mode": prompt_mode,
            "write_mode": write_mode,
            "network_mode": network_mode,
            "approval_required": bool(body.get("approval_required", True)),
            "default_approval_required": True,
            "async_run": bool(body.get("async_run")),
            "inherit_env": bool(body.get("inherit_env")),
            "setup_command": setup_commands[kind],
            "health_command": health_commands[kind],
            "artifact_expectations": ["stdout.log", "stderr.log", "final.md", "events.jsonl"],
        }

    def create_integration(self, body: dict) -> dict:
        kind = body.get("kind")
        role = body.get("role")
        integration_id = body.get("id")
        if not kind or not role:
            raise ApiError(400, "kind and role are required")
        if kind == "openai_compatible":
            integration_id = integration_id or "micro_default"
            api_key_env = body.get("api_key_env") or "ALEXANDRIA_MICRO_API_KEY"
            spec = {
                "base_url": body.get("base_url") or "local://deterministic",
                "chat_path": body.get("chat_path") or "/v1/chat/completions",
                "model": body.get("model") or "deterministic-micro",
                "api_key_env": api_key_env,
                "api_key_ref": body.get("api_key_ref") or f"env:{api_key_env}",
            }
            default_tier = "chat_only"
            capabilities = {"chat": True, "tools": True}
            label = body.get("label") or "OpenAI-compatible micro provider"
        elif kind == "local_command":
            integration_id = integration_id or "local_command"
            network_mode = body.get("network_mode") or "localhost"
            write_mode = body.get("write_mode") or "workspace_only"
            if network_mode not in {"none", "localhost", "full"}:
                raise ApiError(400, "network_mode must be none, localhost, or full")
            if write_mode not in {"read_only", "workspace_only", "full"}:
                raise ApiError(400, "write_mode must be read_only, workspace_only, or full")
            spec = {
                "executable": body.get("executable") or "powershell",
                "args": body.get("args") or ["-NoProfile", "-Command", "Write-Output hello"],
                "cwd": body.get("cwd") or str(self.paths.root),
                "env_allowlist": body.get("env_allowlist") or [],
                "secret_env_refs": body.get("secret_env_refs") or {},
                "secret_file_refs": body.get("secret_file_refs") or {},
                "timeout_sec": int(body.get("timeout_sec") or 30),
                "stdin_mode": "none",
                "prompt_mode": body.get("prompt_mode") or "none",
                "write_mode": write_mode,
                "network_mode": network_mode,
                "approval_required": bool(body.get("approval_required")),
                "async_run": bool(body.get("async_run")),
                "inherit_env": bool(body.get("inherit_env")),
            }
            default_tier = body.get("tier") or "dev_agent"
            capabilities = {"process": True, "stdout": True, "stderr": True}
            label = body.get("label") or "Local command"
        elif kind in {"opencode_go", "codex_go", "codex", "pi"}:
            integration_id = integration_id or kind
            workspace_id = body.get("workspace_id") or self.state.get("default_workspace_id") or "workspace_default"
            workspace = row_to_dict(self.conn.execute("SELECT * FROM workspaces WHERE id = ?", (workspace_id,)).fetchone())
            cwd = body.get("cwd") or (workspace or {}).get("root_path") or str(self.paths.root)
            spec = self._specialist_process_spec(kind, body, cwd)
            default_tier = body.get("tier") or "dev_agent"
            capabilities = {"process": True, "stdout": True, "stderr": True, "external_specialist": True}
            label = body.get("label") or kind.replace("_", "-")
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
                int(body["weekly_budget"]) if body.get("weekly_budget") is not None else None,
                now,
                now,
            ),
        )
        if body.get("make_default"):
            if role == "micro":
                self.state["default_micro_integration_id"] = integration_id
            elif role == "specialist":
                self.state["default_specialist_integration_id"] = integration_id
            save_state(self.paths, self.state)
        append_event(self.conn, "integration.saved", {"integration_id": integration_id, "kind": kind, "role": role})
        append_audit(self.conn, "integration.saved", {"integration_id": integration_id, "kind": kind, "role": role})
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
        if integration["kind"] in {"opencode_go", "codex_go", "codex", "pi"}:
            spec = integration["process_spec"]
            executable = spec.get("executable")
            if not executable:
                raise ApiError(400, "process_spec executable is missing")
            return {
                "ok": True,
                "integration_id": integration_id,
                "kind": integration["kind"],
                "process_spec": {
                    **spec,
                    "secret_env_refs": {key: "env:<redacted>" for key in (spec.get("secret_env_refs") or {})},
                    "secret_file_refs": {key: "<redacted>" for key in (spec.get("secret_file_refs") or {})},
                },
            }
        raise ApiError(400, f"unsupported integration kind: {integration['kind']}")

    def doctor_integration(self, integration_id: str, body: dict | None = None) -> dict:
        body = body or {}
        integration = self.get_integration(integration_id)
        spec = integration.get("process_spec") or {}
        executable = spec.get("executable")
        executable_path = None
        executable_found = False
        diagnosis = "integration does not use a local executable"
        if executable:
            candidate = Path(executable)
            if candidate.exists():
                executable_path = str(candidate.resolve())
                executable_found = True
            else:
                resolved = shutil.which(executable)
                executable_path = resolved
                executable_found = bool(resolved)
            diagnosis = "ready" if executable_found else f"missing executable: {executable}"
        result = {
            "ok": executable_found if integration["kind"] != "openai_compatible" else True,
            "integration_id": integration_id,
            "kind": integration["kind"],
            "diagnosis": diagnosis,
            "executable": executable,
            "executable_path": executable_path,
            "executable_found": executable_found,
            "setup_command": spec.get("setup_command"),
            "health_command": spec.get("health_command") or ([executable, "--version"] if executable else None),
            "prompt_delivery_mode": spec.get("prompt_delivery_mode") or spec.get("prompt_mode"),
            "artifact_expectations": spec.get("artifact_expectations") or ["stdout.log", "stderr.log", "final.md", "events.jsonl"],
            "default_approval_required": bool(spec.get("default_approval_required") or spec.get("approval_required")),
            "process_spec": {
                **spec,
                "secret_env_refs": {key: "env:<redacted>" for key in (spec.get("secret_env_refs") or {})},
                "secret_file_refs": {key: "<redacted>" for key in (spec.get("secret_file_refs") or {})},
            },
        }
        if body.get("run_smoke"):
            if integration["kind"] == "openai_compatible":
                result["smoke"] = self.test_integration(integration_id)
            elif not executable_found:
                result["smoke"] = {"ok": False, "error": diagnosis}
            else:
                result["smoke"] = self._run_integration_doctor_smoke(integration, body)
                result["ok"] = bool(result["smoke"].get("ok"))
        return result

    def _run_integration_doctor_smoke(self, integration: dict, body: dict) -> dict:
        task = body.get("task") or "Alexandria integration doctor smoke: reply with exactly 'doctor smoke ok'."
        handoff = self.create_handoff(
            {
                "workspace_id": body.get("workspace_id") or self.state.get("default_workspace_id") or "workspace_default",
                "target": integration["id"],
                "task": task,
            }
        )
        smoke_spec = {
            **(integration.get("process_spec") or {}),
            "approval_required": False,
            "async_run": False,
            "timeout_sec": int(body.get("timeout_sec") or min(int((integration.get("process_spec") or {}).get("timeout_sec") or 60), 60)),
        }
        smoke_integration = {**integration, "process_spec": smoke_spec}
        briefing = self.get_briefing(handoff["briefing_id"]) if handoff.get("briefing_id") else None
        with self.lock:
            self.conn.execute("UPDATE handoffs SET status = 'scheduled', scheduled_at = ? WHERE id = ?", (utc_now(), handoff["id"]))
            self.emit_event("handoff.scheduled", {"handoff_id": handoff["id"], "doctor": True}, handoff_id=handoff["id"], workspace_id=handoff["workspace_id"])
            self.conn.commit()
        run = schedule_local_run(
            self.conn,
            self.paths,
            handoff,
            smoke_integration,
            briefing,
            registry=self.process_registry,
            emit_event=self.emit_event,
            db_lock=self.lock,
            wait=True,
        )
        final = ""
        final_artifact = self.conn.execute(
            "SELECT * FROM artifacts WHERE run_id = ? AND kind = 'final' ORDER BY created_at DESC LIMIT 1",
            (run["id"],),
        ).fetchone()
        if final_artifact:
            artifact_path = Path(final_artifact["path"])
            if artifact_path.exists():
                final = artifact_path.read_text(encoding="utf-8", errors="replace")
        return {
            "ok": run["status"] == "completed",
            "handoff_id": handoff["id"],
            "run_id": run["id"],
            "status": run["status"],
            "failure_reason": run.get("failure_reason"),
            "final": final.strip(),
        }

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


def render_chatgpt_prompt(task: str, briefing: dict, proof: dict) -> str:
    briefing_json = briefing.get("briefing") or {}
    sections = briefing_json.get("sections") or {}
    admitted = sections.get("admitted", {}).get("items") or []
    supporting = sections.get("supporting", {}).get("items") or []
    rejected = sections.get("rejected", {}).get("items") or []
    proof_summary = {
        "route_id": briefing.get("route_id") or briefing_json.get("route_id"),
        "decision": proof.get("decision") or proof.get("route_proof", {}).get("decision") or proof.get("error") or "unknown",
        "selected_ids": proof.get("selected_ids") or proof.get("route_proof", {}).get("selected_ids") or [],
    }

    def item_lines(items: list[dict], *, include_text: bool = True) -> list[str]:
        if not items:
            return ["- None."]
        lines = []
        for item in items:
            item_id = item.get("id", "unknown")
            text = item.get("text", "") if include_text else ""
            reason = item.get("reason") or item.get("rejected_reason")
            if text:
                lines.append(f"- [{item_id}] {text}")
            elif reason:
                lines.append(f"- [{item_id}] rejected_reason={reason} text_hidden=true")
            else:
                lines.append(f"- [{item_id}] metadata only")
        return lines

    lines = [
        "You are ChatGPT helping with Alexandria.",
        "",
        "Task:",
        task,
        "",
        "Context admitted by Alexandria:",
        *item_lines(admitted),
        "",
        "Supporting context:",
        *item_lines(supporting),
        "",
        "Rejected context metadata:",
        *item_lines(rejected, include_text=False),
        "",
        "Route proof summary:",
        f"route_id={proof_summary['route_id']}",
        f"decision={proof_summary['decision']}",
        f"selected_ids={proof_summary['selected_ids']}",
        "",
        "Requested output:",
        "Critique the task and context, call out missing assumptions, and propose the next concrete steps.",
    ]
    return "\n".join(lines).strip() + "\n"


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
            except json.JSONDecodeError as exc:
                self._send_json(400, {"error": f"invalid JSON body: {exc.msg}"})
            except Exception as exc:  # noqa: BLE001 - API reports failures as JSON
                self._send_json(500, {"error": str(exc)})

        def _read_body(self) -> dict:
            try:
                length = int(self.headers.get("Content-Length") or "0")
            except ValueError as exc:
                raise ApiError(400, "Content-Length must be an integer") from exc
            if length == 0:
                return {}
            try:
                raw = self.rfile.read(length).decode("utf-8")
            except UnicodeDecodeError as exc:
                raise ApiError(400, "request body must be UTF-8") from exc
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

        def _send_text(self, status: int, body: str, content_type: str = "text/plain; charset=utf-8") -> None:
            payload = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    return Handler


_SENT = object()


def parse_int_param(name: str, value: Any, *, minimum: int | None = None, maximum: int | None = None) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise ApiError(400, f"{name} must be an integer") from exc
    if minimum is not None and parsed < minimum:
        raise ApiError(400, f"{name} must be >= {minimum}")
    if maximum is not None and parsed > maximum:
        raise ApiError(400, f"{name} must be <= {maximum}")
    return parsed


def parse_float_param(name: str, value: Any, *, minimum: float | None = None, maximum: float | None = None) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ApiError(400, f"{name} must be a number") from exc
    if parsed != parsed:
        raise ApiError(400, f"{name} must be a number")
    if minimum is not None and parsed < minimum:
        raise ApiError(400, f"{name} must be >= {minimum}")
    if maximum is not None and parsed > maximum:
        raise ApiError(400, f"{name} must be <= {maximum}")
    return parsed


def parse_optional_quality(value: Any) -> float:
    return parse_float_param("quality", value, minimum=0.0, maximum=1.0)


def quality_metadata_from_body(body: dict, *, source: str = "request") -> dict:
    requested = parse_optional_quality(body.get("quality")) if body.get("quality") is not None else None
    return {
        "requested_quality": requested,
        "effective_quality": requested,
        "quality_source": source if requested is not None else "existing_core_default",
        "core_support": "metadata_only_until_core_contract_supports_quality",
        "wrong_feedback_min_quality": WRONG_FEEDBACK_MIN_QUALITY,
        "source_docs": QUALITY_SOURCE_DOCS,
    }


def briefing_effective_quality(briefing: dict) -> float | None:
    quality_info = (briefing.get("briefing") or {}).get("quality") or (briefing.get("render_policy") or {}).get("quality") or {}
    value = quality_info.get("effective_quality")
    if value is None:
        value = quality_info.get("requested_quality")
    return float(value) if value is not None else None


def build_event_scope(app: HarnessApp, *, chat_id: str | None = None, run_id: str | None = None, handoff_id: str | None = None) -> dict:
    scope = {"chat_id": chat_id, "run_id": run_id, "handoff_id": handoff_id, "run_ids": set(), "handoff_ids": set()}
    if chat_id:
        chat = app.get_chat(chat_id)
        scope["run_ids"] = {item["id"] for item in chat.get("runs", [])}
        scope["handoff_ids"] = {item["id"] for item in chat.get("handoffs", [])}
    return scope


def event_matches_scope(item: dict, scope: dict) -> bool:
    payload = item.get("payload") or {}
    chat_id = scope.get("chat_id")
    run_id = scope.get("run_id")
    handoff_id = scope.get("handoff_id")
    if run_id and item.get("run_id") != run_id and payload.get("run_id") != run_id:
        return False
    if handoff_id and item.get("handoff_id") != handoff_id and payload.get("handoff_id") != handoff_id:
        return False
    if chat_id:
        if payload.get("chat_id") == chat_id:
            return True
        if item.get("run_id") and item.get("run_id") in scope.get("run_ids", set()):
            return True
        if item.get("handoff_id") and item.get("handoff_id") in scope.get("handoff_ids", set()):
            return True
        return False
    return True


def route_request(app: HarnessApp, method: str, path: str, query: dict, body: dict, handler) -> Any:
    if method == "GET" and path == "/health":
        return app.health()
    if method == "GET" and path == "/api/bootstrap":
        return app.bootstrap()
    if method == "GET" and path == "/api/commands":
        chat_id = (query.get("chat_id") or [None])[0]
        return app.list_commands(chat_id)
    if method == "GET" and path == "/api/chats":
        return {"chats": rows_to_dicts(app.conn.execute("SELECT * FROM chats ORDER BY updated_at DESC").fetchall())}
    if method == "POST" and path == "/api/chats":
        return app.create_chat(body)
    if method == "POST" and path.startswith("/api/chats/") and path.endswith("/messages"):
        chat_id = path.split("/")[3]
        return app.post_message(chat_id, body)
    if method == "POST" and path.startswith("/api/chats/") and path.endswith("/stream"):
        chat_id = path.split("/")[3]
        send_chat_stream(app, handler, chat_id, body)
        return _SENT
    if method == "POST" and path.startswith("/api/chats/") and path.endswith("/attach-briefing"):
        chat_id = path.split("/")[3]
        briefing_id = body.get("briefing_id")
        if not briefing_id:
            raise ApiError(400, "briefing_id is required")
        briefing = app.get_briefing(briefing_id)
        assistant = insert_chat_message(
            app.conn,
            chat_id=chat_id,
            role="assistant",
            actor="@alexandria",
            content=f"Attached briefing {briefing_id}.",
            briefing_id=briefing_id,
            metadata={"action": "briefing.attached"},
        )
        append_event(app.conn, "briefing.attached", {"briefing_id": briefing_id, "chat_id": chat_id}, workspace_id=briefing["workspace_id"])
        app.conn.commit()
        return {"message": assistant, "chat": app.get_chat(chat_id)}
    if method == "POST" and path.startswith("/api/chats/") and path.endswith("/handoffs"):
        chat_id = path.split("/")[3]
        chat = app.get_chat(chat_id)["chat"]
        body["chat_id"] = chat_id
        body.setdefault("workspace_id", chat["workspace_id"])
        return app.create_handoff(body)
    if method == "GET" and path.startswith("/api/chats/") and path.endswith("/view"):
        chat_id = path.split("/")[3]
        return app.get_chat_view(chat_id)
    if method == "GET" and path.startswith("/api/chats/"):
        return app.get_chat(path.rsplit("/", 1)[-1])
    if method == "POST" and path == "/api/briefings/compile":
        return app.compile_briefing(body)
    if method == "POST" and path == "/api/briefings/assess":
        return app.assess_briefing(body)
    if method == "GET" and path.startswith("/api/briefings/") and path.endswith("/assessment"):
        briefing_id = path.split("/")[3]
        return app.assess_briefing({"briefing_id": briefing_id})
    if method == "GET" and path.startswith("/api/briefings/"):
        return app.get_briefing(path.rsplit("/", 1)[-1])
    if method == "POST" and path == "/api/feedback":
        return app.record_feedback(body)
    if method == "GET" and path.startswith("/api/proofs/"):
        return app.get_proof(path.rsplit("/", 1)[-1])
    if method == "POST" and path == "/api/handoffs/chatgpt":
        if "base_url" not in body and handler.headers.get("Host"):
            body["base_url"] = f"http://{handler.headers.get('Host')}"
        return app.create_chatgpt_handoff(body)
    if method == "GET" and path.startswith("/api/handoffs/chatgpt/") and path.endswith("/prompt.txt"):
        handoff_id = path.split("/")[4]
        handoff = app.mark_chatgpt_handoff_opened(handoff_id, "chatgpt.handoff.copied")
        handler._send_text(200, handoff["prompt_text"])
        return _SENT
    if method == "GET" and path.startswith("/api/handoffs/chatgpt/") and path.endswith("/open"):
        handoff_id = path.split("/")[4]
        handler._send_text(200, app.chatgpt_open_page(handoff_id), "text/html; charset=utf-8")
        return _SENT
    if method == "GET" and path.startswith("/api/handoffs/chatgpt/"):
        return app.get_chatgpt_handoff(path.rsplit("/", 1)[-1])
    if method == "GET" and path == "/api/setup/chatgpt-mcp-guide":
        return app.setup_chatgpt_mcp_guide()
    if method == "GET" and path == "/api/handoffs":
        return {"handoffs": rows_to_dicts(app.conn.execute("SELECT * FROM handoffs ORDER BY created_at DESC").fetchall())}
    if method == "POST" and path == "/api/handoffs":
        return app.create_handoff(body)
    if method == "POST" and path.startswith("/api/handoffs/") and path.endswith("/schedule"):
        handoff_id = path.split("/")[3]
        return app.schedule_handoff(handoff_id, body.get("approval_id"))
    if method == "POST" and path.startswith("/api/handoffs/") and path.endswith("/reject"):
        handoff_id = path.split("/")[3]
        return app.reject_handoff(handoff_id, body.get("reason"))
    if method == "GET" and path.startswith("/api/handoffs/"):
        return app.get_handoff(path.rsplit("/", 1)[-1])
    if method == "POST" and path == "/api/runs":
        handoff_id = body.get("handoff_id")
        if not handoff_id:
            raise ApiError(400, "handoff_id is required")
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
    if method == "GET" and path == "/api/approvals":
        status = (query.get("status") or [None])[0]
        limit = parse_int_param("limit", (query.get("limit") or ["100"])[0], minimum=1, maximum=500)
        return app.list_approvals(status=status, limit=limit)
    if method == "POST" and path.startswith("/api/approvals/") and path.endswith("/approve"):
        approval_id = path.split("/")[3]
        return app.decide_approval(approval_id, "approved", actor=body.get("actor") or "user")
    if method == "POST" and path.startswith("/api/approvals/") and path.endswith("/reject"):
        approval_id = path.split("/")[3]
        return app.decide_approval(approval_id, "rejected", actor=body.get("actor") or "user")
    if method == "GET" and path == "/api/events/stream":
        send_sse(app, handler, query)
        return _SENT
    if method == "GET" and path == "/api/audit":
        limit = parse_int_param("limit", (query.get("limit") or ["100"])[0], minimum=1, maximum=1000)
        return app.list_audit(limit)
    if method == "GET" and path.startswith("/api/artifacts/"):
        return app.get_artifact(path.rsplit("/", 1)[-1])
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
    if method == "POST" and path.startswith("/api/integrations/") and path.endswith("/auth"):
        integration_id = path.split("/")[3]
        return app.update_integration_auth(integration_id, body)
    if method == "GET" and path.startswith("/api/integrations/") and path.endswith("/test"):
        integration_id = path.split("/")[3]
        return app.test_integration(integration_id)
    if method == "POST" and path.startswith("/api/integrations/") and path.endswith("/test"):
        integration_id = path.split("/")[3]
        return app.test_integration(integration_id)
    if method == "GET" and path.startswith("/api/integrations/") and path.endswith("/doctor"):
        integration_id = path.split("/")[3]
        run_smoke = str((query.get("run_smoke") or ["0"])[0]).lower() in {"1", "true", "yes"}
        return app.doctor_integration(integration_id, {"run_smoke": run_smoke})
    if method == "POST" and path.startswith("/api/integrations/") and path.endswith("/doctor"):
        integration_id = path.split("/")[3]
        return app.doctor_integration(integration_id, body)
    if method == "GET" and path.startswith("/api/integrations/"):
        return app.get_integration(path.rsplit("/", 1)[-1])
    if method == "POST" and path == "/api/shutdown":
        if app.shutdown_callback:
            threading.Thread(target=app.shutdown_callback, daemon=True).start()
        return {"ok": True}
    raise ApiError(404, f"not found: {method} {path}")


def send_chat_stream(app: HarnessApp, handler, chat_id: str, body: dict) -> None:
    """Stream chat response as SSE events to the HTTP response."""
    handler.close_connection = True
    handler.send_response(200)
    handler.send_header("Content-Type", "text/event-stream; charset=utf-8")
    handler.send_header("Cache-Control", "no-cache")
    handler.send_header("Connection", "close")
    handler.end_headers()

    try:
        for event in app.stream_message(chat_id, body):
            payload = json.dumps(event, ensure_ascii=False)
            event_type = event.get("type", "message")
            msg = (
                f"event: {event_type}\n"
                f"data: {payload}\n\n"
            ).encode("utf-8")
            try:
                handler.wfile.write(msg)
                handler.wfile.flush()
            except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
                return
    except Exception as exc:
        error_payload = json.dumps({"type": "done", "error": str(exc)}, ensure_ascii=False)
        try:
            handler.wfile.write(f"event: done\ndata: {error_payload}\n\n".encode("utf-8"))
            handler.wfile.flush()
        except Exception:
            pass


def send_sse(app: HarnessApp, handler, query: dict) -> None:
    last_event_id = handler.headers.get("Last-Event-ID")
    after_value = (query.get("after") or query.get("since") or [last_event_id or "0"])[0]
    after = parse_int_param("after", after_value, minimum=0)
    once = str((query.get("once") or ["0"])[0]).lower() in {"1", "true", "yes"}
    heartbeat_sec = parse_float_param("heartbeat", (query.get("heartbeat") or ["10"])[0], minimum=0.1, maximum=60.0)
    chat_id_filter = (query.get("chat_id") or [None])[0]
    run_id_filter = (query.get("run_id") or [None])[0]
    handoff_id_filter = (query.get("handoff_id") or [None])[0]
    scope = build_event_scope(
        app,
        chat_id=chat_id_filter,
        run_id=run_id_filter,
        handoff_id=handoff_id_filter,
    )
    handler.close_connection = True
    handler.send_response(200)
    handler.send_header("Content-Type", "text/event-stream; charset=utf-8")
    handler.send_header("Cache-Control", "no-cache")
    handler.send_header("Connection", "close")
    handler.end_headers()
    last_seq = after
    last_heartbeat = time.time()
    while True:
        with app.lock:
            rows = app.conn.execute("SELECT * FROM events WHERE seq > ? ORDER BY seq", (last_seq,)).fetchall()
        if rows:
            if chat_id_filter:
                scope = build_event_scope(app, chat_id=chat_id_filter, run_id=run_id_filter, handoff_id=handoff_id_filter)
            for row in rows:
                item = row_to_dict(row)
                last_seq = row["seq"]
                if not event_matches_scope(item, scope):
                    continue
                payload = (
                    f"id: {row['seq']}\n"
                    f"event: {row['event_type']}\n"
                    f"data: {json.dumps(item, ensure_ascii=False)}\n\n"
                ).encode("utf-8")
                try:
                    handler.wfile.write(payload)
                    handler.wfile.flush()
                except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
                    return
            if once:
                return
            continue
        if once:
            return
        now = time.time()
        if now - last_heartbeat >= heartbeat_sec:
            try:
                handler.wfile.write(b": heartbeat\n\n")
                handler.wfile.flush()
            except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
                return
            last_heartbeat = now
        app.event_bus.wait(timeout=min(max(heartbeat_sec, 0.1), 15.0))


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
