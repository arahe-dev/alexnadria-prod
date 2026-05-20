from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from .client import HarnessClient
from .config import daemon_host, daemon_port, daemon_url, ensure_dirs, paths_from_env
from .db import initialize
from .http import HttpError


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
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
        return cmd_continue(mode=args.mode)
    if not args.command:
        return interactive()
    command = args.command
    if command == "setup":
        return cmd_setup()
    if command == "status":
        return cmd_status(mode=args.mode)
    if command == "harness":
        return cmd_harness(args)
    if command == "workspace":
        return cmd_workspace(args)
    if command == "integration":
        return cmd_integration(args)
    if command == "briefing":
        return cmd_briefing(args)
    if command == "proof":
        return cmd_proof(args.route_id, mode=args.mode)
    if command == "handoff":
        return cmd_handoff(args)
    if command == "schedule":
        return cmd_schedule(args.handoff_id)
    if command == "run":
        return cmd_run(args)
    parser.error(f"unknown command {command}")
    return 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="alexandria")
    parser.add_argument("--continue", dest="continue_chat", action="store_true", help="resume the last chat")
    parser.add_argument("--print", dest="print_message", nargs="?", const="", help="send one message and exit")
    parser.add_argument("--mode", choices=["text", "json", "rpc"], default="text")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("setup")
    sub.add_parser("status")

    harness = sub.add_parser("harness")
    harness_sub = harness.add_subparsers(dest="harness_command", required=True)
    harness_sub.add_parser("start")
    harness_sub.add_parser("stop")
    harness_sub.add_parser("status")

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
    i_add = integration_sub.add_parser("add")
    i_add.add_argument("kind", choices=["openai-compatible", "local-command"])
    i_add.add_argument("--id")
    i_add.add_argument("--role", choices=["micro", "specialist", "reviewer"], default="micro")
    i_add.add_argument("--base-url")
    i_add.add_argument("--chat-path")
    i_add.add_argument("--model")
    i_add.add_argument("--api-key-env")
    i_add.add_argument("--executable")
    i_add.add_argument("--args", nargs="*")
    i_add.add_argument("--cwd")
    i_add.add_argument("--tier", default="dev_agent")
    i_add.add_argument("--network", default="localhost")

    briefing = sub.add_parser("briefing")
    briefing_sub = briefing.add_subparsers(dest="briefing_command", required=True)
    b_compile = briefing_sub.add_parser("compile")
    b_compile.add_argument("--workspace", default="workspace_default")
    b_compile.add_argument("--task", required=True)
    b_compile.add_argument("--audience", default="local_agent")
    b_inspect = briefing_sub.add_parser("inspect")
    b_inspect.add_argument("briefing_id")

    proof = sub.add_parser("proof")
    proof.add_argument("route_id")

    handoff = sub.add_parser("handoff")
    handoff_sub = handoff.add_subparsers(dest="handoff_command", required=True)
    h_create = handoff_sub.add_parser("create")
    h_create.add_argument("--workspace", default="workspace_default")
    h_create.add_argument("--target", default="local_command")
    h_create.add_argument("--task", required=True)
    h_create.add_argument("--briefing")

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
    return parser


def cmd_setup() -> int:
    paths = paths_from_env()
    ensure_dirs(paths)
    conn = initialize(paths)
    conn.close()
    start_daemon_if_needed()
    client = HarnessClient()
    bootstrap = client.bootstrap()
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
    return 2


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
    if args.integration_command == "add":
        kind = args.kind.replace("-", "_")
        body = {
            "kind": kind,
            "id": args.id,
            "role": args.role,
            "base_url": args.base_url,
            "chat_path": args.chat_path,
            "model": args.model,
            "api_key_env": args.api_key_env,
            "executable": args.executable,
            "args": args.args,
            "cwd": args.cwd,
            "tier": args.tier,
            "network_mode": args.network,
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


def cmd_continue(mode: str = "text") -> int:
    start_daemon_if_needed()
    client = HarnessClient()
    chat = active_or_new_chat(client)
    if mode != "text" or not sys.stdin.isatty():
        emit(chat, mode, text=lambda: format_chat_summary(chat))
        return 0
    print(format_chat_summary(chat))
    return repl(client, chat["chat"]["id"])


def interactive() -> int:
    start_daemon_if_needed()
    client = HarnessClient()
    chat = active_or_new_chat(client)
    print("Alexandria CLI. Type /q to quit.")
    print(format_chat_summary(chat))
    if not sys.stdin.isatty():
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


def cmd_briefing(args) -> int:
    start_daemon_if_needed()
    client = HarnessClient()
    if args.briefing_command == "inspect":
        result = client.get_briefing(args.briefing_id)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    result = HarnessClient().compile_briefing(
        workspace_id=args.workspace,
        task=args.task,
        audience=args.audience,
    )
    print(f"{result['id']} route={result.get('route_id')}")
    return 0


def cmd_proof(route_id: str, mode: str = "text") -> int:
    start_daemon_if_needed()
    result = HarnessClient().proof(route_id)
    emit(result, mode, text=lambda: json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def cmd_handoff(args) -> int:
    start_daemon_if_needed()
    result = HarnessClient().create_handoff(
        workspace_id=args.workspace,
        target=args.target,
        task=args.task,
        briefing_id=args.briefing,
    )
    print(f"{result['id']} target={result['target_integration_id']} status={result['status']}")
    return 0


def cmd_schedule(handoff_id: str) -> int:
    start_daemon_if_needed()
    result = HarnessClient().schedule(handoff_id)
    print(f"{result['id']} status={result['status']}")
    return 0


def cmd_run(args) -> int:
    start_daemon_if_needed()
    client = HarnessClient()
    if args.run_command == "inspect":
        result = client.get_run(args.run_id)
        print(json.dumps(result, indent=2))
        return 0
    if args.run_command == "events":
        result = client.run_events(args.run_id)
        for event in result.get("events", []):
            print(json.dumps(event, ensure_ascii=False))
        return 0
    if args.run_command == "stop":
        result = client.stop_run(args.run_id)
        print(f"{result['run']['id']} status={result['run']['status']}")
        return 0
    if args.run_command == "watch":
        result = client.run_events(args.run_id)
        for event in result.get("events", []):
            payload = event.get("payload", {})
            if event["event_type"] in {"agent.stdout", "agent.stderr"}:
                print(payload.get("line", ""))
            else:
                print(f"{event['seq']} {event['event_type']}")
        run = client.get_run(args.run_id)["run"]
        print(f"run {run['id']} {run['status']}")
        return 0
    return 2


def active_or_new_chat(client: HarnessClient) -> dict:
    bootstrap = client.bootstrap()
    chat_id = bootstrap.get("state", {}).get("active_chat_id")
    if chat_id:
        return client.get_chat(chat_id)
    return client.create_chat("Alexandria chat")


def format_chat_summary(chat: dict) -> str:
    lines = [f"chat: {chat['chat']['id']} workspace={chat['chat']['workspace_id']}"]
    if chat.get("briefings"):
        lines.append("briefings: " + ", ".join(item["id"] for item in chat["briefings"]))
    if chat.get("handoffs"):
        lines.append("handoffs: " + ", ".join(f"{item['id']}:{item['status']}" for item in chat["handoffs"]))
    if chat.get("runs"):
        lines.append("runs: " + ", ".join(f"{item['id']}:{item['status']}" for item in chat["runs"]))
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
