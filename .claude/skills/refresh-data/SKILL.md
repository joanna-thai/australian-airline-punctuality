---
name: refresh-data
description: Pull the latest BITRE month (and OurAirports), rebuild the warehouse, and report exactly what changed, including restated history and new airline or port labels. Use when the user asks to refresh, update, get the latest month, or when data freshness fails in /validate.
---

# /refresh-data

Delegate to the **data-ingestion-engineer** subagent; review its report before accepting.

1. Record the baseline:
   `uv run bench sql "select max(month_start) as latest, count(*) as rows from marts.fct_route_month"`
   and save `git show HEAD:data/raw/manifest.json` sha256 values.
2. `uv run bench ingest` (needs internet). Schema drift stops here with a clear error.
3. If the manifest sha256 is unchanged, report "no new data" and stop.
4. `uv run bench build`. If the airline or port `relationships` test fails, a new label
   appeared: add it to `dbt/seeds/airline_map.csv` or `airports.csv` (ask
   **aviation-domain-expert** to confirm the mapping), then rebuild.
5. Detect restated history: compare per-month totals for months that existed before
   (BITRE sometimes revises history). Report any month whose sectors_flown changed.
6. `uv run bench export && uv run bench viz && uv run bench dashboard && uv run bench validate`.
7. Check every chart title and analysis claim is still true. If a claim in `analyses/`
   now fails, do NOT edit the expected value silently: flag it, because a published finding changed.
8. Report: new latest month, rows added, restated months, mapping changes, validation result.
   Offer to commit as `data: refresh BITRE to <Mon YYYY>`.
