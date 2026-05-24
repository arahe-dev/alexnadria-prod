from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import threading
import time
from contextlib import nullcontext
from pathlib import Path
from typing import Any, Callable

from .db import append_audit, append_event, next_id, row_to_dict, rows_to_dicts
from .util import compact_json, utc_now, write_json


RUNNING_STATUSES = {"running", "stopping"}
MINIMAL_ENV_KEYS = ("PATH", "SystemRoot", "TEMP", "TMP", "COMSPEC", "PATHEXT", "WINDIR")
EmitEvent = Callable[..., dict]


class ProcessRegistry:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._processes: dict[str, subprocess.Popen] = {}

    def register(self, run_id: str, proc: subprocess.Popen) -> None:
        with self._lock:
            self._processes[run_id] = proc

    def get(self, run_id: str) -> subprocess.Popen | None:
        with self._lock:
            return self._processes.get(run_id)

    def unregister(self, run_id: str) -> None:
        with self._lock:
            self._processes.pop(run_id, None)

    def terminate(self, run_id: str, grace_sec: float = 3.0) -> bool:
        proc = self.get(run_id)
        if not proc:
            return False
        terminate_process_tree(proc, grace_sec=grace_sec)
        return True


def schedule_local_run(
    conn,
    paths,
    handoff: dict,
    integration: dict,
    briefing: dict | None,
    *,
    registry: ProcessRegistry | None = None,
    emit_event: EmitEvent | None = None,
    db_lock: threading.RLock | None = None,
    wait: bool = True,
) -> dict:
    event = emit_event or _default_emit_event(conn)
    guard = db_lock or nullcontext()
    run_context = _create_run(conn, paths, handoff, integration, briefing, event, guard)
    try:
        proc = _start_run_process(conn, run_context, integration, registry, event, guard)
    except Exception as exc:  # noqa: BLE001 - launch failures are persisted as failed runs
        _finalize_launch_failure(conn, run_context, integration, str(exc), event, guard)
        return row_to_dict(conn.execute("SELECT * FROM runs WHERE id = ?", (run_context["run_id"],)).fetchone())

    if wait:
        _execute_process_run(conn, run_context, integration, proc, registry, event, guard)
        return row_to_dict(conn.execute("SELECT * FROM runs WHERE id = ?", (run_context["run_id"],)).fetchone())

    thread = threading.Thread(
        target=_execute_process_run,
        args=(conn, run_context, integration, proc, registry, event, guard),
        name=f"alexandria-run-{run_context['run_id']}",
        daemon=True,
    )
    thread.start()
    return row_to_dict(conn.execute("SELECT * FROM runs WHERE id = ?", (run_context["run_id"],)).fetchone())


