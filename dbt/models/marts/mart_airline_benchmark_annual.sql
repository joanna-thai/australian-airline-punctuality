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
        sum(expected_arrivals_on_time) as expected_arrivals_on_time,
        cast(sum(rival_contested_sectors_flown) as bigint) as rival_contested_sectors_flown,
        cast(sum(rival_contested_arrivals_on_time) as bigint) as rival_contested_arrivals_on_time,
        sum(expected_arrivals_on_time_vs_rivals) as expected_arrivals_on_time_vs_rivals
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
        annual.sectors_flown >= 12 * {{ var('min_sectors_for_ranking') }}
        and annual.months_reported >= {{ var('min_months_for_ranking') }} as is_rankable,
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
        on_time_arrival_rate - industry_on_time_rate as raw_gap_vs_industry,
        {{ safe_divide('rival_contested_arrivals_on_time - expected_arrivals_on_time_vs_rivals',
                       'rival_contested_sectors_flown') }} as rival_adjusted_gap
    from metrics
),

-- Uncertainty for the gaps. Delays cluster by day and month (weather, air traffic control),
-- so flights are not independent. Treat each month as a cluster and use the
-- cluster-robust standard error of a ratio estimator:
--   SE = sqrt(n / (n - 1) * sum_m (excess_m - gap * contested_m)^2) / sum_m contested_m
-- With only n <= 12 clusters, intervals use Student t with n - 1 degrees of freedom.
t_critical as (
    select
        degrees_of_freedom,
        t_critical
    from {{ ref('t_critical_95') }}
),

cluster_se as (
    select
        monthly.airline,
        year(monthly.month_start) as calendar_year,
        count(*) as gap_clusters,
        count(*) filter (where monthly.rival_contested_sectors_flown > 0) as rival_gap_clusters,
        sqrt(
            count(*) / nullif(count(*) - 1, 0)
            * sum(power(
                (monthly.contested_arrivals_on_time - monthly.expected_arrivals_on_time)
                - with_gaps.mix_adjusted_gap * monthly.contested_sectors_flown, 2
            ))
        ) / nullif(sum(monthly.contested_sectors_flown), 0) as mix_adjusted_gap_se,
        sqrt(
            count(*) filter (where monthly.rival_contested_sectors_flown > 0)
            / nullif(count(*) filter (where monthly.rival_contested_sectors_flown > 0) - 1, 0)
            * sum(power(
                (monthly.rival_contested_arrivals_on_time - monthly.expected_arrivals_on_time_vs_rivals)
                - with_gaps.rival_adjusted_gap * monthly.rival_contested_sectors_flown, 2
            )) filter (where monthly.rival_contested_sectors_flown > 0)
        ) / nullif(sum(monthly.rival_contested_sectors_flown), 0) as rival_adjusted_gap_se
    from monthly
    inner join with_gaps
        on
            monthly.airline = with_gaps.airline
            and year(monthly.month_start) = with_gaps.calendar_year
    where monthly.contested_sectors_flown > 0
    group by monthly.airline, year(monthly.month_start)
),

with_se as (
    select
        with_gaps.*,
        cluster_se.gap_clusters,
        cluster_se.mix_adjusted_gap_se,
        with_gaps.mix_adjusted_gap
        - coalesce(t_gap.t_critical, {{ var('ci_z') }}) * cluster_se.mix_adjusted_gap_se
            as mix_adjusted_gap_ci_low,
        with_gaps.mix_adjusted_gap
        + coalesce(t_gap.t_critical, {{ var('ci_z') }}) * cluster_se.mix_adjusted_gap_se
            as mix_adjusted_gap_ci_high,
        cluster_se.rival_adjusted_gap_se,
        with_gaps.rival_adjusted_gap
        - coalesce(t_rival.t_critical, {{ var('ci_z') }}) * cluster_se.rival_adjusted_gap_se
            as rival_adjusted_gap_ci_low,
        with_gaps.rival_adjusted_gap
        + coalesce(t_rival.t_critical, {{ var('ci_z') }}) * cluster_se.rival_adjusted_gap_se
            as rival_adjusted_gap_ci_high
    from with_gaps
    left join cluster_se
        on
            with_gaps.airline = cluster_se.airline
            and with_gaps.calendar_year = cluster_se.calendar_year
    left join t_critical as t_gap
        on cluster_se.gap_clusters - 1 = t_gap.degrees_of_freedom
    left join t_critical as t_rival
        on cluster_se.rival_gap_clusters - 1 = t_rival.degrees_of_freedom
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
    end as rank_cancellations,
    case
        when is_rankable
            then
                rank() over (partition by calendar_year, is_rankable order by rival_adjusted_gap desc)
    end as rank_rival_adjusted
from with_se
