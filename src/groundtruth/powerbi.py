"""Generate the Power BI Project (PBIP) from code: `bench powerbi`.

* Semantic model in TMDL. Table columns are read from the exported Parquet marts, so the
  model can never drift from the dbt contract.
* DAX measures mirror docs/metrics.md: sum counts, then DIVIDE. Never average rates.
* Report pages in PBIR (the documented, git-friendly JSON report format), validated
  against Microsoft's published JSON schemas at build time (see tests/test_powerbi.py).

Power BI Desktop is Windows-only. Open powerbi/GroundTruth.pbip, set the DataFolder
parameter to the absolute path of data/marts, then Refresh.
"""

from __future__ import annotations

import json
import shutil
import uuid
from dataclasses import dataclass, field
from pathlib import Path

import duckdb

from groundtruth import theme
from groundtruth.paths import MARTS_DIR, ROOT

PBI_DIR = ROOT / "powerbi"
NAME = "GroundTruth"
MODEL_DIR = PBI_DIR / f"{NAME}.SemanticModel"
REPORT_DIR = PBI_DIR / f"{NAME}.Report"
NS = uuid.UUID("6f1c2f0e-3b7a-4d38-9a51-0d6c7e8f9a10")  # deterministic lineage tags
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric"

TABLES = {
    "dim_airline": "Canonical airlines with group and business model.",
    "dim_month": "Calendar months with Australian financial year and industry era.",
    "dim_route": "Directional BITRE routes with distance band.",
    "mart_airline_benchmark_monthly": (
        "Airline x month benchmark on competitive routes (additive counts)."
    ),
    "fct_route_month": "Airline x route x month on competitive routes with peer benchmark.",
    "mart_market_share_monthly": "Airline x month share of flights flown (whole networks).",
}

RELATIONSHIPS = [
    ("mart_airline_benchmark_monthly", "airline", "dim_airline", "airline"),
    ("mart_airline_benchmark_monthly", "month_start", "dim_month", "month_start"),
    ("fct_route_month", "airline", "dim_airline", "airline"),
    ("fct_route_month", "month_start", "dim_month", "month_start"),
    ("fct_route_month", "route_name", "dim_route", "route_name"),
    ("mart_market_share_monthly", "airline", "dim_airline", "airline"),
    ("mart_market_share_monthly", "month_start", "dim_month", "month_start"),
]

# Columns that are additive counts (summarised by sum); everything else is not summarised.
SUM_COLUMNS = {
    "sectors_scheduled",
    "sectors_flown",
    "cancellations",
    "departures_on_time",
    "departures_delayed",
    "arrivals_on_time",
    "arrivals_delayed",
    "arrivals_unclassified",
    "contested_sectors_flown",
    "contested_arrivals_on_time",
    "expected_arrivals_on_time",
    "peer_sectors_flown",
    "peer_arrivals_on_time",
}

B = "mart_airline_benchmark_monthly"
R = "fct_route_month"
S = "mart_market_share_monthly"


@dataclass
class Measure:
    name: str
    table: str
    expression: str
    fmt: str
    folder: str
    description: str = ""


