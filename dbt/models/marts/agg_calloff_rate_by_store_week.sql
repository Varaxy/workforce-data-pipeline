select
    store_id,
    date_trunc('week', shift_date)::date as week_start,
    count(*)                              as scheduled_shifts,
    sum(is_calloff)                       as calloffs,
    round(100.0 * sum(is_calloff) / count(*), 2) as calloff_rate_pct
from {{ ref('fct_shifts') }}
group by 1, 2
order by 1, 2
