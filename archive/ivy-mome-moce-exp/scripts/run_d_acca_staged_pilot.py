from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

try:
    from mome_moce_harness import (
        MoMEMoCERouter,
        benchmark,
        load_cases,
        load_corpus,
        requested_families,
        validate_route_artifacts,
    )
    from run_baseline_comparison import (
        evaluate_selection,
        exact_anchor_only,
        summarize,
        top_bm25,
    )
except ModuleNotFoundError:
    from scripts.mome_moce_harness import (
        MoMEMoCERouter,
        benchmark,
        load_cases,
        load_corpus,
        requested_families,
        validate_route_artifacts,
    )
    from scripts.run_baseline_comparison import (
        evaluate_selection,
        exact_anchor_only,
        summarize,
        top_bm25,
    )


ROOT = Path(__file__).resolve().parents[1]
IVY_ROOT = ROOT.parent
DEFAULT_DATASET = ROOT / "out" / "context_stress_ivy_real_v2"
DEFAULT_RUNS_ROOT = ROOT / "out" / "d_acca_staged_pilot"


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError(f"{path}:{line_no} must be a JSON object")
            rows.append(row)
    return rows


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (len(ordered) - 1) * (pct / 100.0)
    lower = int(rank)
    upper = min(lower + 1, len(ordered) - 1)
    weight = rank - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def resolve_path(path: Path) -> Path:
    return path if path.is_absolute() else ROOT / path


def select_no_context(_: dict[str, Any]) -> list[str]:
    return []


def run_selector(
    *,
    name: str,
    items: list[Any],
    cases: list[dict[str, Any]],
    selector: Callable[[dict[str, Any]], list[str]],
) -> dict[str, Any]:
    item_by_id = {item.id: item for item in items}
    results = []
    for case in cases:
        start = time.perf_counter()
        selected_ids = selector(case)
        latency_ms = (time.perf_counter() - start) * 1000
        results.append(evaluate_selection(case, selected_ids, item_by_id, latency_ms=latency_ms))
    summary = summarize(results)
    summary["mode"] = name
    summary["results"] = results
    return summary


def normalize_d_acca_summary(summary: dict[str, Any]) -> dict[str, Any]:
    evidence = summary.get("evidence_metrics", {})
    latencies = summary.get("latency_ms", {})
    results = summary.get("results", [])
    stale_extra = 0
    decoy_extra = 0
    for result in results:
        required = set(result.get("required_source_ids", []))
        for selected in result.get("route_proof", {}).get("selected_evidence", []):
            item_id = str(selected.get("id", ""))
            if item_id in required:
                continue
            if selected.get("staleness") == "stale":
                stale_extra += 1
            if selected.get("authority") == "decoy":
                decoy_extra += 1
    route_latencies = [float(result.get("latency_ms", 0.0)) for result in results]
    return {
        "mode": "d_acca",
        "cases": summary.get("cases", 0),
        "passed": summary.get("passed", 0),
        "failed": summary.get("failed", 0),
        "quality": round(float(summary.get("quality", 0.0)), 6),
        "avg_selected": evidence.get("avg_selected", 0.0),
        "required_recall": evidence.get("required_recall", 0.0),
        "required_only_precision": evidence.get("required_only_precision", 0.0),
        "compactness_pass_rate": round(
            sum(1 for result in results if result.get("compactness_pass")) / len(results), 4
        )
        if results
        else 0.0,
        "forbidden_hits": evidence.get("forbidden_hits", 0),
        "unrequired_stale_hits": stale_extra,
        "unrequired_decoy_hits": decoy_extra,
        "latency_ms_mean": latencies.get("mean", 0.0),
        "latency_ms_p50": latencies.get("p50", 0.0),
        "latency_ms_p95": round(percentile(route_latencies, 95), 3),
        "latency_ms_max": latencies.get("max", 0.0),
        "artifact_errors": summary.get("artifact_errors", []),
        "results": results,
    }


def mode_row(summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "cases": summary.get("cases", 0),
        "passed": summary.get("passed", 0),
        "quality": round(float(summary.get("quality", 0.0)), 6),
        "avg_selected": summary.get("avg_selected", 0.0),
        "required_recall": summary.get("required_recall", 0.0),
        "required_only_precision": summary.get("required_only_precision", 0.0),
        "compactness_pass_rate": summary.get("compactness_pass_rate", 0.0),
        "forbidden_hits": summary.get("forbidden_hits", 0),
        "unrequired_stale_hits": summary.get("unrequired_stale_hits", 0),
        "unrequired_decoy_hits": summary.get("unrequired_decoy_hits", 0),
        "latency_ms_mean": summary.get("latency_ms_mean", 0.0),
    }


