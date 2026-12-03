"""SessionStart hook: tell the agent whether this checkout is ready, and how to fix it.

Stdout is added to the session context. Stdlib only, so it works before `uv sync`.
"""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR", Path(__file__).resolve().parents[2]))

problems = []
if shutil.which("uv") is None:
    problems.append("uv is not installed")
if not (ROOT / ".venv").exists():
    problems.append("the Python environment is not installed (.venv missing)")
if not (ROOT / "data/warehouse/ground_truth.duckdb").exists():
    problems.append("the DuckDB warehouse has not been built")

if problems:
    print(
        "Ground Truth environment is NOT ready: " + "; ".join(problems) + ". "
        "Run the /onboard skill (or `uv sync && uv run bench setup`) before analysis work."
    )
else:
    latest = "unknown"
    manifest = ROOT / "data/raw/manifest.json"
    if manifest.exists():
        latest = (
            json.loads(manifest.read_text(encoding="utf-8"))
            .get("bitre_otp", {})
            .get("downloaded_at", latest)
        )
    print(
        f"Ground Truth environment ready. BITRE snapshot downloaded {latest}. "
        "Read AGENTS.md; use /analyze, /explore-data, /write-query, /create-viz, "
        "/build-dashboard, /validate, /refresh-data, /monthly-brief."
    )
