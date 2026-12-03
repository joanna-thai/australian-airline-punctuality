---
title: "Who is Australia's most punctual domestic airline, once you compare like with like?"
date: 2026-12-03
author: data-analyst-specialist (reviewed by statistical-methods-reviewer, aviation-domain-expert, qa-auditor)
data_as_of: "October 2026"
status: validated
claims:
  - id: qantas_2025_otp
    statement: "Qantas was on time for 77.3% of arrivals in 2025"
    sql: >
      select round(on_time_arrival_rate * 100, 1) from marts.mart_airline_benchmark_annual
      where airline = 'Qantas' and calendar_year = 2025
    expected: 77.3
    tolerance: 0.05
  - id: qantas_2025_gap
    statement: "3.3 points better than other airlines on the same routes and months"
    sql: >
      select round(mix_adjusted_gap * 100, 1) from marts.mart_airline_benchmark_annual
      where airline = 'Qantas' and calendar_year = 2025
    expected: 3.3
    tolerance: 0.05
  - id: qantas_2025_gap_ci
    statement: "95% interval 1.5 to 5.0 points"
    sql: >
      select round(mix_adjusted_gap_ci_low * 100, 1) || ' to ' || round(mix_adjusted_gap_ci_high * 100, 1)
      from marts.mart_airline_benchmark_annual where airline = 'Qantas' and calendar_year = 2025
    expected: "1.5 to 5.0"
  - id: only_clear_positive_2025
    statement: "Qantas was the only ranked airline clearly ahead of its own peers in 2025"
    sql: >
      select string_agg(airline, ', ') from marts.mart_airline_benchmark_annual
      where calendar_year = 2025 and is_rankable and mix_adjusted_gap_ci_low > 0
    expected: "Qantas"
  - id: overlaps_qantas_2025
    statement: "Its interval overlaps Virgin Australia's, so its edge over Virgin Australia is not statistically clear"
    sql: >
      select string_agg(b.airline, ', ') from marts.mart_airline_benchmark_annual as b
      cross join (select mix_adjusted_gap_ci_low as q_low from marts.mart_airline_benchmark_annual
                  where airline = 'Qantas' and calendar_year = 2025) as q
      where b.calendar_year = 2025 and b.is_rankable and b.airline <> 'Qantas'
        and b.mix_adjusted_gap_ci_high >= q.q_low
    expected: "Virgin Australia"
  - id: qantas_2025_rival_ci
    statement: "95% interval 0.3 to 5.4"
    sql: >
      select round(rival_adjusted_gap_ci_low * 100, 1) || ' to ' || round(rival_adjusted_gap_ci_high * 100, 1)
      from marts.mart_airline_benchmark_annual where airline = 'Qantas' and calendar_year = 2025
    expected: "0.3 to 5.4"
  - id: qantas_2025_rival_gap
    statement: "Against airlines outside the Qantas Group only, Qantas was still 2.8 points ahead"
    sql: >
      select round(rival_adjusted_gap * 100, 1) from marts.mart_airline_benchmark_annual
      where airline = 'Qantas' and calendar_year = 2025
    expected: 2.8
    tolerance: 0.05
  - id: qantas_2025_own_group_peers
    statement: "38% of Qantas's peer benchmark came from its own group's airlines"
    sql: >
      select round(100 * sum(sectors_flown * (peer_sectors_flown - rival_sectors_flown) * 1.0
                             / peer_sectors_flown) / sum(sectors_flown), 0)
      from marts.fct_route_month
      where is_contested and airline = 'Qantas' and year(month_start) = 2025
    expected: 38
    tolerance: 0.5
  - id: qantaslink_2025_raw_vs_adjusted
    statement: "QantasLink was 76.0% on time, level with Virgin Australia (76.0%), but 1.4 points worse than peers on the same routes"
    sql: >
      select string_agg(airline || ' ' || round(on_time_arrival_rate * 100, 1), ' / ' order by airline)
             || ' / QantasLink gap ' || round(max(mix_adjusted_gap) filter (where airline = 'QantasLink') * 100, 1)
      from marts.mart_airline_benchmark_annual
      where calendar_year = 2025 and airline in ('QantasLink', 'Virgin Australia')
    expected: "QantasLink 76.0 / Virgin Australia 76.0 / QantasLink gap -1.4"
  - id: qantaslink_2025_gap_ci
    statement: "(95% interval -2.5 to -0.3)"
    sql: >
      select round(mix_adjusted_gap_ci_low * 100, 1) || ' to ' || round(mix_adjusted_gap_ci_high * 100, 1)
      from marts.mart_airline_benchmark_annual where airline = 'QantasLink' and calendar_year = 2025
    expected: "-2.5 to -0.3"
  - id: qantaslink_repeat_pattern
    statement: "QantasLink shows the same pattern in 2019, 2020 and 2025"
    sql: >
      select string_agg(cast(calendar_year as varchar), ', ' order by calendar_year)
      from marts.mart_airline_benchmark_annual
      where airline = 'QantasLink' and is_rankable and not is_partial_year
        and raw_gap_vs_industry >= 0 and mix_adjusted_gap_ci_high < 0
    expected: "2019, 2020, 2025"
  - id: qantas_2019_flip
    statement: "In 2019 Qantas was close to the industry average on the raw measure (-0.2 points) but 2.6 points better than peers on the same routes (95% interval 1.3 to 3.9)"
    sql: >
      select round(raw_gap_vs_industry * 100, 1) || ' | ' || round(mix_adjusted_gap * 100, 1) || ' | '
             || round(mix_adjusted_gap_ci_low * 100, 1) || ' to ' || round(mix_adjusted_gap_ci_high * 100, 1)
      from marts.mart_airline_benchmark_annual where airline = 'Qantas' and calendar_year = 2019
    expected: "-0.2 | 2.6 | 1.3 to 3.9"
  - id: qantas_2019_rival_holds
    statement: "and still 2.3 points better against non-Qantas-Group airlines only"
    sql: >
      select round(rival_adjusted_gap * 100, 1) from marts.mart_airline_benchmark_annual
      where airline = 'Qantas' and calendar_year = 2019
    expected: 2.3
    tolerance: 0.05
  - id: clear_flips_count
    statement: "In 11 of 145 ranked airline-years, the raw table shows the airline at or on the other side of average while the like-for-like comparison shows a statistically clear gap"
    sql: >
      select count(*) filter (where (raw_gap_vs_industry >= 0 and mix_adjusted_gap_ci_high < 0)
                                 or (raw_gap_vs_industry < 0 and mix_adjusted_gap_ci_low > 0))
             || ' of ' || count(*)
      from marts.mart_airline_benchmark_annual where is_rankable and not is_partial_year
    expected: "11 of 145"
  - id: clear_flips_hold_vs_rivals
    statement: "All 11 stay statistically clear when same-group airlines are removed from the benchmark"
    sql: >
      select count(*) from marts.mart_airline_benchmark_annual
      where is_rankable and not is_partial_year
        and ((raw_gap_vs_industry >= 0 and mix_adjusted_gap_ci_high < 0 and rival_adjusted_gap_ci_high < 0)
          or (raw_gap_vs_industry < 0 and mix_adjusted_gap_ci_low > 0 and rival_adjusted_gap_ci_low > 0))
    expected: 11
  - id: clear_flips_material
    statement: "In 8 of them the raw table is at least 0.5 points on the wrong side of average"
    sql: >
      select count(*) from marts.mart_airline_benchmark_annual
      where is_rankable and not is_partial_year
        and ((raw_gap_vs_industry >= 0.005 and mix_adjusted_gap_ci_high < 0)
          or (raw_gap_vs_industry <= -0.005 and mix_adjusted_gap_ci_low > 0))
    expected: 8
  - id: leaders_differ_but_rarely_clear
    statement: "The raw #1 and the adjusted #1 were different airlines in 11 of 22 full years, but the difference between them is statistically clear in only 2 (2012 and 2018)"
    sql: >
      with t as (
          select calendar_year,
                 max(airline) filter (where rank_raw = 1) as raw_leader,
                 max(airline) filter (where rank_mix_adjusted = 1) as adjusted_leader,
                 max(mix_adjusted_gap_ci_low) filter (where rank_mix_adjusted = 1) as adjusted_low,
                 max(mix_adjusted_gap_ci_high) filter (where rank_raw = 1) as raw_leader_high
          from marts.mart_airline_benchmark_annual
          where not is_partial_year and is_rankable
          group by calendar_year
      )
      select count(*) filter (where raw_leader <> adjusted_leader) || ' of ' || count(*) || ' | '
             || string_agg(cast(calendar_year as varchar), ', ' order by calendar_year)
                filter (where raw_leader <> adjusted_leader and adjusted_low > raw_leader_high)
      from t
    expected: "11 of 22 | 2012, 2018"
