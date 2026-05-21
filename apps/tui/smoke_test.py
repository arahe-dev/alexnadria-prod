import os, sys
sys.path.insert(0, r"C:\alexandria\src")
os.environ["OPENCODE_GO_PROXY_KEY"] = "tZ4Cy0FrUkMIHo9czocoEvjL7ChDVL544o9Zl7QQVDo"

from alexandria_harness.client import HarnessClient
c = HarnessClient()

# Create a chat
chat = c.create_chat("TUI smoke test")
chat_id = chat["chat"]["id"]
print(f"Chat: {chat_id}")

# Send a test message
result = c.post_message(chat_id, "@micro what is 2+2? answer in one word")
reply = result["assistant_message"]
print(f"Actor: {reply['actor']}")
print(f"Content: {reply['content'][:200]}")
print(f"Briefing: {reply.get('briefing_id', 'none')}")
print(f"Tool calls: {len(result.get('tool_calls', []))}")

# Verify it's not deterministic
is_real = "4" in reply["content"] or "four" in reply["content"].lower()
print(f"Real model response: {is_real}")