def _create_run(conn, paths, handoff: dict, integration: dict, briefing: dict | None, event: EmitEvent, guard) -> dict:
    run_id = next_id(conn, "runs", "run")
    now = utc_now()
    process_spec = dict(integration.get("process_spec") or {})
    workspace_id = handoff["workspace_id"]
    task = handoff["task"]
    cwd = process_spec.get("cwd")
    if not cwd:
        workspace = conn.execute("SELECT root_path FROM workspaces WHERE id = ?", (workspace_id,)).fetchone()
        cwd = workspace["root_path"] if workspace else str(paths.root)

    run_dir = paths.artifacts_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    briefing_path = run_dir / "briefing.md"
    prompt_path = run_dir / "prompt.md"
    if briefing:
        briefing_path.write_text(briefing.get("agent_markdown", ""), encoding="utf-8")
        briefing_json = briefing.get("briefing") or {}
        write_json(run_dir / "briefing.json", briefing_json)
        write_json(run_dir / "packet.json", briefing_json.get("packet_response") or {})
        write_json(
            run_dir / "proof.json",
            (briefing_json.get("sections") or {}).get("route_proof_summary") or {},
        )

    specialist_prompt = build_specialist_prompt(handoff, briefing, integration)
    prompt_path.write_text(specialist_prompt, encoding="utf-8")
    request = {
        "handoff": handoff,
        "integration_id": integration["id"],
        "process_spec": redact_process_spec(process_spec),
        "briefing_id": handoff.get("briefing_id"),
    }
    write_json(run_dir / "request.json", request)
    effective_tier = handoff.get("requested_tier") or integration.get("default_tier") or "dev_agent"
    process_spec["effective_tier"] = effective_tier
    process_spec["alexandria_env"] = {
        "ALEXANDRIA_TASK": task,
        "ALEXANDRIA_BRIEFING_ID": handoff.get("briefing_id") or "",
        "ALEXANDRIA_BRIEFING_PATH": str(briefing_path),
        "ALEXANDRIA_PROMPT_PATH": str(prompt_path),
    }

    with guard:
        conn.execute("UPDATE handoffs SET effective_tier = ? WHERE id = ?", (effective_tier, handoff["id"]))
        conn.execute(
            """
            INSERT INTO runs(
              id, workspace_id, handoff_id, integration_id, task, briefing_id, packet_id,
              route_id, cwd, status, effective_tier, capability_snapshot_json,
              recovery_policy, created_at, started_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'running', ?, ?, 'mark_failed', ?, ?)
            """,
            (
                run_id,
                workspace_id,
                handoff["id"],
                integration["id"],
                task,
                handoff.get("briefing_id"),
                briefing.get("packet_id") if briefing else None,
                briefing.get("route_id") if briefing else None,
                cwd,
                effective_tier,
                compact_json(integration.get("capabilities") or {}),
                now,
                now,
            ),
        )
        event("run.created", {"run_id": run_id}, run_id=run_id, handoff_id=handoff["id"], workspace_id=workspace_id)
        event("run.started", {"run_id": run_id}, run_id=run_id, handoff_id=handoff["id"], workspace_id=workspace_id)
        append_audit(conn, "run.started", {"run_id": run_id, "handoff_id": handoff["id"], "integration_id": integration["id"]})
        if handoff.get("briefing_id"):
            event(
                "briefing.attached",
                {"briefing_id": handoff.get("briefing_id"), "route_id": briefing.get("route_id") if briefing else None},
                run_id=run_id,
                handoff_id=handoff["id"],
                workspace_id=workspace_id,
            )
        conn.commit()

    return {
        "run_id": run_id,
        "workspace_id": workspace_id,
        "handoff_id": handoff["id"],
        "task": task,
        "cwd": cwd,
        "run_dir": run_dir,
        "briefing_path": briefing_path,
        "prompt_path": prompt_path,
        "prompt": specialist_prompt,
        "process_spec": process_spec,
    }


def _start_run_process(
    conn,
    run_context: dict,
    integration: dict,
    registry: ProcessRegistry | None,
    event: EmitEvent,
    guard,
) -> subprocess.Popen:
    process_spec = run_context["process_spec"]
    executable = process_spec["executable"]
    args = process_spec.get("args") or []
    if not isinstance(args, list):
        raise ValueError("ProcessSpec args must be a list")

    secret_file_env, secret_files = resolve_secret_files(process_spec.get("secret_file_refs") or {}, run_context["run_dir"])
    run_context["secret_files"] = secret_files
    env = build_child_env(
        {
            **process_spec,
            "secret_file_env": secret_file_env,
        },
        os.environ,
    )
    final_args, stdin_text = build_process_args(
        args,
        process_spec,
        run_context["prompt"],
        run_context["prompt_path"],
        run_context["cwd"],
    )
    run_context["stdin_text"] = stdin_text

    creationflags = 0
    if os.name == "nt":
        creationflags = subprocess.CREATE_NEW_PROCESS_GROUP
    proc = subprocess.Popen(
        [executable, *final_args],
        cwd=run_context["cwd"],
        env=env,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdin=subprocess.PIPE if stdin_text is not None else subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        shell=False,
        creationflags=creationflags,
    )
    if registry:
        registry.register(run_context["run_id"], proc)
    with guard:
        conn.execute(
            "UPDATE runs SET pid = ?, process_group_id = ?, heartbeat_at = ? WHERE id = ?",
            (proc.pid, proc.pid, utc_now(), run_context["run_id"]),
        )
        event(
            "run.heartbeat",
            {"run_id": run_context["run_id"], "pid": proc.pid},
            run_id=run_context["run_id"],
            handoff_id=run_context["handoff_id"],
            workspace_id=run_context["workspace_id"],
        )
        conn.commit()
    return proc


