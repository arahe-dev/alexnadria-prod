from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from alexandria_harness.engine_client import DogfoodHooksObjectClient
from scripts.alexandria_mcp_server import AlexandriaMcpBridge, AuditLogger
from scripts.d_acca_dogfood_service import DogfoodHooks, sha256_text, utc_now

DEFAULT_SOURCE_CORPUS = Path(r"C:\ivy-data\alexandria\engine\dataset\corpus\corpus_items.jsonl")
DEFAULT_QUERY = "alexandria memory mcp telemetry provenance"


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig") as handle:
        for line in handle:
            if not line.strip():
                continue
            record = json.loads(line)
            if isinstance(record, dict) and str(record.get("text") or "").strip():
                records.append(record)
    return records


def relevant_records(records: list[dict[str, Any]], *, query: str, count: int) -> list[dict[str, Any]]:
    tokens = [token for token in query.lower().replace("-", " ").split() if token]
    scored: list[tuple[int, int, dict[str, Any]]] = []
    for index, record in enumerate(records):
        provenance = record.get("provenance") if isinstance(record.get("provenance"), dict) else {}
        blob = " ".join(
            [
                str(record.get("id") or ""),
                str(record.get("text") or ""),
                " ".join(str(tag) for tag in record.get("tags") or []),
                " ".join(str(alias) for alias in record.get("aliases") or []),
                json.dumps(provenance, ensure_ascii=False, sort_keys=True),
            ]
        ).lower()
        score = sum(1 for token in tokens if token in blob)
        if "alexandria" in blob:
            score += 2
        scored.append((score, index, record))
    scored.sort(key=lambda row: (-row[0], row[1]))
    selected = [record for _, _, record in scored[:count]]
    while len(selected) < count:
        idx = len(selected)
        selected.append(
            {
                "id": f"synthetic_telemetry_source_{idx:03d}",
                "text": f"Synthetic Alexandria telemetry source memory {idx:03d} covers provenance import filtering and MCP memory tests.",
                "source_family": "workflow_trace",
                "authority": "medium",
                "staleness": "current",
                "tags": ["alexandria", "telemetry"],
                "aliases": [f"synthetic telemetry {idx:03d}"],
                "created_at": "2026-05-24",
                "provenance": {"generator": "synthetic_trial", "source_hash": f"synthetic_{idx:03d}"},
            }
        )
    return selected


def duplicate_for_trial(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for index, record in enumerate(records):
        source_id = str(record.get("id") or f"source_{index:03d}")
        source_provenance = record.get("provenance") if isinstance(record.get("provenance"), dict) else {}
        source_created_at = str(record.get("created_at") or source_provenance.get("originated_at") or "")
        predecessor_ids = [items[-1]["id"]] if items else []
        items.append(
            {
                "id": f"telemetry_trial_{index:03d}_{source_id}",
                "text": str(record.get("text") or ""),
                "source_family": str(record.get("source_family") or "workflow_trace"),
                "authority": str(record.get("authority") or "medium"),
                "staleness": str(record.get("staleness") or "current"),
                "tags": [str(tag) for tag in (record.get("tags") or [])[:8]],
                "aliases": [f"telemetry_trial_{index:03d}", source_id, *[str(alias) for alias in (record.get("aliases") or [])[:4]]],
                "provenance": {
                    "source_record_id": source_id,
                    "source_hash": str(source_provenance.get("source_hash") or sha256_text(source_id)[:12]),
                    "originated_at": source_created_at,
                    "observed_at": utc_now(),
                },
                "cursor": {
                    "role": "original" if index == 0 else "follow_up",
                    "basis": "same_import" if index else "manual",
                    "confidence": "inferred" if index else "explicit",
                    "possible_predecessor_ids": predecessor_ids,
                },
            }
        )
    return items


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(round((pct / 100.0) * (len(ordered) - 1)))))
    return ordered[index]


