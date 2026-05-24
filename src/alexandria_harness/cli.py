from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .client import HarnessClient
from .config import daemon_host, daemon_port, daemon_url, ensure_dirs, paths_from_env
from .db import initialize
from .http import HttpError


class AlexandriaArgumentParser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        kwargs["add_help"] = False
        super().__init__(*args, **kwargs)
        self.add_argument(
            "-h",
            "--h",
            "-help",
            "--help",
            action="help",
            default=argparse.SUPPRESS,
            help="show this help message and exit",
        )


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["help"]:
        argv = ["--help", *argv[1:]]
    if argv[:2] == ["daemon", "serve"]:
        from .server import main as daemon_main

        return daemon_main(argv[1:])
    if argv[:1] == ["daemon"]:
        from .server import main as daemon_main

        return daemon_main(argv[1:])

    parser = build_parser()
    args = parser.parse_args(argv)
    if args.print_message is not None:
        return cmd_print(args.print_message, mode=args.mode)
    if args.continue_chat:
        return cmd_continue(mode=args.mode, plain=args.plain)
    if not args.command:
        return interactive(plain=args.plain)
    command = args.command
    if command == "setup":
        return cmd_setup(args, mode=args.mode)
    if command == "status":
        return cmd_status(mode=args.mode)
    if command == "tui":
        return interactive(plain=False)
    if command == "harness":
        return cmd_harness(args)
    if command == "workspace":
        return cmd_workspace(args)
    if command == "integration":
        return cmd_integration(args)
    if command == "briefing":
        return cmd_briefing(args, mode=args.mode)
    if command == "chat":
        return cmd_chat(args, mode=args.mode)
    if command == "feedback":
        return cmd_feedback(args, mode=args.mode)
    if command == "proof":
        return cmd_proof(args.route_id, mode=args.mode)
    if command == "handoff":
        return cmd_handoff(args, mode=args.mode)
    if command == "schedule":
        return cmd_schedule(args.handoff_id, mode=args.mode)
    if command == "run":
        return cmd_run(args, mode=args.mode)
    if command == "approval":
        return cmd_approval(args, mode=args.mode)
    if command == "chatgpt":
        return cmd_chatgpt(args, mode=args.mode)
    if command == "audit":
        return cmd_audit(args, mode=args.mode)
    if command == "artifact":
        return cmd_artifact(args, mode=args.mode)
    parser.error(f"unknown command {command}")
    return 2


