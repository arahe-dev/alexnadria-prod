from __future__ import annotations

import os
import json
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from alexandria_harness.client import HarnessClient
from alexandria_harness.config import HarnessPaths
from alexandria_harness.http import HttpError
from alexandria_harness.runner import process_alive
from alexandria_harness.server import HarnessApp, make_handler
from alexandria_harness.util import compact_json, utc_now


class HarnessServerCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path.cwd()
        self.data = Path(self.tmp.name) / "data"
        self.paths = HarnessPaths(
            root=self.root,
            data_dir=self.data,
            db_path=self.data / "harness.sqlite3",
            config_path=self.data / "config.json",
            pid_path=self.data / "daemon.pid",
            log_dir=self.data / "logs",
            artifacts_dir=self.data / "artifacts",
        )
        self.old_env = dict(os.environ)
        os.environ["ALEXANDRIA_CORE_URL"] = "fixture://local"
        self.app = HarnessApp(self.paths)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.app))
        self.app.shutdown_callback = self.server.shutdown
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"
        self.client = HarnessClient(self.base_url)

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self.app.conn.close()
        os.environ.clear()
        os.environ.update(self.old_env)
        self.tmp.cleanup()

    def test_minimum_api_flow(self) -> None:
        health = self.client.health()
        self.assertTrue(health["ok"])
        self.assertTrue(health["core_ok"])

        chat = self.client.create_chat("minimum flow")
        chat_id = chat["chat"]["id"]
        reply = self.client.post_message(chat_id, "what should we build first?")
        self.assertIn("daemon spine", reply["assistant_message"]["content"])
        self.assertEqual(reply["assistant_message"]["briefing_id"], "brf_001")

        briefing_reply = self.client.post_message(chat_id, "/brief daemon spine")
        self.assertIn("Created briefing brf_002", briefing_reply["assistant_message"]["content"])

        handoff_reply = self.client.post_message(chat_id, '/handoff local "echo hello with this briefing"')
        self.assertIn("Created handoff hnd_001", handoff_reply["assistant_message"]["content"])

        schedule_reply = self.client.post_message(chat_id, "/schedule hnd_001")
        self.assertIn("Run run_001", schedule_reply["assistant_message"]["content"])
        self.assertIn("completed", schedule_reply["assistant_message"]["content"])

        self.assertEqual(self.client.get_handoff("hnd_001")["effective_tier"], "dev_agent")
        run = self.client.get_run("run_001")
        self.assertEqual(run["run"]["status"], "completed")
        stdout_events = [event for event in run["events"] if event["event_type"] == "agent.stdout"]
        self.assertTrue(any(event["payload"]["line"] == "hello" for event in stdout_events))

        resumed = self.client.get_chat(chat_id)
        self.assertEqual(resumed["briefings"][0]["id"], "brf_001")
        self.assertEqual(resumed["briefings"][1]["id"], "brf_002")
        self.assertEqual(resumed["handoffs"][0]["id"], "hnd_001")
        self.assertEqual(resumed["runs"][0]["id"], "run_001")

    def test_cli_print_and_continue_against_daemon(self) -> None:
        env = self._cli_env()
        result = subprocess.run(
            [sys.executable, "-m", "alexandria_harness", "--print", "what should we build first?"],
            cwd=self.root,
            env=env,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("daemon spine", result.stdout)

        chat_id = self.client.bootstrap()["state"]["active_chat_id"]
        self.client.post_message(chat_id, "/brief daemon spine")
        self.client.post_message(chat_id, '/handoff local "echo hello with this briefing"')
        self.client.post_message(chat_id, "/schedule hnd_001")

        resumed = subprocess.run(
            [sys.executable, "-m", "alexandria_harness", "--continue"],
            cwd=self.root,
            env=env,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(resumed.returncode, 0, resumed.stderr)
        self.assertIn("brf_", resumed.stdout)
        self.assertIn("hnd_001", resumed.stdout)
        self.assertIn("run_001:completed", resumed.stdout)

    def test_cli_help_aliases(self) -> None:
        env = self._cli_env()
        for flag in ("-h", "--h", "-help", "--help", "help"):
            result = subprocess.run(
                [sys.executable, "-m", "alexandria_harness", flag],
                cwd=self.root,
                env=env,
                text=True,
                capture_output=True,
                timeout=20,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("usage: alexandria", result.stdout)
            self.assertIn("-h, --h, -help, --help", result.stdout)

        subcommand = subprocess.run(
            [sys.executable, "-m", "alexandria_harness", "integration", "--h"],
            cwd=self.root,
            env=env,
            text=True,
            capture_output=True,
            timeout=20,
        )
        self.assertEqual(subcommand.returncode, 0, subcommand.stderr)
        self.assertIn("usage: alexandria integration", subcommand.stdout)

    def test_v0_plus_programmatic_surfaces(self) -> None:
        workspace = self.client.create_workspace(id="workspace_demo", name="demo", root_path=str(self.root))
        self.assertEqual(workspace["id"], "workspace_demo")
        workspaces = self.client.workspaces()["workspaces"]
        self.assertTrue(any(item["id"] == "workspace_demo" for item in workspaces))

        micro = self.client.create_integration(
            kind="openai_compatible",
            id="micro_demo",
            role="micro",
            base_url="local://deterministic",
            model="deterministic-micro",
        )
        self.assertEqual(micro["kind"], "openai_compatible")
        micro_test = self.client.test_integration("micro_demo")
        self.assertTrue(micro_test["ok"])
        self.assertIn("harness", micro_test["reply"])

        briefing = self.client.compile_briefing(workspace_id="workspace_demo", task="daemon spine", audience="local_agent")
        proof = self.client.proof(briefing["route_id"])
        self.assertEqual(proof["route_id"], "route_001")

        chat = self.client.create_chat("proof command", workspace_id="workspace_demo")
        chat_id = chat["chat"]["id"]
        self.client.post_message(chat_id, "/brief daemon spine")
        proof_reply = self.client.post_message(chat_id, "/proof")
        self.assertIn("Proof route_001", proof_reply["assistant_message"]["content"])

        stream = self._read_stream()
        self.assertIn("event: workspace.saved", stream)
        self.assertIn("event: briefing.compiled", stream)

    def test_full_plan_v2_schema_is_initialized(self) -> None:
        tables = {
            row["name"]
            for row in self.app.conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
        }
        for table in {
            "schema_migrations",
            "workspaces",
            "integrations",
            "chats",
            "chat_messages",
            "briefings",
            "handoffs",
            "chatgpt_handoffs",
            "runs",
            "events",
            "tool_calls",
            "artifacts",
            "approvals",
            "audit_events",
            "audience_grants",
            "feedback_events",
        }:
            self.assertIn(table, tables)
        versions = {
            row["version"]
            for row in self.app.conn.execute("SELECT version FROM schema_migrations").fetchall()
        }
        self.assertIn(1, versions)
        self.assertIn(2, versions)
        self.assertIn(3, versions)
        self.assertIn(4, versions)
        columns = {
            row["name"]
            for row in self.app.conn.execute("PRAGMA table_info(chats)").fetchall()
        }
        self.assertIn("session_mode", columns)

    def test_pre_frontend_contract_surfaces_quality_feedback_and_scoped_events(self) -> None:
        chat = self.client.create_chat("pre frontend")
        chat_id = chat["chat"]["id"]
        self.assertEqual(chat["chat"]["session_mode"], "chat")
        mode_reply = self.client.post_message(chat_id, "/mode brief")
        self.assertIn("Mode set to brief", mode_reply["assistant_message"]["content"])

        briefing = self.client.compile_briefing(workspace_id="workspace_default", task="quality provenance", quality=0.3)
        quality = briefing["render_policy"]["quality"]
        self.assertEqual(quality["requested_quality"], 0.3)
        self.assertIn("docs/admission-quality-spec.md", quality["source_docs"])
        self.assertIn("docs/quality-slider-stress-test.md", quality["source_docs"])

        assessment = self.client.assess_briefing(briefing_id=briefing["id"])
        self.assertEqual(assessment["briefing_id"], briefing["id"])
        self.assertFalse(assessment["complete"])
        self.assertIn("low_quality_briefing", assessment["reason_codes"])

        wrong = self.client.feedback(briefing_id=briefing["id"], rating="wrong", quality=0.3)
        self.assertEqual(wrong["rating"], "wrong")
        self.assertEqual(wrong["accepted"], 0)
        self.assertIn("wrong_feedback_ignored", wrong["reason"])
        useful = self.client.feedback(briefing_id=briefing["id"], rating="useful", quality=0.3)
        self.assertEqual(useful["accepted"], 1)

        handoff = self.client.create_handoff(target="local_command", task="floor context", briefing_id=briefing["id"])
        self.assertNotEqual(handoff["briefing_id"], briefing["id"])
        self.assertTrue(handoff["metadata"]["context_quality_floor_applied"])
        self.assertGreaterEqual(handoff["metadata"]["briefing_quality"]["effective_quality"], 0.7)

        model_text = self.client.post_message(chat_id, "/model fake")
        self.assertNotIn("usage: /mode", model_text["assistant_message"]["content"])

        backup_dir = self.data / "backups"
        backed_up = subprocess.run(
            [sys.executable, "-m", "alexandria_harness", "harness", "backup", "--out-dir", str(backup_dir)],
            cwd=self.root,
            env=self._cli_env(),
            text=True,
            capture_output=True,
            timeout=20,
        )
        self.assertEqual(backed_up.returncode, 0, backed_up.stderr)
        self.assertTrue(Path(backed_up.stdout.strip()).exists())
        self.assertTrue(list(backup_dir.glob("harness.sqlite3.*.bak")))
        self.assertTrue(list(backup_dir.glob("artifact-manifest.*.jsonl")))

        export_path = self.data / "harness-export.jsonl"
        exported = subprocess.run(
            [sys.executable, "-m", "alexandria_harness", "harness", "export-state", "--out", str(export_path)],
            cwd=self.root,
            env=self._cli_env(),
            text=True,
            capture_output=True,
            timeout=20,
        )
        self.assertEqual(exported.returncode, 0, exported.stderr)
        self.assertTrue(export_path.exists())
        self.assertIn('"table": "feedback_events"', export_path.read_text(encoding="utf-8"))

        commands = self.client.commands(chat_id)
        command_ids = {item["id"] for item in commands["commands"]}
        self.assertIn("/brief", command_ids)
        self.assertIn("/mode", command_ids)

        view = self.client.get_chat_view(chat_id)
        self.assertEqual(view["mode"], "brief")
        self.assertIn("available_commands", view)
        self.assertIn("recent_events", view)

        other = self.client.create_chat("other chat")
        other_id = other["chat"]["id"]
        self.client.post_message(other_id, "/status")
        scoped_text = self._read_stream(query=f"once=1&chat_id={chat_id}")
        self.assertIn(f'"chat_id": "{chat_id}"', scoped_text)
        self.assertNotIn(f'"chat_id": "{other_id}"', scoped_text)

    def test_api_reports_bad_client_inputs_as_400(self) -> None:
        bad_json = urllib.request.Request(
            f"{self.base_url}/api/chats",
            data=b"{not json",
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with self.assertRaises(urllib.error.HTTPError) as raised_json:
            urllib.request.urlopen(bad_json, timeout=5)
        self.assertEqual(raised_json.exception.code, 400)
        json_body = json.loads(raised_json.exception.read().decode("utf-8"))
        self.assertIn("invalid JSON body", json_body["error"])

        for path, expected in {
            "/api/approvals?limit=nope": "limit must be an integer",
            "/api/audit?limit=0": "limit must be >= 1",
            "/api/events/stream?after=abc&once=1": "after must be an integer",
        }.items():
            with self.subTest(path=path):
                with self.assertRaises(urllib.error.HTTPError) as raised:
                    urllib.request.urlopen(f"{self.base_url}{path}", timeout=5)
                self.assertEqual(raised.exception.code, 400)
                body = json.loads(raised.exception.read().decode("utf-8"))
                self.assertIn(expected, body["error"])

    def test_custom_openai_compatible_provider_drives_micro_chat_and_cli(self) -> None:
        fake = FakeOpenAIServer()
        fake.start()
        self.addCleanup(fake.stop)
        os.environ["ALEXANDRIA_MICRO_API_KEY"] = "fake-secret"
        self.client.create_integration(
            kind="openai_compatible",
            id="micro_default",
            role="micro",
            base_url=fake.base_url,
            chat_path="/v1/chat/completions",
            model="fake-custom-model",
            api_key_env="ALEXANDRIA_MICRO_API_KEY",
        )

        probe = self.client.test_integration("micro_default")
        self.assertTrue(probe["ok"])
        self.assertEqual(probe["reply"], "custom micro says: status")
        self.assertEqual(fake.last_body["model"], "fake-custom-model")
        self.assertEqual(fake.last_authorization, "Bearer fake-secret")

        chat = self.client.create_chat("custom micro")
        reply = self.client.post_message(chat["chat"]["id"], "@micro hello custom server")
        self.assertEqual(reply["assistant_message"]["actor"], "@micro")
        self.assertEqual(reply["assistant_message"]["briefing_id"], "brf_001")
        self.assertIn("custom micro says: hello custom server", reply["assistant_message"]["content"])
        provider_context = "\n".join(message["content"] for message in fake.last_body["messages"])
        self.assertIn("Fixture admitted context for: hello custom server", provider_context)
        self.assertIn("REJECTED CONTEXT", provider_context)
        self.assertIn("route_id: route_001", provider_context)

        env = self._cli_env()
        env["ALEXANDRIA_MICRO_API_KEY"] = "fake-secret"
        cli = subprocess.run(
            [sys.executable, "-m", "alexandria_harness", "--print", "@micro cli custom server"],
            cwd=self.root,
            env=env,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(cli.returncode, 0, cli.stderr)
        self.assertIn("custom micro says: cli custom server", cli.stdout)

    def test_openai_compatible_responses_provider(self) -> None:
        fake = FakeResponsesServer()
        fake.start()
        self.addCleanup(fake.stop)
        os.environ["ALEXANDRIA_MICRO_API_KEY"] = "fake-secret"
        self.client.create_integration(
            kind="openai_compatible",
            id="micro_default",
            role="micro",
            base_url=fake.base_url,
            chat_path="/v1/responses",
            model="fake-responses-model",
            api_key_env="ALEXANDRIA_MICRO_API_KEY",
        )
        chat = self.client.create_chat("responses provider")
        reply = self.client.post_message(chat["chat"]["id"], "@micro hello responses server")
        self.assertEqual(reply["assistant_message"]["actor"], "@micro")
        self.assertIn("responses micro saw context", reply["assistant_message"]["content"])
        self.assertEqual(fake.last_body["model"], "fake-responses-model")
        self.assertIn("Fixture admitted context for: hello responses server", fake.last_body["input"])
        self.assertIn("USER:\nhello responses server", fake.last_body["input"])

    def test_responses_provider_can_call_alexandria_memory_tools(self) -> None:
        fake = FakeToolResponsesServer()
        fake.start()
        self.addCleanup(fake.stop)
        os.environ["ALEXANDRIA_MICRO_API_KEY"] = "fake-secret"
        self.client.create_integration(
            kind="openai_compatible",
            id="micro_default",
            role="micro",
            base_url=fake.base_url,
            chat_path="/v1/responses",
            model="fake-tool-model",
            api_key_env="ALEXANDRIA_MICRO_API_KEY",
        )
        chat = self.client.create_chat("tool loop")
        chat_id = chat["chat"]["id"]
        reply = self.client.post_message(chat_id, "@micro use tools to search daemon spine")

        self.assertIn("tool result first_memory_id=mem_001", reply["assistant_message"]["content"])
        self.assertGreaterEqual(len(fake.bodies), 2)
        self.assertEqual(fake.bodies[0]["tools"][0]["name"], "alexandria_status")
        tool_names = {tool["name"] for tool in fake.bodies[0]["tools"]}
        self.assertIn("alexandria_search_memories", tool_names)
        self.assertIn("Alexandria tool alexandria_search_memories returned", fake.bodies[1]["input"])
        self.assertIn("mem_001", fake.bodies[1]["input"])

        rows = self.app.conn.execute(
            "SELECT * FROM tool_calls WHERE chat_id = ? ORDER BY created_at",
            (chat_id,),
        ).fetchall()
        self.assertEqual(len(rows), 1)
        tool_call = dict(rows[0])
        self.assertEqual(tool_call["tool_name"], "alexandria_search_memories")
        self.assertEqual(tool_call["status"], "completed")
        resumed = self.client.get_chat(chat_id)
        self.assertEqual(resumed["tool_calls"][0]["id"], "tool_001")
        tools_reply = self.client.post_message(chat_id, "/tools")
        self.assertIn("tool_001 completed alexandria_search_memories", tools_reply["assistant_message"]["content"])
        stream = self._read_stream()
        self.assertIn("event: tool.call", stream)
        self.assertIn("event: tool.result", stream)

    def test_chatgpt_handoff_prompt_page_artifact_and_setup_guide(self) -> None:
        chat = self.client.create_chat("chatgpt handoff")
        chat_id = chat["chat"]["id"]
        self.client.post_message(chat_id, "/brief daemon spine")
        reply = self.client.post_message(chat_id, '/handoff chatgpt "critique the daemon plan"')
        self.assertIn("Created ChatGPT handoff cgpt_001", reply["assistant_message"]["content"])

        handoff = self.client.get_chatgpt_handoff("cgpt_001")
        self.assertEqual(handoff["briefing_id"], "brf_001")
        self.assertEqual(handoff["route_id"], "route_001")
        prompt = self.client.chatgpt_prompt("cgpt_001")
        self.assertIn("You are ChatGPT helping with Alexandria.", prompt)
        self.assertIn("Context admitted by Alexandria:", prompt)
        self.assertIn("Rejected context metadata:", prompt)
        self.assertIn("route_id=route_001", prompt)

        page = self.client.chatgpt_open_page("cgpt_001")
        self.assertIn("Copy prompt", page)
        self.assertIn("MCP setup guide", page)
        artifact = self.client.artifact(handoff["artifact"]["id"])
        self.assertEqual(artifact["kind"], "chatgpt_prompt")
        self.assertIn("critique the daemon plan", artifact["content"])

        guide = self.client.setup_chatgpt_mcp_guide()
        self.assertIn("Alexandria ChatGPT MCP Setup Guide", guide["markdown"])
        self.assertIn("Local MCP bridge", guide["markdown"])

        audit_types = {event["event_type"] for event in self.client.audit(50)["audit_events"]}
        self.assertIn("chatgpt.handoff.created", audit_types)
        self.assertIn("chatgpt.handoff.copied", audit_types)
        self.assertIn("chatgpt.handoff.opened", audit_types)

    def test_chat_mentions_workspace_agent_approve_and_budget_rejection(self) -> None:
        self.client.create_workspace(id="workspace_demo", name="demo", root_path=str(self.root))
        self.client.create_integration(
            kind="openai_compatible",
            id="reviewer_demo",
            role="reviewer",
            base_url="local://deterministic",
            model="deterministic-reviewer",
        )
        self.client.create_integration(
            kind="local_command",
            id="quota_command",
            role="specialist",
            executable="powershell",
            args=["-NoProfile", "-Command", "Write-Output quota"],
            cwd=str(self.root),
            weekly_budget=0,
        )

        chat = self.client.create_chat("routing")
        chat_id = chat["chat"]["id"]
        self.assertIn("Workspace set to workspace_demo", self.client.post_message(chat_id, "/workspace workspace_demo")["assistant_message"]["content"])
        self.assertIn("Default agent set to @specialist", self.client.post_message(chat_id, "/agent @specialist")["assistant_message"]["content"])
        proposed = self.client.post_message(chat_id, "inspect the workspace")
        self.assertIn("Specialist handoff proposed: hnd_001", proposed["assistant_message"]["content"])
        self.assertIn("No pending approvals", self.client.post_message(chat_id, "/approve")["assistant_message"]["content"])

        reviewer = self.client.post_message(chat_id, "@reviewer status")
        self.assertEqual(reviewer["assistant_message"]["actor"], "@reviewer")
        self.assertIn("harness", reviewer["assistant_message"]["content"])

        limited = self.client.create_handoff(workspace_id="workspace_demo", target="quota_command", task="budget check")
        with self.assertRaises(HttpError) as raised:
            self.client.schedule(limited["id"])
        self.assertEqual(raised.exception.status, 403)
        self.assertIn("budget exhausted", str(raised.exception.body))

    def test_run_artifacts_and_sse_resume(self) -> None:
        chat = self.client.create_chat("artifacts")
        chat_id = chat["chat"]["id"]
        self.client.post_message(chat_id, "/brief daemon spine")
        self.client.post_message(chat_id, '/handoff local "echo hello with this briefing"')
        self.client.post_message(chat_id, "/schedule hnd_001")
        run = self.client.get_run("run_001")
        kinds = {artifact["kind"] for artifact in run["artifacts"]}
        for kind in {"briefing_json", "packet_json", "proof_json", "stdout", "stderr", "final", "request", "events", "files_changed"}:
            self.assertIn(kind, kinds)
        final_artifact = next(item for item in run["artifacts"] if item["kind"] == "final")
        final = self.client.artifact(final_artifact["id"])
        self.assertEqual(final["content"].strip(), "hello")

        first_event_seq = run["events"][0]["seq"]
        resumed = self._read_stream(last_event_id=first_event_seq)
        self.assertNotIn(f"id: {first_event_seq}\n", resumed)
        self.assertIn("event: run.started", resumed)

    def test_external_specialist_adapter_requires_approval_and_receives_handoff_prompt(self) -> None:
        self.client.create_integration(
            kind="codex_go",
            id="codex_go_test",
            role="specialist",
            executable=sys.executable,
            args=[
                "-c",
                "import sys; prompt=sys.argv[-1]; print('adapter-saw=' + prompt.splitlines()[0]); print('task-present=' + str('adapter task' in prompt))",
            ],
            cwd=str(self.root),
            prompt_mode="append_arg",
            approval_required=True,
            timeout_sec=30,
        )
        chat = self.client.create_chat("approved specialist")
        chat_id = chat["chat"]["id"]
        self.client.post_message(chat_id, "/brief adapter task")
        handoff_reply = self.client.post_message(chat_id, '/handoff codex_go_test "adapter task"')
        self.assertIn("Created handoff hnd_001", handoff_reply["assistant_message"]["content"])

        schedule = self.client.schedule("hnd_001")
        self.assertEqual(schedule["kind"], "approval_required")
        self.assertEqual(schedule["approval"]["id"], "apv_001")
        self.assertEqual(self.client.approvals(status="pending")["approvals"][0]["id"], "apv_001")

        approved = self.client.approve("apv_001")
        self.assertEqual(approved["approval"]["status"], "approved")
        self.assertEqual(approved["run"]["status"], "completed")
        run = self.client.get_run(approved["run"]["id"])
        stdout = "\n".join(event["payload"]["line"] for event in run["events"] if event["event_type"] == "agent.stdout")
        self.assertIn("adapter-saw=# HANDOFF hnd_001", stdout)
        self.assertIn("task-present=True", stdout)
        artifact_kinds = {artifact["kind"] for artifact in run["artifacts"]}
        self.assertIn("prompt", artifact_kinds)
        stream = self._read_stream()
        self.assertIn("event: approval.requested", stream)
        self.assertIn("event: approval.approved", stream)

    def test_child_env_is_isolated_with_allowlist_and_secret_refs(self) -> None:
        os.environ["ALEXANDRIA_RANDOM_SHOULD_NOT_LEAK"] = "leaked"
        os.environ["ALEXANDRIA_ALLOWED_CHILD"] = "allowed"
        os.environ["ALEXANDRIA_SECRET_SOURCE"] = "secret-value"
        script = (
            "import json, os; "
            "print(json.dumps({"
            "'random': os.environ.get('ALEXANDRIA_RANDOM_SHOULD_NOT_LEAK'), "
            "'allowed': os.environ.get('ALEXANDRIA_ALLOWED_CHILD'), "
            "'secret': os.environ.get('CHILD_SECRET'), "
            "'task': os.environ.get('ALEXANDRIA_TASK')"
            "}, sort_keys=True))"
        )
        self.client.create_integration(
            kind="local_command",
            id="env_probe",
            role="specialist",
            executable=sys.executable,
            args=["-c", script],
            cwd=str(self.root),
            env_allowlist=["ALEXANDRIA_ALLOWED_CHILD"],
            secret_env_refs={"CHILD_SECRET": "env:ALEXANDRIA_SECRET_SOURCE"},
            timeout_sec=10,
        )
        handoff = self.client.create_handoff(target="env_probe", task="env isolation task")
        run = self.client.schedule(handoff["id"])
        self.assertEqual(run["status"], "completed")
        events = self.client.get_run(run["id"])["events"]
        stdout = "\n".join(event["payload"]["line"] for event in events if event["event_type"] == "agent.stdout")
        seen = json.loads(stdout)
        self.assertIsNone(seen["random"])
        self.assertEqual(seen["allowed"], "allowed")
        self.assertEqual(seen["secret"], "secret-value")
        self.assertEqual(seen["task"], "env isolation task")

    def test_async_run_live_sse_stop_and_timeout(self) -> None:
        live_script = (
            "import time; "
            "[(print(f'tick {i}', flush=True), time.sleep(0.2)) for i in range(50)]"
        )
        self.client.create_integration(
            kind="local_command",
            id="async_sleep",
            role="specialist",
            executable=sys.executable,
            args=["-c", live_script],
            cwd=str(self.root),
            async_run=True,
            timeout_sec=20,
        )
        handoff = self.client.create_handoff(target="async_sleep", task="live stop")
        last_seq = self.app.conn.execute("SELECT COALESCE(MAX(seq), 0) AS seq FROM events").fetchone()["seq"]
        live_events: list[dict] = []
        live_ready = threading.Event()

        def read_live() -> None:
            for event in self.client.stream_events(after=last_seq, timeout=10):
                live_events.append(event)
                if event.get("event_type") == "agent.stdout":
                    live_ready.set()
                    return

        reader = threading.Thread(target=read_live, daemon=True)
        reader.start()
        started_at = time.monotonic()
        run = self.client.schedule(handoff["id"])
        elapsed = time.monotonic() - started_at
        self.assertLess(elapsed, 1.0)
        self.assertEqual(run["status"], "running")
        self.assertTrue(live_ready.wait(timeout=5), live_events)
        self.assertTrue(any(event.get("event_type") == "agent.stdout" for event in live_events))
        stopped = self.client.stop_run(run["id"])
        self.assertEqual(stopped["run"]["status"], "stopped")
        self.assertFalse(process_alive(stopped["run"]["pid"]))

        timeout_script = "import time; print('before sleep', flush=True); time.sleep(5)"
        self.client.create_integration(
            kind="local_command",
            id="async_timeout",
            role="specialist",
            executable=sys.executable,
            args=["-c", timeout_script],
            cwd=str(self.root),
            async_run=True,
            timeout_sec=1,
        )
        timeout_handoff = self.client.create_handoff(target="async_timeout", task="timeout")
        timeout_run = self.client.schedule(timeout_handoff["id"])
        self.assertEqual(timeout_run["status"], "running")
        final = self._wait_for_run_status(timeout_run["id"], {"failed"})
        self.assertEqual(final["run"]["failure_reason"], "timeout")
        stderr = "\n".join(event["payload"]["line"] for event in final["events"] if event["event_type"] == "agent.stderr")
        self.assertIn("process timed out", stderr)

        self.client.create_integration(
            kind="local_command",
            id="watch_local",
            role="specialist",
            executable=sys.executable,
            args=["-c", "print('watch ok', flush=True)"],
            cwd=str(self.root),
            async_run=True,
            timeout_sec=10,
        )
        watch_handoff = self.client.create_handoff(target="watch_local", task="watch")
        watch_run = self.client.schedule(watch_handoff["id"])
        self._wait_for_run_status(watch_run["id"], {"completed"})
        cli = subprocess.run(
            [sys.executable, "-m", "alexandria_harness", "run", "watch", watch_run["id"]],
            cwd=self.root,
            env=self._cli_env(),
            text=True,
            capture_output=True,
            timeout=20,
        )
        self.assertEqual(cli.returncode, 0, cli.stderr)
        self.assertIn("watch ok", cli.stdout)
        self.assertIn(f"run {watch_run['id']} completed", cli.stdout)

    def test_integration_doctor_reports_missing_executable_and_smoke_records_run(self) -> None:
        self.client.create_integration(
            kind="codex_go",
            id="missing_codex_go",
            role="specialist",
            executable="definitely-not-installed-alexandria-tool",
            args=["--version"],
            cwd=str(self.root),
            approval_required=True,
        )
        missing = self.client.doctor_integration("missing_codex_go")
        self.assertFalse(missing["ok"])
        self.assertIn("missing executable", missing["diagnosis"])
        self.assertEqual(missing["prompt_delivery_mode"], "stdin")

        self.client.create_integration(
            kind="local_command",
            id="doctor_local",
            role="specialist",
            executable=sys.executable,
            args=["-c", "import sys; prompt=sys.argv[-1]; print('doctor saw ' + prompt.splitlines()[0])"],
            cwd=str(self.root),
            prompt_mode="append_arg",
        )
        smoke = self.client.doctor_integration("doctor_local", run_smoke=True)
        self.assertTrue(smoke["ok"], smoke)
        self.assertEqual(smoke["smoke"]["status"], "completed")
        run = self.client.get_run(smoke["smoke"]["run_id"])
        stdout = "\n".join(event["payload"]["line"] for event in run["events"] if event["event_type"] == "agent.stdout")
        self.assertIn("doctor saw # HANDOFF", stdout)
        cli = subprocess.run(
            [sys.executable, "-m", "alexandria_harness", "integration", "doctor", "doctor_local"],
            cwd=self.root,
            env=self._cli_env(),
            text=True,
            capture_output=True,
            timeout=20,
        )
        self.assertEqual(cli.returncode, 0, cli.stderr)
        self.assertIn("doctor_local: ok", cli.stdout)
        self.assertIn("prompt: append_arg", cli.stdout)

    def test_daemon_start_recovers_interrupted_running_runs(self) -> None:
        now = utc_now()
        self.app.conn.execute(
            """
            INSERT INTO runs(
              id, workspace_id, handoff_id, integration_id, task, briefing_id, packet_id,
              route_id, cwd, status, effective_tier, capability_snapshot_json, pid,
              recovery_policy, created_at, started_at
            ) VALUES ('run_stale', 'workspace_default', NULL, 'local_command', 'stale task', NULL, NULL,
              NULL, ?, 'running', 'dev_agent', ?, 999999, 'mark_failed', ?, ?)
            """,
            (str(self.root), compact_json({}), now, now),
        )
        self.app.conn.commit()
        recovered = HarnessApp(self.paths)
        try:
            run = dict(recovered.conn.execute("SELECT * FROM runs WHERE id = 'run_stale'").fetchone())
            self.assertEqual(run["status"], "failed")
            self.assertEqual(run["failure_reason"], "daemon_restarted")
            event_types = {
                row["event_type"]
                for row in recovered.conn.execute("SELECT event_type FROM events WHERE run_id = 'run_stale'").fetchall()
            }
            self.assertIn("run.recovered_failed", event_types)
        finally:
            recovered.conn.close()

    def _cli_env(self) -> dict[str, str]:
        env = os.environ.copy()
        env["PYTHONPATH"] = f"{self.root / 'src'};{env.get('PYTHONPATH', '')}"
        env["ALEXANDRIA_DAEMON_URL"] = self.base_url
        env["ALEXANDRIA_HARNESS_DATA"] = str(self.data)
        env["ALEXANDRIA_CORE_URL"] = "fixture://local"
        return env

    def _read_stream(self, last_event_id: int | None = None, query: str = "once=1") -> str:
        request = urllib.request.Request(f"{self.base_url}/api/events/stream?{query}")
        if last_event_id is not None:
            request.add_header("Last-Event-ID", str(last_event_id))
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.read().decode("utf-8")

    def _wait_for_run_status(self, run_id: str, statuses: set[str], timeout: float = 8.0) -> dict:
        deadline = time.monotonic() + timeout
        last = None
        while time.monotonic() < deadline:
            last = self.client.get_run(run_id)
            if last["run"]["status"] in statuses:
                return last
            time.sleep(0.1)
        self.fail(f"run {run_id} did not reach {statuses}; last={last}")


class FakeOpenAIHandler(BaseHTTPRequestHandler):
    last_body: dict | None = None
    last_authorization: str | None = None

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return

    def do_GET(self) -> None:
        if self.path == "/v1/models":
            self._send_json({"data": [{"id": "fake-custom-model"}]})
            return
        self.send_error(404)

    def do_POST(self) -> None:
        if self.path != "/v1/chat/completions":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length") or "0")
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        FakeOpenAIHandler.last_body = body
        FakeOpenAIHandler.last_authorization = self.headers.get("Authorization")
        last_user = ""
        for message in reversed(body.get("messages", [])):
            if message.get("role") == "user":
                last_user = message.get("content", "")
                break
        self._send_json({"choices": [{"message": {"content": f"custom micro says: {last_user}"}}]})

    def _send_json(self, body: dict) -> None:
        payload = json.dumps(body).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


class FakeOpenAIServer:
    def __init__(self) -> None:
        FakeOpenAIHandler.last_body = None
        FakeOpenAIHandler.last_authorization = None
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeOpenAIHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

    @property
    def last_body(self) -> dict:
        return FakeOpenAIHandler.last_body or {}

    @property
    def last_authorization(self) -> str | None:
        return FakeOpenAIHandler.last_authorization

    def start(self) -> None:
        self.thread.start()

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)


class FakeResponsesHandler(BaseHTTPRequestHandler):
    last_body: dict | None = None

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return

    def do_POST(self) -> None:
        if self.path != "/v1/responses":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length") or "0")
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        FakeResponsesHandler.last_body = body
        payload = {
            "output": [
                {
                    "type": "message",
                    "role": "assistant",
                    "content": [{"type": "output_text", "text": "responses micro saw context"}],
                }
            ]
        }
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class FakeResponsesServer:
    def __init__(self) -> None:
        FakeResponsesHandler.last_body = None
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeResponsesHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

    @property
    def last_body(self) -> dict:
        return FakeResponsesHandler.last_body or {}

    def start(self) -> None:
        self.thread.start()

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)


class FakeToolResponsesHandler(BaseHTTPRequestHandler):
    bodies: list[dict] = []

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return

    def do_POST(self) -> None:
        if self.path != "/v1/responses":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length") or "0")
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        FakeToolResponsesHandler.bodies.append(body)
        if "Alexandria tool alexandria_search_memories returned" not in body.get("input", ""):
            payload = {
                "output": [
                    {
                        "type": "function_call",
                        "name": "alexandria_search_memories",
                        "call_id": "call_001",
                        "arguments": json.dumps({"query": "daemon spine", "limit": 2, "include_text": False}),
                    }
                ]
            }
        else:
            payload = {
                "output": [
                    {
                        "type": "message",
                        "role": "assistant",
                        "content": [{"type": "output_text", "text": "tool result first_memory_id=mem_001"}],
                    }
                ]
            }
        self._send_json(payload)

    def _send_json(self, body: dict) -> None:
        raw = json.dumps(body).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class FakeToolResponsesServer:
    def __init__(self) -> None:
        FakeToolResponsesHandler.bodies = []
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeToolResponsesHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

    @property
    def bodies(self) -> list[dict]:
        return FakeToolResponsesHandler.bodies

    def start(self) -> None:
        self.thread.start()

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)


if __name__ == "__main__":
    unittest.main()
