from __future__ import annotations

from .alexandria_client import packet_evidence, packet_rejected, packet_route_id


def render_briefing(
    *,
    briefing_id: str,
    task: str,
    audience: str,
    strategy: str,
    packet_response: dict,
    quality_metadata: dict | None = None,
) -> tuple[dict, str]:
    route_id = packet_route_id(packet_response) or "route_unknown"
    admitted = packet_evidence(packet_response)
    rejected = packet_rejected(packet_response)
    route_summary = packet_response.get("route_summary") or {
        "route_id": route_id,
        "decision": packet_response.get("decision", "unknown"),
        "selected_ids": packet_response.get("selected_ids", []),
    }
    sections = {
        "admitted": {
            "label": "Allowed context",
            "instruction": "These memories are admitted, current, and authoritative. You may rely on them.",
            "items": admitted,
        },
        "supporting": {
            "label": "Supporting context",
            "instruction": "Use these only for orientation and cross-check against allowed context.",
            "items": [],
        },
        "rejected": {
            "label": "Rejected metadata",
            "instruction": "Do not use rejected memories as facts. Raw rejected text is hidden by default.",
            "items": [
                {
                    "id": item.get("id"),
                    "reason": item.get("reason") or item.get("rejection_gate") or "not_admitted",
                    "text_available_to": "human_inspector_only",
                }
                for item in rejected
            ],
        },
        "route_proof_summary": route_summary,
        "recommended_action": "Use allowed context as primary context. Treat supporting context as orientation only.",
    }
    render_policy = {
        "include_rejected_text_in_agent_markdown": False,
        "include_rejected_metadata_in_agent_markdown": True,
    }
    if quality_metadata:
        render_policy["quality"] = quality_metadata
    briefing = {
        "briefing_id": briefing_id,
        "route_id": route_id,
        "query": task,
        "strategy": strategy,
        "audience": audience,
        "quality": quality_metadata or {},
        "render_policy": render_policy,
        "sections": sections,
        "packet_response": packet_response,
    }
    markdown = render_agent_markdown(briefing)
    return briefing, markdown


def render_agent_markdown(briefing: dict) -> str:
    task = briefing["query"]
    route_id = briefing["route_id"]
    admitted = briefing["sections"]["admitted"]["items"]
    supporting = briefing["sections"]["supporting"]["items"]
    rejected = briefing["sections"]["rejected"]["items"]
    lines = [
        f"# BRIEFING: {task}",
        "",
        f"route_id: {route_id}",
        "",
        "## ALLOWED CONTEXT - you may rely on these facts",
    ]
    if admitted:
        for item in admitted:
            text = item.get("text", "")
            if text:
                lines.append(f"- [{item.get('id', 'unknown')}] {text}")
            else:
                lines.append(f"- [{item.get('id', 'unknown')}] metadata only")
    else:
        lines.append("- No admitted context was returned.")
    lines.extend(["", "## SUPPORTING CONTEXT - orientation only, cross-check against allowed context"])
    if supporting:
        for item in supporting:
            lines.append(f"- [{item.get('id', 'unknown')}] {item.get('text', '')}")
    else:
        lines.append("- None.")
    lines.extend(["", "## REJECTED CONTEXT - do not use"])
    if rejected:
        lines.append(f"The admission engine rejected {len(rejected)} candidate memory item(s).")
        for item in rejected:
            lines.append(
                f"- [{item.get('id', 'unknown')}] rejected_reason={item.get('reason', 'not_admitted')} text_hidden=true"
            )
    else:
        lines.append("- None.")
    return "\n".join(lines).strip() + "\n"
