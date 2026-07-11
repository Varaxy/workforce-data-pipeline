select
    sh.shift_id,
    sh.shift_date,
    sh.employee_id,
    sh.store_id,
    sh.department,
    sh.role,
    sh.scheduled_hours,
    sh.status,
    sh.is_calloff,
    extract(hour from sh.scheduled_start) as start_hour,
    date_diff('day', e.hire_date, sh.shift_date) as tenure_days_at_shift,
    d.day_of_week,
    d.is_weekend
from {{ ref('stg_shifts') }} sh
left join {{ ref('stg_employees') }} e on sh.employee_id = e.employee_id
left join {{ ref('dim_date') }} d on sh.shift_date = d.date_day
