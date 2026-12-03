{#- Reusable metric expressions. Keep every rate definition here so SQL, Python and
    Power BI all agree on the same formula (see docs/metrics.md). -#}

{% macro safe_divide(numerator, denominator) -%}
    ({{ numerator }})::double / nullif({{ denominator }}, 0)
{%- endmacro %}

{#- Wilson score interval for a binomial proportion x/n. Better than the normal
    approximation for rates near 0 or 1 and for small n. -#}
{% macro wilson_lower(successes, trials, z=var('ci_z')) -%}
    case when {{ trials }} > 0 then
        (
            ({{ successes }})::double / {{ trials }}
            + {{ z }} * {{ z }} / (2.0 * {{ trials }})
            - {{ z }} * sqrt(
                (({{ successes }})::double / {{ trials }})
                * (1 - ({{ successes }})::double / {{ trials }}) / {{ trials }}
                + {{ z }} * {{ z }} / (4.0 * {{ trials }} * {{ trials }})
            )
        ) / (1 + {{ z }} * {{ z }} / {{ trials }})
    end
{%- endmacro %}

{% macro wilson_upper(successes, trials, z=var('ci_z')) -%}
    case when {{ trials }} > 0 then
        (
            ({{ successes }})::double / {{ trials }}
            + {{ z }} * {{ z }} / (2.0 * {{ trials }})
            + {{ z }} * sqrt(
                (({{ successes }})::double / {{ trials }})
                * (1 - ({{ successes }})::double / {{ trials }}) / {{ trials }}
                + {{ z }} * {{ z }} / (4.0 * {{ trials }} * {{ trials }})
            )
        ) / (1 + {{ z }} * {{ z }} / {{ trials }})
    end
{%- endmacro %}

{#- Great-circle distance in kilometres. -#}
{% macro haversine_km(lat1, lon1, lat2, lon2) -%}
    2 * 6371.0 * asin(sqrt(
        power(sin(radians({{ lat2 }} - {{ lat1 }}) / 2), 2)
        + cos(radians({{ lat1 }})) * cos(radians({{ lat2 }}))
        * power(sin(radians({{ lon2 }} - {{ lon1 }}) / 2), 2)
    ))
{%- endmacro %}

{#- Australian financial year label: Jul 2024 - Jun 2025 => 'FY2025'. -#}
{% macro australian_fy(date_col) -%}
    'FY' || cast(year({{ date_col }}) + case when month({{ date_col }}) >= 7 then 1 else 0 end as varchar)
{%- endmacro %}