---

# Who is Australia's most punctual domestic airline, once you compare like with like?

![Raw vs mix-adjusted ranking](../reports/figures/01_rank_shift_mix_adjusted.png)

## Answer
In 2025, **Qantas** had the highest raw on-time rate and the largest like-for-like gap, but
there is no statistically clear #1. **Qantas was on time for 77.3% of arrivals in 2025**,
**3.3 points better than other airlines on the same routes and months** (**95% interval 1.5
to 5.0 points**). **Qantas was the only ranked airline clearly ahead of its own peers in
2025.** **Its interval overlaps Virgin Australia's, so its edge over Virgin Australia is not
statistically clear.** Qantas's result is not an artefact of being compared with its own
sister airlines: **against airlines outside the Qantas Group only, Qantas was still 2.8
points ahead** (**95% interval 0.3 to 5.4**).

The raw league table's clearest error is lower down. **QantasLink was 76.0% on time, level
with Virgin Australia (76.0%), but 1.4 points worse than peers on the same routes**
**(95% interval -2.5 to -0.3)**. Its raw rate is flattered by the regional routes it flies.
This is not a one-off: **QantasLink shows the same pattern in 2019, 2020 and 2025**.
(QantasLink has improved sharply in 2026 to date; see the
[October 2026 brief](../reports/briefs/2026-10_monthly_brief.md).)