def _execute_process_run(
    conn,
    run_context: dict,
    integration: dict,
    proc: subprocess.Popen,
    registry: ProcessRegistry | None,
    event: EmitEvent,
    guard,
) -> None:
    stdout_lines: list[str] = []
    stderr_lines: list[str] = []
    readers = [
        threading.Thread(
            target=_stream_pipe,
            args=(conn, run_context, integration, proc.stdout, "agent.stdout", stdout_lines, event, guard),
            daemon=True,
        ),
        threading.Thread(
            target=_stream_pipe,
            args=(conn, run_context, integration, proc.stderr, "agent.stderr", stderr_lines, event, guard),
            daemon=True,
        ),
    ]
    for reader in readers:
        reader.start()

    status = "completed"
    failure_reason = None
    returncode = None
    timeout_sec = int(run_context["process_spec"].get("timeout_sec") or 30)
    try:
        _write_stdin(proc, run_context.get("stdin_text"))
        returncode = proc.wait(timeout=timeout_sec)
        if returncode != 0:
            status = "failed"
            failure_reason = f"exit_code_{returncode}"
    except subprocess.TimeoutExpired:
        status = "failed"
        failure_reason = "timeout"
        timeout_line = f"process timed out after {timeout_sec} seconds"
        stderr_lines.append(timeout_line)
        _emit_line(conn, run_context, integration, "agent.stderr", timeout_line, event, guard)
        terminate_process_tree(proc)
    except Exception as exc:  # noqa: BLE001 - persisted failure is intentional
        status = "failed"
        failure_reason = str(exc)
        error_line = str(exc)
        stderr_lines.append(error_line)
        _emit_line(conn, run_context, integration, "agent.stderr", error_line, event, guard)
        terminate_process_tree(proc)
    finally:
        for reader in readers:
            reader.join(timeout=2)
        if registry:
            registry.unregister(run_context["run_id"])
        _remove_secret_files(run_context.get("secret_files") or [])

    with guard:
        current = row_to_dict(conn.execute("SELECT * FROM runs WHERE id = ?", (run_context["run_id"],)).fetchone())
        if current and current.get("status") in {"stopped", "stopping"}:
            status = "stopped"
            failure_reason = current.get("failure_reason") or "stopped"
        elif status == "completed" and returncode is None:
            status = "failed"
            failure_reason = failure_reason or "no_exit_code"
        _finalize_run(conn, run_context, integration, stdout_lines, stderr_lines, status, failure_reason, event)
        conn.commit()


def _stream_pipe(
    conn,
    run_context: dict,
    integration: dict,
    pipe,
    event_type: str,
    buffer: list[str],
    event: EmitEvent,
    guard,
) -> None:
    if pipe is None:
        return
    try:
        for raw in iter(pipe.readline, ""):
            if raw == "":
                break
            line = raw.rstrip("\r\n")
            buffer.append(line)
            _emit_line(conn, run_context, integration, event_type, line, event, guard)
    finally:
        try:
            pipe.close()
        except Exception:
            pass


def _emit_line(conn, run_context: dict, integration: dict, event_type: str, line: str, event: EmitEvent, guard) -> None:
    with guard:
        event(
            event_type,
            {"line": line},
            actor=f"integration:{integration['id']}",
            run_id=run_context["run_id"],
            handoff_id=run_context["handoff_id"],
            workspace_id=run_context["workspace_id"],
        )
        conn.execute("UPDATE runs SET heartbeat_at = ? WHERE id = ?", (utc_now(), run_context["run_id"]))
        conn.commit()


