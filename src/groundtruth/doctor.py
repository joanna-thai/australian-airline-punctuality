"""Environment health checks used by `bench doctor` and the /onboard skill.

Every check returns (ok, detail, fix). Nothing here installs software: it only reports,
so it is safe to run anywhere, any number of times.
"""

from __future__ import annotations

import importlib
import platform
import shutil
import sys
from dataclasses import dataclass

from groundtruth.paths import MARTS_DIR, ROOT, WAREHOUSE_PATH, load_sources


@dataclass
class Check:
    name: str
    ok: bool
    detail: str
    fix: str = ""
    required: bool = True


def _python() -> Check:
    ok = (3, 11) <= sys.version_info[:2] < (3, 13)
    return Check(
        "Python 3.11-3.12",
        ok,
        platform.python_version(),
        "Run `uv sync` (uv reads .python-version and installs Python 3.12).",
    )


def _tool(name: str, fix: str, required: bool = True) -> Check:
    path = shutil.which(name)
    return Check(f"`{name}` on PATH", path is not None, path or "not found", fix, required)


def _package(module: str) -> Check:
    try:
        mod = importlib.import_module(module)
        return Check(f"package {module}", True, getattr(mod, "__version__", "installed"))
    except ImportError:
        return Check(f"package {module}", False, "missing", "Run `uv sync`.")


def _snapshots() -> list[Check]:
    checks = []
    for name, cfg in load_sources().items():
        path = ROOT / cfg["snapshot"]
        checks.append(
            Check(
                f"snapshot {name}",
                path.exists(),
                cfg["snapshot"],
                "Run `uv run bench ingest` (needs internet) or `git pull`.",
            )
        )
    return checks


def _warehouse() -> Check:
    return Check(
        "warehouse built",
        WAREHOUSE_PATH.exists(),
        str(WAREHOUSE_PATH.relative_to(ROOT)),
        "Run `uv run bench build`.",
        required=False,
    )


def _marts() -> Check:
    files = list(MARTS_DIR.glob("*.parquet")) if MARTS_DIR.exists() else []
    return Check(
        "marts exported",
        bool(files),
        f"{len(files)} parquet files",
        "Run `uv run bench export`.",
        required=False,
    )


def _powerbi() -> Check:
    is_windows = platform.system() == "Windows"
    detail = (
        "Windows: open powerbi/GroundTruth.pbip in Power BI Desktop"
        if is_windows
        else f"{platform.system()}: Power BI Desktop is Windows-only; "
        "use dashboards/benchmark.html or a Windows VM"
    )
    return Check("Power BI Desktop path", is_windows, detail, required=False)


def run_checks() -> list[Check]:
    return [
        _python(),
        _tool("git", "Install git: https://git-scm.com/downloads"),
        _tool("uv", "Install uv: https://docs.astral.sh/uv/getting-started/installation/"),
        _package("duckdb"),
        _package("dbt"),
        _package("plotly"),
        *_snapshots(),
        _warehouse(),
        _marts(),
        _powerbi(),
    ]


def is_healthy(checks: list[Check]) -> bool:
    return all(c.ok for c in checks if c.required)
