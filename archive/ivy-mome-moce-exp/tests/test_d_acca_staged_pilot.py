from __future__ import annotations

import json

from scripts.run_d_acca_staged_pilot import main


def test_staged_pilot_routing_smoke(tmp_path) -> None:
    out_dir = tmp_path / "pilot"
    rc = main(
        [
            "--mode",
            "routing",
            "--dataset",
            "out/context_stress_ivy_real_v2",
            "--limit",
            "3",
            "--out",
            str(out_dir),
        ]
    )
    assert rc == 0

    summary_path = out_dir / "pilot_summary.json"
    assert summary_path.exists()
    summary = json.loads(summary_path.read_text(encoding="utf-8"))

    dataset_report = summary["natural_context_recovery"]["datasets"][0]
    d_acca = dataset_report["modes"]["d_acca"]
    bm25 = dataset_report["modes"]["naive_bm25_top_k"]

    assert d_acca["cases"] == 3
    assert d_acca["passed"] == 3
    assert d_acca["required_only_precision"] == 1.0
    assert bm25["required_only_precision"] < d_acca["required_only_precision"]
    assert all(dataset_report["pre_alpha_gate"].values())
