-- Grain: one row per (airline, directional route, month) on BITRE's competitive routes.
-- Two leave-one-out benchmarks per row:
--   peer  = every OTHER airline on the same route in the same month;
--   rival = every airline outside the airline's corporate group on that route-month
--           (so Qantas is not benchmarked against Jetstar/QantasLink). Independents are
--           each their own group.
with

route_rows as (
    select
        *,
        case when airline_group = 'Independent' then airline else airline_group end
            as corporate_group
    from {{ ref('int_otp__enriched') }}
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

group_month_totals as (
    select
        route_name,
        month_start,
        corporate_group,
        cast(sum(sectors_flown) as bigint) as group_sectors_flown,
        cast(sum(arrivals_on_time) as bigint) as group_arrivals_on_time
    from route_rows
    group by route_name, month_start, corporate_group
),

with_peers as (
    select
        route_rows.*,
        totals.route_airlines_operating,
        totals.route_sectors_flown - route_rows.sectors_flown as peer_sectors_flown,
        totals.route_arrivals_on_time - route_rows.arrivals_on_time as peer_arrivals_on_time,
        totals.route_sectors_flown - grp.group_sectors_flown as rival_sectors_flown,
        totals.route_arrivals_on_time - grp.group_arrivals_on_time as rival_arrivals_on_time
    from route_rows
    inner join route_month_totals as totals
        on
            route_rows.route_name = totals.route_name
            and route_rows.month_start = totals.month_start
    inner join group_month_totals as grp
        on
            route_rows.route_name = grp.route_name
            and route_rows.month_start = grp.month_start
            and route_rows.corporate_group = grp.corporate_group
)

select
    airline,
    airline_group,
    corporate_group,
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
    end as expected_arrivals_on_time,
    rival_sectors_flown,
    rival_arrivals_on_time,
    {{ safe_divide('rival_arrivals_on_time', 'rival_sectors_flown') }} as rival_on_time_rate,
    rival_sectors_flown > 0 and sectors_flown > 0 as is_contested_by_rival,
    case
        when rival_sectors_flown > 0
            then sectors_flown * {{ safe_divide('rival_arrivals_on_time', 'rival_sectors_flown') }}
    end as expected_arrivals_on_time_vs_rivals
from with_peers
