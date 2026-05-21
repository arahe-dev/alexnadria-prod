import os, sys
sys.path.insert(0, r"C:\alexandria\src")
os.environ["OPENCODE_GO_PROXY_KEY"] = "tZ4Cy0FrUkMIHo9czocoEvjL7ChDVL544o9Zl7QQVDo"

from alexandria_harness.client import HarnessClient
c = HarnessClient()

# Update micro_default to use real DeepSeek Flash V4 via OpenCode Go proxy
r = c.create_integration(
    kind="openai_compatible",
    id="micro_default",
    role="micro",
    base_url="http://127.0.0.1:14531",
    chat_path="/v1/responses",
    model="deepseek-v4-flash",
    api_key_env="OPENCODE_GO_PROXY_KEY",
    make_default=True,
)
print(f"updated: {r['id']} kind={r['kind']}")

# Test it
t = c.test_integration("micro_default")
print(f"test: ok={t.get('ok')}  reply={str(t.get('reply',''))[:120]}")
