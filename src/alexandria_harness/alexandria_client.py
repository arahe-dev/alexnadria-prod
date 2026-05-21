from __future__ import annotations

from dataclasses import dataclass
from typing import Any
import urllib.parse

from .http import request_json


@dataclass(frozen=True)
class AlexandriaClient:
    base_url: str

    def health(self) -> dict:
        if self.base_url.startswith("fixture://"):
            return {
                "ok": True,
                "service_version": "fixture",
                "root": "fixture",
                "candidate_backend": "fixture",
                "memory_count": 1,
            }
        return request_json("GET", f"{self.base_url}/health", timeout=3)

    def packet(self, query: str, strategy: str = "helper-lazy", audience: str = "local_agent") -> dict:
        if self.base_url.startswith("fixture://"):
            return {
                "service_version": "fixture",
                "route_id": "route_001",
                "strategy": strategy,
                "decision": "context_packet_ready",
                "confidence": 0.99,
                "selected_ids": ["mem_001"],
                "packet": {
                    "packet_version": "fixture.v0",
                    "role": "frontier_model_context_packet",
                    "query": query,
                    "route_id": "route_001",
                    "strategy": strategy,
                    "answerability": "answerable_with_context",
                    "instruction": "Use only admitted evidence below.",
                    "evidence": [
                        {
                            "id": "mem_001",
                            "source_family": "workflow_trace",
                            "authority": "high",
                            "staleness": "current",
                            "safety_label": "normal",
                            "taint_labels": ["normal"],
                            "exposure_policy": "frontier_ok",
                            "text_policy": "verbatim_excerpt",
                            "tags": ["alexandria", "fixture"],
                            "text": f"Fixture admitted context for: {query}",
                        }
                    ],
                    "rejected_evidence_summary": [
                        {"id": "mem_old", "reason": "lower_ranked_candidate", "safety_label": "normal"}
                    ],
                },
                "route_summary": {
                    "route_id": "route_001",
                    "proof_version": "fixture.route_proof.v0",
                    "decision": "context_packet_ready",
                    "selected_ids": ["mem_001"],
                    "latency_ms": 1,
                },
            }
        return request_json(
            "POST",
            f"{self.base_url}/packet",
            {"query": query, "strategy": strategy, "audience": audience},
            timeout=15,
        )

    def proof(self, route_id: str) -> dict:
        if self.base_url.startswith("fixture://"):
            return {
                "route_id": route_id,
                "decision": "context_packet_ready",
                "activated_experts": ["fixture"],
            }
        return request_json("GET", f"{self.base_url}/proof/{route_id}", timeout=10)

    def search(self, query: str, limit: int = 5, include_text: bool = False) -> dict:
        if self.base_url.startswith("fixture://"):
            text = "Fixture admitted context for daemon spine and Alexandria CLI harness."
            return {
                "query": query,
                "count": 1,
                "items": [
                    {
                        "id": "mem_001",
                        "authority": "high",
                        "source_family": "workflow_trace",
                        "staleness": "current",
                        "tags": ["alexandria", "fixture"],
                        **({"text": text} if include_text else {}),
                    }
                ],
            }
        params = urllib.parse.urlencode(
            {"q": query, "limit": limit, "include_text": "true" if include_text else "false"}
        )
        return request_json("GET", f"{self.base_url}/search?{params}", timeout=10)

    def memories(self, limit: int = 10, offset: int = 0, include_text: bool = False) -> dict:
        if self.base_url.startswith("fixture://"):
            return self.search("fixture", limit=limit, include_text=include_text)
        params = urllib.parse.urlencode(
            {"limit": limit, "offset": offset, "include_text": "true" if include_text else "false"}
        )
        return request_json("GET", f"{self.base_url}/memories?{params}", timeout=10)


def packet_evidence(packet_response: dict) -> list[dict]:
    packet = packet_response.get("packet") or packet_response.get("model_visible_packet") or {}
    evidence = packet.get("evidence") or []
    return [item for item in evidence if isinstance(item, dict)]


def packet_rejected(packet_response: dict) -> list[dict]:
    packet = packet_response.get("packet") or packet_response.get("model_visible_packet") or {}
    rejected = (
        packet.get("rejected_evidence_summary")
        or packet_response.get("rejected_evidence_summary")
        or packet_response.get("route_proof", {}).get("rejected_evidence")
        or []
    )
    return [item for item in rejected if isinstance(item, dict)]


def packet_route_id(packet_response: dict) -> str | None:
    return (
        packet_response.get("route_id")
        or (packet_response.get("packet") or {}).get("route_id")
        or (packet_response.get("model_visible_packet") or {}).get("case_id")
    )
