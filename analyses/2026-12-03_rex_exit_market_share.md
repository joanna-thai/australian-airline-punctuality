---
title: "After Rex's jet exit, did Qantas and Virgin take over?"
date: 2026-12-03
author: data-analyst-specialist (reviewed by aviation-domain-expert, statistical-methods-reviewer, qa-auditor)
data_as_of: "October 2026"
status: validated
claims:
  - id: rex_trunk_2023
    statement: "Rex flew 9,050 flights on the Sydney/Melbourne/Brisbane trunk routes in 2023"
    sql: >
      select sum(sectors_flown) from marts.fct_route_month
      where airline = 'Rex' and year(month_start) = 2023
        and route_name in ('Sydney-Melbourne', 'Melbourne-Sydney', 'Sydney-Brisbane',
                           'Brisbane-Sydney', 'Melbourne-Brisbane', 'Brisbane-Melbourne')
    expected: 9050
  - id: rex_trunk_2025
    statement: "and none in 2025"
    sql: >
      select coalesce(sum(sectors_flown), 0) from marts.fct_route_month
      where airline = 'Rex' and year(month_start) = 2025
        and route_name in ('Sydney-Melbourne', 'Melbourne-Sydney', 'Sydney-Brisbane',
                           'Brisbane-Sydney', 'Melbourne-Brisbane', 'Brisbane-Melbourne')
    expected: 0
  - id: trunk_total_flat
    statement: "Total trunk flights barely changed (100,867 in 2023, 100,380 in 2025)"
    sql: >
      select string_agg(cast(f as varchar), ' / ' order by yr) from (
          select year(month_start) as yr, sum(sectors_flown) as f from marts.fct_route_month
          where year(month_start) in (2023, 2025)
            and route_name in ('Sydney-Melbourne', 'Melbourne-Sydney', 'Sydney-Brisbane',
                               'Brisbane-Sydney', 'Melbourne-Brisbane', 'Brisbane-Melbourne')
          group by 1)
    expected: "100867 / 100380"
  - id: trunk_group_shares
    statement: "Qantas Group's trunk share rose from 55.2% to 62.1% and Virgin Australia Group's from 35.8% to 37.9%"
    sql: >
      with g as (
          select year(month_start) as yr, airline_group, sum(sectors_flown) as f from marts.fct_route_month
          where year(month_start) in (2023, 2025)
            and route_name in ('Sydney-Melbourne', 'Melbourne-Sydney', 'Sydney-Brisbane',
                               'Brisbane-Sydney', 'Melbourne-Brisbane', 'Brisbane-Melbourne')
          group by all),
      s as (select yr, airline_group, round(100.0 * f / sum(f) over (partition by yr), 1) as pct from g)
      select string_agg(airline_group || ' ' || pct, ' / ' order by airline_group, yr) from s
      where airline_group in ('Qantas Group', 'Virgin Australia Group')
    expected: "Qantas Group 55.2 / Qantas Group 62.1 / Virgin Australia Group 35.8 / Virgin Australia Group 37.9"
  - id: trunk_jetstar_qantaslink
    statement: "Jetstar added 5,377 trunk flights and QantasLink 3,738, while Qantas itself flew 2,486 fewer"
    sql: >
      with a as (
          select airline,
                 sum(sectors_flown) filter (where year(month_start) = 2025)
                 - sum(sectors_flown) filter (where year(month_start) = 2023) as d
          from marts.fct_route_month
          where route_name in ('Sydney-Melbourne', 'Melbourne-Sydney', 'Sydney-Brisbane',
                               'Brisbane-Sydney', 'Melbourne-Brisbane', 'Brisbane-Melbourne')
            and airline in ('Jetstar', 'QantasLink', 'Qantas')
          group by airline)
      select string_agg(airline || ' ' || cast(d as varchar), ' / ' order by airline) from a
    expected: "Jetstar 5377 / Qantas -2486 / QantasLink 3738"
  - id: all_exited_routes
    statement: "Across all 20 routes Rex flew in 2023 but not in 2025 (14,163 Rex flights), Qantas Group's share rose from 55.7% to 61.4% and Virgin Australia Group's from 36.4% to 38.6%"
    sql: >
      with exited as (
          select route_name from marts.fct_route_month where airline = 'Rex' group by route_name
          having sum(sectors_flown) filter (where year(month_start) = 2023) > 0
             and coalesce(sum(sectors_flown) filter (where year(month_start) = 2025), 0) = 0),
      g as (
          select year(f.month_start) as yr, f.airline_group, sum(f.sectors_flown) as flights
          from marts.fct_route_month as f inner join exited as e on f.route_name = e.route_name
          where year(f.month_start) in (2023, 2025) group by all),
      p as (select yr, airline_group, round(100.0 * flights / sum(flights) over (partition by yr), 1) as pct from g)
      select (select count(*) from exited) || ' routes, '
             || (select sum(flights) from g where airline_group = 'Rex Group') || ' Rex flights: '
             || string_agg(airline_group || ' ' || pct, ' / ' order by airline_group, yr)
      from p where airline_group in ('Qantas Group', 'Virgin Australia Group')
    expected: "20 routes, 14163 Rex flights: Qantas Group 55.7 / Qantas Group 61.4 / Virgin Australia Group 36.4 / Virgin Australia Group 38.6"
  - id: rex_network_change
    statement: "Rex's whole network shrank 28% from 2023 to 2025"
    sql: >
      select round(100.0 * (sum(sectors_flown) filter (where year(month_start) = 2025)
                            / sum(sectors_flown) filter (where year(month_start) = 2023) - 1), 0)
      from marts.fct_airline_network_month where airline = 'Rex'
    expected: -28
    tolerance: 0.5
  - id: constant_reporter_shares
    statement: "Among airlines that reported every month of both years, Qantas Group's share rose from 59.8% to 62.1% and Rex's fell from 13.7% to 10.0%"
    sql: >
      with r as (
          select airline from marts.mart_market_share_monthly group by airline
          having count(*) filter (where year(month_start) = 2023 and sectors_flown > 0) = 12
             and count(*) filter (where year(month_start) = 2025 and sectors_flown > 0) = 12),
      g as (
          select year(s.month_start) as yr, s.airline_group, sum(s.sectors_flown) as f
          from marts.mart_market_share_monthly as s inner join r on s.airline = r.airline
          where year(s.month_start) in (2023, 2025) group by all),
      p as (select yr, airline_group, round(100.0 * f / sum(f) over (partition by yr), 1) as pct from g)
      select string_agg(airline_group || ' ' || pct, ' / ' order by airline_group, yr) from p
      where airline_group in ('Qantas Group', 'Rex Group')
    expected: "Qantas Group 59.8 / Qantas Group 62.1 / Rex Group 13.7 / Rex Group 10.0"
  - id: all_reporters_qantas_share
    statement: "On all reported flights, Qantas Group's share looks flat at 59.4% in both years"
    sql: >
      with g as (select year(month_start) as yr, airline_group, sum(sectors_flown) as f
                 from marts.mart_market_share_monthly where year(month_start) in (2023, 2025)
                 group by all),
      s as (select yr, round(100.0 * sum(f) filter (where airline_group = 'Qantas Group') / sum(f), 1) as share
            from g group by yr)
      select string_agg(cast(share as varchar), ' / ' order by yr) from s
    expected: "59.4 / 59.4"
  - id: hinterland_first_month
    statement: "Hinterland Aviation first reported to BITRE in March 2024"
    sql: >
      select strftime(first_reported_month, '%B %Y') from marts.dim_airline
      where airline = 'Hinterland Aviation'
    expected: "March 2024"
  - id: hinterland_2025_flights
    statement: "and flew 18,261 reported flights in 2025"
    sql: >
      select sum(sectors_flown) from marts.mart_market_share_monthly
      where airline = 'Hinterland Aviation' and year(month_start) = 2025
    expected: 18261
  - id: bonza_window
    statement: "Bonza reported from November 2023 to March 2024"
    sql: >
      select strftime(min(month_start), '%B %Y') || ' to ' || strftime(max(month_start), '%B %Y')
      from marts.mart_market_share_monthly where airline = 'Bonza' and sectors_flown > 0
    expected: "November 2023 to March 2024"