def build_parser() -> argparse.ArgumentParser:
    parser = AlexandriaArgumentParser(prog="alexandria")
    parser.add_argument("--continue", dest="continue_chat", action="store_true", help="resume the last chat")
    parser.add_argument("--print", dest="print_message", nargs="?", const="", help="send one message and exit")
    parser.add_argument("--mode", choices=["text", "json", "rpc"], default="text")
    parser.add_argument("--plain", action="store_true", help="use the plain REPL instead of the dashboard TUI")
    sub = parser.add_subparsers(dest="command")
    setup = sub.add_parser("setup")
    setup.add_argument("setup_topic", nargs="?", choices=["chatgpt-mcp"])
    setup.add_argument("--workspace-root")
    setup.add_argument("--workspace-name")
    setup.add_argument("--workspace-id")
    setup.add_argument("--micro-base-url")
    setup.add_argument("--micro-chat-path", default="/v1/chat/completions")
    setup.add_argument("--micro-model")
    setup.add_argument("--micro-api-key-env")
    setup.add_argument("--specialist-executable")
    setup.add_argument("--specialist-args", nargs="*")
    setup.add_argument("--specialist-cwd")
    setup.add_argument("--test", action="store_true", help="test configured integrations before returning")
    sub.add_parser("status")
    sub.add_parser("tui")

    harness = sub.add_parser("harness")
    harness_sub = harness.add_subparsers(dest="harness_command", required=True)
    harness_sub.add_parser("start")
    harness_sub.add_parser("stop")
    harness_sub.add_parser("status")
    h_export = harness_sub.add_parser("export-state")
    h_export.add_argument("--out", required=True)
    h_backup = harness_sub.add_parser("backup")
    h_backup.add_argument("--out-dir")

    workspace = sub.add_parser("workspace")
    workspace_sub = workspace.add_subparsers(dest="workspace_command", required=True)
    workspace_sub.add_parser("list")
    w_inspect = workspace_sub.add_parser("inspect")
    w_inspect.add_argument("workspace_id")
    w_add = workspace_sub.add_parser("add")
    w_add.add_argument("root_path")
    w_add.add_argument("--name", required=True)
    w_add.add_argument("--id")

    integration = sub.add_parser("integration")
    integration_sub = integration.add_subparsers(dest="integration_command", required=True)
    integration_sub.add_parser("list")
    i_inspect = integration_sub.add_parser("inspect")
    i_inspect.add_argument("integration_id")
    i_test = integration_sub.add_parser("test")
    i_test.add_argument("integration_id")
    i_doctor = integration_sub.add_parser("doctor")
    i_doctor.add_argument("integration_id")
    i_doctor.add_argument("--smoke", action="store_true", help="run a short handoff through this integration")
    i_doctor.add_argument("--task")
    i_doctor.add_argument("--timeout-sec", type=int)
    i_auth = integration_sub.add_parser("auth")
    i_auth.add_argument("integration_id")
    i_auth.add_argument("--api-key-env")
    i_auth.add_argument("--auth-ref")
    i_add = integration_sub.add_parser("add")
    i_add.add_argument("kind", choices=["openai-compatible", "local-command", "opencode-go", "codex-go", "codex", "pi"])
    i_add.add_argument("--id")
    i_add.add_argument("--role", choices=["micro", "specialist", "reviewer"], default="micro")
    i_add.add_argument("--base-url")
    i_add.add_argument("--chat-path")
    i_add.add_argument("--model")
    i_add.add_argument("--api-key-env")
    i_add.add_argument("--api-key-ref")
    i_add.add_argument("--provider")
    i_add.add_argument("--reasoning-effort")
    i_add.add_argument("--executable")
    i_add.add_argument("--args", nargs="*")
    i_add.add_argument("--cwd")
    i_add.add_argument("--tier", default="dev_agent")
    i_add.add_argument("--network", default="localhost")
    i_add.add_argument("--write-mode", default="workspace_only")
    i_add.add_argument("--weekly-budget", type=int)
    i_add.add_argument("--timeout-sec", type=int)
    i_add.add_argument("--prompt-mode", choices=["none", "append_arg", "prompt_file_arg", "at_prompt_file_arg", "stdin"])
    i_add.add_argument("--approval-required", action="store_true")
    i_add.add_argument("--async-run", action="store_true")
    i_add.add_argument("--inherit-env", action="store_true", help="only effective for full_trust_local integrations")

    briefing = sub.add_parser("briefing")
    briefing_sub = briefing.add_subparsers(dest="briefing_command", required=True)
    b_compile = briefing_sub.add_parser("compile")
    b_compile.add_argument("--workspace", default="workspace_default")
    b_compile.add_argument("--task", required=True)
    b_compile.add_argument("--audience", default="local_agent")
    b_compile.add_argument("--quality", type=float)
    b_inspect = briefing_sub.add_parser("inspect")
    b_inspect.add_argument("briefing_id")
    b_assess = briefing_sub.add_parser("assess")
    b_assess.add_argument("--briefing")
    b_assess.add_argument("--route-id")

    chat_cmd = sub.add_parser("chat")
    chat_sub = chat_cmd.add_subparsers(dest="chat_command", required=True)
    chat_view = chat_sub.add_parser("view")
    chat_view.add_argument("chat_id")
    chat_commands = chat_sub.add_parser("commands")
    chat_commands.add_argument("chat_id", nargs="?")

    feedback = sub.add_parser("feedback")
    feedback_sub = feedback.add_subparsers(dest="feedback_command", required=True)
    feedback_record = feedback_sub.add_parser("record")
    feedback_record.add_argument("--briefing")
    feedback_record.add_argument("--route-id")
    feedback_record.add_argument("--rating", required=True, choices=["useful", "wrong", "skip"])
    feedback_record.add_argument("--quality", type=float)
    feedback_record.add_argument("--note")
    feedback_record.add_argument("--tag", action="append", default=[])
    feedback_record.add_argument("--expected-id", action="append", default=[])

    proof = sub.add_parser("proof")
    proof.add_argument("route_id")

    handoff = sub.add_parser("handoff")
    handoff_sub = handoff.add_subparsers(dest="handoff_command", required=True)
    handoff_sub.add_parser("list")
    h_inspect = handoff_sub.add_parser("inspect")
    h_inspect.add_argument("handoff_id")
    h_reject = handoff_sub.add_parser("reject")
    h_reject.add_argument("handoff_id")
    h_reject.add_argument("--reason")
    h_create = handoff_sub.add_parser("create")
    h_create.add_argument("--workspace", default="workspace_default")
    h_create.add_argument("--target", default="local_command")
    h_create.add_argument("--task", required=True)
    h_create.add_argument("--briefing")
    h_create.add_argument("--quality", type=float)

    schedule = sub.add_parser("schedule")
    schedule.add_argument("handoff_id")

    run = sub.add_parser("run")
    run_sub = run.add_subparsers(dest="run_command", required=True)
    r_watch = run_sub.add_parser("watch")
    r_watch.add_argument("run_id")
    r_inspect = run_sub.add_parser("inspect")
    r_inspect.add_argument("run_id")
    r_events = run_sub.add_parser("events")
    r_events.add_argument("run_id")
    r_stop = run_sub.add_parser("stop")
    r_stop.add_argument("run_id")

    approval = sub.add_parser("approval")
    approval_sub = approval.add_subparsers(dest="approval_command", required=True)
    approval_list = approval_sub.add_parser("list")
    approval_list.add_argument("--status")
    approval_list.add_argument("--limit", type=int, default=100)
    approval_approve = approval_sub.add_parser("approve")
    approval_approve.add_argument("approval_id")
    approval_reject = approval_sub.add_parser("reject")
    approval_reject.add_argument("approval_id")

    chatgpt = sub.add_parser("chatgpt")
    chatgpt_sub = chatgpt.add_subparsers(dest="chatgpt_command", required=True)
    cg_handoff = chatgpt_sub.add_parser("handoff")
    cg_handoff.add_argument("--chat")
    cg_handoff.add_argument("--workspace", default="workspace_default")
    cg_handoff.add_argument("--briefing")
    cg_handoff.add_argument("--task", required=True)
    cg_open = chatgpt_sub.add_parser("open")
    cg_open.add_argument("handoff_id")
    cg_copy = chatgpt_sub.add_parser("copy")
    cg_copy.add_argument("handoff_id")
    cg_show = chatgpt_sub.add_parser("show")
    cg_show.add_argument("handoff_id")

    audit = sub.add_parser("audit")
    audit_sub = audit.add_subparsers(dest="audit_command", required=True)
    audit_list = audit_sub.add_parser("list")
    audit_list.add_argument("--limit", type=int, default=100)

    artifact = sub.add_parser("artifact")
    artifact_sub = artifact.add_subparsers(dest="artifact_command", required=True)
    artifact_inspect = artifact_sub.add_parser("inspect")
    artifact_inspect.add_argument("artifact_id")
    return parser


