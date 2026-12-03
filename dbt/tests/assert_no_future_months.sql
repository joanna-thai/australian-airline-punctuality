-- Data cannot describe months that have not happened yet.
select month_start
from {{ ref('dim_month') }}
where month_start > current_date
