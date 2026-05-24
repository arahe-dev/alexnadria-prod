from __future__ import annotations

import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PATHS = [
    ROOT / "alexandria.cmd",
    ROOT / "alexandria.ps1",
    ROOT / "apps" / "tui" / "alexandria-tui.cmd",
    ROOT / "apps" / "tui" / "alexandria-tui.ps1",
]
SECRET_NAME = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD)", re.IGNORECASE)
CMD_SET = re.compile(r"^\s*set\s+\"?([^=\"]+)=(.*)\"?\s*$", re.IGNORECASE)
PS_ENV_SET = re.compile(r"^\s*\$env:([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+?)\s*$", re.IGNORECASE)
SAFE_VALUE_MARKERS = ("%", "$env:", "if not defined", "<", "${")


def main(argv: list[str] | None = None) -> int:
    paths = [Path(arg) for arg in (argv if argv is not None else sys.argv[1:])] or DEFAULT_PATHS
    findings: list[str] = []
    for path in paths:
        full_path = path if path.is_absolute() else ROOT / path
        if not full_path.exists() or not full_path.is_file():
            continue
        for line_no, line in enumerate(full_path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            finding = inspect_line(line)
            if finding:
                findings.append(f"{full_path.relative_to(ROOT)}:{line_no}: {finding}")
    if findings:
        print("Potential hardcoded launcher secret assignments found:", file=sys.stderr)
        for finding in findings:
            print(f"- {finding}", file=sys.stderr)
        return 1
    print("launcher secret audit: ok")
    return 0


def inspect_line(line: str) -> str | None:
    stripped = line.strip()
    if not stripped or stripped.startswith(("::", "#", "REM ", "rem ")):
        return None
    match = CMD_SET.match(stripped)
    if match:
        name = match.group(1).strip().strip('"')
        value = match.group(2).strip().strip('"')
        if SECRET_NAME.search(name) and looks_literal(value):
            return f"{name}=<redacted literal>"
        return None
    match = PS_ENV_SET.match(stripped)
    if match:
        name = match.group(1)
        value = match.group(2).strip().strip('"').strip("'")
        if SECRET_NAME.search(name) and looks_literal(value):
            return f"{name}=<redacted literal>"
    return None


def looks_literal(value: str) -> bool:
    if not value:
        return False
    lowered = value.lower()
    if lowered in {"none", "null", "changeme", "placeholder"}:
        return False
    return not any(marker.lower() in lowered for marker in SAFE_VALUE_MARKERS)


if __name__ == "__main__":
    raise SystemExit(main())