def cmd_setup(args, mode: str = "text") -> int:
    paths = paths_from_env()
    ensure_dirs(paths)
    conn = initialize(paths)
    conn.close()
    start_daemon_if_needed()
    client = HarnessClient()
    if args.setup_topic == "chatgpt-mcp":
        guide = client.setup_chatgpt_mcp_guide()
        emit(guide, mode, text=lambda: guide["markdown"])
        return 0

    if sys.stdin.isatty() and sys.stdout.isatty() and not any(
        [
            args.workspace_root,
            args.micro_base_url,
            args.micro_model,
            args.specialist_executable,
        ]
    ):
        args.workspace_root = prompt_default("Workspace root", str(paths.root))
        micro_base = prompt_default("OpenAI-compatible base_url", "local://deterministic")
        args.micro_base_url = micro_base or None
        if args.micro_base_url and not args.micro_base_url.startswith("local://"):
            args.micro_model = prompt_default("Model", args.micro_model or "local-model")
            args.micro_api_key_env = prompt_default("API key env var", args.micro_api_key_env or "ALEXANDRIA_MICRO_API_KEY")

    if args.workspace_root:
        workspace = client.create_workspace(
            id=args.workspace_id,
            name=args.workspace_name or Path(args.workspace_root).name or "workspace",
            root_path=args.workspace_root,
            make_default=True,
        )
        print(f"workspace: {workspace['id']} {workspace['root_path']}")
    if args.micro_base_url or args.micro_model:
        micro = client.create_integration(
            kind="openai_compatible",
            id="micro_default",
            role="micro",
            base_url=args.micro_base_url or "local://deterministic",
            chat_path=args.micro_chat_path,
            model=args.micro_model or "deterministic-micro",
            api_key_env=args.micro_api_key_env or "ALEXANDRIA_MICRO_API_KEY",
            make_default=True,
        )
        print(f"micro: {micro['id']} {micro['process_spec']['base_url']} model={micro['process_spec']['model']}")
    if args.specialist_executable:
        specialist = client.create_integration(
            kind="local_command",
            id="local_command",
            role="specialist",
            executable=args.specialist_executable,
            args=args.specialist_args,
            cwd=args.specialist_cwd,
            tier="dev_agent",
            make_default=True,
        )
        print(f"specialist: {specialist['id']} {specialist['process_spec']['executable']}")
    if args.test:
        for integration_id in ("micro_default", "local_command"):
            try:
                result = client.test_integration(integration_id)
                print(f"test {integration_id}: ok")
                if result.get("reply"):
                    print(result["reply"])
            except Exception as exc:  # noqa: BLE001 - setup reports failed checks
                print(f"test {integration_id}: failed: {exc}", file=sys.stderr)
    bootstrap = client.bootstrap()
    if mode in {"json", "rpc"}:
        emit(bootstrap, mode, text=lambda: "")
        return 0
    print("Alexandria setup complete.")
    print(f"Daemon: {daemon_url()}")
    print(f"Data: {paths.data_dir}")
    print("Workspaces:")
    for workspace in bootstrap.get("workspaces", []):
        print(f"  {workspace['id']} {workspace['root_path']}")
    print("Integrations:")
    for integration in bootstrap.get("integrations", []):
        print(f"  {integration['id']} role={integration['role']} kind={integration['kind']}")
    return 0


