from __future__ import annotations

import os
import subprocess
from pathlib import Path

from .db import append_audit, append_event, next_id, row_to_dict, rows_to_dicts
from .util import compact_json, parse_json, utc_now, write_json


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
    if briefing:
        briefing_path.write_text(briefing.get("agent_markdown", ""), encoding="utf-8")
        briefing_json = briefing.get("briefing") or {}
        write_json(run_dir / "briefing.json", briefing_json)
        write_json(run_dir / "packet.json", briefing_json.get("packet_response") or {})
        write_json(
            run_dir / "proof.json",
            (briefing_json.get("sections") or {}).get("route_proof_summary") or {},
        )
    request = {
        "handoff": handoff,
        "integration_id": integration["id"],
        "process_spec": process_spec,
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
        env.update(
            {
                "ALEXANDRIA_TASK": task,
                "ALEXANDRIA_BRIEFING_ID": handoff.get("briefing_id") or "",
                "ALEXANDRIA_BRIEFING_PATH": str(briefing_path),
            }
        )
        proc = subprocess.run(
            [executable, *args],
            cwd=cwd,
            env={**os.environ, **env},
            text=True,
            capture_output=True,
            timeout=int(process_spec.get("timeout_sec") or 30),
            shell=False,
        )
        stdout_text = proc.stdout or ""
        stderr_text = proc.stderr or ""
        if proc.returncode != 0:
            status = "failed"
            failure_reason = f"exit_code_{proc.returncode}"
    except Exception as exc:  # noqa: BLE001 - persisted failure is intentional
        status = "failed"
        failure_reason = str(exc)
        stderr_text = str(exc)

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
