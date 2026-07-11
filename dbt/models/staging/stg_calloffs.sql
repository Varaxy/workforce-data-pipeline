select
    calloff_id,
    employee_id,
    store_id,
    shift_id,
    cast(calloff_date as date) as calloff_date,
    reason,
    hours_lost
from {{ source('raw','calloffs') }}
