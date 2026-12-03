-- Grain: one row per calendar month covered by the BITRE data.
with

bounds as (
    select
        min(month_start) as first_month,
        max(month_start) as last_month
    from {{ ref('stg_bitre__otp') }}
),

months as (
    select
        cast(unnest(generate_series(first_month, last_month, interval 1 month)) as date)
            as month_start
    from bounds
)

select
    month_start,
    year(month_start) as calendar_year,
    month(month_start) as month_number,
    strftime(month_start, '%b %Y') as month_label,
    strftime(month_start, '%b') as month_name,
    'Q' || quarter(month_start) as calendar_quarter,
    {{ australian_fy('month_start') }} as financial_year,
    case
        when month_start < date '2020-03-01' then '1. Pre-COVID'
        when month_start < date '2022-07-01' then '2. COVID disruption'
        else '3. Recovery & new normal'
    end as industry_era
from months
