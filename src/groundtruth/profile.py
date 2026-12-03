"""Deterministic dataset profiler behind `bench profile` and the /explore-data skill."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from groundtruth.paths import REPORTS_DIR
from groundtruth.warehouse import connect


def _fmt(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:,.4g}"
    text = str(value)
    return text if len(text) <= 40 else text[:37] + "..."


def profile_table(relation: str, top_n: int = 5) -> str:
    """Return a Markdown profile of `relation` (e.g. marts.fct_route_month)."""
    with connect() as con:
        n_rows = con.execute(f"select count(*) from {relation}").fetchone()[0]
        summary = con.execute(f"summarize {relation}").df()
        lines = [
            f"# Profile: `{relation}`",
            "",
            f"Generated {date.today():%Y-%m-%d} by `uv run bench profile {relation}`.",
            "",
            f"- Rows: **{n_rows:,}**",
            f"- Columns: **{len(summary)}**",
            "",
            "| Column | Type | Null % | Distinct (approx) | Min | Max | Mean |",
            "|---|---|---|---|---|---|---|",
        ]
        for row in summary.itertuples(index=False):
            lines.append(
                f"| {row.column_name} | {row.column_type} | {_fmt(row.null_percentage)} | "
                f"{_fmt(row.approx_unique)} | {_fmt(row.min)} | {_fmt(row.max)} | "
                f"{_fmt(row.avg)} |"
            )
        text_cols = summary.loc[summary.column_type == "VARCHAR", "column_name"].tolist()
        for col in text_cols:
            top = con.execute(
                f'select "{col}" as value, count(*) as n from {relation} '
                f"group by 1 order by n desc limit {top_n}"
            ).fetchall()
            lines += ["", f"**Top values: `{col}`**", ""]
            lines += [f"- {_fmt(v)}: {n:,}" for v, n in top]
    return "\n".join(lines) + "\n"


def write_profile(relation: str) -> Path:
    out_dir = REPORTS_DIR / "profiles"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{relation.replace('.', '__')}.md"
    out.write_text(profile_table(relation), encoding="utf-8")
    return out