def prompt_default(label: str, default: str) -> str:
    value = input(f"{label} [{default}]: ").strip()
    return value or default


def cmd_status(mode: str = "text") -> int:
    start_daemon_if_needed()
    health = HarnessClient().health()
    emit(health, mode, text=lambda: f"daemon: ok\ncore: {'ok' if health.get('core_ok') else 'down'}")
    return 0


def cmd_harness(args) -> int:
    if args.harness_command == "start":
        start_daemon_if_needed()
        print(f"daemon: {daemon_url()}")
        return 0
    if args.harness_command == "stop":
        client = HarnessClient()
        try:
            client.shutdown()
            print("daemon stopping")
        except HttpError as exc:
            print(exc, file=sys.stderr)
            return 1
        return 0
    if args.harness_command == "status":
        return cmd_status()
    if args.harness_command == "export-state":
        return cmd_export_state(args.out)
    if args.harness_command == "backup":
        return cmd_backup(args.out_dir)
    return 2


def cmd_backup(out_dir: str | None = None) -> int:
    paths = paths_from_env()
    backup_dir = Path(out_dir) if out_dir else paths.data_dir / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    manifest = {
        "created_at": stamp,
        "source_db": str(paths.db_path),
        "backup_dir": str(backup_dir),
        "files": [],
    }
    if paths.db_path.exists():
        backup_db = backup_dir / f"harness.sqlite3.{stamp}.bak"
        source = sqlite3.connect(str(paths.db_path))
        target = sqlite3.connect(str(backup_db))
        try:
            source.backup(target)
        finally:
            target.close()
            source.close()
        manifest["files"].append({"kind": "sqlite_backup", "path": str(backup_db), "size": backup_db.stat().st_size})
        for suffix in ("", "-wal", "-shm"):
            raw_src = Path(str(paths.db_path) + suffix)
            if raw_src.exists():
                raw_dest = backup_dir / f"{raw_src.name}.{stamp}.raw"
                shutil.copy2(raw_src, raw_dest)
                manifest["files"].append({"kind": "raw_sqlite_file", "path": str(raw_dest), "size": raw_dest.stat().st_size})
    artifact_manifest = backup_dir / f"artifact-manifest.{stamp}.jsonl"
    artifact_count = 0
    with artifact_manifest.open("w", encoding="utf-8") as handle:
        if paths.artifacts_dir.exists():
            for path in sorted(paths.artifacts_dir.glob("**/*")):
                if path.is_file():
                    rel = path.relative_to(paths.artifacts_dir).as_posix()
                    stat = path.stat()
                    handle.write(json.dumps({"path": rel, "size": stat.st_size, "mtime": stat.st_mtime}, ensure_ascii=False) + "\n")
                    artifact_count += 1
    manifest["files"].append({"kind": "artifact_manifest", "path": str(artifact_manifest), "count": artifact_count})
    manifest_path = backup_dir / f"backup-manifest.{stamp}.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(str(manifest_path))
    return 0


def cmd_export_state(out_path: str) -> int:
    paths = paths_from_env()
    if not paths.db_path.exists():
        print(f"harness DB not found: {paths.db_path}", file=sys.stderr)
        return 1
    tables = [
        "schema_migrations",
        "workspaces",
        "integrations",
        "chats",
        "chat_messages",
        "briefings",
        "handoffs",
        "chatgpt_handoffs",
        "runs",
        "events",
        "artifacts",
        "tool_calls",
        "approvals",
        "audit_events",
        "audience_grants",
        "feedback_events",
    ]
    destination = Path(out_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(paths.db_path))
    conn.row_factory = sqlite3.Row
    count = 0
    try:
        with destination.open("w", encoding="utf-8") as handle:
            for table in tables:
                exists = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name = ?", (table,)).fetchone()
                if not exists:
                    continue
                for row in conn.execute(f"SELECT * FROM {table}").fetchall():
                    handle.write(json.dumps({"table": table, "row": dict(row)}, ensure_ascii=False) + "\n")
                    count += 1
    finally:
        conn.close()
    print(f"exported {count} row(s) to {destination}")
    return 0


