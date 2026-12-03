-- Grain: one row per (airline, month) using BITRE's whole-network totals ("All Ports").
-- This covers each airline's full reported network, not only the competitive routes.
select
    airline,
    airline_group,
    business_model,
    month_start,
    sectors_scheduled,
    sectors_flown,
    cancellations,
    departures_on_time,
    arrivals_on_time,
    arrivals_delayed,
    {{ safe_divide('arrivals_on_time', 'sectors_flown') }} as on_time_arrival_rate,
    {{ safe_divide('cancellations', 'sectors_scheduled') }} as cancellation_rate
from {{ ref('int_otp__enriched') }}
where is_network_total
