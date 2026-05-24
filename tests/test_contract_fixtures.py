from __future__ import annotations

import json
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

from alexandria_harness.client import HarnessClient
from alexandria_harness.config import HarnessPaths
from alexandria_harness.server import HarnessApp, make_handler


ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "contracts"


EXAMPLES = {
    "command.v1.schema.json": "command.example.json",
    "chat.view.v1.schema.json": "chat.view.example.json",
    "briefing.assessment.v1.schema.json": "briefing.assessment.example.json",
    "feedback.request.v1.schema.json": "feedback.request.example.json",
    "event.v1.schema.json": "event.example.json",
}


class ContractValidationError(AssertionError):
    pass


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_minimal(instance, schema: dict, path: str = "$") -> None:
    """Small JSON-schema subset validator for repo fixtures.

    The project has no runtime jsonschema dependency. This validates the subset used by
    the pre-frontend draft schemas: required, type, enum, properties, arrays, anyOf,
    minimum/maximum, and additionalProperties=false.
    """
    if "anyOf" in schema:
        errors = []
        for option in schema["anyOf"]:
            merged = {**schema, **option}
            merged.pop("anyOf", None)
            try:
                validate_minimal(instance, merged, path)
                break
            except ContractValidationError as exc:
                errors.append(str(exc))
        else:
            raise ContractValidationError(f"{path}: did not satisfy anyOf: {errors}")

    expected_type = schema.get("type")
    if expected_type is not None:
        expected = expected_type if isinstance(expected_type, list) else [expected_type]
        if not any(type_matches(instance, item) for item in expected):
            raise ContractValidationError(f"{path}: expected type {expected}, got {type(instance).__name__}")

    if "enum" in schema and instance not in schema["enum"]:
        raise ContractValidationError(f"{path}: expected one of {schema['enum']}, got {instance!r}")

    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            raise ContractValidationError(f"{path}: expected >= {schema['minimum']}")
        if "maximum" in schema and instance > schema["maximum"]:
            raise ContractValidationError(f"{path}: expected <= {schema['maximum']}")

    if isinstance(instance, dict):
        for key in schema.get("required", []):
            if key not in instance:
                raise ContractValidationError(f"{path}: missing required key {key}")
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            extra = set(instance) - set(properties)
            if extra:
                raise ContractValidationError(f"{path}: unexpected keys {sorted(extra)}")
        for key, subschema in properties.items():
            if key not in instance or "$ref" in subschema:
                continue
            validate_minimal(instance[key], subschema, f"{path}.{key}")

    if isinstance(instance, list) and "items" in schema and "$ref" not in schema["items"]:
        for index, item in enumerate(instance):
            validate_minimal(item, schema["items"], f"{path}[{index}]")


def type_matches(value, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "null":
        return value is None
    return True


class ContractFixtureCase(unittest.TestCase):
    def test_static_examples_validate_against_draft_schemas(self) -> None:
        for schema_name, example_name in EXAMPLES.items():
            with self.subTest(schema=schema_name, example=example_name):
                schema = load_json(CONTRACTS / "jsonschema" / schema_name)
                example = load_json(CONTRACTS / "examples" / example_name)
                validate_minimal(example, schema)

    def test_launcher_secret_audit_passes(self) -> None:
        import subprocess
        import sys

        result = subprocess.run(
            [sys.executable, "scripts/audit_launcher_secrets.py"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("launcher secret audit: ok", result.stdout)

    def test_live_python_surfaces_match_contract_shapes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            paths = HarnessPaths(
                root=ROOT,
                data_dir=Path(tmp) / "data",
                db_path=Path(tmp) / "data" / "harness.sqlite3",
                config_path=Path(tmp) / "data" / "config.json",
                pid_path=Path(tmp) / "data" / "daemon.pid",
                log_dir=Path(tmp) / "data" / "logs",
                artifacts_dir=Path(tmp) / "data" / "artifacts",
            )
            old_core = __import__("os").environ.get("ALEXANDRIA_CORE_URL")
            __import__("os").environ["ALEXANDRIA_CORE_URL"] = "fixture://local"
            app = HarnessApp(paths)
            server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(app))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                client = HarnessClient(f"http://127.0.0.1:{server.server_port}")
                chat = client.create_chat("contract live")
                chat_id = chat["chat"]["id"]
                client.post_message(chat_id, "/mode brief")
                briefing = client.compile_briefing(task="contract live", quality=0.3)
                assessment = client.assess_briefing(briefing_id=briefing["id"])
                feedback = {"briefing_id": briefing["id"], "rating": "wrong", "quality": 0.3}
                view = client.get_chat_view(chat_id)
                commands = client.commands(chat_id)["commands"]

                validate_minimal(view, load_json(CONTRACTS / "jsonschema" / "chat.view.v1.schema.json"))
                validate_minimal(commands[0], load_json(CONTRACTS / "jsonschema" / "command.v1.schema.json"))
                validate_minimal(assessment, load_json(CONTRACTS / "jsonschema" / "briefing.assessment.v1.schema.json"))
                validate_minimal(feedback, load_json(CONTRACTS / "jsonschema" / "feedback.request.v1.schema.json"))
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)
                app.conn.close()
                if old_core is None:
                    __import__("os").environ.pop("ALEXANDRIA_CORE_URL", None)
                else:
                    __import__("os").environ["ALEXANDRIA_CORE_URL"] = old_core


if __name__ == "__main__":
    unittest.main()
