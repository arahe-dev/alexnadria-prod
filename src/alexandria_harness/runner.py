from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from .db import append_audit, append_event, next_id, row_to_dict, rows_to_dicts
from .util import compact_json, parse_json, utc_now, write_json


RUNNING_STATUSES = {"running", "stopping"}


def schedule_local_run(conn, paths, handoff: dict, integration: dict, briefing: dict | None) -> dict:
    run_id = next_id(conn, "runs", "run")
    now = utc_now()
    process_spec = integration.get("process_spec") or {}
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
            handoff.get("requested_tier") or integration.get("default_tier") or "dev_agent",
            compact_json(integration.get("capabilities") or {}),
            now,
            now,
        ),
    )
    append_event(conn, "run.created", {"run_id": run_id}, run_id=run_id, handoff_id=handoff["id"], workspace_id=workspace_id)
    append_event(conn, "run.started", {"run_id": run_id}, run_id=run_id, handoff_id=handoff["id"], workspace_id=workspace_id)
    append_audit(conn, "run.started", {"run_id": run_id, "handoff_id": handoff["id"], "integration_id": integration["id"]})
    if handoff.get("briefing_id"):
        append_event(
            conn,
            "briefing.attached",
            {"briefing_id": handoff.get("briefing_id"), "route_id": briefing.get("route_id") if briefing else None},
            run_id=run_id,
            handoff_id=handoff["id"],
            workspace_id=workspace_id,
        )
    conn.commit()

    stdout_text = ""
    stderr_text = ""
    status = "completed"
    failure_reason = None
    secret_files: list[Path] = []
    proc: subprocess.Popen | None = None
    try:
        executable = process_spec["executable"]
        args = process_spec.get("args") or []
        if not isinstance(args, list):
            raise ValueError("ProcessSpec args must be a list")
        env = {}
        allowlist = process_spec.get("env_allowlist") or []
        for key in allowlist:
            if key in os.environ:
                env[key] = os.environ[key]
        env.update(resolve_secret_env(process_spec.get("secret_env_refs") or {}))
        secret_file_env, secret_files = resolve_secret_files(process_spec.get("secret_file_refs") or {}, run_dir)
        env.update(secret_file_env)
        env.update(
            {
                "ALEXANDRIA_TASK": task,
                "ALEXANDRIA_BRIEFING_ID": handoff.get("briefing_id") or "",
                "ALEXANDRIA_BRIEFING_PATH": str(briefing_path),
                "ALEXANDRIA_PROMPT_PATH": str(prompt_path),
            }
        )
        final_args, stdin_text = build_process_args(args, process_spec, specialist_prompt, prompt_path, cwd)
        proc = subprocess.Popen(
            [executable, *final_args],
            cwd=cwd,
            env={**os.environ, **env},
            text=True,
            stdin=subprocess.PIPE if stdin_text is not None else subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
        )
        conn.execute(
            "UPDATE runs SET pid = ?, process_group_id = ?, heartbeat_at = ? WHERE id = ?",
            (proc.pid, proc.pid, utc_now(), run_id),
        )
        append_event(conn, "run.heartbeat", {"run_id": run_id, "pid": proc.pid}, run_id=run_id, handoff_id=handoff["id"], workspace_id=workspace_id)
        conn.commit()
        stdout_text, stderr_text = proc.communicate(input=stdin_text, timeout=int(process_spec.get("timeout_sec") or 30))
        stdout_text = stdout_text or ""
        stderr_text = stderr_text or ""
        if proc.returncode != 0:
            status = "failed"
            failure_reason = f"exit_code_{proc.returncode}"
    except subprocess.TimeoutExpired as exc:
        status = "failed"
        failure_reason = "timeout"
        stderr_text = f"process timed out after {process_spec.get('timeout_sec') or 30} seconds"
        if proc:
            proc.kill()
    except Exception as exc:  # noqa: BLE001 - persisted failure is intentional
        status = "failed"
        failure_reason = str(exc)
        stderr_text = str(exc)
    finally:
        for path in secret_files:
            try:
                path.unlink(missing_ok=True)
            except Exception:
                pass

    (run_dir / "stdout.log").write_text(stdout_text, encoding="utf-8")
    (run_dir / "stderr.log").write_text(stderr_text, encoding="utf-8")
    (run_dir / "final.md").write_text(stdout_text if stdout_text else stderr_text, encoding="utf-8")
    write_json(run_dir / "files_changed.json", [])
    for line in stdout_text.splitlines():
        append_event(conn, "agent.stdout", {"line": line}, actor=f"integration:{integration['id']}", run_id=run_id, handoff_id=handoff["id"], workspace_id=workspace_id)
    for line in stderr_text.splitlines():
        append_event(conn, "agent.stderr", {"line": line}, actor=f"integration:{integration['id']}", run_id=run_id, handoff_id=handoff["id"], workspace_id=workspace_id)
    artifact_ids = []
    for kind, file_name in (("stdout", "stdout.log"), ("stderr", "stderr.log"), ("final", "final.md"), ("request", "request.json")):
        artifact_id = next_id(conn, "artifacts", "art")
        artifact_ids.append(artifact_id)
        conn.execute(
            """
            INSERT INTO artifacts(id, run_id, kind, path, metadata_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (artifact_id, run_id, kind, str(run_dir / file_name), compact_json({}), utc_now()),
        )
        append_event(conn, "artifact.created", {"artifact_id": artifact_id, "kind": kind}, run_id=run_id, handoff_id=handoff["id"], workspace_id=workspace_id)
    completed_at = utc_now()
    conn.execute(
        """
        UPDATE runs
        SET status = ?, failure_reason = ?, completed_at = ?
        WHERE id = ?
        """,
        (status, failure_reason, completed_at, run_id),
    )
    conn.execute(
        """
        UPDATE handoffs
        SET status = ?, effective_tier = ?, completed_at = ?
        WHERE id = ?
        """,
        ("completed" if status == "completed" else "failed", handoff.get("requested_tier"), completed_at, handoff["id"]),
    )
    append_event(conn, f"run.{status}", {"run_id": run_id, "failure_reason": failure_reason}, run_id=run_id, handoff_id=handoff["id"], workspace_id=workspace_id)
    append_audit(conn, f"run.{status}", {"run_id": run_id, "failure_reason": failure_reason})
    events = rows_to_dicts(conn.execute("SELECT * FROM events WHERE run_id = ? ORDER BY seq", (run_id,)).fetchall())
    with (run_dir / "events.jsonl").open("w", encoding="utf-8") as handle:
        for event in events:
            handle.write(compact_json(event))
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
    existing = {row["path"] for row in conn.execute("SELECT path FROM artifacts WHERE run_id = ?", (run_id,)).fetchall()}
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
            (artifact_id, run_id, kind, str(path), compact_json({}), utc_now()),
        )
        append_event(conn, "artifact.created", {"artifact_id": artifact_id, "kind": kind}, run_id=run_id, handoff_id=handoff["id"], workspace_id=workspace_id)
    conn.commit()
    return row_to_dict(conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone())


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


def resolve_secret_env(secret_env_refs: dict[str, str]) -> dict[str, str]:
    env: dict[str, str] = {}
    for target, ref in secret_env_refs.items():
        env[target] = resolve_auth_ref(ref)
    return env


def resolve_secret_files(secret_file_refs: dict[str, str], run_dir: Path) -> tuple[dict[str, str], list[Path]]:
    env: dict[str, str] = {}
    files: list[Path] = []
    if not secret_file_refs:
        return env, files
    secret_dir = Path(tempfile.mkdtemp(prefix="secrets_", dir=str(run_dir)))
    for target, ref in secret_file_refs.items():
        value = resolve_auth_ref(ref)
        path = secret_dir / f"{target}.secret"
        path.write_text(value, encoding="utf-8")
        env[target] = str(path)
        files.append(path)
    return env, files


def resolve_auth_ref(ref: str) -> str:
    if ref.startswith("env:"):
        key = ref.removeprefix("env:")
        if key not in os.environ:
            raise RuntimeError(f"missing env secret: {key}")
        return os.environ[key]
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
