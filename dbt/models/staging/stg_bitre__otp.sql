-- Grain: one row per (route, airline, month) exactly as published by BITRE.
-- Staging only renames, trims and casts. No filtering of business meaning happens here.
with

source as (
    select * from {{ source('raw', 'bitre_otp') }}
),

renamed as (
    select
        trim(route) as route_name,
        trim(departing_port) as origin_port,
        trim(arriving_port) as destination_port,
        trim(airline) as airline_raw,
        make_date(cast(year as integer), cast(month_num as integer), 1) as month_start,
        cast(sectors_scheduled as integer) as sectors_scheduled,
        cast(sectors_flown as integer) as sectors_flown,
        cast(cancellations as integer) as cancellations,
        cast(departures_on_time as integer) as departures_on_time,
        cast(departures_delayed as integer) as departures_delayed,
        cast(arrivals_on_time as integer) as arrivals_on_time,
        cast(arrivals_delayed as integer) as arrivals_delayed,
        trim(route) = 'All Ports-All Ports' as is_network_total,
        trim(airline) = 'All Airlines' as is_all_airlines
    from source
    where nullif(trim(route), '') is not null
)

select * from renamed