def _write_stdin(proc: subprocess.Popen, stdin_text: str | None) -> None:
    if stdin_text is None or proc.stdin is None:
        return
    try:
        proc.stdin.write(stdin_text)
        proc.stdin.flush()
    finally:
        proc.stdin.close()


def _finalize_launch_failure(conn, run_context: dict, integration: dict, failure_reason: str, event: EmitEvent, guard) -> None:
    _remove_secret_files(run_context.get("secret_files") or [])
    with guard:
        _finalize_run(conn, run_context, integration, [], [failure_reason], "failed", failure_reason, event)
        conn.commit()


def _finalize_run(
    conn,
    run_context: dict,
    integration: dict,
    stdout_lines: list[str],
    stderr_lines: list[str],
    status: str,
    failure_reason: str | None,
    event: EmitEvent,
) -> None:
    run_dir = run_context["run_dir"]
    stdout_text = "\n".join(stdout_lines)
    stderr_text = "\n".join(stderr_lines)
    if stdout_text:
        stdout_text += "\n"
    if stderr_text:
        stderr_text += "\n"
    (run_dir / "stdout.log").write_text(stdout_text, encoding="utf-8")
    (run_dir / "stderr.log").write_text(stderr_text, encoding="utf-8")
    (run_dir / "final.md").write_text(stdout_text if stdout_text else stderr_text, encoding="utf-8")
    write_json(run_dir / "files_changed.json", [])

    for kind, file_name in (("stdout", "stdout.log"), ("stderr", "stderr.log"), ("final", "final.md"), ("request", "request.json")):
        artifact_id = next_id(conn, "artifacts", "art")
        conn.execute(
            """
            INSERT INTO artifacts(id, run_id, kind, path, metadata_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (artifact_id, run_context["run_id"], kind, str(run_dir / file_name), compact_json({}), utc_now()),
        )
        event(
            "artifact.created",
            {"artifact_id": artifact_id, "kind": kind},
            run_id=run_context["run_id"],
            handoff_id=run_context["handoff_id"],
            workspace_id=run_context["workspace_id"],
        )

    completed_at = utc_now()
    conn.execute(
        """
        UPDATE runs
        SET status = ?, failure_reason = ?, completed_at = ?
        WHERE id = ?
        """,
        (status, failure_reason, completed_at, run_context["run_id"]),
    )
    handoff_status = "completed" if status == "completed" else status
    conn.execute(
        """
        UPDATE handoffs
        SET status = ?, effective_tier = ?, completed_at = ?
        WHERE id = ?
        """,
        (handoff_status, run_context["process_spec"].get("effective_tier"), completed_at, run_context["handoff_id"]),
    )
    event(
        f"run.{status}",
        {"run_id": run_context["run_id"], "failure_reason": failure_reason},
        run_id=run_context["run_id"],
        handoff_id=run_context["handoff_id"],
        workspace_id=run_context["workspace_id"],
    )
    append_audit(conn, f"run.{status}", {"run_id": run_context["run_id"], "failure_reason": failure_reason})

    events = rows_to_dicts(conn.execute("SELECT * FROM events WHERE run_id = ? ORDER BY seq", (run_context["run_id"],)).fetchall())
    with (run_dir / "events.jsonl").open("w", encoding="utf-8") as handle:
        for item in events:
            handle.write(compact_json(item))
            handle.write("\n")
    artifact_files = [
        ("prompt", "prompt.md"),
        ("briefing_markdown", "briefing.md"),
        ("briefing_json", "briefing.json"),
        ("packet_json", "packet.json"),
        ("proof_json", "proof.json"),
        ("stdout", "stdout.log"),
        ("stderr", "stderr.log"),
        ("final", "final.md"),
        ("request", "request.json"),
        ("events", "events.jsonl"),
        ("files_changed", "files_changed.json"),
    ]
    existing = {row["path"] for row in conn.execute("SELECT path FROM artifacts WHERE run_id = ?", (run_context["run_id"],)).fetchall()}
    for kind, file_name in artifact_files:
        path = run_dir / file_name
        if not path.exists() or str(path) in existing:
            continue
        artifact_id = next_id(conn, "artifacts", "art")
        conn.execute(
            """
            INSERT INTO artifacts(id, run_id, kind, path, metadata_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (artifact_id, run_context["run_id"], kind, str(path), compact_json({}), utc_now()),
        )
        event(
            "artifact.created",
            {"artifact_id": artifact_id, "kind": kind},
            run_id=run_context["run_id"],
            handoff_id=run_context["handoff_id"],
            workspace_id=run_context["workspace_id"],
        )


def build_child_env(process_spec: dict, base_env: dict[str, str]) -> dict[str, str]:
    tier = process_spec.get("effective_tier") or process_spec.get("tier")
    inherit_env = bool(process_spec.get("inherit_env")) and tier == "full_trust_local"
    env = dict(base_env) if inherit_env else {key: base_env[key] for key in MINIMAL_ENV_KEYS if key in base_env}

    for key, value in (process_spec.get("alexandria_env") or {}).items():
        env[str(key)] = str(value)
    for key in process_spec.get("env_allowlist") or []:
        if key in base_env:
            env[key] = base_env[key]
    env.update(resolve_secret_env(process_spec.get("secret_env_refs") or {}, base_env))
    env.update(process_spec.get("secret_file_env") or {})
    return env


def build_specialist_prompt(handoff: dict, briefing: dict | None, integration: dict) -> str:
    lines = [
        f"# HANDOFF {handoff['id']}",
        "",
        f"Target: {integration['id']}",
        f"Tier: {handoff.get('requested_tier') or integration.get('default_tier') or 'dev_agent'}",
        "",
        "## Task",
        handoff["task"],
    ]
    if briefing:
        lines.extend(["", "## Alexandria Briefing", briefing.get("agent_markdown", "")])
    lines.extend(
        [
            "",
            "## Output Contract",
            "Return a concise final result. Do not assume rejected-context text is factual.",
        ]
    )
    return "\n".join(lines).strip() + "\n"


def build_process_args(args: list[Any], process_spec: dict, prompt: str, prompt_path: Path, cwd: str) -> tuple[list[str], str | None]:
    final_args = [replace_placeholders(str(arg), prompt_path, cwd) for arg in args]
    prompt_mode = process_spec.get("prompt_mode") or "none"
    stdin_text = None
    if prompt_mode == "append_arg":
        final_args.append(prompt)
    elif prompt_mode == "prompt_file_arg":
        final_args.append(str(prompt_path))
    elif prompt_mode == "at_prompt_file_arg":
        final_args.append(f"@{prompt_path}")
    elif prompt_mode == "stdin":
        stdin_text = prompt
    elif prompt_mode == "none":
        pass
    else:
        raise ValueError(f"unsupported prompt_mode: {prompt_mode}")
    return final_args, stdin_text


def replace_placeholders(value: str, prompt_path: Path, cwd: str) -> str:
    return value.replace("{prompt_file}", str(prompt_path)).replace("{workspace}", cwd)


def resolve_secret_env(secret_env_refs: dict[str, str], base_env: dict[str, str] | None = None) -> dict[str, str]:
    env: dict[str, str] = {}
    for target, ref in secret_env_refs.items():
        env[target] = resolve_auth_ref(ref, base_env)
    return env


def resolve_secret_files(secret_file_refs: dict[str, str], run_dir: Path) -> tuple[dict[str, str], list[Path]]:
    env: dict[str, str] = {}
    files: list[Path] = []
    if not secret_file_refs:
        return env, files
    secret_dir = Path(tempfile.mkdtemp(prefix="secrets_", dir=str(run_dir)))
    files.append(secret_dir)
    for target, ref in secret_file_refs.items():
        value = resolve_auth_ref(ref)
        path = secret_dir / f"{target}.secret"
        path.write_text(value, encoding="utf-8")
        env[target] = str(path)
        files.append(path)
    return env, files


def resolve_auth_ref(ref: str, base_env: dict[str, str] | None = None) -> str:
    source_env = base_env or os.environ
    if ref.startswith("env:"):
        key = ref.removeprefix("env:")
        if key not in source_env:
            raise RuntimeError(f"missing env secret: {key}")
        return source_env[key]
    if ref.startswith("file:"):
        return Path(ref.removeprefix("file:")).read_text(encoding="utf-8")
    raise RuntimeError(f"unsupported auth_ref: {ref}")


def redact_process_spec(process_spec: dict) -> dict:
    redacted = dict(process_spec)
    if redacted.get("secret_env_refs"):
        redacted["secret_env_refs"] = {key: redact_ref(ref) for key, ref in redacted["secret_env_refs"].items()}
    if redacted.get("secret_file_refs"):
        redacted["secret_file_refs"] = {key: redact_ref(ref) for key, ref in redacted["secret_file_refs"].items()}
    return redacted


def redact_ref(ref: str) -> str:
    if ref.startswith("env:"):
        return ref
    if ref.startswith("file:"):
        return "file:<redacted>"
    return "<redacted>"


def recover_interrupted_runs(conn) -> list[dict]:
    rows = rows_to_dicts(
        conn.execute("SELECT * FROM runs WHERE status IN ('running', 'stopping') ORDER BY created_at").fetchall()
    )
    recovered: list[dict] = []
    for run in rows:
        policy = run.get("recovery_policy") or "mark_failed"
        pid = run.get("pid")
        alive = process_alive(pid)
        if policy == "reattach" and alive:
            conn.execute("UPDATE runs SET heartbeat_at = ? WHERE id = ?", (utc_now(), run["id"]))
            append_event(conn, "run.recovered", {"run_id": run["id"], "pid": pid, "policy": policy}, run_id=run["id"], handoff_id=run.get("handoff_id"), workspace_id=run.get("workspace_id"))
            continue
        status = "failed"
        reason = "daemon_restarted"
        conn.execute(
            "UPDATE runs SET status = ?, failure_reason = ?, completed_at = ? WHERE id = ?",
            (status, reason, utc_now(), run["id"]),
        )
        append_event(conn, "run.recovered_failed", {"run_id": run["id"], "pid": pid, "policy": policy, "process_alive": alive}, run_id=run["id"], handoff_id=run.get("handoff_id"), workspace_id=run.get("workspace_id"))
        append_audit(conn, "run.recovered_failed", {"run_id": run["id"], "policy": policy, "process_alive": alive})
        recovered.append(row_to_dict(conn.execute("SELECT * FROM runs WHERE id = ?", (run["id"],)).fetchone()))
    conn.commit()
    return recovered


def process_alive(pid: int | None) -> bool:
    if not pid:
        return False
    if os.name == "nt":
        result = subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], text=True, capture_output=True, timeout=5)
        return str(pid) in result.stdout
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def terminate_process_tree(proc: subprocess.Popen, grace_sec: float = 3.0) -> None:
    if proc.poll() is not None:
        return
    if os.name == "nt":
        taskkill = shutil.which("taskkill")
        if taskkill:
            subprocess.run([taskkill, "/PID", str(proc.pid), "/T", "/F"], text=True, capture_output=True, timeout=10)
        else:
            proc.terminate()
    else:
        proc.terminate()
    deadline = time.time() + grace_sec
    while time.time() < deadline:
        if proc.poll() is not None:
            return
        time.sleep(0.05)
    if proc.poll() is None:
        proc.kill()


def _remove_secret_files(paths: list[Path]) -> None:
    for path in reversed(paths):
        try:
            if path.is_dir():
                path.rmdir()
            else:
                path.unlink(missing_ok=True)
        except Exception:
            pass


def _default_emit_event(conn) -> EmitEvent:
    def _emit(event_type: str, payload: dict, **kwargs) -> dict:
        return append_event(conn, event_type, payload, **kwargs)

    return _emit
