from __future__ import annotations

import os
import urllib.parse
from typing import Any, Callable

from .http import request_json


def chat_with_micro(integration: dict | None, messages: list[dict[str, str]]) -> str:
    result = chat_with_micro_tools(integration, messages)
    return result["content"]


def chat_with_micro_tools(
    integration: dict | None,
    messages: list[dict[str, Any]],
    *,
    tools: list[dict[str, Any]] | None = None,
    execute_tool: Callable[[str, dict[str, Any]], dict[str, Any]] | None = None,
    max_rounds: int = 4,
) -> dict[str, Any]:
    if not integration:
        return {"content": deterministic_reply(messages), "tool_calls": []}
    spec = integration.get("process_spec") or integration.get("process_spec_json") or {}
    base_url = spec.get("base_url", "local://deterministic")
    if base_url.startswith("local://"):
        return {"content": deterministic_reply(messages), "tool_calls": []}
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
    active_messages = list(messages)
    tool_records: list[dict[str, Any]] = []
    for _ in range(max_rounds):
        response = request_json(
            "POST",
            url,
            openai_compatible_body(model, active_messages, chat_path, tools=tools),
            headers=headers,
            timeout=60,
        )
        calls = parse_tool_calls(response, chat_path)
        if calls and tools and execute_tool:
            tool_result_messages = []
            for call in calls:
                result = execute_tool(call["name"], call["arguments"])
                record = {**call, "result": result}
                tool_records.append(record)
                tool_result_messages.append(tool_result_text(call["name"], result))
            if "responses" in chat_path:
                active_messages.append(
                    {
                        "role": "user",
                        "content": "\n\n".join(tool_result_messages)
                        + "\n\nContinue using these Alexandria tool results. If enough information is available, answer now.",
                    }
                )
            else:
                active_messages.append(
                    {
                        "role": "assistant",
                        "content": response["choices"][0]["message"].get("content") or "",
                        "tool_calls": response["choices"][0]["message"].get("tool_calls") or [],
                    }
                )
                for record in tool_records[-len(calls) :]:
                    active_messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": record["call_id"],
                            "content": compact_tool_result(record["name"], record["result"]),
                        }
                    )
            continue
        return {"content": parse_response_text(response, chat_path), "tool_calls": tool_records, "raw_response": response}
    return {
        "content": "Tool-call loop stopped after reaching the maximum number of rounds.",
        "tool_calls": tool_records,
    }


def openai_compatible_body(
    model: str,
    messages: list[dict[str, Any]],
    chat_path: str,
    *,
    tools: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if "responses" in chat_path:
        body = {"model": model, "input": messages_to_prompt(messages), "store": False}
        if tools:
            body["tools"] = [responses_tool(tool) for tool in tools]
        return body
    body = {"model": model, "messages": messages, "stream": False}
    if tools:
        body["tools"] = [chat_completion_tool(tool) for tool in tools]
        body["tool_choice"] = "auto"
    return body


def messages_to_prompt(messages: list[dict[str, Any]]) -> str:
    lines = []
    for message in messages:
        role = message.get("role", "user")
        content = message.get("content", "")
        if content:
            lines.append(f"{role.upper()}:\n{content}")
    return "\n\n".join(lines).strip()


def responses_tool(tool: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "function",
        "name": tool["name"],
        "description": tool.get("description", ""),
        "parameters": tool.get("parameters") or {"type": "object", "properties": {}},
    }


def chat_completion_tool(tool: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": tool["name"],
            "description": tool.get("description", ""),
            "parameters": tool.get("parameters") or {"type": "object", "properties": {}},
        },
    }


def parse_response_text(response: dict[str, Any], chat_path: str) -> str:
    if "responses" in chat_path:
        return parse_responses_api_text(response)
    try:
        return response["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"OpenAI-compatible provider returned an unexpected response: {response}") from exc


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


def parse_tool_calls(response: dict[str, Any], chat_path: str) -> list[dict[str, Any]]:
    if "responses" in chat_path:
        calls = []
        for item in response.get("output") or []:
            if not isinstance(item, dict) or item.get("type") != "function_call":
                continue
            calls.append(
                {
                    "call_id": item.get("call_id") or item.get("id") or "",
                    "name": item.get("name") or "",
                    "arguments": parse_tool_arguments(item.get("arguments")),
                }
            )
        return [call for call in calls if call["name"]]
    try:
        tool_calls = response["choices"][0]["message"].get("tool_calls") or []
    except (KeyError, IndexError, TypeError):
        return []
    calls = []
    for item in tool_calls:
        function = item.get("function") or {}
        calls.append(
            {
                "call_id": item.get("id") or "",
                "name": function.get("name") or "",
                "arguments": parse_tool_arguments(function.get("arguments")),
            }
        )
    return [call for call in calls if call["name"]]


def parse_tool_arguments(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if isinstance(value, str) and value.strip():
        import json

        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return {}
        return parsed if isinstance(parsed, dict) else {}
    return {}


def compact_tool_result(name: str, result: dict[str, Any]) -> str:
    import json

    return json.dumps({"tool": name, "result": result}, ensure_ascii=False, separators=(",", ":"))


def tool_result_text(name: str, result: dict[str, Any]) -> str:
    return f"Alexandria tool {name} returned:\n{compact_tool_result(name, result)}"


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
