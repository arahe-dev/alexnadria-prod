import os, sys, json, urllib.request
sys.path.insert(0, r"C:\alexandria\src")
os.environ["OPENCODE_GO_PROXY_KEY"] = "tZ4Cy0FrUkMIHo9czocoEvjL7ChDVL544o9Zl7QQVDo"

from alexandria_harness.client import HarnessClient
c = HarnessClient()

# Get active chat
boot = c.bootstrap()
cid = boot["state"]["active_chat_id"]
if not cid:
    chat = c.create_chat("stream test")
    cid = chat["chat"]["id"]
print(f"chat: {cid}")

# Test streaming endpoint
url = f"http://127.0.0.1:8795/api/chats/{cid}/stream"
body = json.dumps({"content": "@micro count from 1 to 5"}).encode("utf-8")
req = urllib.request.Request(url, data=body, method="POST", headers={"Content-Type": "application/json", "Accept": "text/event-stream"})

print("Streaming response:")
chunks = 0
tool_calls = 0
with urllib.request.urlopen(req, timeout=60) as resp:
    for raw in resp:
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        if line.startswith("data: "):
            data = json.loads(line[6:])
            t = data.get("type", "")
            if t == "chunk":
                chunks += 1
                print(f"  chunk: {data.get('text','')[:60]}")
            elif t == "tool_call":
                tool_calls += 1
                print(f"  tool_call: {data.get('name')} {data.get('arguments')}")
            elif t == "tool_result":
                print(f"  tool_result: {data.get('name')}")
            elif t == "done":
                print(f"  DONE: {data.get('elapsed_ms')}ms  briefing={data.get('briefing_id')}  route={data.get('route_id')}")

print(f"\nchunks={chunks} tool_calls={tool_calls}")
print("TEST PASSED" if chunks > 0 else "TEST FAILED")