---

# After Rex's jet exit, did Qantas and Virgin take over?

![Group share of flights](../reports/figures/03_group_share.png)

## Answer
On the routes Rex left, yes, and mostly the Qantas Group. **Rex flew 9,050 flights on the
Sydney/Melbourne/Brisbane trunk routes in 2023** **and none in 2025**. **Total trunk flights
barely changed (100,867 in 2023, 100,380 in 2025)**, so Rex's flights were replaced, not
lost. **Qantas Group's trunk share rose from 55.2% to 62.1% and Virgin Australia's from
35.8% to 37.9%**. Within the Qantas Group the growth came from its other brands: **Jetstar
added 5,377 trunk flights and QantasLink 3,738, while Qantas itself flew 2,486 fewer**.
The trunk routes are the largest part, but the pattern holds on every route Rex left:
**across all 20 routes Rex flew in 2023 but not in 2025 (14,163 Rex flights), Qantas Group's
share rose from 55.7% to 61.4% and Virgin Australia Group's from 36.4% to 38.6%**. (Routes
that fell below BITRE's two-airline threshold after Rex left, such as Armidale-Sydney, drop
out of the data entirely.)

Across whole networks the direction is the same. **Rex's whole network shrank 28% from 2023
to 2025**. **Among airlines that reported every month of both years, Qantas Group's share
rose from 59.8% to 62.1% and Rex's fell from 13.7% to 10.0%.**

