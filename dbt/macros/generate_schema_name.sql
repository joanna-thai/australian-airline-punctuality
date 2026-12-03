{#- Use the configured schema name as-is (staging, marts, ...) instead of dbt's
    default "<target>_<schema>" prefixing. Keeps Power BI and SQL references stable. -#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ custom_schema_name if custom_schema_name is not none else target.schema }}
{%- endmacro %}
