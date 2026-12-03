-- Grain: one row per BITRE port (airport).
select
    ports.port_name,
    ports.iata_code,
    ports.state,
    airports.airport_name,
    airports.latitude,
    airports.longitude
from {{ ref('airports') }} as ports
left join {{ ref('stg_ourairports__airports') }} as airports
    on ports.iata_code = airports.iata_code
