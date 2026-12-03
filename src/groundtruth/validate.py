"""Automated QA gate behind `bench validate` and the /validate skill.

Three layers of checks:
1. Pipeline integrity: snapshot hashes match the manifest, exports match the warehouse,
   data is fresh.
2. Independent recomputation: headline benchmark numbers are recomputed straight from
   the raw CSV with separate SQL and compared with the dbt mart.
3. Claim registry: every analysis in analyses/*.md declares its numeric claims in YAML
   front matter (`claims:`). Each claim's SQL is re-run and compared with the number
   written in the text. A published number that drifts from the data fails the gate.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import duckdb
import yaml

from groundtruth.paths import ANALYSES_DIR, MARTS_DIR, REPORTS_DIR, ROOT
from groundtruth.warehouse import EXPORTED_MARTS, connect

MAX_STALENESS_MONTHS = 4
RATE_TOLERANCE = 1e-9


@dataclass
class Result:
    check: str
    passed: bool
    detail: str


def check_snapshot_hashes() -> list[Result]:
    manifest = json.loads((ROOT / "data/raw/manifest.json").read_text(encoding="utf-8"))
    results = []
    for name, rec in manifest.items():
        path = ROOT / rec["snapshot"]
        if not path.exists():
            results.append(Result(f"snapshot hash: {name}", False, "file missing"))
            continue
        digest = hashlib.sha256(gzip.decompress(path.read_bytes())).hexdigest()
        results.append(
            Result(
                f"snapshot hash: {name}",
                digest == rec["sha256"],
                f"sha256 {digest[:12]}... vs manifest {rec['sha256'][:12]}...",
            )
        )
    return results


def check_freshness(con: duckdb.DuckDBPyConnection, today: date | None = None) -> Result:
    today = today or date.today()
    latest = con.execute("select max(month_start) from marts.dim_month").fetchone()[0]
    months_old = (today.year - latest.year) * 12 + today.month - latest.month
    return Result(
        "data freshness",
        months_old <= MAX_STALENESS_MONTHS,
        f"latest month {latest:%b %Y} ({months_old} months before today)",
    )


def check_exports(con: duckdb.DuckDBPyConnection) -> list[Result]:
    results = []
    for name in EXPORTED_MARTS:
        path = MARTS_DIR / f"{name}.parquet"
        if not path.exists():
            results.append(Result(f"export: {name}", False, "parquet missing; run bench export"))
            continue
        wh = con.execute(f"select count(*) from marts.{name}").fetchone()[0]
        pq = con.execute(f"select count(*) from read_parquet('{path.as_posix()}')").fetchone()[0]
        results.append(Result(f"export: {name}", wh == pq, f"warehouse {wh:,} vs parquet {pq:,}"))
    return results


def check_independent_recompute(con: duckdb.DuckDBPyConnection) -> Result:
    """Recompute annual on-time arrival rate per airline from the raw file, bypassing dbt."""
    raw = (ROOT / "data/raw/bitre_otp.csv.gz").as_posix()
    mapping = (ROOT / "dbt/seeds/airline_map.csv").as_posix()
    sql = f"""
        with raw as (
            select r.*, m.airline as canonical
            from read_csv('{raw}', header=true) r
            join read_csv('{mapping}', header=true) m on trim(r.Airline) = m.airline_raw
            where r.Route <> 'All Ports-All Ports'
        ),
        recomputed as (
            select canonical as airline, Year as calendar_year,
                   sum(least(Arrivals_On_Time, Sectors_Flown))::double
                       / nullif(sum(Sectors_Flown), 0) as rate
            from raw group by all
        )
        select count(*) as compared,
               count(*) filter (where abs(r.rate - m.on_time_arrival_rate) > {RATE_TOLERANCE})
                   as mismatched
        from recomputed r
        join marts.mart_airline_benchmark_annual m using (airline, calendar_year)
    """
    compared, mismatched = con.execute(sql).fetchone()
    return Result(
        "independent recompute (raw CSV vs mart)",
        mismatched == 0 and compared > 0,
        f"{compared} airline-years compared, {mismatched} mismatched",
    )


FRONT_MATTER = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)


def load_claims(path: Path) -> list[dict]:
    match = FRONT_MATTER.match(path.read_text(encoding="utf-8"))
    if not match:
        return []
    meta = yaml.safe_load(match.group(1)) or {}
    return meta.get("claims", [])


def check_claims(con: duckdb.DuckDBPyConnection) -> list[Result]:
    results = []
    for path in sorted(ANALYSES_DIR.glob("*.md")):
        for claim in load_claims(path):
            label = f"claim {path.stem}:{claim['id']}"
            try:
                actual = con.execute(claim["sql"]).fetchone()[0]
            except duckdb.Error as exc:
                results.append(Result(label, False, f"SQL error: {exc}"))
                continue
            expected = claim["expected"]
            tol = claim.get("tolerance", 0)
            if isinstance(expected, (int, float)) and actual is not None:
                ok = abs(float(actual) - float(expected)) <= tol
            else:
                ok = str(actual) == str(expected)
            results.append(Result(label, ok, f"expected {expected}, got {actual}"))
    return results


def run(write_report: bool = True) -> list[Result]:
    results = check_snapshot_hashes()
    with connect() as con:
        results.append(check_freshness(con))
        results += check_exports(con)
        results.append(check_independent_recompute(con))
        results += check_claims(con)
    if write_report:
        write_markdown(results)
    return results


def write_markdown(results: list[Result]) -> Path:
    passed = sum(r.passed for r in results)
    status = "PASS" if passed == len(results) else "FAIL"
    lines = [
        "# Validation report",
        "",
        f"**Status: {status}** ({passed}/{len(results)} checks passed) on {date.today():%Y-%m-%d}.",
        "",
        "Generated by `uv run bench validate`. The qualitative half of QA (method, framing,",
        "caveats) is done by the `qa-auditor` subagent through the `/validate` skill.",
        "",
        "| Check | Result | Detail |",
        "|---|---|---|",
    ]
    lines += [f"| {r.check} | {'PASS' if r.passed else 'FAIL'} | {r.detail} |" for r in results]
    REPORTS_DIR.mkdir(exist_ok=True)
    out = REPORTS_DIR / "validation_report.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out
