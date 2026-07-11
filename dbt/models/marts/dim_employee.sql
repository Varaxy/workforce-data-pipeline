select
    e.employee_id,
    e.full_name,
    e.department,
    e.role,
    e.employment_type,
    e.hire_date,
    s.store_id,
    s.store_name,
    s.region,
    date_diff('day', e.hire_date, current_date) as tenure_days
from {{ ref('stg_employees') }} e
left join {{ ref('stg_stores') }} s on e.home_store_id = s.store_id
