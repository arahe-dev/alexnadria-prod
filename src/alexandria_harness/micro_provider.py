from __future__ import annotations

import os
import urllib.parse
from typing import Any

from .http import request_json


def chat_with_micro(integration: dict | None, messages: list[dict[str, str]]) -> str:
    if not integration:
        return deterministic_reply(messages)
    spec = integration.get("process_spec") or integration.get("process_spec_json") or {}
    base_url = spec.get("base_url", "local://deterministic")
    if base_url.startswith("local://"):
        return deterministic_reply(messages)
    chat_path = spec.get("chat_path", "/v1/chat/completions")
    model = spec.get("model", "default")
    api_key_env = spec.get("api_key_env") or ""
    api_key_ref = spec.get("api_key_ref") or ""
    if not api_key_env and api_key_ref.startswith("env:"):
        api_key_env = api_key_ref.removeprefix("env:")
    api_key = os.environ.get(api_key_env or "ALEXANDRIA_MICRO_API_KEY", "")
    headers = {}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    url = urllib.parse.urljoin(f"{base_url.rstrip('/')}/", chat_path.lstrip("/"))
    response = request_json(
        "POST",
        url,
        openai_compatible_body(model, messages, chat_path),
        headers=headers,
        timeout=30,
    )
    if "responses" in chat_path:
        return parse_responses_api_text(response)
    try:
        return response["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"OpenAI-compatible provider returned an unexpected response: {response}") from exc


def openai_compatible_body(model: str, messages: list[dict[str, str]], chat_path: str) -> dict[str, Any]:
    if "responses" in chat_path:
        return {"model": model, "input": messages_to_prompt(messages), "store": False}
    return {"model": model, "messages": messages, "stream": False}


def messages_to_prompt(messages: list[dict[str, str]]) -> str:
    lines = []
    for message in messages:
        role = message.get("role", "user")
        content = message.get("content", "")
        if content:
            lines.append(f"{role.upper()}:\n{content}")
    return "\n\n".join(lines).strip()


def parse_responses_api_text(response: dict[str, Any]) -> str:
    if isinstance(response.get("output_text"), str):
        return response["output_text"]
    output = response.get("output") or []
    chunks: list[str] = []
    for item in output:
        for content in item.get("content", []) if isinstance(item, dict) else []:
            if isinstance(content, dict) and isinstance(content.get("text"), str):
                chunks.append(content["text"])
    if chunks:
        return "\n".join(chunks)
    raise RuntimeError(f"OpenAI-compatible responses provider returned an unexpected response: {response}")


def deterministic_reply(messages: list[dict[str, str]]) -> str:
    last = ""
    for message in reversed(messages):
        if message.get("role") == "user":
            last = message.get("content", "")
            break
    lower = last.lower()
    if "what should we build first" in lower:
        return "I would build the daemon spine first, then compile a briefing and prove handoff scheduling with local-command."
    if "brief" in lower or "daemon spine" in lower:
        return "I can compile a briefing for the daemon spine."
    if "status" in lower:
        return "The local harness can report daemon, storage, and Alexandria core health."
    return "I can help turn this into a briefing, handoff, or local specialist run."
