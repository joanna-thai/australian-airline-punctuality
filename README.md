# Australian Airline Punctuality Benchmark

**Ground Truth: who really runs Australia's most punctual airline?** An AI-agent-built analytics project
that benchmarks Australia's domestic airlines on 22 years of government punctuality data.
It runs from raw CSV to a validated Power BI model and interactive dashboard, and is
operated by a team of 11 specialist Claude Code subagents.

<a href="dashboards/benchmark.html">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="reports/figures/dashboard_dark.png">
    <img alt="Ground Truth interactive dashboard: KPI tiles, raw vs mix-adjusted leaderboard, rolling on-time trend, group market share and route explorer" src="reports/figures/dashboard_light.png">
  </picture>
</a>

<sub>The interactive dashboard (<code>dashboards/benchmark.html</code>): a single offline HTML
file with year, airline, metric and route filters and a light/dark theme. Every number is
recomputed in the browser from additive counts.</sub>

> **Headline finding:** compare each airline with *the other airlines on the same route in
> the same month* and the raw league table can point the wrong way. In 2025 QantasLink was
> level with Virgin Australia on raw punctuality (76.0%) but clearly worse than its peers on
> the same routes (-1.4 pts, 95% CI -2.5 to -0.3). Qantas was the only airline clearly ahead
> of its peers (+3.3 pts), and stays ahead when its sister airlines are removed from the
> benchmark, but its edge over Virgin Australia is not statistically clear. Across 22 years,
> the raw table misreads an airline with a statistically clear gap in 11 of 145 airline-years.
> ([analysis](analyses/2026-12-03_who_is_most_punctual.md))

---

## Quick start (any OS)