## The trap: new reporters hide the shift
**On all reported flights, Qantas Group's share looks flat at 59.4% in both years.** That
is an artefact of who reports to BITRE, not of who flies. **Hinterland Aviation first
reported to BITRE in March 2024** **and flew 18,261 reported flights in 2025**; Skytrans and
SmartLynx also joined during the period, and **Bonza reported from November 2023 to March
2024** before it stopped flying. New reporters enlarge the denominator, so every incumbent's
share appears to fall. Comparing a constant set of airlines removes this effect.

An earlier draft of this analysis concluded that smaller operators filled the gap. The
independent QA review showed that conclusion came from the reporting artefact above, and it
has been withdrawn.

## Evidence: share of reported flights (whole networks, all reporters)

| Group | 2019 | 2023 | 2024 | 2025 | 2026 YTD |
|---|---:|---:|---:|---:|---:|
| Qantas Group | 55.8% | 59.4% | 58.5% | 59.4% | 60.1% |
| Virgin Australia Group | 31.2% | 26.3% | 25.9% | 26.6% | 26.2% |
| Rex Group | 12.9% | 13.6% | 11.3% | 9.6% | 9.3% |
| Independent | 0.0% | 0.7% | 4.4% | 4.5% | 4.3% |

Source: `marts.mart_market_share_monthly` (sum of flights by group and year, divided by the
year's total). Use this table for the reporting picture; use the constant-reporter figures
above for competitive change.

## Caveats
- **Flights, not passengers or seats.** Rex's regional turboprops carry far fewer people per
  flight than a 737, so passenger share would look different. Jetstar's growth on the trunk
  routes adds more seats than the same number of QantasLink flights.
- **Competitive routes only.** BITRE covers routes with two or more airlines; routes that
  became single-airline after Rex's exit drop out of the data.
- Group assignment follows `dbt/seeds/airline_map.csv` (Rex = Regional Express + Rex Airlines).
- The data shows capacity, not causes: whether Qantas Group expanded *because* Rex left
  cannot be established from flight counts.
