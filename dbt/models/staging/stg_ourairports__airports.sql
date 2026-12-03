-- Grain: one row per Australian airport with an IATA code.
with

source as (
    select * from {{ source('raw', 'ourairports_au') }}
),

renamed as (
    select
        upper(trim(iata_code)) as iata_code,
        trim(name) as airport_name,
        trim(municipality) as municipality,
        cast(latitude_deg as double) as latitude,
        cast(longitude_deg as double) as longitude,
        replace(trim(iso_region), 'AU-', '') as iso_state,
        trim(type) as airport_type
    from source
    where nullif(trim(iata_code), '') is not null
),

-- A handful of IATA codes are shared by closed and open airports; keep the open, larger one.
ranked as (
    select
        *,
        row_number() over (
            partition by iata_code
            order by
                case airport_type
                    when 'large_airport' then 1
                    when 'medium_airport' then 2
                    when 'small_airport' then 3
                    else 4
                end
        ) as rn
    from renamed
)

select
    iata_code,
    airport_name,
    municipality,
    latitude,
    longitude,
    iso_state,
    airport_type
from ranked
where rn = 1
