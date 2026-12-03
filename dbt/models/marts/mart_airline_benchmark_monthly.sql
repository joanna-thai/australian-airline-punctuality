-- Grain: one row per (airline, month). Competitive-route benchmark with route-mix adjustment.
-- All count columns are additive, so the annual mart re-aggregates from here.
with

route_month as (
    select * from {{ ref('fct_route_month') }}
),

airline_month as (
    select
        airline,
        any_value(airline_group) as airline_group,
        month_start,
        count(distinct route_name) filter (where sectors_flown > 0) as routes_operated,
        cast(sum(sectors_scheduled) as bigint) as sectors_scheduled,
        cast(sum(sectors_flown) as bigint) as sectors_flown,
        cast(sum(cancellations) as bigint) as cancellations,
        cast(sum(departures_on_time) as bigint) as departures_on_time,
        cast(sum(arrivals_on_time) as bigint) as arrivals_on_time,
        cast(sum(sectors_flown) filter (where is_contested) as bigint) as contested_sectors_flown,
        cast(sum(arrivals_on_time) filter (where is_contested) as bigint) as contested_arrivals_on_time,
        sum(expected_arrivals_on_time) filter (where is_contested) as expected_arrivals_on_time,
        cast(sum(sectors_flown) filter (where is_contested_by_rival) as bigint)
            as rival_contested_sectors_flown,
        cast(sum(arrivals_on_time) filter (where is_contested_by_rival) as bigint)
            as rival_contested_arrivals_on_time,
        sum(expected_arrivals_on_time_vs_rivals) filter (where is_contested_by_rival)
            as expected_arrivals_on_time_vs_rivals
    from route_month
    group by airline, month_start
),

industry as (
    select
        month_start,
        {{ safe_divide('sum(arrivals_on_time)', 'sum(sectors_flown)') }} as industry_on_time_rate,
        {{ safe_divide('sum(cancellations)', 'sum(sectors_scheduled)') }} as industry_cancellation_rate
    from route_month
    group by month_start
),

metrics as (
    select
        airline_month.*,
        {{ safe_divide('arrivals_on_time', 'sectors_flown') }} as on_time_arrival_rate,
        {{ wilson_lower('arrivals_on_time', 'sectors_flown') }} as on_time_arrival_rate_ci_low,
        {{ wilson_upper('arrivals_on_time', 'sectors_flown') }} as on_time_arrival_rate_ci_high,
        {{ safe_divide('departures_on_time', 'sectors_flown') }} as on_time_departure_rate,
        {{ safe_divide('cancellations', 'sectors_scheduled') }} as cancellation_rate,
        {{ safe_divide('contested_arrivals_on_time', 'contested_sectors_flown') }}
            as contested_on_time_rate,
        {{ safe_divide('expected_arrivals_on_time', 'contested_sectors_flown') }}
            as expected_on_time_rate,
        industry.industry_on_time_rate,
        industry.industry_cancellation_rate,
        airline_month.sectors_flown >= {{ var('min_sectors_for_ranking') }} as is_rankable
    from airline_month
    inner join industry on airline_month.month_start = industry.month_start
)

select
    *,
    -- Positive = beats peers on the same routes in the same month (percentage points / 100).
    contested_on_time_rate - expected_on_time_rate as mix_adjusted_gap,
    -- Same idea, but benchmarked only against airlines outside the corporate group.
    {{ safe_divide('rival_contested_arrivals_on_time - expected_arrivals_on_time_vs_rivals',
                   'rival_contested_sectors_flown') }} as rival_adjusted_gap,
    on_time_arrival_rate - industry_on_time_rate as raw_gap_vs_industry,
    case
        when is_rankable
            then
                rank() over (
                    partition by month_start, is_rankable order by on_time_arrival_rate desc
                )
    end as rank_raw
from metrics
