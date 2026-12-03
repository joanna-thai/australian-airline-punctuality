"""Single source of truth for filesystem locations.

Every path is resolved from the repository root, so commands behave the same on
macOS, Linux, Windows and inside the dev container, regardless of the caller's cwd.
"""

from __future__ import annotations

import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def _load_dotenv() -> None:
    """Load KEY=VALUE pairs from .env without overriding the real environment."""
    env_file = ROOT / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()

CONFIG_DIR = ROOT / "config"
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
MARTS_DIR = DATA_DIR / "marts"
DBT_DIR = ROOT / "dbt"
REPORTS_DIR = ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
DASHBOARDS_DIR = ROOT / "dashboards"
ANALYSES_DIR = ROOT / "analyses"

WAREHOUSE_PATH = ROOT / os.environ.get("GT_WAREHOUSE_PATH", "data/warehouse/ground_truth.duckdb")
HTTP_TIMEOUT = float(os.environ.get("GT_HTTP_TIMEOUT", "120"))


def load_sources() -> dict:
    """Return the `sources` mapping from config/sources.yaml."""
    with (CONFIG_DIR / "sources.yaml").open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)["sources"]
