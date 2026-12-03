# AGENTS.md: operating manual for AI agents (and humans)

> **New environment? Run `/onboard` first.**
> Not using Claude Code? Follow [.claude/skills/onboard/SKILL.md](.claude/skills/onboard/SKILL.md)
> by hand, or run `uv sync && uv run bench setup`.

This file is the single source of truth for any coding agent working in this repository
(Claude Code reads it through `CLAUDE.md`; Codex, Cursor and Copilot read it directly).

## 1. What this project is

**Ground Truth** benchmarks Australia's domestic airlines on punctuality and reliability
using BITRE's monthly On Time Performance data (Jan 2004 onwards, CC BY 3.0 AU).

The core question: *who is actually the most punctual airline?* Raw rankings are biased
because airlines fly different routes. The project's signature metric, the
**mix-adjusted gap**, compares each airline with *the other airlines on the same route in
the same month* (leave-one-out peer benchmark), so route mix cannot flatter or punish anyone.

Deliverables: a dbt-on-DuckDB warehouse, static charts, an interactive HTML dashboard,
a Power BI project (PBIP / TMDL / PBIR as code), and validated written analyses.

## 2. Map of the repository

| Path | What lives there |
|---|---|
| `config/sources.yaml` | Every upstream URL and expected schema. Never hard-code URLs elsewhere. |
| `data/raw/` | Immutable gzip snapshots + `manifest.json` (sha256). Committed, so everything works offline. |
| `dbt/` | `staging` (rename/cast) -> `intermediate` (canonical airlines) -> `marts` (facts, dims, benchmarks). |
| `dbt/seeds/` | `airline_map.csv` (rebrands, groups), `airports.csv`, `industry_events.csv` (context only). |
| `src/groundtruth/` | Python package behind the `bench` CLI: ingest, warehouse, viz, dashboard, validate, profile, doctor. |
| `analyses/` | One Markdown file per answered question, with a machine-checked `claims:` block. |
| `reports/` | Figures, data profiles, monthly briefs and `validation_report.md`. |
| `dashboards/benchmark.html` | Single-file interactive dashboard (committed so it can be opened without Python). |
| `powerbi/` | `GroundTruth.pbip`, TMDL model and PBIR report, **generated** by `bench powerbi` from `src/groundtruth/powerbi.py`. Reads `data/marts/*.parquet`. |
| `docs/` | Architecture, metric definitions, data-quality log, decision records (ADRs). |
| `.claude/` | Subagents, skills, hooks and settings: the agentic layer. |

## 3. Commands (cross-platform; never call dbt or python scripts directly)

```bash
uv run bench doctor          # environment check, changes nothing
uv run bench all             # ingest(offline) -> build -> export -> viz -> dashboard -> powerbi -> validate
uv run bench all --refresh   # same, but download the latest BITRE month first
uv run bench build --select marts
uv run bench sql "select ..."            # read-only SQL against the warehouse
uv run bench sql "select ..." --explain  # EXPLAIN ANALYZE
uv run bench profile marts.fct_route_month
uv run bench powerbi         # regenerate the Power BI project from code
uv run bench validate        # QA gate; must pass before anything is shared
uv run pytest && uv run ruff check src tests && uv run sqlfluff lint dbt/models
```

## 4. Skills (slash commands) and when to use them

| Skill | Use it to | Owner subagent |
|---|---|---|
| `/onboard` | Set up any machine from a fresh clone | (main agent) |
| `/refresh-data` | Pull the latest BITRE month, rebuild, report what changed | `data-ingestion-engineer` |
| `/explore-data` | Profile a dataset's shape, completeness and anomalies | `data-profiling-specialist` |
| `/write-query` | Write optimised, convention-following SQL | `analytics-engineer`, `sql-performance-specialist` |
| `/analyze` | Answer an ad-hoc business question end to end | `data-analyst-specialist` |
| `/create-viz` | Make a publication-quality Python chart | `data-viz-designer` |
| `/build-dashboard` | Change or rebuild the interactive HTML dashboard | `data-viz-designer` |
| `/validate` | QA an analysis before sharing (automated + independent review) | `qa-auditor` |
| `/monthly-brief` | Full agentic run: refresh -> analyse -> review -> visualise -> validate -> write | (main agent orchestrates) |

