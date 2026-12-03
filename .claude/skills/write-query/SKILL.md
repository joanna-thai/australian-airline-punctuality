---
name: write-query
description: Write optimised, correct DuckDB SQL that follows project conventions, verified with row-count checks and EXPLAIN ANALYZE, and linted with sqlfluff. Use for any new SQL (ad-hoc query, dbt model, claim SQL) or when asked to optimise or review a query.
argument-hint: "<what the query should return>"
---

# /write-query

Draft as **analytics-engineer** (models) or the main agent (ad-hoc); review with
**sql-performance-specialist** before it lands in a model.

## 1. Define before you type
Write a comment with: grain of the output, population (competitive routes? network?),
period, and the exact metric definitions from `docs/metrics.md`.

## 2. Start from the right model
| Need | Use |
|---|---|
| Airline x year headline | `marts.mart_airline_benchmark_annual` |
| Airline x month trend | `marts.mart_airline_benchmark_monthly` |
| Route-level, peer benchmark | `marts.fct_route_month` (+ `dim_route`) |
| Whole-network share | `marts.mart_market_share_monthly` |
| Route competition | `marts.mart_route_competition_monthly` |

## 3. Conventions (sqlfluff enforces most)
```sql
-- Grain: one row per airline per year.
with

source as (
    select airline, calendar_year, arrivals_on_time, sectors_flown
    from marts.mart_airline_benchmark_annual
    where calendar_year between 2019 and 2025      -- filter early
),

final as (
    select
        airline,
        sum(arrivals_on_time)::double / nullif(sum(sectors_flown), 0) as on_time_rate  -- counts, then divide
    from source
    group by airline
)

select * from final
```
- Lower-case keywords; one CTE per logical step; explicit `as` for every alias.
- Never average a rate: sum numerators and denominators, then divide (`nullif(...,0)`).
- Qualify columns whenever more than one relation is in scope.
- `filter (where ...)` instead of `sum(case when ...)`; `qualify` for top-n per group.
- In dbt models use `{{ safe_divide() }}`, `{{ ref() }}`, and `cast(sum(x) as bigint)`.

## 4. Verify
1. Row count and grain uniqueness of the result.
2. If you joined, compare row counts before and after the join (fan-out check).
3. `uv run bench sql "<query>" --explain`: look for full scans you can filter, exploding joins.
4. Cross-check one number against a mart value or an independent query.
5. Saved to a `.sql` file? `uv run sqlfluff lint <file>` (the hook does this on edit).

Return the final SQL, the result (first rows), and the verification notes.
