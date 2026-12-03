---
name: explore-data
description: Profile a dataset's shape and quality (grain, row counts, nulls, duplicates, coverage gaps, outliers, internal consistency) before analysis or modelling. Use when the user asks to explore, profile, understand, sanity-check or audit a table or source.
argument-hint: "<schema.table | raw source name>"
---

# /explore-data <table>

Delegate to the **data-profiling-specialist** subagent.

1. Resolve the target. Warehouse tables: `staging.*`, `intermediate.*`, `marts.*`,
   `reference.*`. Raw files: query `read_csv('data/raw/<name>.csv.gz')` through `bench sql`.
2. `uv run bench profile <schema.table>` for the column-level profile (types, null %,
   distinct counts, min/max/mean, top values).
3. Verify the documented grain is unique.
4. Coverage: series start/end per entity, missing months
   (`dim_month` left join), entities appearing or disappearing.
5. BITRE identities: scheduled = flown + cancellations; flown ~ on time + delayed;
   airline rows sum to the "All Airlines" total; on-time counts never exceed flown.
6. Outliers and label hygiene (casing variants, rebrands, stray whitespace).
7. Write `reports/profiles/<table>_findings.md` and append confirmed issues to
   `docs/data_quality.md` (date, issue, rows affected, handling).

Output: a numbered issue list with severity and the recommended handling for each
(fix in staging with a flag / document as caveat / ignore with reason).
