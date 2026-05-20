from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def run(cmd: list[str], env: dict[str, str], input_text: str | None = None) -> str:
    result = subprocess.run(
        cmd,
        cwd=ROOT,
        env=env,
        input=input_text,
        text=True,
        capture_output=True,
        timeout=120,
    )
    if result.returncode != 0:
        raise SystemExit(f"command failed: {' '.join(cmd)}\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}")
    return result.stdout


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        env = os.environ.copy()
        env["PYTHONPATH"] = f"{ROOT / 'src'};{env.get('PYTHONPATH', '')}"
        env["ALEXANDRIA_ROOT"] = str(ROOT)
        env["ALEXANDRIA_HARNESS_DATA"] = str(Path(tmp) / "data")
        env["ALEXANDRIA_DAEMON_PORT"] = "8796"
        env["ALEXANDRIA_CORE_URL"] = "fixture://local"
        run([sys.executable, "-m", "alexandria_harness", "setup"], env)
        transcript = run(
            [sys.executable, "-m", "alexandria_harness"],
            env,
            "\n".join(
                [
                    "what should we build first?",
                    "/brief daemon spine",
                    '/handoff local "echo hello with this briefing"',
                    "/schedule hnd_001",
                    "/runs",
                    "/q",
                    "",
                ]
            ),
        )
        if "Created briefing brf_001" not in transcript:
            raise SystemExit(transcript)
        if "Created handoff hnd_001" not in transcript:
            raise SystemExit(transcript)
        if "Run run_001 started" not in transcript:
            raise SystemExit(transcript)
        resumed = run([sys.executable, "-m", "alexandria_harness", "--continue"], env)
        for expected in ("brf_001", "hnd_001", "run_001:completed"):
            if expected not in resumed:
                raise SystemExit(resumed)
        run([sys.executable, "-m", "alexandria_harness", "harness", "stop"], env)
        deadline = time.time() + 5
        while time.time() < deadline:
            try:
                urllib.request.urlopen("http://127.0.0.1:8796/health", timeout=0.5).read()
            except urllib.error.URLError:
                break
            time.sleep(0.2)
        time.sleep(0.5)
    print("minimum flow smoke passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
