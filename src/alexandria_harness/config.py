from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from .util import read_json, write_json


DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8795
DEFAULT_CORE_URL = "http://127.0.0.1:8767"


@dataclass(frozen=True)
class HarnessPaths:
    root: Path
    data_dir: Path
    db_path: Path
    config_path: Path
    pid_path: Path
    log_dir: Path
    artifacts_dir: Path


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def paths_from_env() -> HarnessPaths:
    root = Path(os.environ.get("ALEXANDRIA_ROOT", project_root())).resolve()
    data_dir = Path(os.environ.get("ALEXANDRIA_HARNESS_DATA", root / "data")).resolve()
    return HarnessPaths(
        root=root,
        data_dir=data_dir,
        db_path=data_dir / "harness.sqlite3",
        config_path=data_dir / "config.json",
        pid_path=data_dir / "daemon.pid",
        log_dir=data_dir / "logs",
        artifacts_dir=data_dir / "artifacts",
    )


def daemon_host() -> str:
    return os.environ.get("ALEXANDRIA_DAEMON_HOST", DEFAULT_HOST)


def daemon_port() -> int:
    return int(os.environ.get("ALEXANDRIA_DAEMON_PORT", str(DEFAULT_PORT)))


def daemon_url() -> str:
    explicit = os.environ.get("ALEXANDRIA_DAEMON_URL")
    if explicit:
        return explicit.rstrip("/")
    return f"http://{daemon_host()}:{daemon_port()}"


def core_url() -> str:
    return os.environ.get("ALEXANDRIA_CORE_URL", DEFAULT_CORE_URL).rstrip("/")


def ensure_dirs(paths: HarnessPaths) -> None:
    paths.data_dir.mkdir(parents=True, exist_ok=True)
    paths.log_dir.mkdir(parents=True, exist_ok=True)
    paths.artifacts_dir.mkdir(parents=True, exist_ok=True)


def load_state(paths: HarnessPaths) -> dict:
    return read_json(
        paths.config_path,
        {
            "active_chat_id": None,
            "default_workspace_id": "workspace_default",
            "default_micro_integration_id": "micro_default",
            "default_specialist_integration_id": "local_command",
            "core_base_url": core_url(),
        },
    )


def save_state(paths: HarnessPaths, state: dict) -> None:
    write_json(paths.config_path, state)
