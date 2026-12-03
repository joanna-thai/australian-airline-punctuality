-- Grain: one row per (airline, directional route, month) on BITRE's competitive routes.
-- Adds the leave-one-out "peer" on-time rate: how every OTHER airline performed on the
-- same route in the same month. That peer rate is the benchmark for route-mix adjustment.
with

route_rows as (
    select * from {{ ref('int_otp__enriched') }}
    where not is_network_total
),

route_month_totals as (
    select
        route_name,
        month_start,
        cast(sum(sectors_flown) as bigint) as route_sectors_flown,
        cast(sum(arrivals_on_time) as bigint) as route_arrivals_on_time,
        count(*) filter (where sectors_flown > 0) as route_airlines_operating
    from route_rows
    group by route_name, month_start
),

with_peers as (
    select
        route_rows.*,
        totals.route_airlines_operating,
        totals.route_sectors_flown - route_rows.sectors_flown as peer_sectors_flown,
        totals.route_arrivals_on_time - route_rows.arrivals_on_time as peer_arrivals_on_time
    from route_rows
    inner join route_month_totals as totals
        on
            route_rows.route_name = totals.route_name
            and route_rows.month_start = totals.month_start
)

select
    airline,
    airline_group,
    route_name,
    month_start,
    sectors_scheduled,
    sectors_flown,
    cancellations,
    departures_on_time,
    departures_delayed,
    arrivals_on_time,
    arrivals_delayed,
    arrivals_unclassified,
    route_airlines_operating,
    peer_sectors_flown,
    peer_arrivals_on_time,
    {{ safe_divide('peer_arrivals_on_time', 'peer_sectors_flown') }} as peer_on_time_rate,
    peer_sectors_flown > 0 and sectors_flown > 0 as is_contested,
    -- On-time arrivals this airline would have had at its peers' rate on the same flights.
    case
        when peer_sectors_flown > 0
            then sectors_flown * {{ safe_divide('peer_arrivals_on_time', 'peer_sectors_flown') }}
    end as expected_arrivals_on_time
from with_peers
