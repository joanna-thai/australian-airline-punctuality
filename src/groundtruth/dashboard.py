"""Build dashboards/benchmark.html: a single-file interactive dashboard with filters.

The page embeds compact, additive aggregates (counts, not rates) so every metric,
including the route-mix-adjusted ranking, is recomputed correctly in the browser for
whatever period and airline selection the viewer picks.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from groundtruth import theme
from groundtruth.paths import DASHBOARDS_DIR
from groundtruth.warehouse import query

TEMPLATE_DIR = Path(__file__).parent / "templates"


def _columns(df) -> dict:
    """Column-oriented JSON (much smaller than records)."""
    out = {}
    for col in df.columns:
        series = df[col]
        if str(series.dtype).startswith("datetime"):
            out[col] = series.dt.strftime("%Y-%m").tolist()
        elif series.dtype.kind == "f":
            out[col] = [None if v != v else round(float(v), 3) for v in series]
        else:
            out[col] = series.tolist()
    return out


def collect_data() -> dict:
    monthly = query("""
        select airline, month_start, sectors_scheduled, sectors_flown, cancellations,
               arrivals_on_time, departures_on_time,
               coalesce(contested_sectors_flown, 0) as contested_flown,
               coalesce(contested_arrivals_on_time, 0) as contested_on_time,
               coalesce(expected_arrivals_on_time, 0) as expected_on_time
        from marts.mart_airline_benchmark_monthly
        order by month_start, airline
    """)
    routes = query("""
        select r.route_name as route, r.distance_km, f.airline, year(f.month_start) as year,
               sum(f.sectors_scheduled)::int as scheduled, sum(f.sectors_flown)::int as flown,
               sum(f.cancellations)::int as cancelled, sum(f.arrivals_on_time)::int as on_time
        from marts.fct_route_month f
        join marts.dim_route r using (route_name)
        group by all
        having sum(f.sectors_scheduled) > 0
        order by route, airline, year
    """)
    share = query("""
        select month_start, airline_group, any_value(group_share) as share
        from marts.mart_market_share_monthly group by all order by month_start, airline_group
    """)
    as_of = query("select max(month_start) from marts.dim_month").iloc[0, 0]
    return {
        "monthly": _columns(monthly),
        "routes": _columns(routes),
        "share": _columns(share),
        "asOf": f"{as_of:%B %Y}",
        "builtOn": f"{date.today():%d %b %Y}",
        "airlineOrder": theme.AIRLINE_ORDER,
        "airlineColors": theme.AIRLINE_COLORS,
        "airlineColorsDark": theme.AIRLINE_COLORS_DARK,
        "groupOrder": theme.GROUP_ORDER,
        "groupColors": theme.GROUP_COLORS,
        "shortNames": theme.SHORT_NAMES,
    }


def build(output: Path | None = None) -> Path:
    env = Environment(loader=FileSystemLoader(TEMPLATE_DIR), autoescape=select_autoescape())
    html = env.get_template("dashboard.html.j2").render(
        data_json=json.dumps(collect_data(), separators=(",", ":"))
    )
    output = output or DASHBOARDS_DIR / "benchmark.html"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html, encoding="utf-8")
    return output
