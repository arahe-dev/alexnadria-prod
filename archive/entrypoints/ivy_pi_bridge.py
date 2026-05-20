import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen
from datetime import datetime

LLAMA_BASE = os.environ.get("IVY_LLAMA_BASE", "http://127.0.0.1:8141")
SLOT_ID = int(os.environ.get("IVY_SLOT_ID", "0"))
STATIC_PREFIX_PATH = os.environ.get("IVY_STATIC_PREFIX_PATH", r"C:\ivy\ivy\prompts\static_prefix\ivy_agent_static_prefix.txt")
SEED = int(os.environ.get("IVY_SEED", "12345"))
LOG_PATH = os.environ.get("IVY_BRIDGE_LOG", r"C:\ivy\runs\piqwen_bridge.log")

with open(STATIC_PREFIX_PATH, "r", encoding="utf-8") as f:
    STATIC_PREFIX = f.read().strip()


def to_user_text(messages):
    parts = []
    for m in messages or []:
        role = m.get("role", "user")
        content = m.get("content", "")
        if isinstance(content, list):
            text_parts = []
            for c in content:
                if isinstance(c, dict) and c.get("type") == "text":
                    text_parts.append(c.get("text", ""))
            content = "\n".join(text_parts)
        parts.append(f"[{role}]\n{content}".strip())
    return "\n\n".join(parts).strip()


class Handler(BaseHTTPRequestHandler):
    def _log(self, msg):
        ts = datetime.utcnow().isoformat()
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(f"[{ts}] {msg}\n")

    def _json(self, code, body):
        data = json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            self._json(200, {"status": "ok", "bridge": "ivy-pi"})
            return
        if self.path.startswith("/v1/models"):
            self._json(
                200,
                {
                    "object": "list",
                    "data": [
                        {
                            "id": "ivy-qwen-hot",
                            "object": "model",
                            "owned_by": "ivy-local",
                        }
                    ],
                },
            )
            return
        self._json(404, {"error": "not_found"})

    def do_POST(self):
        if self.path not in ("/v1/chat/completions", "/v1/responses"):
            self._json(404, {"error": "not_found"})
            return
        self._log(f"POST {self.path}")

        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        try:
            incoming = json.loads(raw.decode("utf-8"))
        except Exception as e:
            self._json(400, {"error": f"invalid_json: {e}"})
            return
        self._log(f"incoming keys: {list(incoming.keys())}")

        user_text = to_user_text(incoming.get("messages", []))
        prompt = STATIC_PREFIX + "\n\nDYNAMIC TASK:\n" + user_text

        llama_req = {
            "id_slot": SLOT_ID,
            "cache_prompt": True,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
            "top_k": 1,
            "top_p": 1,
            "min_p": 0,
            "repeat_penalty": 1,
            "seed": SEED,
            "stream": False,
        }

        req = Request(
            LLAMA_BASE + "/v1/chat/completions",
            data=json.dumps(llama_req).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with urlopen(req, timeout=300) as resp:
                llama_body = json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            self._json(502, {"error": f"llama_upstream_error: {e}"})
            return
        self._log("upstream ok")

        # Normalize minimal OpenAI chat shape for strict clients.
        if "choices" not in llama_body:
            llama_body = {
                "id": "chatcmpl-ivy-bridge",
                "object": "chat.completion",
                "created": int(datetime.utcnow().timestamp()),
                "model": incoming.get("model", "ivy-qwen-hot"),
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": ""},
                    }
                ],
                "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
            }

        self._json(200, llama_body)


if __name__ == "__main__":
    host = os.environ.get("IVY_BRIDGE_HOST", "127.0.0.1")
    port = int(os.environ.get("IVY_BRIDGE_PORT", "8145"))
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"IVY PI bridge listening on http://{host}:{port} -> {LLAMA_BASE}")
    server.serve_forever()
