with bounds as (
    select min(shift_date) as d0, max(shift_date) as d1 from {{ ref('stg_shifts') }}
),
days as (
    select unnest(generate_series(d0, d1, interval 1 day))::date as date_day
    from bounds
)
select
    date_day,
    extract(year  from date_day)            as year,
    extract(month from date_day)            as month,
    extract(day   from date_day)            as day_of_month,
    extract(dow   from date_day)            as day_of_week,   -- 0=Sun in duckdb
    dayname(date_day)                       as day_name,
    case when extract(dow from date_day) in (0,6) then true else false end as is_weekend
from days
