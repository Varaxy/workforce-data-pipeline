with src as (select * from {{ source('raw','shifts') }})
select
    shift_id,
    employee_id,
    store_id,
    cast(shift_date as date)            as shift_date,
    cast(scheduled_start as timestamp)  as scheduled_start,
    cast(scheduled_end   as timestamp)  as scheduled_end,
    role,
    department,
    status,
    scheduled_hours,
    case when status = 'called_off' then 1 else 0 end as is_calloff
from src
