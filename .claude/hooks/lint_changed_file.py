"""PostToolUse hook: lint the file Claude just edited and feed problems back.

Python files: `ruff format` + `ruff check --fix`, then report what remains.
dbt model SQL: `sqlfluff lint`. Exit code 2 sends stderr back to Claude so it fixes
issues immediately. Stdlib only; skips quietly if the venv is not set up yet.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR", Path(__file__).resolve().parents[2]))


def run(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["uv", "run", "--no-sync", "--quiet", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    file_path = (payload.get("tool_input") or {}).get("file_path")
    if not file_path or not (ROOT / ".venv").exists():
        return 0
    path = Path(file_path)
    try:
        rel = path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return 0

    if rel.endswith(".py"):
        run(["ruff", "format", rel])
        result = run(["ruff", "check", "--fix", rel])
    elif rel.startswith("dbt/models/") and rel.endswith(".sql"):
        result = run(["sqlfluff", "lint", rel, "--disable-progress-bar"])
    else:
        return 0

    if result.returncode != 0:
        sys.stderr.write(
            f"Lint issues in {rel} (fix before continuing):\n"
            f"{result.stdout[-3000:]}{result.stderr[-1000:]}"
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
