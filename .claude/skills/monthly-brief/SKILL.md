---
name: monthly-brief
description: Fully agentic monthly benchmark brief. Orchestrates the subagent team to refresh data, analyse the latest month and year-to-date, review statistics and domain logic, refresh charts and the dashboard, validate, and write an executive brief in reports/briefs/. Use when asked for the monthly brief, monthly report, or "what changed this month".
---

# /monthly-brief

You are the lead analyst orchestrating specialists. Run independent steps in parallel.

## 1. Data (sequential)
- **data-ingestion-engineer**: `/refresh-data` (or `uv run bench all` offline if no
  network). Record the latest month M.

## 2. Analysis (parallel, data-analyst-specialist x 3)
Each writes `analyses/<date>_brief_<topic>.md` with a `claims:` block:
- **Punctuality**: month M and year-to-date on-time arrival rate by airline, raw and
  mix-adjusted, vs same period last year.
- **Reliability**: cancellation rate by airline, worst routes in month M (min 100 flights).
- **Competition**: group share of flights (latest 3 months vs a year earlier), routes whose
  number of operating airlines changed.

## 3. Review (parallel)
- **statistical-methods-reviewer** on all three (intervals, seasonality, small n).
- **aviation-domain-expert** on all three (definitions, events, groupings).
Apply their fixes.

## 4. Visuals (data-viz-designer)
`uv run bench viz && uv run bench dashboard`; confirm every computed title is still true.

## 5. Gate (qa-auditor)
`/validate` on the three analyses and figures. Do not continue on FAIL.

## 6. Write (insights-writer)
`reports/briefs/<YYYY-MM>_monthly_brief.md`: BLUF, 3-5 findings each with one number,
one chart per finding, "What this does not tell us", links to analyses and dashboard.

## 7. Report back
Brief path, the five-line summary, the validation verdict, and any reviewer issues that
remain open. Offer to commit as `brief: <Mon YYYY> monthly benchmark`.
