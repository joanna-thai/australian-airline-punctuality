---
title: "Sydney-Melbourne in 2025: who should you book if you need to arrive on time?"
date: 2026-12-03
author: data-analyst-specialist (reviewed by statistical-methods-reviewer, aviation-domain-expert, qa-auditor)
data_as_of: "October 2026"
status: validated
claims:
  - id: syd_mel_busiest
    statement: "Melbourne-Sydney and Sydney-Melbourne were the two busiest routes in BITRE's data in 2025"
    sql: >
      select string_agg(route_name, ' | ' order by route_name) from (
          select route_name from marts.fct_route_month where year(month_start) = 2025
          group by route_name order by sum(sectors_flown) desc limit 2)
    expected: "Melbourne-Sydney | Sydney-Melbourne"
  - id: corridor_cancellation_rate
    statement: "4.32% of scheduled flights on the corridor were cancelled"
    sql: >
      select round(sum(cancellations) * 100.0 / sum(sectors_scheduled), 2) from marts.fct_route_month
      where route_name in ('Sydney-Melbourne', 'Melbourne-Sydney') and year(month_start) = 2025
    expected: 4.32
    tolerance: 0.005
  - id: other_routes_cancellation_rate
    statement: "against 2.28% on all other competitive routes"
    sql: >
      select round(sum(cancellations) * 100.0 / sum(sectors_scheduled), 2) from marts.fct_route_month
      where year(month_start) = 2025 and route_name not in ('Sydney-Melbourne', 'Melbourne-Sydney')
    expected: 2.28
    tolerance: 0.005
  - id: corridor_cx_by_airline
    statement: "Qantas cancelled 5.44% of its scheduled corridor flights, Jetstar 4.03% and Virgin Australia 3.19%"
    sql: >
      select string_agg(airline || ' ' || cx, ' / ' order by cx desc) from (
          select airline, round(sum(cancellations) * 100.0 / sum(sectors_scheduled), 2) as cx
          from marts.fct_route_month
          where route_name in ('Sydney-Melbourne', 'Melbourne-Sydney') and year(month_start) = 2025
            and airline in ('Qantas', 'Jetstar', 'Virgin Australia')
          group by airline)
    expected: "Qantas 5.44 / Jetstar 4.03 / Virgin Australia 3.19"
  - id: qantas_cx_months
    statement: "Qantas cancelled a higher share than Virgin Australia in 10 of 12 months"
    sql: >
      with m as (
          select month_start, airline, sum(cancellations) * 1.0 / sum(sectors_scheduled) as cx
          from marts.fct_route_month
          where route_name in ('Sydney-Melbourne', 'Melbourne-Sydney') and year(month_start) = 2025
          group by all)
      select count(*) filter (where q.cx > v.cx) || ' of ' || count(*)
      from m as q inner join m as v on q.month_start = v.month_start and v.airline = 'Virgin Australia'
      where q.airline = 'Qantas'
    expected: "10 of 12"
  - id: on_time_of_flown_range
    statement: "On BITRE's headline measure the three airlines were within 2.9 points of each other"
    sql: >
      with r as (
          select route_name, airline, sum(arrivals_on_time) * 100.0 / sum(sectors_flown) as rate
          from marts.fct_route_month
          where route_name in ('Sydney-Melbourne', 'Melbourne-Sydney')
            and year(month_start) = 2025 and airline in ('Qantas', 'Jetstar', 'Virgin Australia')
          group by route_name, airline)
      select round(max(spread), 1) from (
          select route_name, max(rate) - min(rate) as spread from r group by route_name)
    expected: 2.9
    tolerance: 0.05
  - id: strict_measure_spread
    statement: "Counting a cancellation as a failure, they were within 1.1 points of each other in either direction"
    sql: >
      with r as (
          select route_name, airline, sum(arrivals_on_time) * 100.0 / sum(sectors_scheduled) as rate
          from marts.fct_route_month
          where route_name in ('Sydney-Melbourne', 'Melbourne-Sydney')
            and year(month_start) = 2025 and airline in ('Qantas', 'Jetstar', 'Virgin Australia')
          group by route_name, airline)
      select round(max(spread), 1) from (
          select route_name, max(rate) - min(rate) as spread from r group by route_name)
    expected: 1.1
    tolerance: 0.05
---

# Sydney-Melbourne in 2025: who should you book if you need to arrive on time?

## Answer
On punctuality, it makes little difference. **On BITRE's headline measure the three
airlines were within 2.9 points of each other**, and **counting a cancellation as a failure,
they were within 1.1 points of each other in either direction**. Gaps that small are within
normal month-to-month variation, so no airline is clearly the most punctual on this corridor.

The one robust difference is cancellations. **Qantas cancelled 5.44% of its scheduled
corridor flights, Jetstar 4.03% and Virgin Australia 3.19%**, and **Qantas cancelled a
higher share than Virgin Australia in 10 of 12 months**, so this is a consistent pattern,
not one bad month. If the risk you most want to avoid is a cancelled flight, Virgin
Australia had the lowest rate in 2025, though its edge over Jetstar is not clear.

## Context
**Melbourne-Sydney and Sydney-Melbourne were the two busiest routes in BITRE's data in 2025.**
The corridor is unusually cancellation-prone: **4.32% of scheduled flights on the corridor
were cancelled**, **against 2.28% on all other competitive routes**.

## Evidence (2025, airlines with > 1,000 flights on the route)

| Direction | Airline | Flights flown | On time (of flown) | Cancelled (of scheduled) | On time (of scheduled) |
|---|---|---:|---:|---:|---:|
| SYD -> MEL | Qantas | 9,818 | 77.1% | 5.43% | 72.9% |
| SYD -> MEL | Jetstar | 5,743 | 76.8% | 4.12% | 73.6% |
| SYD -> MEL | Virgin Australia | 8,576 | 75.8% | 3.25% | 73.4% |
| MEL -> SYD | Qantas | 9,809 | 76.3% | 5.46% | 72.1% |
| MEL -> SYD | Jetstar | 5,745 | 75.2% | 3.95% | 72.2% |
| MEL -> SYD | Virgin Australia | 8,676 | 73.4% | 3.14% | 71.1% |

QantasLink flew about 50 flights each way and is excluded as too small to compare. Within
each direction, the on-time differences between airlines are a point or two, which is the
size of one bad weather month; read the table as "roughly level", not as a ranking.

## Method
`on time (of scheduled) = arrivals_on_time / sectors_scheduled`. This treats a cancellation
the same as a late arrival, which matches a traveller's experience. BITRE's headline
measure divides by flights *flown*, so cancelled flights drop out of the denominator.
Source: `marts.fct_route_month`.

## Caveats
- **Cancellation causes are not in the data.** A cancellation can be the airline's choice
  (consolidating flights) or forced (weather, air traffic control, Sydney's curfew and
  movement cap). Do not read the higher Qantas rate as intent.
- **Recording differs**: Qantas and Jetstar jets record times automatically (ACARS); Virgin
  Australia records manually. Sub-point on-time differences between them may be measurement.
- **Competitive routes only**: "all other competitive routes" means BITRE's routes with two or
  more airlines, not every domestic route.
- One year, one corridor; check other years before generalising.