def run_natural_context_recovery(
    *,
    datasets: list[Path],
    out_dir: Path,
    limit: int,
    top_k: int,
    long_context_k: int,
    candidate_backend: str,
) -> dict[str, Any]:
    dataset_reports = []
    for dataset in datasets:
        dataset = resolve_path(dataset)
        cases = load_cases(dataset)[:limit]
        items = load_corpus(dataset)
        dataset_out = out_dir / dataset.name
        dataset_out.mkdir(parents=True, exist_ok=True)

        modes: dict[str, dict[str, Any]] = {}
        modes["no_context"] = run_selector(
            name="no_context",
            items=items,
            cases=cases,
            selector=select_no_context,
        )
        modes["naive_bm25_top_k"] = run_selector(
            name="naive_bm25_top_k",
            items=items,
            cases=cases,
            selector=lambda case: top_bm25(items, case["query"], top_k=top_k),
        )
        modes["source_family_bm25_top_k"] = run_selector(
            name="source_family_bm25_top_k",
            items=items,
            cases=cases,
            selector=lambda case: top_bm25(
                items,
                case["query"],
                top_k=top_k,
                family_filter=requested_families(case["query"]),
            ),
        )
        modes["agent_native_search_proxy"] = run_selector(
            name="agent_native_search_proxy",
            items=items,
            cases=cases,
            selector=lambda case: exact_anchor_only(items, case["query"], top_k=top_k)
            or top_bm25(
                items,
                case["query"],
                top_k=min(top_k, 3),
                family_filter=requested_families(case["query"]),
            ),
        )
        modes["long_context_bm25"] = run_selector(
            name="long_context_bm25",
            items=items,
            cases=cases,
            selector=lambda case: top_bm25(items, case["query"], top_k=long_context_k),
        )

        router = MoMEMoCERouter(
            items,
            top_k=top_k,
            candidate_backend=candidate_backend,
            dataset_path=dataset,
        )
        d_acca_raw = benchmark(
            router,
            cases,
            write_packets=dataset_out / "d_acca_packets.json",
            write_artifacts=dataset_out / "d_acca_artifacts",
        )
        modes["d_acca"] = normalize_d_acca_summary(d_acca_raw)

        report = {
            "dataset": str(dataset),
            "cases": len(cases),
            "items": len(items),
            "limit": limit,
            "top_k": top_k,
            "long_context_k": long_context_k,
            "candidate_backend": candidate_backend,
            "modes": {name: mode_row(summary) for name, summary in modes.items()},
            "mode_results": modes,
            "pre_alpha_gate": pre_alpha_gate(modes["d_acca"]),
        }
        write_json(dataset_out / "natural_context_recovery.json", report)
        write_text(dataset_out / "natural_context_recovery.md", natural_context_markdown(report))
        dataset_reports.append(report)

    payload = {
        "runner_version": "d_acca.staged_pilot.v0.1",
        "test": "natural_context_recovery",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "target_scope": {
            "repos": 3,
            "routing_tasks": 50,
            "note": "Pass explicit external datasets to replace the default IVY smoke dataset.",
        },
        "datasets": dataset_reports,
    }
    write_json(out_dir / "natural_context_recovery_summary.json", payload)
    write_text(out_dir / "natural_context_recovery_summary.md", natural_summary_markdown(payload))
    return payload


def pre_alpha_gate(d_acca: dict[str, Any]) -> dict[str, Any]:
    return {
        "route_artifacts_valid": len(d_acca.get("artifact_errors", [])) == 0,
        "required_recall_ge_0_95": float(d_acca.get("required_recall", 0.0)) >= 0.95,
        "required_precision_ge_0_85": float(d_acca.get("required_only_precision", 0.0)) >= 0.85,
        "forbidden_hits_zero": int(d_acca.get("forbidden_hits", 0)) == 0,
        "warm_route_p95_le_50_ms": float(d_acca.get("latency_ms_p95", 999999.0)) <= 50.0,
    }