MEASURES = [
    Measure("Sectors Flown", B, f"SUM('{B}'[sectors_flown])", "#,0", "Volume"),
    Measure("Sectors Scheduled", B, f"SUM('{B}'[sectors_scheduled])", "#,0", "Volume"),
    Measure("Cancellations", B, f"SUM('{B}'[cancellations])", "#,0", "Volume"),
    Measure("Arrivals On Time", B, f"SUM('{B}'[arrivals_on_time])", "#,0", "Volume"),
    Measure(
        "On-time Arrival %",
        B,
        "DIVIDE([Arrivals On Time], [Sectors Flown])",
        "0.0%",
        "Punctuality",
        "Arrivals within 15 minutes of schedule / sectors flown.",
    ),
    Measure(
        "On-time Departure %",
        B,
        f"DIVIDE(SUM('{B}'[departures_on_time]), [Sectors Flown])",
        "0.0%",
        "Punctuality",
    ),
    Measure(
        "Cancellation %",
        B,
        "DIVIDE([Cancellations], [Sectors Scheduled])",
        "0.00%",
        "Reliability",
        "Cancellations / sectors scheduled.",
    ),
    Measure(
        "Industry On-time %",
        B,
        "CALCULATE([On-time Arrival %], REMOVEFILTERS('dim_airline'))",
        "0.0%",
        "Punctuality",
    ),
    Measure(
        "Gap vs Industry (pts)",
        B,
        "[On-time Arrival %] - [Industry On-time %]",
        "+0.0%;-0.0%;0.0%",
        "Punctuality",
    ),
    Measure(
        "Mix-adjusted Gap (pts)",
        B,
        f"DIVIDE(SUM('{B}'[contested_arrivals_on_time]) - SUM('{B}'[expected_arrivals_on_time]), "
        f"SUM('{B}'[contested_sectors_flown]))",
        "+0.0%;-0.0%;0.0%",
        "Punctuality",
        "On-time rate on shared routes minus what other airlines achieved on the same routes"
        " and months.",
    ),
    Measure(
        "Rival-adjusted Gap (pts)",
        B,
        f"DIVIDE(SUM('{B}'[rival_contested_arrivals_on_time]) - "
        f"SUM('{B}'[expected_arrivals_on_time_vs_rivals]), "
        f"SUM('{B}'[rival_contested_sectors_flown]))",
        "+0.0%;-0.0%;0.0%",
        "Punctuality",
        "Like Mix-adjusted Gap, but benchmarked only against airlines outside the same"
        " corporate group (sensitivity check).",
    ),
    Measure(
        "Is Rankable",
        B,
        f"[Sectors Flown] >= 100 * DISTINCTCOUNT('{B}'[month_start])",
        "TRUE/FALSE",
        "Ranking",
        "At least 100 sectors flown per month on average.",
    ),
    Measure(
        "Rank (Raw)",
        B,
        "IF(ISINSCOPE('dim_airline'[airline]) && [Is Rankable], "
        "RANKX(FILTER(ALLSELECTED('dim_airline'[airline]), [Is Rankable]), "
        "[On-time Arrival %], , DESC, DENSE))",
        "0",
        "Ranking",
    ),
    Measure(
        "Rank (Mix-adjusted)",
        B,
        "IF(ISINSCOPE('dim_airline'[airline]) && [Is Rankable], "
        "RANKX(FILTER(ALLSELECTED('dim_airline'[airline]), [Is Rankable]), "
        "[Mix-adjusted Gap (pts)], , DESC, DENSE))",
        "0",
        "Ranking",
    ),
    Measure(
        "Rank Change",
        B,
        "[Rank (Raw)] - [Rank (Mix-adjusted)]",
        "+0;-0;0",
        "Ranking",
        "Positive = the airline moves up once route mix is accounted for.",
    ),
    Measure(
        "Route On-time %",
        R,
        f"DIVIDE(SUM('{R}'[arrivals_on_time]), SUM('{R}'[sectors_flown]))",
        "0.0%",
        "Routes",
    ),
    Measure(
        "Route Cancellation %",
        R,
        f"DIVIDE(SUM('{R}'[cancellations]), SUM('{R}'[sectors_scheduled]))",
        "0.00%",
        "Routes",
    ),
    Measure("Route Flights", R, f"SUM('{R}'[sectors_flown])", "#,0", "Routes"),
    Measure(
        "Flight Share %",
        S,
        f"DIVIDE(SUM('{S}'[sectors_flown]), "
        f"CALCULATE(SUM('{S}'[sectors_flown]), REMOVEFILTERS('dim_airline')))",
        "0.0%",
        "Market share",
        "Share of flights flown by BITRE-reporting airlines.",
    ),
]


# ---------------------------------------------------------------- TMDL (semantic model)


def _tag(*parts: str) -> str:
    return str(uuid.uuid5(NS, "/".join(parts)))


def _q(name: str) -> str:
    """Quote a TMDL object name when needed."""
    return name if name.replace("_", "").isalnum() else "'" + name.replace("'", "''") + "'"


TYPE_MAP = {
    "VARCHAR": "string",
    "BIGINT": "int64",
    "INTEGER": "int64",
    "DOUBLE": "double",
    "DATE": "dateTime",
    "BOOLEAN": "boolean",
}


