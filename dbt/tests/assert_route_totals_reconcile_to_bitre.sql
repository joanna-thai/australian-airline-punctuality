-- BITRE publishes an "All Airlines" total for every route-month. Our airline-level rows
-- must add up to it. Small upstream discrepancies exist (3 of ~30k route-months at build
-- time), so this warns rather than fails unless the gap is material.
{{ config(severity='warn', warn_if='>0', error_if='>10') }}

with

airline_rows as (
    select route_name, month_start, sum(sectors_flown) as sectors_flown
    from {{ ref('stg_bitre__otp') }}
    where not is_all_airlines and not is_network_total
    group by route_name, month_start
),

published_totals as (
    select route_name, month_start, sectors_flown
    from {{ ref('stg_bitre__otp') }}
    where is_all_airlines and not is_network_total
)

select
    coalesce(t.route_name, a.route_name) as route_name,
    coalesce(t.month_start, a.month_start) as month_start,
    t.sectors_flown as published_sectors_flown,
    a.sectors_flown as summed_sectors_flown
from published_totals as t
full outer join airline_rows as a
    on t.route_name = a.route_name and t.month_start = a.month_start
where coalesce(t.sectors_flown, -1) <> coalesce(a.sectors_flown, -1)