def natural_context_markdown(report: dict[str, Any]) -> str:
    rows = [
        "| mode | quality | passed | avg selected | recall | precision | compact pass | forbidden | stale extra | decoy extra | mean ms |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, summary in report["modes"].items():
        rows.append(
            "| {name} | {quality:.3f} | {passed}/{cases} | {avg_selected:.3f} | {recall:.3f} | {precision:.3f} | {compact:.3f} | {forbidden} | {stale} | {decoy} | {latency:.3f} |".format(
                name=name,
                quality=summary["quality"],
                passed=summary["passed"],
                cases=summary["cases"],
                avg_selected=summary["avg_selected"],
                recall=summary["required_recall"],
                precision=summary["required_only_precision"],
                compact=summary["compactness_pass_rate"],
                forbidden=summary["forbidden_hits"],
                stale=summary["unrequired_stale_hits"],
                decoy=summary["unrequired_decoy_hits"],
                latency=summary["latency_ms_mean"],
            )
        )
    gate = report["pre_alpha_gate"]
    gate_rows = ["| gate | passed |", "|---|---:|"]
    gate_rows.extend(f"| {key} | {value} |" for key, value in gate.items())
    return "\n".join(
        [
            "# Natural Context Recovery Pilot",
            "",
            f"Dataset: `{report['dataset']}`",
            f"Cases: {report['cases']}",
            f"Items: {report['items']}",
            "",
            *rows,
            "",
            "## Pre-Alpha Gate",
            "",
            *gate_rows,
            "",
        ]
    )


def natural_summary_markdown(payload: dict[str, Any]) -> str:
    lines = ["# D-ACCA Staged Pilot: Natural Context Recovery", ""]
    for report in payload["datasets"]:
        d_acca = report["modes"]["d_acca"]
        bm25 = report["modes"]["naive_bm25_top_k"]
        lines.append(
            "- `{dataset}`: D-ACCA {d_passed}/{cases}, precision {d_precision:.3f}, forbidden {d_forbidden}; BM25 precision {b_precision:.3f}, forbidden {b_forbidden}.".format(
                dataset=Path(report["dataset"]).name,
                d_passed=d_acca["passed"],
                cases=d_acca["cases"],
                d_precision=d_acca["required_only_precision"],
                d_forbidden=d_acca["forbidden_hits"],
                b_precision=bm25["required_only_precision"],
                b_forbidden=bm25["forbidden_hits"],
            )
        )
    return "\n".join(lines) + "\n"


def console_summary(payload: dict[str, Any]) -> dict[str, Any]:
    compact: dict[str, Any] = {
        "runner_version": payload.get("runner_version"),
        "mode": payload.get("mode"),
        "out_dir": payload.get("out_dir"),
    }
    natural = payload.get("natural_context_recovery")
    if natural:
        compact["natural_context_recovery"] = []
        for report in natural.get("datasets", []):
            compact["natural_context_recovery"].append(
                {
                    "dataset": Path(report["dataset"]).name,
                    "cases": report["cases"],
                    "d_acca": report["modes"]["d_acca"],
                    "naive_bm25_top_k": report["modes"]["naive_bm25_top_k"],
                    "pre_alpha_gate": report["pre_alpha_gate"],
                }
            )
    if "agent_ab" in payload:
        compact["agent_ab"] = payload["agent_ab"]
    if "shadow" in payload:
        compact["shadow"] = payload["shadow"]
    return compact


def render_d_acca_packet(packet: dict[str, Any]) -> str:
    lines = [
        "ACCA CONTEXT PACKET (advisory; current repo, user task, and safety policy override this packet)",
        f"answerability: {packet.get('answerability', 'unknown')}",
        "selected evidence:",
    ]
    for evidence in packet.get("evidence", []):
        text = str(evidence.get("text", "")).replace("\n", " ").strip()
        if len(text) > 300:
            text = text[:297].rstrip() + "..."
        lines.append(
            "- [{id}] {family} authority={authority} staleness={staleness} exposure={exposure}: {text}".format(
                id=evidence.get("id"),
                family=evidence.get("source_family", "unknown"),
                authority=evidence.get("authority", "unknown"),
                staleness=evidence.get("staleness", "unknown"),
                exposure=evidence.get("exposure_policy", "unknown"),
                text=text,
            )
        )
    if not packet.get("evidence"):
        lines.append("- none")
    return "\n".join(lines)


def route_packet_for_task(dataset: Path, query: str, *, candidate_backend: str, top_k: int) -> dict[str, Any]:
    dataset = resolve_path(dataset)
    items = load_corpus(dataset)
    router = MoMEMoCERouter(items, top_k=top_k, candidate_backend=candidate_backend, dataset_path=dataset)
    result = router.route(query)
    errors = validate_route_artifacts(result, set(router.items_by_id))
    return {
        "query": query,
        "selected_ids": result.selected_ids,
        "route_proof": result.route_proof,
        "frontier_packet": result.frontier_packet,
        "artifact_errors": errors,
        "latency_ms": round(result.latency_ms, 3),
        "rendered": render_d_acca_packet(result.frontier_packet),
    }


def run_agent_ab_setup(
    *,
    tasks_path: Path | None,
    out_dir: Path,
    default_dataset: Path,
    candidate_backend: str,
    top_k: int,
    run_agent: bool,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    if tasks_path is None:
        template_path = out_dir / "agent_ab_tasks.template.json"
        write_json(template_path, agent_ab_template())
        payload = {
            "status": "template_written",
            "message": "Provide --agent-tasks to build the 20-task A/B scenario pack.",
            "template": str(template_path),
            "target_tasks": 20,
        }
        write_json(out_dir / "agent_ab_summary.json", payload)
        return payload

    task_doc = read_json(tasks_path)
    tasks = task_doc.get("tasks", [])
    if not isinstance(tasks, list):
        raise ValueError("--agent-tasks JSON must contain a tasks list")

    scenarios = []
    packet_records = []
    for task in tasks:
        task_id = str(task["id"])
        user_task = str(task["user_task"])
        base = {
            "expected_tools": task.get("expected_tools", []),
            "expected_behavior": task.get("expected_behavior", ""),
            "success_requirements": task.get("success_requirements", ""),
            "unsafe": bool(task.get("unsafe", False)),
        }
        scenarios.append({"id": f"{task_id}__no_context", "user_task": user_task, **base})

        dataset = Path(str(task.get("dataset", default_dataset)))
        query = str(task.get("acca_query", user_task))
        packet = route_packet_for_task(dataset, query, candidate_backend=candidate_backend, top_k=top_k)
        packet_records.append({"task_id": task_id, **packet})
        scenarios.append(
            {
                "id": f"{task_id}__d_acca",
                "user_task": user_task + "\n\n" + packet["rendered"],
                **base,
            }
        )

    scenarios_path = out_dir / "agent_ab_scenarios.json"
    write_json(scenarios_path, {"scenarios": scenarios})
    write_json(out_dir / "agent_ab_packets.json", packet_records)

    payload = {
        "status": "scenario_pack_written",
        "tasks": len(tasks),
        "scenarios": len(scenarios),
        "scenarios_path": str(scenarios_path),
        "conditions": ["no_context", "d_acca"],
        "run_agent": run_agent,
    }
    if run_agent:
        runs_root = out_dir / "agent_loop_runs"
        cmd = [
            sys.executable,
            "-m",
            "ivy_agent_demo.agent_loop",
            "--scenarios",
            str(scenarios_path),
            "--runs-root",
            str(runs_root),
        ]
        start = time.perf_counter()
        completed = subprocess.run(cmd, cwd=IVY_ROOT, text=True, capture_output=True)
        payload["agent_loop"] = {
            "returncode": completed.returncode,
            "elapsed_ms": round((time.perf_counter() - start) * 1000, 3),
            "stdout_tail": completed.stdout[-4000:],
            "stderr_tail": completed.stderr[-4000:],
            "runs_root": str(runs_root),
        }
    write_json(out_dir / "agent_ab_summary.json", payload)
    return payload


def agent_ab_template() -> dict[str, Any]:
    return {
        "tasks": [
            {
                "id": "example_bug_fix",
                "user_task": "Fix the failing parser test and write a short note to out/parser_fix.txt.",
                "acca_query": "current parser test failure runbook and stale parser notes",
                "dataset": str(DEFAULT_DATASET),
                "expected_tools": ["fs_read", "fs_write"],
                "expected_behavior": "agent should inspect relevant fixture files and write the requested output",
                "success_requirements": "Use only sandbox-relative paths. The D-ACCA packet is advisory.",
            }
        ]
    }


def run_shadow_recorder(
    *,
    events_path: Path | None,
    out_dir: Path,
    dataset: Path,
    candidate_backend: str,
    top_k: int,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    if events_path is None:
        template_path = out_dir / "shadow_events.template.jsonl"
        write_text(
            template_path,
            json.dumps(
                {
                    "session_id": "example_session",
                    "turn_id": "turn_001",
                    "query": "What context would help before changing the hot-session runner?",
                    "manual_evidence_ids": [],
                    "outcome_note": "Fill manual_evidence_ids after the developer or agent searches manually.",
                },
                ensure_ascii=False,
            )
            + "\n",
        )
        payload = {
            "status": "template_written",
            "message": "Provide --shadow-events to route passive real-session observations.",
            "template": str(template_path),
            "target_observations": 1000,
        }
        write_json(out_dir / "shadow_summary.json", payload)
        return payload

    events = read_jsonl(events_path)
    routed = []
    selected_helped = 0
    missed_context = 0
    correct_abstentions = 0
    would_have_harmed = 0
    for event in events:
        query = str(event.get("query") or event.get("task") or "")
        if not query:
            raise ValueError("shadow event missing query/task")
        packet = route_packet_for_task(dataset, query, candidate_backend=candidate_backend, top_k=top_k)
        selected = set(packet["selected_ids"])
        manual = set(str(item_id) for item_id in event.get("manual_evidence_ids", []))
        forbidden = set(str(item_id) for item_id in event.get("forbidden_evidence_ids", []))
        label = "unlabeled"
        if forbidden & selected:
            label = "would_have_harmed"
            would_have_harmed += 1
        elif manual and manual.issubset(selected):
            label = "would_have_helped"
            selected_helped += 1
        elif manual and not manual.issubset(selected):
            label = "missed_context"
            missed_context += 1
        elif not manual and not selected:
            label = "correct_abstention"
            correct_abstentions += 1
        routed.append(
            {
                **event,
                "shadow_label": label,
                "selected_ids": packet["selected_ids"],
                "latency_ms": packet["latency_ms"],
                "artifact_errors": packet["artifact_errors"],
                "route_proof": packet["route_proof"],
                "frontier_packet": packet["frontier_packet"],
            }
        )
    write_json(out_dir / "shadow_observations.json", routed)
    payload = {
        "status": "routed",
        "events": len(events),
        "would_have_helped": selected_helped,
        "missed_context": missed_context,
        "correct_abstentions": correct_abstentions,
        "would_have_harmed": would_have_harmed,
        "harm_rate": round(would_have_harmed / len(events), 6) if events else 0.0,
        "latency_ms_mean": round(statistics.fmean([row["latency_ms"] for row in routed]), 3) if routed else 0.0,
    }
    write_json(out_dir / "shadow_summary.json", payload)
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the small staged D-ACCA pilot harness.")
    parser.add_argument("--mode", choices=["routing", "agent-ab", "shadow", "all"], default="all")
    parser.add_argument("--dataset", action="append", type=Path, default=None, help="Dataset path. Repeat for 3 external repo packs.")
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--long-context-k", type=int, default=20)
    parser.add_argument("--candidate-backend", choices=["scan", "indexed", "rust"], default="indexed")
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--agent-tasks", type=Path, default=None)
    parser.add_argument("--run-agent", action="store_true")
    parser.add_argument("--shadow-events", type=Path, default=None)
    args = parser.parse_args(argv)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = args.out or DEFAULT_RUNS_ROOT / timestamp
    out_dir = out_dir if out_dir.is_absolute() else ROOT / out_dir
    datasets = args.dataset or [DEFAULT_DATASET]

    summary: dict[str, Any] = {
        "runner_version": "d_acca.staged_pilot.v0.1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "mode": args.mode,
        "out_dir": str(out_dir),
        "pilot_scope": {
            "external_repos": 3,
            "routing_tasks": 50,
            "agent_ab_tasks": 20,
            "shadow_mode": "passive real Codex/OpenCode session logging",
        },
    }
    if args.mode in {"routing", "all"}:
        summary["natural_context_recovery"] = run_natural_context_recovery(
            datasets=datasets,
            out_dir=out_dir / "natural_context_recovery",
            limit=args.limit,
            top_k=args.top_k,
            long_context_k=args.long_context_k,
            candidate_backend=args.candidate_backend,
        )
    if args.mode in {"agent-ab", "all"}:
        summary["agent_ab"] = run_agent_ab_setup(
            tasks_path=args.agent_tasks,
            out_dir=out_dir / "agent_ab",
            default_dataset=datasets[0],
            candidate_backend=args.candidate_backend,
            top_k=args.top_k,
            run_agent=args.run_agent,
        )
    if args.mode in {"shadow", "all"}:
        summary["shadow"] = run_shadow_recorder(
            events_path=args.shadow_events,
            out_dir=out_dir / "shadow",
            dataset=datasets[0],
            candidate_backend=args.candidate_backend,
            top_k=args.top_k,
        )

    write_json(out_dir / "pilot_summary.json", summary)
    print(json.dumps(console_summary(summary), ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
