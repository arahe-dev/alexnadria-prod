from __future__ import annotations

from .config import daemon_url
from .http import request_json, request_text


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

    def chats(self) -> dict:
        return request_json("GET", f"{self.base_url}/api/chats", timeout=5)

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

    def handoffs(self) -> dict:
        return request_json("GET", f"{self.base_url}/api/handoffs", timeout=10)

    def get_handoff(self, handoff_id: str) -> dict:
        return request_json("GET", f"{self.base_url}/api/handoffs/{handoff_id}", timeout=10)

    def reject_handoff(self, handoff_id: str, reason: str | None = None) -> dict:
        return request_json("POST", f"{self.base_url}/api/handoffs/{handoff_id}/reject", {"reason": reason}, timeout=10)

    def schedule(self, handoff_id: str, approval_id: str | None = None) -> dict:
        body = {"approval_id": approval_id} if approval_id else {}
        return request_json("POST", f"{self.base_url}/api/handoffs/{handoff_id}/schedule", body, timeout=60)

    def get_run(self, run_id: str) -> dict:
        return request_json("GET", f"{self.base_url}/api/runs/{run_id}", timeout=10)

    def run_events(self, run_id: str) -> dict:
        return request_json("GET", f"{self.base_url}/api/runs/{run_id}/events", timeout=10)

    def stop_run(self, run_id: str) -> dict:
        return request_json("POST", f"{self.base_url}/api/runs/{run_id}/stop", {}, timeout=10)

    def approvals(self, status: str | None = None, limit: int = 100) -> dict:
        suffix = f"?limit={limit}"
        if status:
            suffix += f"&status={status}"
        return request_json("GET", f"{self.base_url}/api/approvals{suffix}", timeout=10)

    def approve(self, approval_id: str) -> dict:
        return request_json("POST", f"{self.base_url}/api/approvals/{approval_id}/approve", {}, timeout=60)

    def reject_approval(self, approval_id: str) -> dict:
        return request_json("POST", f"{self.base_url}/api/approvals/{approval_id}/reject", {}, timeout=10)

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

    def update_integration_auth(self, integration_id: str, **body) -> dict:
        return request_json("POST", f"{self.base_url}/api/integrations/{integration_id}/auth", body, timeout=10)

    def create_chatgpt_handoff(self, **body) -> dict:
        return request_json("POST", f"{self.base_url}/api/handoffs/chatgpt", body, timeout=30)

    def get_chatgpt_handoff(self, handoff_id: str) -> dict:
        return request_json("GET", f"{self.base_url}/api/handoffs/chatgpt/{handoff_id}", timeout=10)

    def chatgpt_prompt(self, handoff_id: str) -> str:
        return request_text("GET", f"{self.base_url}/api/handoffs/chatgpt/{handoff_id}/prompt.txt", timeout=10)

    def chatgpt_open_page(self, handoff_id: str) -> str:
        return request_text("GET", f"{self.base_url}/api/handoffs/chatgpt/{handoff_id}/open", timeout=10)

    def setup_chatgpt_mcp_guide(self) -> dict:
        return request_json("GET", f"{self.base_url}/api/setup/chatgpt-mcp-guide", timeout=10)

    def audit(self, limit: int = 100) -> dict:
        return request_json("GET", f"{self.base_url}/api/audit?limit={limit}", timeout=10)

    def artifact(self, artifact_id: str) -> dict:
        return request_json("GET", f"{self.base_url}/api/artifacts/{artifact_id}", timeout=10)

    def shutdown(self) -> dict:
        return request_json("POST", f"{self.base_url}/api/shutdown", {}, timeout=5)
