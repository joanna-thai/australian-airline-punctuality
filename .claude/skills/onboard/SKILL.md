---
name: onboard
description: Set up Ground Truth on any machine (macOS, Linux, Windows, dev container) from a fresh clone, verify it end to end, and explain what to do next. Use when the user says onboard, set up, install, get started, first run, or when `bench doctor` fails or the SessionStart hook says the environment is not ready.
---

# /onboard: portable first-run setup

Goal: from a fresh clone to a validated dashboard in a few minutes, on any OS, without
touching anything outside this repository. Safe to re-run (idempotent).

## Step 1: Detect the platform
Run `uname -s 2>/dev/null || ver` (or read the session environment) and note OS and shell.
On Windows prefer PowerShell commands below; Git Bash also works.

## Step 2: Check the only two prerequisites: git and uv
```bash
git --version
uv --version
```
If `uv` is missing, show the user the official one-liner for their OS and **ask before
running it** (it installs software outside the repo):
- macOS / Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh`
- Windows (PowerShell): `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
- Alternative: `pipx install uv` or `brew install uv`.
Python is NOT a prerequisite: uv reads `.python-version` and fetches Python 3.12 itself.

## Step 3: Install the project environment
```bash
uv sync
```
This creates `.venv/` with DuckDB, dbt-duckdb, Plotly, matplotlib, pytest, ruff and
sqlfluff. No system DuckDB, no database server, no API keys.

## Step 4: Health check
```bash
uv run bench doctor
```
Every `MISSING` row prints its fix. `TODO` rows (warehouse, marts, Power BI) are expected
on a fresh clone and are resolved by the next step.

## Step 5: Build everything from the committed snapshot (offline)
```bash
uv run bench setup
```
This runs doctor, then ingest (offline) -> dbt build (85 tests) -> Parquet export ->
charts -> dashboard -> validation gate. Expect `Pipeline complete` and all validation checks PASS.

## Step 6: Prove it works
```bash
uv run pytest
uv run bench sql "select calendar_year, airline, round(on_time_arrival_rate*100,1) as otp_pct, rank_raw, rank_mix_adjusted from marts.mart_airline_benchmark_annual where calendar_year = 2025 and is_rankable order by rank_mix_adjusted"
```

## Step 7: Optional extras (ask the user)
- **Fresh data** (needs internet): `uv run bench all --refresh`.
- **Git hooks**: `uv run pre-commit install`.
- **Power BI** (Windows only): open `powerbi/GroundTruth.pbip` in Power BI Desktop, set the
  `DataFolder` parameter to the absolute path of `data/marts`, then Refresh.
  On macOS/Linux use `dashboards/benchmark.html` instead, or a Windows VM.
- **Zero-install**: open the repo in GitHub Codespaces / VS Code Dev Containers
  (`.devcontainer/` runs `uv sync && uv run bench setup` automatically).

## Step 8: Report
Summarise in a short table: OS, uv version, Python version, doctor result, dbt test
counts, validation result, and where to look next (`dashboards/benchmark.html`,
`reports/figures/`, `AGENTS.md`). Suggest a first command: `/analyze who was most
punctual on Sydney-Melbourne in 2025?`

## Troubleshooting
| Symptom | Fix |
|---|---|
| `uv: command not found` after install | Open a new terminal (PATH refresh) or `source $HOME/.local/bin/env` |
| `Can't open a connection to same database file` | Another process holds `data/warehouse/ground_truth.duckdb`; close it (e.g. a notebook) and re-run |
| dbt `relationships` test fails after a refresh | A new airline or port label; follow `/refresh-data` step 3 |
| Corporate proxy blocks downloads | Use the committed snapshot: `uv run bench all` (offline is the default) |
| Windows path too long | `git config --system core.longpaths true` |