def cmd_workspace(args) -> int:
    start_daemon_if_needed()
    client = HarnessClient()
    if args.workspace_command == "list":
        result = client.workspaces()
        for workspace in result.get("workspaces", []):
            print(f"{workspace['id']} {workspace['name']} {workspace['root_path']} {workspace['status']}")
        return 0
    if args.workspace_command == "inspect":
        print(json.dumps(client.workspace(args.workspace_id), indent=2, ensure_ascii=False))
        return 0
    if args.workspace_command == "add":
        result = client.create_workspace(id=args.id, name=args.name, root_path=args.root_path)
        print(f"{result['id']} {result['root_path']}")
        return 0
    return 2


def cmd_integration(args) -> int:
    start_daemon_if_needed()
    client = HarnessClient()
    if args.integration_command == "list":
        result = client.integrations()
        for integration in result.get("integrations", []):
            print(f"{integration['id']} role={integration['role']} kind={integration['kind']} tier={integration['default_tier']}")
        return 0
    if args.integration_command == "inspect":
        print(json.dumps(client.integration(args.integration_id), indent=2, ensure_ascii=False))
        return 0
    if args.integration_command == "test":
        result = client.test_integration(args.integration_id)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    if args.integration_command == "doctor":
        result = client.doctor_integration(
            args.integration_id,
            run_smoke=args.smoke,
            task=args.task,
            timeout_sec=args.timeout_sec,
        )
        if result.get("ok"):
            print(f"{result['integration_id']}: ok")
        else:
            print(f"{result['integration_id']}: not ready")
        print(f"kind: {result['kind']}")
        print(f"diagnosis: {result['diagnosis']}")
        print(f"executable: {result.get('executable') or 'none'}")
        print(f"path: {result.get('executable_path') or 'not found'}")
        print(f"prompt: {result.get('prompt_delivery_mode') or 'none'}")
        print(f"approval_required: {result.get('default_approval_required')}")
        if result.get("setup_command"):
            print(f"setup: {result['setup_command']}")
        if result.get("health_command"):
            print("health: " + " ".join(str(part) for part in result["health_command"]))
        if result.get("smoke"):
            smoke = result["smoke"]
            print(f"smoke: {smoke.get('status') or ('ok' if smoke.get('ok') else 'failed')}")
            if smoke.get("run_id"):
                print(f"run: {smoke['run_id']}")
            if smoke.get("final"):
                print(smoke["final"])
        return 0
    if args.integration_command == "auth":
        result = client.update_integration_auth(
            args.integration_id,
            api_key_env=args.api_key_env,
            auth_ref=args.auth_ref,
        )
        print(f"{result['id']} auth_ref={result.get('auth_ref') or 'none'}")
        return 0
    if args.integration_command == "add":
        kind = args.kind.replace("-", "_")
        body = {
            "kind": kind,
            "id": args.id,
            "role": args.role,
            "base_url": args.base_url,
            "chat_path": args.chat_path,
            "model": args.model,
            "provider": args.provider,
            "reasoning_effort": args.reasoning_effort,
            "api_key_env": args.api_key_env,
            "api_key_ref": args.api_key_ref,
            "executable": args.executable,
            "args": args.args,
            "cwd": args.cwd,
            "tier": args.tier,
            "network_mode": args.network,
            "write_mode": args.write_mode,
            "weekly_budget": args.weekly_budget,
            "timeout_sec": args.timeout_sec,
            "prompt_mode": args.prompt_mode,
            "approval_required": args.approval_required,
            "async_run": args.async_run,
            "inherit_env": args.inherit_env,
            "make_default": args.role in {"micro", "specialist"},
        }
        result = client.create_integration(**{k: v for k, v in body.items() if v is not None})
        print(f"{result['id']} role={result['role']} kind={result['kind']}")
        return 0
    return 2


def cmd_print(message: str, mode: str = "text") -> int:
    start_daemon_if_needed()
    client = HarnessClient()
    chat = active_or_new_chat(client)
    result = client.post_message(chat["chat"]["id"], message)
    assistant = result["assistant_message"]
    emit(result, mode, text=lambda: assistant["content"])
    return 0


def cmd_continue(mode: str = "text", plain: bool = False) -> int:
    start_daemon_if_needed()
    client = HarnessClient()
    chat = active_or_new_chat(client)
    emit(chat, mode, text=lambda: format_chat_summary(chat))
    return 0


def interactive(plain: bool = False) -> int:
    start_daemon_if_needed()
    client = HarnessClient()
    chat = active_or_new_chat(client)
    if not sys.stdin.isatty():
        print("Alexandria CLI. Type /q to quit.")
        print(format_chat_summary(chat))
        for raw in sys.stdin:
            line = raw.strip()
            line = line.lstrip("\ufeff")
            if not line:
                continue
            if line in {"/q", "/quit", "q"}:
                break
            print(f"> {line}")
            result = client.post_message(chat["chat"]["id"], line)
            print(result["assistant_message"]["content"])
        return 0
    if not plain:
        return tui_loop(client, chat["chat"]["id"])
    print("Alexandria CLI. Type /q to quit.")
    print(format_chat_summary(chat))
    return repl(client, chat["chat"]["id"])


