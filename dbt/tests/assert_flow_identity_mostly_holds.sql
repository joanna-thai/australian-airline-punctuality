-- Scheduled = flown + cancelled should hold for almost every row. A handful of upstream
-- exceptions are tolerated; a jump means a parsing or mapping regression.
{{ config(severity='warn', warn_if='>50', error_if='>200') }}

select *
from {{ ref('int_otp__enriched') }}
where sectors_scheduled <> sectors_flown + cancellations
