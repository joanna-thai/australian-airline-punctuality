"""`bench`: the single, cross-platform task runner (no make/bash required).

Humans and agents use the same commands. Every skill in .claude/skills calls these.
"""

from __future__ import annotations

import sys
import time

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="Ground Truth: agentic airline benchmarking pipeline.",
)
console = Console()


def _step(label: str):
    console.print(f"[bold cyan]>[/] {label}")
    return time.perf_counter()


def _done(start: float, detail: str = "") -> None:
    console.print(f"  [green]done[/] in {time.perf_counter() - start:.1f}s {detail}")


@app.command()
def doctor() -> None:
    """Check the environment and report fixes. Safe to run any time; changes nothing."""
    from groundtruth.doctor import is_healthy, run_checks

    checks = run_checks()
    table = Table(title="Ground Truth environment check")
    for col in ("Check", "Status", "Detail", "Fix"):
        table.add_column(col)
    for c in checks:
        status = (
            "[green]OK[/]" if c.ok else ("[red]MISSING[/]" if c.required else "[yellow]TODO[/]")
        )
        table.add_row(c.name, status, c.detail, "" if c.ok else c.fix)
    console.print(table)
    if not is_healthy(checks):
        raise typer.Exit(code=1)


@app.command()
def ingest(
    offline: bool = typer.Option(False, help="Use committed snapshots; no network."),
) -> None:
    """Download BITRE + OurAirports into versioned snapshots under data/raw/."""
    from groundtruth import ingest as ingest_mod

    start = _step("Ingesting sources" + (" (offline)" if offline else ""))
    records = ingest_mod.run(offline=offline)
    for r in records:
        console.print(f"  {r.source}: {r.rows:,} rows, sha256 {r.sha256[:12]}...")
    _done(start)


@app.command()
def build(
    select: str = typer.Option(None, help="dbt selector, e.g. 'marts' or '+mart_x'."),
) -> None:
    """Run `dbt build` (seeds, models and all data tests)."""
    from groundtruth import warehouse

    start = _step("dbt build")
    if not warehouse.build(select):
        console.print("[red]dbt build failed. Read the log above; fix models/tests first.[/]")
        raise typer.Exit(code=1)
    _done(start)


@app.command()
def export() -> None:
    """Export marts to data/marts/*.parquet (consumed by Power BI and the dashboard)."""
    from groundtruth import warehouse

    start = _step("Exporting marts to Parquet")
    paths = warehouse.export_marts()
    _done(start, f"({len(paths)} files)")


@app.command()
def viz() -> None:
    """Render static charts to reports/figures/ (PNG + SVG)."""
    from groundtruth import viz as viz_mod

    start = _step("Rendering charts")
    paths = viz_mod.build_all()
    _done(start, f"({len(paths)} files)")


@app.command()
def dashboard() -> None:
    """Build the single-file interactive dashboard at dashboards/benchmark.html."""
    from groundtruth import dashboard as dash

    start = _step("Building HTML dashboard")
    path = dash.build()
    _done(start, f"-> {path.name} ({path.stat().st_size // 1024} KB)")


@app.command()
def powerbi() -> None:
    """Generate the Power BI project (TMDL model + PBIR report) under powerbi/."""
    from groundtruth import powerbi as pbi

    start = _step("Generating Power BI project")
    files = pbi.build()
    _done(start, f"({len(files)} files)")


@app.command()
def validate() -> None:
    """Run the automated QA gate and write reports/validation_report.md."""
    from groundtruth import validate as val

    start = _step("Validating")
    results = val.run()
    failed = [r for r in results if not r.passed]
    for r in results:
        mark = "[green]PASS[/]" if r.passed else "[red]FAIL[/]"
        console.print(f"  {mark} {r.check}: {r.detail}")
    _done(start, f"({len(results) - len(failed)}/{len(results)} passed)")
    if failed:
        raise typer.Exit(code=1)


@app.command()
def sql(
    statement: str = typer.Argument(..., help="Read-only SQL. Use '-' to read from stdin."),
    limit: int = typer.Option(50, help="Max rows to print."),
    explain: bool = typer.Option(False, help="Print EXPLAIN ANALYZE instead of results."),
) -> None:
    """Run read-only SQL against the warehouse (used by /analyze and /write-query)."""
    from groundtruth import warehouse

    if statement == "-":
        statement = sys.stdin.read()
    if explain:
        statement = f"explain analyze {statement}"
    import duckdb

    try:
        with warehouse.connect() as con:
            df = con.execute(statement).df()
    except duckdb.Error as exc:
        # One clean line: agents read this output and fix the SQL.
        console.print(f"[red]SQL error:[/] {type(exc).__name__}: {exc}", soft_wrap=True)
        raise typer.Exit(code=1) from None
    if explain:
        console.print(df.iloc[0, -1])
        return
    import pandas as pd

    with pd.option_context("display.max_columns", None, "display.width", 200):
        console.print(df.head(limit).to_string(index=False))
    if len(df) > limit:
        console.print(f"[dim]... {len(df) - limit:,} more rows[/]")


@app.command()
def profile(relation: str = typer.Argument(..., help="e.g. marts.fct_route_month")) -> None:
    """Profile a table's shape and quality; writes reports/profiles/<relation>.md."""
    from groundtruth.profile import write_profile

    path = write_profile(relation)
    console.print(path.read_text(encoding="utf-8"))
    console.print(f"[dim]Saved to {path}[/]")


@app.command(name="all")
def run_all(
    refresh: bool = typer.Option(False, help="Download fresh data first (needs internet)."),
) -> None:
    """End-to-end: ingest -> build -> export -> viz -> dashboard -> powerbi -> validate."""
    ingest(offline=not refresh)
    build(select=None)
    export()
    viz()
    dashboard()
    powerbi()
    validate()
    console.print("[bold green]Pipeline complete.[/] Open dashboards/benchmark.html")


@app.command()
def setup() -> None:
    """First-run setup from the committed snapshot (what /onboard runs after `uv sync`)."""
    doctor_ok = True
    try:
        doctor()
    except typer.Exit:
        doctor_ok = False
    if not doctor_ok:
        console.print("[yellow]Some required checks failed; fix them and re-run.[/]")
        raise typer.Exit(code=1)
    run_all(refresh=False)


if __name__ == "__main__":
    app()