def repl(client: HarnessClient, chat_id: str) -> int:
    while True:
        try:
            line = input("> ").strip()
            line = line.lstrip("\ufeff")
        except EOFError:
            print()
            return 0
        if not line:
            continue
        if line in {"/q", "/quit", "q"}:
            return 0
        result = client.post_message(chat_id, line)
        print(result["assistant_message"]["content"])


def tui_loop(client: HarnessClient, chat_id: str) -> int:
    while True:
        chat = client.get_chat(chat_id)
        render_tui(chat)
        try:
            line = input("you> ").strip().lstrip("\ufeff")
        except EOFError:
            print()
            return 0
        if not line:
            continue
        if line in {"/q", "/quit", "q"}:
            return 0
        result = client.post_message(chat_id, line)
        chat = result.get("chat") or client.get_chat(chat_id)
        render_tui(chat)
        print(result["assistant_message"]["content"])
        if not sys.stdin.isatty():
            return 0


def render_tui(chat: dict) -> None:
    if sys.stdout.isatty():
        print("\033[2J\033[H", end="")
    chat_row = chat["chat"]
    width = max(72, min(120, terminal_width()))
    print("Alexandria".ljust(width - 32) + f"{chat_row['id']} [{chat_row.get('session_mode', 'chat')}] {chat_row['workspace_id']}")
    print("=" * width)
    print("Chat")
    for msg in chat.get("messages", [])[-10:]:
        actor = msg["actor"][:14].rjust(14)
        content = compact_line(msg["content"], width - 18)
        print(f"{actor}  {content}")
    print("-" * width)
    print("State")
    latest_briefing = (chat.get("briefings") or [None])[-1]
    latest_handoff = (chat.get("handoffs") or [None])[-1]
    latest_run = (chat.get("runs") or [None])[-1]
    print(f"briefing: {latest_briefing['id'] + ' route=' + str(latest_briefing.get('route_id')) if latest_briefing else 'none'}")
    print(f"handoff : {latest_handoff['id'] + ' ' + latest_handoff['status'] + ' target=' + latest_handoff['target_integration_id'] if latest_handoff else 'none'}")
    print(f"run     : {latest_run['id'] + ' ' + latest_run['status'] if latest_run else 'none'}")
    print("-" * width)
    print("@micro  @reviewer  @specialist    /brief  /handoff  /schedule  /runs  /tools  /approve  /status  /q")


def terminal_width() -> int:
    try:
        return os.get_terminal_size().columns
    except OSError:
        return 100


def compact_line(value: str, max_len: int) -> str:
    clean = " ".join(value.splitlines()).strip()
    if len(clean) <= max_len:
        return clean
    return clean[: max(0, max_len - 3)] + "..."


