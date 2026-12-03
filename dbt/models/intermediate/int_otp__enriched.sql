-- Grain: one row per (route, canonical airline, month), excluding BITRE's "All Airlines" totals.
-- Adds canonical airline attributes and derived counts used by every downstream mart.
with

otp as (
    select * from {{ ref('stg_bitre__otp') }}
    where not is_all_airlines
),

airline_map as (
    select * from {{ ref('airline_map') }}
),

joined as (
    select
        otp.route_name,
        otp.origin_port,
        otp.destination_port,
        otp.is_network_total,
        otp.month_start,
        otp.airline_raw,
        airline_map.airline,
        airline_map.airline_group,
        airline_map.business_model,
        otp.sectors_scheduled,
        otp.sectors_flown,
        otp.cancellations,
        -- Upstream occasionally reports more on-time flights than flights flown
        -- (2 rows at build time, e.g. Qantas DRW-SYD Aug 2004). Cap and flag; see docs/data_quality.md.
        least(otp.departures_on_time, otp.sectors_flown) as departures_on_time,
        otp.departures_delayed,
        least(otp.arrivals_on_time, otp.sectors_flown) as arrivals_on_time,
        otp.arrivals_delayed,
        (
            otp.arrivals_on_time > otp.sectors_flown
            or otp.departures_on_time > otp.sectors_flown
        ) as has_capped_on_time_count
    from otp
    inner join airline_map
        on otp.airline_raw = airline_map.airline_raw
),

-- Two raw labels can map to one canonical airline in the same month (e.g. a rebrand
-- month). Re-aggregate so the grain is guaranteed to be route x airline x month.
aggregated as (
    select
        route_name,
        origin_port,
        destination_port,
        is_network_total,
        month_start,
        airline,
        airline_group,
        business_model,
        cast(sum(sectors_scheduled) as bigint) as sectors_scheduled,
        cast(sum(sectors_flown) as bigint) as sectors_flown,
        cast(sum(cancellations) as bigint) as cancellations,
        cast(sum(departures_on_time) as bigint) as departures_on_time,
        cast(sum(departures_delayed) as bigint) as departures_delayed,
        cast(sum(arrivals_on_time) as bigint) as arrivals_on_time,
        cast(sum(arrivals_delayed) as bigint) as arrivals_delayed,
        bool_or(has_capped_on_time_count) as has_capped_on_time_count
    from joined
    group by all
)

select
    *,
    -- Flown sectors that are neither on time nor delayed: diversions or reporting gaps.
    sectors_flown - arrivals_on_time - arrivals_delayed as arrivals_unclassified
from aggregated
