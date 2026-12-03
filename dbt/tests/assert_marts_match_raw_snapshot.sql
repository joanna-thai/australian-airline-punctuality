-- Reconciliation to source: total sectors flown on competitive routes in the benchmark
-- mart must equal the raw snapshot exactly. Catches join fan-out or dropped rows.
with

raw_total as (
    select sum(cast(sectors_flown as bigint)) as sectors_flown
    from {{ source('raw', 'bitre_otp') }}
    where airline <> 'All Airlines' and route <> 'All Ports-All Ports'
      and nullif(trim(route), '') is not null
),

mart_total as (
    select sum(sectors_flown) as sectors_flown
    from {{ ref('mart_airline_benchmark_monthly') }}
)

select raw_total.sectors_flown as raw_sectors, mart_total.sectors_flown as mart_sectors
from raw_total
cross join mart_total
where raw_total.sectors_flown <> mart_total.sectors_flown