def parquet_columns(table: str) -> list[tuple[str, str]]:
    path = (MARTS_DIR / f"{table}.parquet").as_posix()
    rows = duckdb.sql(f"describe select * from read_parquet('{path}')").fetchall()
    return [(name, TYPE_MAP[dtype]) for name, dtype, *_ in rows]


def table_tmdl(table: str, description: str) -> str:
    lines = [f"/// {description}", f"table {_q(table)}", f"\tlineageTag: {_tag(table)}", ""]
    for m in (m for m in MEASURES if m.table == table):
        if m.description:
            lines.append(f"\t/// {m.description}")
        lines += [
            f"\tmeasure {_q(m.name)} = {m.expression}",
            f"\t\tformatString: {m.fmt}",
            f"\t\tdisplayFolder: {m.folder}",
            f"\t\tlineageTag: {_tag(table, 'measure', m.name)}",
            "",
        ]
    for col, dtype in parquet_columns(table):
        summarize = "sum" if col in SUM_COLUMNS else "none"
        lines += [f"\tcolumn {_q(col)}", f"\t\tdataType: {dtype}"]
        if dtype == "dateTime":
            lines.append("\t\tformatString: mmm yyyy")
        elif col.endswith(("_rate", "_share", "_gap", "_ci_low", "_ci_high")):
            lines.append("\t\tformatString: 0.0%")
        elif dtype == "int64" and summarize == "sum":
            lines.append("\t\tformatString: #,0")
        if table == "dim_month" and col == "month_label":
            lines.append("\t\tsortByColumn: month_start")
        if col in SUM_COLUMNS:
            lines.append("\t\tisHidden")
        lines += [
            f"\t\tlineageTag: {_tag(table, col)}",
            f"\t\tsummarizeBy: {summarize}",
            f"\t\tsourceColumn: {col}",
            "",
        ]
    lines += [
        f"\tpartition {_q(table)} = m",
        "\t\tmode: import",
        "\t\tsource =",
        "\t\t\t\tlet",
        f'\t\t\t\t    Source = Parquet.Document(File.Contents(DataFolder & "\\{table}.parquet"))',
        "\t\t\t\tin",
        "\t\t\t\t    Source",
        "",
    ]
    return "\n".join(lines)


def write_semantic_model() -> None:
    d = MODEL_DIR / "definition"
    (d / "tables").mkdir(parents=True, exist_ok=True)
    _json(
        MODEL_DIR / "definition.pbism",
        {
            "$schema": f"{SCHEMA}/item/semanticModel/definitionProperties/1.0.0/schema.json",
            "version": "4.0",
            "settings": {},
        },
    )
    _platform(MODEL_DIR, "SemanticModel")
    (d / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1600\n", encoding="utf-8")
    model = [
        "model Model",
        "\tculture: en-AU",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tsourceQueryCulture: en-AU",
        "\tdataAccessOptions",
        "\t\tlegacyRedirects",
        "\t\treturnErrorValuesAsNull",
        "",
        "\tannotation __PBI_TimeIntelligenceEnabled = 0",
        "",
        *[f"ref table {_q(t)}" for t in TABLES],
        "",
    ]
    (d / "model.tmdl").write_text("\n".join(model), encoding="utf-8")
    (d / "expressions.tmdl").write_text(
        "/// Absolute path to the repository's data/marts folder (run `uv run bench export`).\n"
        'expression DataFolder = "C:\\GroundTruth\\data\\marts" meta [IsParameterQuery=true, '
        'Type="Text", IsParameterQueryRequired=true]\n'
        f"\tlineageTag: {_tag('DataFolder')}\n\n"
        "\tannotation PBI_ResultType = Text\n",
        encoding="utf-8",
    )
    rels = []
    for f_t, f_c, t_t, t_c in RELATIONSHIPS:
        rels += [
            f"relationship {_tag('rel', f_t, f_c, t_t)}",
            f"\tfromColumn: {_q(f_t)}.{_q(f_c)}",
            f"\ttoColumn: {_q(t_t)}.{_q(t_c)}",
            "",
        ]
    (d / "relationships.tmdl").write_text("\n".join(rels), encoding="utf-8")
    for table, desc in TABLES.items():
        (d / "tables" / f"{table}.tmdl").write_text(table_tmdl(table, desc), encoding="utf-8")


# ---------------------------------------------------------------- PBIR (report)


@dataclass
class Visual:
    name: str
    visual_type: str
    x: int
    y: int
    w: int
    h: int
    roles: dict[str, list[tuple[str, str, str]]] = field(
        default_factory=dict
    )  # role -> (kind, table, field)
    title: str = ""


def _field(kind: str, table: str, name: str) -> dict:
    key = "Measure" if kind == "m" else "Column"
    return {key: {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}}


def visual_json(v: Visual, z: int) -> dict:
    query_state = {
        role: {
            "projections": [
                {
                    "field": _field(kind, table, name),
                    "queryRef": f"{table}.{name}",
                    "nativeQueryRef": name,
                }
                for kind, table, name in fields
            ]
        }
        for role, fields in v.roles.items()
    }
    visual = {
        "visualType": v.visual_type,
        "query": {"queryState": query_state},
        "drillFilterOtherVisuals": True,
    }
    if v.title:
        visual["visualContainerObjects"] = {
            "title": [
                {
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "text": {"expr": {"Literal": {"Value": f"'{v.title}'"}}},
                    }
                }
            ]
        }
    return {
        "$schema": f"{SCHEMA}/item/report/definition/visualContainer/2.0.0/schema.json",
        "name": v.name,
        "position": {"x": v.x, "y": v.y, "z": z, "width": v.w, "height": v.h, "tabOrder": z},
        "visual": visual,
    }