## 5. Subagent team (`.claude/agents/`)

The main session is the **lead analyst**: it plans, delegates to specialists and integrates.
Delegate whenever a task matches a specialist; pass file paths and the question, not conclusions.

| Subagent | Specialism | Can edit? |
|---|---|---|
| `aviation-domain-expert` | BITRE definitions, airline ownership, industry timeline; sanity-checks business logic | No |
| `data-ingestion-engineer` | Downloads, snapshots, manifests, schema drift | Yes |
| `data-profiling-specialist` | Shape, nulls, duplicates, anomalies, data-quality log | Reports only |
| `analytics-engineer` | dbt models, tests, contracts, docs | Yes |
| `sql-performance-specialist` | Query plans, conventions, anti-patterns | No (reviews) |
| `data-analyst-specialist` | Turns questions into findings with caveats | Analyses only |
| `statistical-methods-reviewer` | Mix adjustment, intervals, small-n, seasonality | No (reviews) |
| `data-viz-designer` | Chart form, colour, labelling, dashboard UX | Viz code only |
| `powerbi-developer` | TMDL semantic model, DAX measures, PBIR pages | `powerbi/` only |
| `qa-auditor` | Independent final gate; never reviews its own work | No (read-only) |
| `insights-writer` | Executive briefs, README narrative | Reports/docs only |

## 6. Conventions

**Data and metrics** (full definitions in [docs/metrics.md](docs/metrics.md)):
- On time = arrived (or departed) within 15 minutes of schedule (BITRE definition).
- `on_time_arrival_rate = arrivals_on_time / sectors_flown`.
- `cancellation_rate = cancellations / sectors_scheduled` (not / flown).
- `mix_adjusted_gap = contested on-time rate - peer rate on the same route-months`.
- Rank only when `is_rankable` (>= 100 sectors per month on average). Never rank tiny samples.
- Aggregate **counts**, then divide. Never average rates.
- Airline groups follow `dbt/seeds/airline_map.csv`; change mappings there, never in SQL.
- Data covers BITRE *competitive routes* (two or more airlines, >= 8,000 passengers/month). Say so.

**SQL** (enforced by sqlfluff, see `/write-query`): lower-case keywords, CTE chains
(`source` -> `renamed` -> ... -> final select), one grain comment at the top of every model,
explicit `as` aliases, qualified columns in joins, no `select *` in marts' final select
except from the last CTE, and `{{ safe_divide() }}` for every ratio.

**Python**: ruff-clean, type hints, `pathlib` paths from `groundtruth.paths` (never
`os.getcwd()` or string paths), pure functions where possible, tests for business logic.

**Charts**: title states the takeaway and is computed from data; subtitle states measure,
scope and source; colour follows the airline (`groundtruth/theme.py`); one y-axis; direct labels.

## 7. Rules agents must follow

1. **Never edit `data/raw/`** by hand. Only `bench ingest` writes there.
2. **Every number you publish must be reproducible.** Put it in an analysis `claims:` block
   or derive it in code. `bench validate` re-runs every claim.
3. **Nothing is shared until `/validate` passes** (automated gate + `qa-auditor` review).
4. **Write titles after looking at the numbers**, not before. (During the build, two
   pre-written chart titles turned out to be false; see docs/data_quality.md.)
5. Prefer fixing upstream issues in staging/intermediate with a flag and a note in
   `docs/data_quality.md` over silently dropping rows.
6. Keep the project portable: no absolute paths, no OS-specific shell in Python, no secrets.
   Nothing in this project needs an API key.
7. Hooks lint every edited `.py` and `.sql` file. Fix lint before moving on.
8. Commit in small, logical steps with clear messages; never commit `.env` or `data/warehouse/`.