## Why raw rankings mislead, and how often it matters
Punctuality depends heavily on the route: Sydney-Melbourne and Sydney-Brisbane are congested
and weather-exposed, while many regional routes are not. An airline that flies more of the
hard routes looks worse on a raw average even if it beats its competitors on each route
(Simpson's paradox). **In 2019 Qantas was close to the industry average on the raw measure
(-0.2 points) but 2.6 points better than peers on the same routes (95% interval 1.3 to
3.9)**, **and still 2.3 points better against non-Qantas-Group airlines only**.

Across the full history, **in 11 of 145 ranked airline-years, the raw table shows the airline
at or on the other side of average while the like-for-like comparison shows a statistically
clear gap**. **All 11 stay statistically clear when same-group airlines are removed from the
benchmark.** **In 8 of them the raw table is at least 0.5 points on the wrong side of
average**; in the other 3 it shows the airline as roughly average and misses a clear gap.
This is the robust version of "raw rankings mislead": it happens in a minority of cases,
but when it does, the raw table misreads the airline.

At the very top, the picture is noisier. **The raw #1 and the adjusted #1 were different
airlines in 11 of 22 full years, but the difference between them is statistically clear in
only 2 (2012 and 2018).** In most years the leading airlines are too close to separate, and a
single "most punctual airline" title should not be awarded.

## Definition
- **On-time arrival rate**: arrivals within 15 minutes of schedule / sectors flown (BITRE definition).
- **Mix-adjusted gap**: the airline's on-time rate on routes it shares with competitors, minus the
  rate *the other airlines* achieved on exactly the same route-months, weighted by the airline's
  own flights (leave-one-out indirect standardisation, [docs/metrics.md](../docs/metrics.md)).
- **Rival-adjusted gap**: the same, but the benchmark excludes airlines in the same corporate
  group (so Qantas is not compared with Jetstar or QantasLink).
- **95% interval**: month-clustered standard error of the ratio estimator, because delays
  cluster by month (weather, air traffic control), with a Student t critical value for the
  number of months (2.20 for 12 months). "Clearly above/below zero" means the
  interval excludes zero. "Statistically clear" for two leaders means their intervals do not
  overlap, which is conservative.
- **Population**: BITRE competitive routes. **Period**: calendar years 2004-2025 (2026 is partial).
- **Ranked**: airlines with at least 100 sectors flown per month on average and at least 6
  months of data in the year (`is_rankable`).

## Evidence: 2025

| Airline | Flights | On time | Raw rank | Mix-adjusted gap (95% CI) | Gap vs rivals only (95% CI) | Vs own peers |
|---|---:|---:|---:|---|---|---|
| Qantas | 82,807 | 77.3% | 1 | +3.3 (+1.5 to +5.0) | +2.8 (+0.3 to +5.4) | Clearly ahead |
| Virgin Australia | 139,016 | 76.0% | =2 | +0.6 (-1.7 to +2.9) | +0.5 (-1.8 to +2.8) | Not clear |
| QantasLink | 89,581 | 76.0% | =2 | -1.4 (-2.5 to -0.3) | -1.6 (-2.8 to -0.4) | Clearly behind |
| Jetstar | 77,760 | 74.3% | =4 | -1.4 (-4.0 to +1.2) | -1.5 (-5.1 to +2.1) | Not clear |
| Rex | 16,636 | 74.3% | =4 | -4.8 (-6.7 to -3.0) | -4.8 (-6.7 to -3.0) | Clearly behind |
| VARA | 1,741 | 68.9% | 6 | -7.9 (-14.6 to -1.2) | -8.7 (-16.0 to -1.3) | Clearly behind |

"=" marks a raw tie (within 0.1 point). Raw ranks are descriptive: gaps of about a point
between airlines are within month-to-month variation. There is no adjusted rank column on
purpose: the gaps measure each airline against its own peers, the intervals of the top
airlines overlap, and the model's strict ranks (`rank_raw`, `rank_mix_adjusted`) break
near-ties arbitrarily. Do not quote them.

Reproduce: `uv run bench sql "select * from marts.mart_airline_benchmark_annual where calendar_year = 2025 and is_rankable order by rank_mix_adjusted"`.

## Caveats (from the statistical and domain reviews)
- **Not a common scale.** Each airline is compared with its own set of peers on its own routes,
  so gaps compare each airline with its competitors; they are not a league table on one
  scale. A fixed-effects model (airline + route-month) would give a common scale and is
  listed as future work in [ADR 0002](../docs/decisions/0002-leave-one-out-benchmark.md).
- **Own-group peers.** **38% of Qantas's peer benchmark came from its own group's airlines.**
  The rival-adjusted gap removes them; headline conclusions hold under both.
- **Recording differs**: Qantas and Jetstar jets record times automatically (ACARS); other
  airlines record manually. Small gaps between airlines that record differently may reflect
  measurement, not performance.
- **Cancelled flights are excluded from on-time rates.** An airline that cancels more can look
  more punctual. See the Sydney-Melbourne analysis.
- Competitive routes only; regional monopoly routes are not in BITRE's route data.
- Association, not causation: the adjustment removes route mix, not differences in fleet,
  schedule padding or hub congestion.
