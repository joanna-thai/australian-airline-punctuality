-- Grain: one row per directional route (e.g. Sydney-Melbourne and Melbourne-Sydney are two rows).
with

routes as (
    select distinct
        route_name,
        origin_port,
        destination_port
    from {{ ref('int_otp__enriched') }}
    where not is_network_total
),

ports as (
    select * from {{ ref('dim_port') }}
),

joined as (
    select
        routes.route_name,
        routes.origin_port,
        routes.destination_port,
        origin.iata_code as origin_iata,
        destination.iata_code as destination_iata,
        origin.state as origin_state,
        destination.state as destination_state,
        origin.latitude as origin_latitude,
        origin.longitude as origin_longitude,
        destination.latitude as destination_latitude,
        destination.longitude as destination_longitude,
        least(routes.origin_port, routes.destination_port)
        || ' - ' || greatest(routes.origin_port, routes.destination_port) as city_pair,
        {{ haversine_km('origin.latitude', 'origin.longitude',
                        'destination.latitude', 'destination.longitude') }} as distance_km
    from routes
    left join ports as origin on routes.origin_port = origin.port_name
    left join ports as destination on routes.destination_port = destination.port_name
)

select
    route_name,
    origin_iata || '-' || destination_iata as route_code,
    city_pair,
    origin_port,
    destination_port,
    origin_iata,
    destination_iata,
    origin_state,
    destination_state,
    origin_latitude,
    origin_longitude,
    destination_latitude,
    destination_longitude,
    round(distance_km, 0) as distance_km,
    case
        when distance_km < 600 then 'Short haul (<600 km)'
        when distance_km < 1500 then 'Medium haul (600-1500 km)'
        else 'Long haul (1500+ km)'
    end as distance_band,
    origin_state <> destination_state as is_interstate
from joined