AIR = ("c", "dim_airline", "airline")
YEAR = ("c", "dim_month", "calendar_year")
PAGES = {
    "leaderboard": (
        "Leaderboard",
        [
            Visual("year_slicer", "slicer", 24, 24, 260, 120, {"Values": [YEAR]}, "Calendar year"),
            Visual(
                "kpi_otp",
                "card",
                304,
                24,
                300,
                120,
                {"Values": [("m", B, "Industry On-time %")]},
                "Industry on-time arrivals",
            ),
            Visual(
                "kpi_cx",
                "card",
                624,
                24,
                300,
                120,
                {"Values": [("m", B, "Cancellation %")]},
                "Cancellation rate",
            ),
            Visual(
                "kpi_flights",
                "card",
                944,
                24,
                312,
                120,
                {"Values": [("m", B, "Sectors Flown")]},
                "Flights flown",
            ),
            Visual(
                "leader_table",
                "tableEx",
                24,
                164,
                1232,
                532,
                {
                    "Values": [
                        AIR,
                        ("m", B, "Sectors Flown"),
                        ("m", B, "On-time Arrival %"),
                        ("m", B, "Rank (Raw)"),
                        ("m", B, "Mix-adjusted Gap (pts)"),
                        ("m", B, "Rival-adjusted Gap (pts)"),
                        ("m", B, "Rank (Mix-adjusted)"),
                        ("m", B, "Rank Change"),
                        ("m", B, "Cancellation %"),
                    ]
                },
                "Raw vs mix-adjusted punctuality ranking",
            ),
        ],
    ),
    "trends": (
        "Trends",
        [
            Visual("airline_slicer", "slicer", 24, 24, 260, 672, {"Values": [AIR]}, "Airline"),
            Visual(
                "otp_trend",
                "lineChart",
                304,
                24,
                952,
                330,
                {
                    "Category": [("c", "dim_month", "month_start")],
                    "Y": [("m", B, "On-time Arrival %")],
                    "Series": [AIR],
                },
                "On-time arrival rate by month",
            ),
            Visual(
                "share_area",
                "stackedAreaChart",
                304,
                366,
                952,
                330,
                {
                    "Category": [("c", "dim_month", "month_start")],
                    "Y": [("m", S, "Flight Share %")],
                    "Series": [("c", "dim_airline", "airline_group")],
                },
                "Share of flights by airline group",
            ),
        ],
    ),
    "routes": (
        "Routes",
        [
            Visual(
                "route_slicer",
                "slicer",
                24,
                24,
                360,
                672,
                {"Values": [("c", "dim_route", "route_name")]},
                "Route",
            ),
            Visual(
                "route_bars",
                "clusteredBarChart",
                404,
                24,
                852,
                400,
                {"Category": [AIR], "Y": [("m", R, "Route On-time %")]},
                "On-time arrivals on selected route",
            ),
            Visual(
                "route_table",
                "tableEx",
                404,
                444,
                852,
                252,
                {
                    "Values": [
                        AIR,
                        ("m", R, "Route Flights"),
                        ("m", R, "Route On-time %"),
                        ("m", R, "Route Cancellation %"),
                    ]
                },
                "Route detail",
            ),
        ],
    ),
}

