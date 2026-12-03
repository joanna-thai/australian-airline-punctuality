-- Grain: one row per (airline, month). Share of all sectors flown by BITRE-reporting
-- airlines across their whole networks. Reporting airlines carry the vast majority of
-- domestic passengers, but this is a share of flights, not of passengers or seats.
with

network as (
    select * from {{ ref('fct_airline_network_month') }}
),

totals as (
    select
        month_start,
        cast(sum(sectors_flown) as bigint) as industry_sectors_flown
    from network
    group by month_start
),

groups as (
    select
        month_start,
        airline_group,
        cast(sum(sectors_flown) as bigint) as group_sectors_flown
    from network
    group by month_start, airline_group
)

select
    network.airline,
    network.airline_group,
    network.month_start,
    network.sectors_flown,
    groups.group_sectors_flown,
    totals.industry_sectors_flown,
    {{ safe_divide('network.sectors_flown', 'totals.industry_sectors_flown') }} as airline_share,
    {{ safe_divide('groups.group_sectors_flown', 'totals.industry_sectors_flown') }} as group_share
from network
inner join totals on network.month_start = totals.month_start
inner join groups
    on
        network.month_start = groups.month_start
        and network.airline_group = groups.airline_group
