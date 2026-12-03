"""PreToolUse hook: block hand edits to immutable raw snapshots (AGENTS.md rule 1)."""

from __future__ import annotations

import json
import sys


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    file_path = ((payload.get("tool_input") or {}).get("file_path") or "").replace("\\", "/")
    if "/data/raw/" in file_path or file_path.startswith("data/raw/"):
        sys.stderr.write(
            "Blocked: data/raw/ holds immutable source snapshots. Change data through "
            "`uv run bench ingest`, and fix data issues in dbt staging/intermediate models "
            "with a flag and a note in docs/data_quality.md.\n"
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
