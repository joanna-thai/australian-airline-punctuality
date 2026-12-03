-- Grain: one row per (airline, calendar year). Headline benchmark used by the dashboard,
-- Power BI and every /analyze answer about "who is most punctual".
with

monthly as (
    select * from {{ ref('mart_airline_benchmark_monthly') }}
),

latest as (
    select max(month_start) as latest_month from monthly
),

annual as (
    select
        airline,
        any_value(airline_group) as airline_group,
        year(month_start) as calendar_year,
        count(distinct month_start) as months_reported,
        max(routes_operated) as max_routes_operated,
        cast(sum(sectors_scheduled) as bigint) as sectors_scheduled,
        cast(sum(sectors_flown) as bigint) as sectors_flown,
        cast(sum(cancellations) as bigint) as cancellations,
        cast(sum(departures_on_time) as bigint) as departures_on_time,
        cast(sum(arrivals_on_time) as bigint) as arrivals_on_time,
        cast(sum(contested_sectors_flown) as bigint) as contested_sectors_flown,
        cast(sum(contested_arrivals_on_time) as bigint) as contested_arrivals_on_time,
        sum(expected_arrivals_on_time) as expected_arrivals_on_time
    from monthly
    group by airline, year(month_start)
),

industry as (
    select
        year(month_start) as calendar_year,
        {{ safe_divide('sum(arrivals_on_time)', 'sum(sectors_flown)') }} as industry_on_time_rate,
        {{ safe_divide('sum(cancellations)', 'sum(sectors_scheduled)') }} as industry_cancellation_rate
    from monthly
    group by year(month_start)
),

metrics as (
    select
        annual.*,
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
        annual.sectors_flown >= 12 * {{ var('min_sectors_for_ranking') }} as is_rankable,
        annual.calendar_year = year(latest.latest_month)
        and month(latest.latest_month) < 12 as is_partial_year
    from annual
    inner join industry on annual.calendar_year = industry.calendar_year
    cross join latest
),

with_gaps as (
    select
        *,
        contested_on_time_rate - expected_on_time_rate as mix_adjusted_gap,
        on_time_arrival_rate - industry_on_time_rate as raw_gap_vs_industry
    from metrics
)

select
    *,
    case
        when is_rankable
            then
                rank() over (partition by calendar_year, is_rankable order by on_time_arrival_rate desc)
    end as rank_raw,
    case
        when is_rankable
            then
                rank() over (partition by calendar_year, is_rankable order by mix_adjusted_gap desc)
    end as rank_mix_adjusted,
    case
        when is_rankable
            then
                rank() over (partition by calendar_year, is_rankable order by cancellation_rate asc)
    end as rank_cancellations
from with_gaps