def run_trial(args: argparse.Namespace) -> dict[str, Any]:
    source_records = relevant_records(load_jsonl(Path(args.source_corpus)), query=args.query, count=args.count)
    trial_root = Path(args.trial_root) if args.trial_root else ROOT / "out" / "telemetry_trials" / utc_now().replace(":", "")
    hooks = DogfoodHooks(trial_root / "dogfood", candidate_backend="indexed")
    bridge = AlexandriaMcpBridge(DogfoodHooksObjectClient(hooks), AuditLogger(None))

    items = duplicate_for_trial(source_records)
    import_started = time.perf_counter()
    imported = bridge._call_tool(  # in-process MCP tool path; no live corpus mutation.
        "alexandria_import_memories",
        {
            "items": items,
            "agent": args.agent,
            "project": "alexandria",
            "source": "telemetry_trial_duplicate_100",
            "conversation_title": "Telemetry 100-memory trial",
            "source_client": "pi-coding-agent",
            "source_agent_version": "telemetry-trial",
            "import_mode": "manual",
            "approval_mode": "user_approved",
            "observed_at": utc_now(),
        },
        auth_mode="trial",
    )["structuredContent"]
    import_latency_ms = (time.perf_counter() - import_started) * 1000.0

    import_id = imported["import_id"]
    listed = hooks.list_memories(
        limit=args.count,
        include_text=True,
        filters={
            "import_id": import_id,
            "source_agent": args.agent,
            "source_client": "pi-coding-agent",
            "import_mode": "manual",
            "approval_mode": "user_approved",
        },
    )
    by_id = {record["id"]: record for record in listed["items"]}

    # Warm the router so measured latency reflects the hot path.
    bridge._call_tool(
        "alexandria_search_memories",
        {"query": "telemetry_trial_000", "import_id": import_id, "source_agent": args.agent, "limit": 1},
        auth_mode="trial",
    )

    failures: list[dict[str, Any]] = []
    latencies_ms: list[float] = []
    for index, item_id in enumerate(imported["ids"]):
        alias = f"telemetry_trial_{index:03d}"
        record = by_id.get(item_id)
        if record is None:
            failures.append({"index": index, "id": item_id, "reason": "missing_imported_record"})
            continue
        provenance = record.get("provenance") if isinstance(record.get("provenance"), dict) else {}
        expected_hash = sha256_text(record.get("text") or "")
        if provenance.get("import_id") != import_id:
            failures.append({"index": index, "id": item_id, "reason": "wrong_import_id"})
        if provenance.get("content_hash") != expected_hash:
            failures.append({"index": index, "id": item_id, "reason": "wrong_content_hash"})
        for key, expected in {
            "source_agent": args.agent,
            "source_client": "pi-coding-agent",
            "import_mode": "manual",
            "approval_mode": "user_approved",
        }.items():
            if provenance.get(key) != expected:
                failures.append({"index": index, "id": item_id, "reason": f"wrong_{key}", "actual": provenance.get(key)})
        forbidden_tags = {"alexandria_import", f"agent:{args.agent}", "conversation"}
        if forbidden_tags.intersection(set(record.get("tags") or [])):
            failures.append({"index": index, "id": item_id, "reason": "telemetry_tag_leak", "tags": record.get("tags")})

        started = time.perf_counter()
        found = bridge._call_tool(
            "alexandria_search_memories",
            {"query": alias, "import_id": import_id, "source_agent": args.agent, "limit": 1},
            auth_mode="trial",
        )["structuredContent"]
        latencies_ms.append((time.perf_counter() - started) * 1000.0)
        found_id = found.get("items", [{}])[0].get("id") if found.get("items") else None
        if found_id != item_id:
            failures.append({"index": index, "id": item_id, "reason": "search_miss", "found_id": found_id})

    latency = {
        "min_ms": round(min(latencies_ms or [0.0]), 3),
        "p50_ms": round(statistics.median(latencies_ms or [0.0]), 3),
        "p95_ms": round(percentile(latencies_ms, 95), 3),
        "max_ms": round(max(latencies_ms or [0.0]), 3),
    }
    report = {
        "source_corpus": str(args.source_corpus),
        "trial_root": str(trial_root),
        "count": args.count,
        "import_id": import_id,
        "import_latency_ms": round(import_latency_ms, 3),
        "validation_cases": len(imported["ids"]),
        "successes": len(imported["ids"]) - len({failure["index"] for failure in failures}),
        "failures": failures,
        "latency": latency,
        "latency_target_p95_ms": args.max_p95_ms,
        "passed": not failures and latency["p95_ms"] <= args.max_p95_ms,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Duplicate 100 memories through content-neutral telemetry and validate hot-path latency.")
    parser.add_argument("--source-corpus", default=str(DEFAULT_SOURCE_CORPUS))
    parser.add_argument("--query", default=DEFAULT_QUERY)
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--agent", default="pi")
    parser.add_argument("--max-p95-ms", type=float, default=4.0)
    parser.add_argument("--trial-root", default="")
    parser.add_argument("--report", type=Path, default=ROOT / "out" / "telemetry_trials" / "latest-report.json")
    args = parser.parse_args(argv)

    report = run_trial(args)
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