The only prerequisites are `git` and [`uv`](https://docs.astral.sh/uv/). uv installs Python 3.12 itself.

```bash
git clone https://github.com/joanna-thai/australian-airline-punctuality.git && cd australian-airline-punctuality
uv sync
uv run bench setup
```

Then open `dashboards/benchmark.html`. A fresh clone reaches a validated dashboard in
**27 seconds** (measured with a warm uv cache) and needs no API keys or database server.
It works offline, because the source data snapshot is committed.

In Claude Code, just type **`/onboard`**: the agent detects your OS, checks prerequisites,
builds and verifies everything, and explains what to do next. No local setup at all?
Open the repo in **GitHub Codespaces** (`.devcontainer/`).

## What the agents do

```text
You: /analyze who should I fly Sydney-Melbourne with if I can't be late?

Lead analyst ──► data-analyst-specialist   writes SQL: SYD→MEL Qantas 77.1% on time, Jetstar 76.8%…
             ├─► statistical-methods-reviewer  …a 0.3-point gap is noise; check cancellations
             ├─► aviation-domain-expert        …Qantas cancels most (5.44% vs Virgin 3.19%)
             ├─► qa-auditor (read-only)        rejects "Jetstar leads": all within 1.1 pts
             └─► result: on-time is a draw; the robust difference is cancellations
                 (Qantas higher than Virgin in 10 of 12 months). Every number re-checked
                 by `bench validate`.
```

| Skill | What it does |
|---|---|
| `/onboard` | Portable first-run setup and verification on macOS, Linux, Windows or a dev container |
| `/explore-data` | Profiles a dataset: grain, nulls, coverage gaps, BITRE identities, label hygiene |
| `/write-query` | Optimised DuckDB SQL following conventions, checked with EXPLAIN ANALYZE and sqlfluff |
| `/analyze` | Question -> SQL -> findings -> caveats, saved with machine-checked `claims:` |
| `/create-viz` | Publication-quality chart with a data-computed title and colour-blind-safe palette |
| `/build-dashboard` | Extends the single-file interactive HTML dashboard |
| `/validate` | Automated QA gate plus an independent read-only auditor |
| `/refresh-data` | Pulls the latest BITRE month and reports restated history and new labels |
| `/monthly-brief` | End-to-end orchestration of 6 agents into an executive brief |

**11 specialist subagents** (`.claude/agents/`), each with scoped tools and an output
contract: `aviation-domain-expert`, `data-ingestion-engineer`, `data-profiling-specialist`,
`analytics-engineer`, `sql-performance-specialist`, `data-analyst-specialist`,
`statistical-methods-reviewer`, `data-viz-designer`, `powerbi-developer`, `qa-auditor`,
`insights-writer`. Reviewers and the auditor are read-only, so the agent that wrote a piece
of work never approves it.

**Guard rails enforced by the harness, not by prompts**: a hook blocks edits to raw data,
a hook lints every edited `.py`/`.sql` file and feeds errors back to the agent, a
session-start hook detects an unready environment, and `bench validate` re-executes every
number published in `analyses/`.

## Findings

![2025: raw gap to industry vs like-for-like gap to peers, with 95% intervals](reports/figures/01_rank_shift_mix_adjusted.png)

| Question | Answer |
|---|---|
| [Most punctual airline?](analyses/2026-12-03_who_is_most_punctual.md) | No clear #1. 2025: Qantas is the only airline clearly ahead of its peers (+3.3 pts, 95% CI +1.5 to +5.0; +2.8 vs non-Qantas-Group rivals), but its edge over Virgin Australia is not clear. QantasLink ties Virgin raw but trails its peers. |
| [Sydney-Melbourne, if you can't be late?](analyses/2026-12-03_sydney_melbourne_reliability.md) | On-time is a draw (within 1.1 pts counting cancellations). The robust difference: Qantas cancels 5.44% vs Virgin 3.19%. |
| [Did Qantas/Virgin absorb Rex's exit?](analyses/2026-12-03_rex_exit_market_share.md) | Yes, mostly Qantas Group: trunk share 55.2% to 62.1% on flat total flights. On all reporters it looks flat, an artefact of new airlines reporting. |
| [October 2026 brief](reports/briefs/2026-10_monthly_brief.md) | Year-to-date on-time up to 78.4%. Qantas (+6.5 pts vs peers, +4.4 vs rivals only) and QantasLink improved; Jetstar and Rex slipped (changes of 2.6 to 5.1 standard errors). |

**The QA gate changed the answers.** The first draft of these analyses failed the independent
`qa-auditor` review: one conclusion was a reporting artefact, two rested on noise. The method
was extended (rival-only benchmark, month-clustered confidence intervals, explicit ties) and
the findings rewritten. The full record is in [docs/data_quality.md](docs/data_quality.md).

## Architecture

```text
BITRE CSV ─┐                         ┌─► data/marts/*.parquet ─► Power BI (TMDL + PBIR, generated)
OurAirports┴► bench ingest ─► data/raw (sha256 manifest) ─► dbt-duckdb ─┼─► reports/figures (PNG/SVG)
                                       staging → intermediate → marts   ├─► dashboards/benchmark.html
                                       89 tests, enforced contract      └─► analyses/*.md (claims)
                                                                                 │
                                         bench validate ◄─────────────────────────┘
                     (hashes · freshness · export parity · raw-CSV recompute · 50 claims)
```

Full diagrams: [docs/architecture.md](docs/architecture.md). Metric definitions:
[docs/metrics.md](docs/metrics.md). Decisions: [docs/decisions/](docs/decisions/).
Data issues found and handled: [docs/data_quality.md](docs/data_quality.md).

### The signature metric: mix-adjusted gap
For every route-month, an airline is compared with the **other** airlines on that route in
that month (leave-one-out, so a dominant carrier cannot be its own benchmark):

```
expected on-time = Σ airline flights × peer on-time rate     (per route-month)
mix-adjusted gap = (actual on-time − expected on-time) / contested flights
```

Because it is built from additive counts, it re-aggregates correctly for any period in
SQL, in DAX, and live in the browser dashboard. Annual gaps carry month-clustered 95%
intervals, and a **rival-adjusted gap** repeats the comparison without same-group airlines
(so Qantas is not benchmarked against Jetstar).

## Tech stack

| Layer | Tools |
|---|---|
| Agentic | Claude Code: `AGENTS.md` (+ `CLAUDE.md` import), 11 subagents, 9 skills, 3 hooks, permissions |
| Ingest | Python, httpx, data.gov.au CKAN API, deterministic gzip snapshots + sha256 manifest |
| Warehouse | DuckDB, dbt-duckdb (staging/intermediate/marts, seeds, custom generic tests, contracts) |
| Quality | 89 dbt tests, 23 pytest tests, `bench validate` (64 checks), sqlfluff, ruff, pre-commit |
| Analysis & viz | pandas, matplotlib (static), Plotly.js (interactive), CVD-validated palette |
| BI | Power BI Project (PBIP): TMDL semantic model, 19 DAX measures, 3 PBIR pages; schema-validated |
| Portability | uv, `bench` CLI (no make/bash), dev container, CI on Ubuntu, macOS and Windows |

## Command reference

```bash
uv run bench doctor                 # environment check (changes nothing)
uv run bench all [--refresh]        # full pipeline (offline from snapshot, or fetch latest)
uv run bench sql "select ..." [--explain]
uv run bench profile marts.fct_route_month
uv run bench validate               # QA gate
uv run python scripts/screenshot_dashboard.py   # refresh README screenshots (needs Chrome/Edge)
uv run pytest && uv run ruff check src tests && uv run sqlfluff lint dbt/models
```

**Power BI** (Windows): open `powerbi/GroundTruth.pbip`, set the `DataFolder` parameter
to the absolute path of `data/marts`, then Refresh. The project is generated by
`uv run bench powerbi`. On macOS/Linux, use the HTML dashboard.

## Resume summary

**Ground Truth: agentic airline benchmarking (Python · SQL/dbt · DuckDB · Power BI · Claude Code)**

*Built an AI-first analytics platform in which 11 specialist AI agents benchmark Australia's
domestic airlines on 22 years of government data, with a route-mix-adjusted benchmark,
confidence intervals and an independent AI auditor that overturned three draft findings.*

- Designed an **agentic analytics workflow** (11 Claude Code subagents, 9 reusable skills,
  3 enforcement hooks) that takes a business question to validated SQL, charts and an
  executive brief. `bench validate` re-runs every published number, and a read-only QA agent
  independently re-derives the key ones with its own SQL.
- Built a reproducible **Python → DuckDB → dbt** pipeline over 120k monthly airline-route
  records (2004-2026) with **89 data tests**, an enforced data contract and source
  reconciliation. It caught upstream anomalies such as more on-time flights than flights flown.
- Designed a **route-mix-adjusted benchmark** (leave-one-out indirect standardisation with
  month-clustered confidence intervals and a same-group-excluded sensitivity check). It shows
  where raw league tables point the wrong way, e.g. an airline level on raw punctuality but
  clearly behind its competitors on the same routes.
- Delivered **Power BI as code**: a TMDL semantic model with 19 DAX measures and 3 PBIR
  pages, generated from the dbt marts and validated against Microsoft's JSON schemas in CI.
  Also built a filterable single-file HTML dashboard.
- Introduced a **claim registry** that re-executes every number in written analyses on each
  run (64 automated checks), plus a read-only **AI QA auditor** whose review overturned three
  draft conclusions (a reporting artefact and two noise-level rankings) before publication.
- Made it **portable**: one-command `/onboard`, a 27-second fresh-clone setup and CI on
  Ubuntu, macOS and Windows.

## Data and licence

- **BITRE**, *Domestic Airlines: On Time Performance*, via
  [data.gov.au](https://data.gov.au/data/dataset/domestic-airline-on-time-performance),
  Creative Commons Attribution 3.0 Australia.
- **OurAirports**, [airports.csv](https://ourairports.com/data/), Public Domain.
- Code: MIT.

Limitations: competitive routes only; flights not passengers; no delay causes; airlines
record times differently (ACARS vs manual). See each analysis's caveats.