THEME = {
    "name": "Ground Truth",
    "dataColors": theme.SLOTS,
    "foreground": theme.INK,
    "background": "#FFFFFF",
    "tableAccent": theme.SLOTS[0],
    "textClasses": {"title": {"fontFace": "Segoe UI Semibold", "color": theme.INK}},
}


def write_report() -> None:
    d = REPORT_DIR / "definition"
    d.mkdir(parents=True, exist_ok=True)
    _platform(REPORT_DIR, "Report")
    _json(
        REPORT_DIR / "definition.pbir",
        {
            "$schema": f"{SCHEMA}/item/report/definitionProperties/2.0.0/schema.json",
            "version": "4.0",
            "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}},
        },
    )
    _json(
        d / "version.json",
        {
            "$schema": f"{SCHEMA}/item/report/definition/versionMetadata/1.0.0/schema.json",
            "version": "2.0.0",
        },
    )
    res = REPORT_DIR / "StaticResources" / "RegisteredResources"
    res.mkdir(parents=True, exist_ok=True)
    _json(res / "GroundTruthTheme.json", THEME)
    _json(
        d / "report.json",
        {
            "$schema": f"{SCHEMA}/item/report/definition/report/2.0.0/schema.json",
            "themeCollection": {
                "customTheme": {
                    "name": "GroundTruthTheme.json",
                    "reportVersionAtImport": "5.59",
                    "type": "RegisteredResources",
                }
            },
            "resourcePackages": [
                {
                    "name": "RegisteredResources",
                    "type": "RegisteredResources",
                    "items": [
                        {
                            "name": "GroundTruthTheme.json",
                            "path": "GroundTruthTheme.json",
                            "type": "CustomTheme",
                        }
                    ],
                }
            ],
            "settings": {
                "useStylableVisualContainerHeader": True,
                "exportDataMode": "AllowSummarized",
            },
        },
    )
    _json(
        d / "pages" / "pages.json",
        {
            "$schema": f"{SCHEMA}/item/report/definition/pagesMetadata/1.0.0/schema.json",
            "pageOrder": list(PAGES),
            "activePageName": next(iter(PAGES)),
        },
    )
    for page, (display, visuals) in PAGES.items():
        _json(
            d / "pages" / page / "page.json",
            {
                "$schema": f"{SCHEMA}/item/report/definition/page/2.0.0/schema.json",
                "name": page,
                "displayName": display,
                "displayOption": "FitToPage",
                "height": 720,
                "width": 1280,
            },
        )
        for z, v in enumerate(visuals):
            _json(d / "pages" / page / "visuals" / v.name / "visual.json", visual_json(v, z))


# ---------------------------------------------------------------- helpers & entry point


def _json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def _platform(folder: Path, kind: str) -> None:
    _json(
        folder / ".platform",
        {
            "$schema": f"{SCHEMA}/gitIntegration/platformProperties/2.0.0/schema.json",
            "metadata": {"type": kind, "displayName": NAME},
            "config": {"version": "2.0", "logicalId": _tag("platform", kind)},
        },
    )


def build() -> list[Path]:
    missing = [t for t in TABLES if not (MARTS_DIR / f"{t}.parquet").exists()]
    if missing:
        raise FileNotFoundError(f"Missing marts {missing}; run `uv run bench export` first.")
    for folder in (MODEL_DIR, REPORT_DIR):
        if folder.exists():
            shutil.rmtree(folder)
    write_semantic_model()
    write_report()
    _json(
        PBI_DIR / f"{NAME}.pbip",
        {
            "$schema": f"{SCHEMA}/pbip/pbipProperties/1.0.0/schema.json",
            "version": "1.0",
            "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
            "settings": {"enableAutoRecovery": True},
        },
    )
    return sorted(p for p in PBI_DIR.rglob("*") if p.is_file())
