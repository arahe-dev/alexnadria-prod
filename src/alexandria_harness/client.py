from __future__ import annotations

from .config import daemon_url
from .http import request_json


class HarnessClient:
    def __init__(self, base_url: str | None = None):
        self.base_url = (base_url or daemon_url()).rstrip("/")

    def health(self) -> dict:
        return request_json("GET", f"{self.base_url}/health", timeout=2)

    def bootstrap(self) -> dict:
        return request_json("GET", f"{self.base_url}/api/bootstrap", timeout=5)

    def create_chat(self, title: str | None = None, workspace_id: str | None = None) -> dict:
        body = {}
        if title:
            body["title"] = title
        if workspace_id:
            body["workspace_id"] = workspace_id
        return request_json("POST", f"{self.base_url}/api/chats", body, timeout=5)

    def get_chat(self, chat_id: str) -> dict:
        return request_json("GET", f"{self.base_url}/api/chats/{chat_id}", timeout=5)

    def post_message(self, chat_id: str, content: str) -> dict:
        return request_json("POST", f"{self.base_url}/api/chats/{chat_id}/messages", {"content": content}, timeout=60)

    def compile_briefing(self, **body) -> dict:
        return request_json("POST", f"{self.base_url}/api/briefings/compile", body, timeout=30)

    def get_briefing(self, briefing_id: str) -> dict:
        return request_json("GET", f"{self.base_url}/api/briefings/{briefing_id}", timeout=10)

    def proof(self, route_id: str) -> dict:
        return request_json("GET", f"{self.base_url}/api/proofs/{route_id}", timeout=10)

    def create_handoff(self, **body) -> dict:
        return request_json("POST", f"{self.base_url}/api/handoffs", body, timeout=30)

    def schedule(self, handoff_id: str) -> dict:
        return request_json("POST", f"{self.base_url}/api/handoffs/{handoff_id}/schedule", {}, timeout=60)

    def get_run(self, run_id: str) -> dict:
        return request_json("GET", f"{self.base_url}/api/runs/{run_id}", timeout=10)

    def run_events(self, run_id: str) -> dict:
        return request_json("GET", f"{self.base_url}/api/runs/{run_id}/events", timeout=10)

    def stop_run(self, run_id: str) -> dict:
        return request_json("POST", f"{self.base_url}/api/runs/{run_id}/stop", {}, timeout=10)

    def workspaces(self) -> dict:
        return request_json("GET", f"{self.base_url}/api/workspaces", timeout=10)

    def workspace(self, workspace_id: str) -> dict:
        return request_json("GET", f"{self.base_url}/api/workspaces/{workspace_id}", timeout=10)

    def create_workspace(self, **body) -> dict:
        return request_json("POST", f"{self.base_url}/api/workspaces", body, timeout=10)

    def integrations(self) -> dict:
        return request_json("GET", f"{self.base_url}/api/integrations", timeout=10)

    def integration(self, integration_id: str) -> dict:
        return request_json("GET", f"{self.base_url}/api/integrations/{integration_id}", timeout=10)

    def create_integration(self, **body) -> dict:
        return request_json("POST", f"{self.base_url}/api/integrations", body, timeout=10)

    def test_integration(self, integration_id: str) -> dict:
        return request_json("POST", f"{self.base_url}/api/integrations/{integration_id}/test", {}, timeout=30)

    def shutdown(self) -> dict:
        return request_json("POST", f"{self.base_url}/api/shutdown", {}, timeout=5)
