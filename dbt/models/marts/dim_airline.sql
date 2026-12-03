-- Grain: one row per canonical airline.
with

airlines as (
    select distinct
        airline,
        airline_group,
        business_model
    from {{ ref('airline_map') }}
),

activity as (
    select
        airline,
        min(month_start) as first_reported_month,
        max(month_start) as last_reported_month,
        cast(sum(sectors_flown) as bigint) as lifetime_sectors_flown
    from {{ ref('int_otp__enriched') }}
    where is_network_total
    group by airline
),

latest as (
    select max(month_start) as latest_month from {{ ref('stg_bitre__otp') }}
)

select
    airlines.airline,
    airlines.airline_group,
    airlines.business_model,
    activity.first_reported_month,
    activity.last_reported_month,
    activity.lifetime_sectors_flown,
    coalesce(activity.last_reported_month = latest.latest_month, false) as is_currently_reporting
from airlines
left join activity on airlines.airline = activity.airline
cross join latest
