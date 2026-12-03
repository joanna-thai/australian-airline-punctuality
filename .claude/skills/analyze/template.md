---
title: "<Question as asked>"
date: YYYY-MM-DD
author: data-analyst-specialist (reviewed by statistical-methods-reviewer, aviation-domain-expert)
data_as_of: "<latest BITRE month>"
status: validated
claims:
  - id: headline
    statement: "<the sentence the number appears in>"
    sql: >
      select round(on_time_arrival_rate * 100, 1)
      from marts.mart_airline_benchmark_annual
      where airline = 'Qantas' and calendar_year = 2025
    expected: 77.3
    tolerance: 0.05
---

# <Question>

## Answer
<Two or three sentences. Lead with the answer and the number.>

## Definition
- Metric: <exact definition, link docs/metrics.md>
- Population: <BITRE competitive routes | whole network>
- Period: <...>; partial year? <yes/no>

## Evidence
<Table or chart. Each number appears in `claims:`.>

## Method
<SQL summary; why raw vs mix-adjusted; sample-size rules.>

## Caveats
- Competitive routes only (two or more airlines, >= 8,000 passengers a month).
- Flights, not passengers. Recording methods differ (ACARS vs manual).
- <question-specific caveats>

## Reproduce
```bash
uv run bench sql "<main query>"
uv run bench validate
```