def cmd_briefing(args, mode: str = "text") -> int:
    start_daemon_if_needed()
    client = HarnessClient()
    if args.briefing_command == "inspect":
        result = client.get_briefing(args.briefing_id)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    if args.briefing_command == "assess":
        result = client.assess_briefing(briefing_id=args.briefing, route_id=args.route_id)
        emit(result, mode, text=lambda: json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    body = {
        "workspace_id": args.workspace,
        "task": args.task,
        "audience": args.audience,
    }
    if args.quality is not None:
        body["quality"] = args.quality
    result = client.compile_briefing(**body)
    print(f"{result['id']} route={result.get('route_id')}")
    return 0


def cmd_chat(args, mode: str = "text") -> int:
    start_daemon_if_needed()
    client = HarnessClient()
    if args.chat_command == "view":
        result = client.get_chat_view(args.chat_id)
        emit(result, mode, text=lambda: format_chat_summary(result))
        return 0
    if args.chat_command == "commands":
        result = client.commands(args.chat_id)
        if mode in {"json", "rpc"}:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            for command in result.get("commands", []):
                status = "enabled" if command.get("enabled") else f"disabled ({command.get('disabled_reason')})"
                print(f"{command['id']:<18} {status:<30} {command['description']}")
        return 0
    return 2


def cmd_feedback(args, mode: str = "text") -> int:
    start_daemon_if_needed()
    body = {
        "briefing_id": args.briefing,
        "route_id": args.route_id,
        "rating": args.rating,
        "quality": args.quality,
        "note": args.note,
        "tags": args.tag,
        "expected_ids": args.expected_id,
    }
    result = HarnessClient().feedback(**{key: value for key, value in body.items() if value is not None})
    emit(result, mode, text=lambda: f"{result['id']} rating={result['rating']} accepted={bool(result['accepted'])} reason={result['reason']}")
    return 0


def cmd_proof(route_id: str, mode: str = "text") -> int:
    start_daemon_if_needed()
    result = HarnessClient().proof(route_id)
    emit(result, mode, text=lambda: json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def cmd_handoff(args, mode: str = "text") -> int:
    start_daemon_if_needed()
    client = HarnessClient()
    if args.handoff_command == "list":
        result = client.handoffs()
        if mode in {"json", "rpc"}:
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return 0
        for handoff in result.get("handoffs", []):
            print(f"{handoff['id']} {handoff['status']} target={handoff['target_integration_id']} {handoff['task']}")
        return 0
    if args.handoff_command == "inspect":
        result = client.get_handoff(args.handoff_id)
        emit(result, mode, text=lambda: json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    if args.handoff_command == "reject":
        result = client.reject_handoff(args.handoff_id, args.reason)
        emit(result, mode, text=lambda: f"{result['id']} status={result['status']}")
        return 0
    body = {
        "workspace_id": args.workspace,
        "target": args.target,
        "task": args.task,
        "briefing_id": args.briefing,
        "quality": args.quality,
    }
    result = client.create_handoff(**{key: value for key, value in body.items() if value is not None})
    emit(result, mode, text=lambda: f"{result['id']} target={result['target_integration_id']} status={result['status']}")
    return 0


def cmd_schedule(handoff_id: str, mode: str = "text") -> int:
    start_daemon_if_needed()
    result = HarnessClient().schedule(handoff_id)
    if result.get("kind") == "approval_required":
        approval = result["approval"]
        emit(result, mode, text=lambda: f"approval required: {approval['id']} status={approval['status']}")
        return 0
    emit(result, mode, text=lambda: f"{result['id']} status={result['status']}")
    return 0


def cmd_run(args, mode: str = "text") -> int:
    start_daemon_if_needed()
    client = HarnessClient()
    if args.run_command == "inspect":
        result = client.get_run(args.run_id)
        emit(result, mode, text=lambda: json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    if args.run_command == "events":
        result = client.run_events(args.run_id)
        if mode in {"json", "rpc"}:
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return 0
        for event in result.get("events", []):
            print(json.dumps(event, ensure_ascii=False))
        return 0
    if args.run_command == "stop":
        result = client.stop_run(args.run_id)
        emit(result, mode, text=lambda: f"{result['run']['id']} status={result['run']['status']}")
        return 0
    if args.run_command == "watch":
        if mode in {"json", "rpc"}:
            result = client.run_events(args.run_id)
            run = client.get_run(args.run_id)["run"]
            print(json.dumps({"run": run, "events": result.get("events", [])}, indent=2, ensure_ascii=False))
            return 0
        terminal = {"run.completed", "run.failed", "run.stopped"}
        for event in client.stream_events(after=0, timeout=None):
            if event.get("run_id") != args.run_id:
                continue
            payload = event.get("payload", {})
            if event["event_type"] in {"agent.stdout", "agent.stderr"}:
                print(payload.get("line", ""))
            else:
                print(f"{event['seq']} {event['event_type']}")
            if event["event_type"] in terminal:
                break
        run = client.get_run(args.run_id)["run"]
        print(f"run {run['id']} {run['status']}")
        return 0
    return 2


def cmd_approval(args, mode: str = "text") -> int:
    start_daemon_if_needed()
    client = HarnessClient()
    if args.approval_command == "list":
        result = client.approvals(status=args.status, limit=args.limit)
        if mode in {"json", "rpc"}:
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return 0
        approvals = result.get("approvals", [])
        if not approvals:
            print("No approvals.")
            return 0
        for approval in approvals:
            request = approval.get("request") or {}
            print(f"{approval['id']} {approval['status']} {approval['action_type']} handoff={request.get('handoff_id')}")
        return 0
    if args.approval_command == "approve":
        result = client.approve(args.approval_id)
        emit(result, mode, text=lambda: approval_result_text(result, "approved"))
        return 0
    if args.approval_command == "reject":
        result = client.reject_approval(args.approval_id)
        emit(result, mode, text=lambda: approval_result_text(result, "rejected"))
        return 0
    return 2


def approval_result_text(result: dict, decision: str) -> str:
    approval = result["approval"]
    if result.get("run"):
        run = result["run"]
        return f"{decision}: {approval['id']}\nrun {run['id']} {run['status']}"
    return f"{decision}: {approval['id']} status={approval['status']}"


def cmd_chatgpt(args, mode: str = "text") -> int:
    start_daemon_if_needed()
    client = HarnessClient()
    if args.chatgpt_command == "handoff":
        result = client.create_chatgpt_handoff(
            chat_id=args.chat,
            workspace_id=args.workspace,
            briefing_id=args.briefing,
            task=args.task,
        )
        emit(
            result,
            mode,
            text=lambda: f"{result['id']} briefing={result.get('briefing_id')} open={result['local_open_url']}",
        )
        return 0
    if args.chatgpt_command == "show":
        result = client.get_chatgpt_handoff(args.handoff_id)
        emit(result, mode, text=lambda: json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    if args.chatgpt_command == "copy":
        prompt = client.chatgpt_prompt(args.handoff_id)
        if mode in {"json", "rpc"}:
            print(json.dumps({"handoff_id": args.handoff_id, "prompt_text": prompt}, indent=2, ensure_ascii=False))
        else:
            print(prompt, end="")
        return 0
    if args.chatgpt_command == "open":
        result = client.get_chatgpt_handoff(args.handoff_id)
        emit(result, mode, text=lambda: result["local_open_url"])
        return 0
    return 2


def cmd_audit(args, mode: str = "text") -> int:
    start_daemon_if_needed()
    result = HarnessClient().audit(args.limit)
    if mode in {"json", "rpc"}:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    for event in result.get("audit_events", []):
        print(f"{event['created_at']} {event['id']} {event['event_type']} {event.get('payload', {})}")
    return 0


def cmd_artifact(args, mode: str = "text") -> int:
    start_daemon_if_needed()
    result = HarnessClient().artifact(args.artifact_id)
    if mode in {"json", "rpc"}:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    print(f"{result['id']} kind={result['kind']} path={result['path']} size={result['size']}")
    if result.get("content") is not None:
        print(result["content"], end="" if result["content"].endswith("\n") else "\n")
    return 0


def active_or_new_chat(client: HarnessClient) -> dict:
    bootstrap = client.bootstrap()
    chat_id = bootstrap.get("state", {}).get("active_chat_id")
    if chat_id:
        return client.get_chat(chat_id)
    return client.create_chat("Alexandria chat")


def format_chat_summary(chat: dict) -> str:
    lines = [f"chat: {chat['chat']['id']} mode={chat['chat'].get('session_mode', 'chat')} workspace={chat['chat']['workspace_id']}"]
    if chat.get("briefings"):
        lines.append("briefings: " + ", ".join(item["id"] for item in chat["briefings"]))
    if chat.get("handoffs"):
        lines.append("handoffs: " + ", ".join(f"{item['id']}:{item['status']}" for item in chat["handoffs"]))
    if chat.get("chatgpt_handoffs"):
        lines.append("chatgpt: " + ", ".join(item["id"] for item in chat["chatgpt_handoffs"]))
    if chat.get("runs"):
        lines.append("runs: " + ", ".join(f"{item['id']}:{item['status']}" for item in chat["runs"]))
    if chat.get("tool_calls"):
        lines.append("tools: " + ", ".join(f"{item['id']}:{item['status']}:{item['tool_name']}" for item in chat["tool_calls"]))
    lines.append("messages:")
    for msg in chat.get("messages", [])[-12:]:
        lines.append(f"{msg['actor']:>11}  {msg['content']}")
    return "\n".join(lines)


def emit(value: Any, mode: str, text) -> None:
    if mode in {"json", "rpc"}:
        print(json.dumps(value, indent=2, ensure_ascii=False))
    else:
        print(text())


def start_daemon_if_needed() -> None:
    client = HarnessClient()
    try:
        client.health()
        return
    except Exception:
        pass
    if os.environ.get("ALEXANDRIA_DAEMON_URL"):
        raise RuntimeError(f"daemon is not reachable at {daemon_url()}")
    paths = paths_from_env()
    ensure_dirs(paths)
    log_out = (paths.log_dir / "daemon.out.log").open("ab")
    log_err = (paths.log_dir / "daemon.err.log").open("ab")
    env = os.environ.copy()
    env["PYTHONPATH"] = f"{paths.root / 'src'};{env.get('PYTHONPATH', '')}"
    args = [
        sys.executable,
        "-m",
        "alexandria_harness",
        "daemon",
        "serve",
        "--host",
        daemon_host(),
        "--port",
        str(daemon_port()),
    ]
    creationflags = 0
    if os.name == "nt":
        creationflags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
    proc = subprocess.Popen(
        args,
        cwd=str(paths.root),
        stdout=log_out,
        stderr=log_err,
        env=env,
        creationflags=creationflags,
        close_fds=True,
    )
    paths.pid_path.write_text(str(proc.pid), encoding="utf-8")
    deadline = time.time() + 8
    last_error = None
    while time.time() < deadline:
        try:
            client.health()
            return
        except Exception as exc:  # noqa: BLE001 - retry loop
            last_error = exc
            time.sleep(0.2)
    raise RuntimeError(f"daemon did not start: {last_error}")
