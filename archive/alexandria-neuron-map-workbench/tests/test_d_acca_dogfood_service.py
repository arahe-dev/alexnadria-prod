from __future__ import annotations

import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

from scripts.d_acca_dogfood_service import DogfoodHooks, make_handler, sha256_text


def test_dogfood_hooks_ingest_packet_proof_feedback_and_forget(tmp_path) -> None:
    hooks = DogfoodHooks(tmp_path / "dogfood")

    ingest = hooks.ingest(
        {
            "items": [
                {
                    "id": "signal_phone_bridge",
                    "text": "Signal phone pings use the local Signal daemon plus the phone bridge. Use this memory for ping-my-phone agent progress updates.",
                    "source_family": "runbook",
                    "authority": "high",
                    "tags": ["signal", "phone", "runbook"],
                    "aliases": ["ping my phone", "signalcli", "phone bridge"],
                    "helper_query": "Signal local push reply phone daemon Tailscale Web Push agent pings",
                    "guard_terms": ["signal"],
                    "replay_match_terms": ["ping my phone", "signalcli"],
                    "distillation_patterns": [["ping", "phone"], ["signalcli"]],
                },
                {
                    "id": "recall_board_memory",
                    "text": "Recall Board is the visual second-brain surface for editable Excalidraw graph context.",
                    "source_family": "doc_memory",
                    "authority": "medium",
                    "tags": ["recall", "second brain"],
                    "aliases": ["recall-board", "visual second brain"],
                },
            ]
        }
    )
    assert ingest["ingested"] == 2
    signal_id = next(item_id for item_id in ingest["ids"] if item_id.startswith("signal_phone_bridge"))

    search = hooks.search("signalcli ping my phone", include_text=False)
    assert search["items"][0]["id"] == signal_id
    assert "text_preview" in search["items"][0]
    assert "text" not in search["items"][0]

    packet = hooks.packet(
        {
            "query": "how do I ping my phone from codex with signalcli?",
            "strategy": "helper-lazy",
            "include_proof": True,
        }
    )
    assert packet["strategy"] == "helper-lazy"
    assert signal_id in packet["selected_ids"]
    assert packet["packet"]["evidence"][0]["id"] == signal_id
    assert packet["route_proof"]["selected_ids"] == packet["selected_ids"]

    stored = hooks.proof(packet["route_id"])
    assert stored["route_id"] == packet["route_id"]
    assert stored["route_proof"]["selected_ids"] == packet["selected_ids"]

    feedback = hooks.feedback({"route_id": packet["route_id"], "rating": "useful", "note": "correct phone bridge memory"})
    assert feedback["saved"] is True
    assert feedback["feedback"]["rating"] == "useful"

    forgotten = hooks.forget({"ids": [signal_id], "reason": "test cleanup"})
    assert forgotten["removed"] == 1
    assert signal_id not in {item["id"] for item in hooks.list_memories(include_text=True)["items"]}


def test_dogfood_hooks_content_neutral_telemetry_filters(tmp_path) -> None:
    hooks = DogfoodHooks(tmp_path / "dogfood")
    ingest = hooks.ingest(
        {
            "items": [
                {
                    "id": "telemetry_alpha",
                    "text": "Telemetry alpha memory uses provenance fields for source and import footprints.",
                    "aliases": ["telemetry-alpha"],
                    "provenance": {
                        "source_agent": "pi",
                        "source_client": "pi-coding-agent",
                        "import_mode": "manual",
                        "approval_mode": "user_approved",
                        "originated_at": "2026-05-20T00:00:00Z",
                        "source_time_range": {"started_at": "2026-05-20T00:00:00Z", "ended_at": "2026-05-20T00:10:00Z"},
                    },
                    "cursor": {"role": "update", "basis": "explicit", "confidence": "explicit", "possible_predecessor_ids": ["seed_alpha"]},
                },
                {
                    "id": "telemetry_beta",
                    "text": "Telemetry beta memory comes from another client and should be filtered out.",
                    "aliases": ["telemetry-beta"],
                    "provenance": {"source_agent": "chatgpt", "source_client": "chatgpt", "import_mode": "manual"},
                },
            ]
        }
    )
    alpha_id = next(item_id for item_id in ingest["ids"] if item_id.startswith("telemetry_alpha"))

    listed = hooks.list_memories(filters={"source_agent": "pi", "source_client": "pi-coding-agent"}, include_text=True)
    assert listed["total"] == 1
    assert listed["items"][0]["id"] == alpha_id
    provenance = listed["items"][0]["provenance"]
    assert provenance["import_id"] == ingest["import_id"]
    assert provenance["imported_at"]
    assert provenance["content_hash"] == sha256_text(listed["items"][0]["text"])
    assert provenance["source_time_range"]["started_at"] == "2026-05-20T00:00:00Z"
    assert provenance["cursor"]["possible_predecessor_ids"] == ["seed_alpha"]

    filtered = hooks.search("telemetry-alpha", filters={"import_id": ingest["import_id"], "approval_mode": "user_approved"})
    assert filtered["items"][0]["id"] == alpha_id
    assert hooks.search("telemetry-alpha", filters={"source_agent": "chatgpt"})["items"] == []


