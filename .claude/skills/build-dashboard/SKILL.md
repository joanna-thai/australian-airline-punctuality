---
name: build-dashboard
description: Build or extend the single-file interactive HTML dashboard (filters, KPI tiles, leaderboard, trend, share and route explorer) at dashboards/benchmark.html. Use when asked for a dashboard, interactive view, filters, or a shareable HTML report.
---

# /build-dashboard

Delegate to **data-viz-designer**.

## Architecture (keep it)
- `src/groundtruth/dashboard.py` queries marts and embeds **additive counts** (not rates)
  as column-oriented JSON. The browser recomputes every rate, including the
  mix-adjusted gap and ranks, for any filter selection. That is why the leaderboard is
  correct for any year range.
- `src/groundtruth/templates/dashboard.html.j2`: layout, CSS tokens (light/dark),
  vanilla JS and Plotly.js (pinned CDN version). No build step, no framework.

## To add a panel
1. Add the aggregate to `collect_data()` (counts only; keep payload < 2 MB).
2. Add a `<div class="card">` and a `renderX()` function; call it from `render()`.
3. Respect the filters in `state` (`from`, `to`, `selected`, `metric`).
4. Colours via `colorOf(airline)`; text in `--ink` tokens; direct labels; hover tooltips.

## Verify
1. `uv run bench dashboard`.
2. Serve and open it: the `dashboard` launch config in `.claude/launch.json`
   (`uv run python -m http.server 8765 --directory dashboards`) then http://localhost:8765/benchmark.html.
3. Check: no console errors; every filter changes every panel; light and dark theme;
   width 375 px (no horizontal scroll); numbers in the leaderboard match
   `marts.mart_airline_benchmark_annual` for a single full year.
4. If the layout changed, refresh the README screenshots:
   `uv run python scripts/screenshot_dashboard.py` (light and dark, needs Chrome or Edge).
5. `/validate` before sharing.
