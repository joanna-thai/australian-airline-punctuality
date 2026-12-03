-- Grain: one row per (directional route, month). Competitive intensity on each route.
with

route_month as (
    select * from {{ ref('fct_route_month') }}
    where sectors_flown > 0
),

shares as (
    select
        route_name,
        month_start,
        airline,
        sectors_flown,
        arrivals_on_time,
        cancellations,
        sectors_scheduled,
        sectors_flown::double / sum(sectors_flown) over (partition by route_name, month_start)
            as airline_route_share
    from route_month
),

ranked as (
    select
        *,
        row_number() over (
            partition by route_name, month_start order by sectors_flown desc, airline asc
        ) as share_rank
    from shares
)

select
    route_name,
    month_start,
    (count(*))::bigint as airlines_operating,
    (sum(sectors_flown))::bigint as sectors_flown,
    (sum(sectors_scheduled))::bigint as sectors_scheduled,
    {{ safe_divide('sum(arrivals_on_time)', 'sum(sectors_flown)') }} as on_time_arrival_rate,
    {{ safe_divide('sum(cancellations)', 'sum(sectors_scheduled)') }} as cancellation_rate,
    -- Herfindahl-Hirschman Index on a 0-10,000 scale; above 2,500 = highly concentrated.
    round(sum(power(airline_route_share * 100, 2)), 0) as hhi,
    max(airline) filter (where share_rank = 1) as leading_airline,
    max(airline_route_share) as leading_airline_share
from ranked
group by route_name, month_start