def test_dogfood_hooks_direct_d_acca_packet(tmp_path) -> None:
    hooks = DogfoodHooks(tmp_path / "dogfood")
    ingest = hooks.ingest(
        {
            "text": "ACCA packets are compact admissible context packets with selected evidence and route proofs.",
            "source": "manual",
            "source_family": "doc_memory",
            "authority": "high",
            "tags": ["acca", "context packet"],
        }
    )
    item_id = ingest["ids"][0]

    packet = hooks.packet({"query": "ACCA context packet route proof", "strategy": "d-acca", "include_proof": True})
    assert packet["strategy"] == "d-acca"
    assert item_id in packet["selected_ids"]
    assert packet["artifact_errors"] == []
    assert packet["packet"]["packet_version"] == "acca.frontier_context_packet.v0.1"


def test_dogfood_hooks_discovery_contract(tmp_path) -> None:
    hooks = DogfoodHooks(tmp_path / "dogfood")
    spec = hooks.hooks()
    paths = {(endpoint["method"], endpoint["path"]) for endpoint in spec["endpoints"]}
    assert ("POST", "/packet") in paths
    assert ("POST", "/ingest") in paths
    assert ("GET", "/proof/{route_id}") in paths
    assert ("GET", "/graph?project=alexandria") in paths
    assert ("POST", "/graph/update") in paths
    assert spec["model_visible_default"].startswith("Only /packet.packet")


def test_dogfood_graph_projects_edges_layout_agents_and_checkpoints(tmp_path) -> None:
    hooks = DogfoodHooks(tmp_path / "dogfood")

    saved = hooks.graph_update(
        {
            "project": "alexandria",
            "project_name": "Alexandria",
            "edges": [
                {"from": "memory_a", "to": "memory_b", "relation": "supports"},
                {"id": "custom_edge", "from": "memory_b", "to": "memory_c", "relation": "depends_on"},
            ],
            "layouts": {"memory_a": {"x": 120, "y": 220}},
            "agent_runs": [
                {
                    "id": "agent_cleanup",
                    "selected_ids": ["memory_a", "memory_b"],
                    "status": "running",
                    "goal": "Clean up a PR",
                    "context_packet_id": "route_123",
                }
            ],
            "checkpoints": [
                {
                    "id": "chat_checkpoint",
                    "provider": "codex",
                    "title": "Resume map work",
                    "summary": "Continue from selected neurons.",
                    "selected_ids": ["memory_a"],
                }
            ],
            "source_objects": [{"url": "https://github.com/example/repo/pull/42", "type": "pull_request"}],
        }
    )

    graph = saved["graph"]
    assert graph["schema_version"] == "alexandria.neuron_graph_state.v0.1"
    assert graph["layouts"]["memory_a"]["x"] == 120.0
    assert {edge["relation"] for edge in graph["edges"]} == {"supports", "depends_on"}
    assert graph["agent_runs"][0]["status"] == "running"
    assert graph["checkpoints"][0]["conversation_title"] == "Resume map work"
    assert graph["source_objects"][0]["source_uri"] == "https://github.com/example/repo/pull/42"

    removed = hooks.graph_update({"project": "alexandria", "remove_edge_ids": ["custom_edge"]})["graph"]
    assert "custom_edge" not in {edge["id"] for edge in removed["edges"]}


def test_dogfood_graph_project_shorthand_does_not_wipe_metadata(tmp_path) -> None:
    hooks = DogfoodHooks(tmp_path / "dogfood")

    hooks.graph_update(
        {
            "project": "alexandria",
            "projects": [
                {
                    "id": "alexandria",
                    "name": "Alexandria",
                    "thesis": "Context admission workbench",
                    "current_state": "Agent controls are scaffold only.",
                    "constraints": ["Runtime data stays outside git."],
                }
            ],
        }
    )
    graph = hooks.graph_update({"project": "alexandria", "edges": [{"from": "a", "to": "b"}]})["graph"]

    project = graph["projects"][0]
    assert project["thesis"] == "Context admission workbench"
    assert project["current_state"] == "Agent controls are scaffold only."
    assert project["constraints"] == ["Runtime data stays outside git."]


def test_dogfood_http_hooks_smoke(tmp_path) -> None:
    hooks = DogfoodHooks(tmp_path / "dogfood")
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(hooks))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_port}"
    try:
        options = urllib.request.Request(f"{base_url}/packet", method="OPTIONS")
        with urllib.request.urlopen(options, timeout=5) as response:
            assert response.status == 204
            assert response.headers["Access-Control-Allow-Origin"] == "*"
            assert "POST" in response.headers["Access-Control-Allow-Methods"]

        spec = http_get_json(f"{base_url}/hooks")
        assert spec["service_version"] == "d_acca.dogfood_hooks.v0.1"

        ingest = http_post_json(
            f"{base_url}/ingest",
            {
                "text": "ACCA service hooks expose packet, proof, feedback, search, and forget APIs.",
                "tags": ["acca", "hooks"],
                "aliases": ["exposable hooks"],
            },
        )
        assert ingest["ingested"] == 1

        packet = http_post_json(
            f"{base_url}/packet",
            {"query": "ACCA exposable hooks packet proof feedback", "strategy": "helper-lazy"},
        )
        assert packet["route_id"].startswith("route_")
        assert "packet" in packet

        proof = http_get_json(f"{base_url}/proof/{packet['route_id']}")
        assert proof["route_id"] == packet["route_id"]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def http_get_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=5) as response:
        return json.loads(response.read().decode("utf-8"))


def http_post_json(url: str, payload: dict) -> dict:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=5) as response:
        return json.loads(response.read().decode("utf-8"))
