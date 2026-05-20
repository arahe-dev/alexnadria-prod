from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

from alexandria_harness.client import HarnessClient
from alexandria_harness.config import HarnessPaths
from alexandria_harness.server import HarnessApp, make_handler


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

        briefing_reply = self.client.post_message(chat_id, "/brief daemon spine")
        self.assertIn("Created briefing brf_001", briefing_reply["assistant_message"]["content"])

        handoff_reply = self.client.post_message(chat_id, '/handoff local "echo hello with this briefing"')
        self.assertIn("Created handoff hnd_001", handoff_reply["assistant_message"]["content"])

        schedule_reply = self.client.post_message(chat_id, "/schedule hnd_001")
        self.assertIn("Run run_001", schedule_reply["assistant_message"]["content"])
        self.assertIn("completed", schedule_reply["assistant_message"]["content"])

        run = self.client.get_run("run_001")
        self.assertEqual(run["run"]["status"], "completed")
        stdout_events = [event for event in run["events"] if event["event_type"] == "agent.stdout"]
        self.assertTrue(any(event["payload"]["line"] == "hello" for event in stdout_events))

        resumed = self.client.get_chat(chat_id)
        self.assertEqual(resumed["briefings"][0]["id"], "brf_001")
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
        self.assertIn("brf_001", resumed.stdout)
        self.assertIn("hnd_001", resumed.stdout)
        self.assertIn("run_001:completed", resumed.stdout)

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

    def _cli_env(self) -> dict[str, str]:
        env = os.environ.copy()
        env["PYTHONPATH"] = f"{self.root / 'src'};{env.get('PYTHONPATH', '')}"
        env["ALEXANDRIA_DAEMON_URL"] = self.base_url
        env["ALEXANDRIA_HARNESS_DATA"] = str(self.data)
        env["ALEXANDRIA_CORE_URL"] = "fixture://local"
        return env

    def _read_stream(self) -> str:
        import urllib.request

        with urllib.request.urlopen(f"{self.base_url}/api/events/stream", timeout=5) as response:
            return response.read().decode("utf-8")


if __name__ == "__main__":
    unittest.main()
