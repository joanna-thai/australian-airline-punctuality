"""Build the DuckDB warehouse with dbt and export marts to Parquet."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import duckdb

from groundtruth.paths import DBT_DIR, MARTS_DIR, WAREHOUSE_PATH

# Marts exported for Power BI, the HTML dashboard and ad-hoc analysis.
EXPORTED_MARTS = [
    "dim_airline",
    "dim_port",
    "dim_route",
    "dim_month",
    "fct_route_month",
    "fct_airline_network_month",
    "mart_airline_benchmark_monthly",
    "mart_airline_benchmark_annual",
    "mart_market_share_monthly",
    "mart_route_competition_monthly",
]


def _dbt_executable() -> str:
    """The dbt CLI installed in this venv (bin/dbt on macOS/Linux, Scripts/dbt.exe on Windows)."""
    found = shutil.which("dbt", path=str(Path(sys.executable).parent)) or shutil.which("dbt")
    if not found:
        raise FileNotFoundError("dbt not found. Run `uv sync`.")
    return found


def run_dbt(args: list[str]) -> bool:
    """Run a dbt command in a subprocess from the dbt/ directory. Returns True on success.

    A subprocess (not dbtRunner) guarantees dbt releases its DuckDB file lock before
    the export step opens the warehouse.
    """
    WAREHOUSE_PATH.parent.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "GT_DBT_WAREHOUSE": str(WAREHOUSE_PATH)}
    cmd = [_dbt_executable(), *args, "--profiles-dir", str(DBT_DIR)]
    return subprocess.run(cmd, cwd=DBT_DIR, env=env, check=False).returncode == 0


def build(select: str | None = None) -> bool:
    args = ["build"]
    if select:
        args += ["--select", select]
    return run_dbt(args)


def connect(read_only: bool = True) -> duckdb.DuckDBPyConnection:
    if not WAREHOUSE_PATH.exists():
        raise FileNotFoundError(
            f"Warehouse not found at {WAREHOUSE_PATH}. Run `uv run bench build` first."
        )
    return duckdb.connect(str(WAREHOUSE_PATH), read_only=read_only)


def export_marts() -> list[Path]:
    """Write every exported mart to data/marts/<name>.parquet."""
    MARTS_DIR.mkdir(parents=True, exist_ok=True)
    written = []
    with connect() as con:
        for name in EXPORTED_MARTS:
            target = MARTS_DIR / f"{name}.parquet"
            con.execute(
                f"copy (select * from marts.{name}) to '{target.as_posix()}' "
                "(format parquet, compression zstd)"
            )
            written.append(target)
    return written


def query(sql: str):
    """Run read-only SQL against the warehouse and return a pandas DataFrame."""
    with connect() as con:
        return con.execute(sql).df()
