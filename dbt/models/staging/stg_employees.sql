with src as (select * from {{ source('raw','employees') }})
select
    employee_id,
    full_name,
    home_store_id,
    department,
    role,
    employment_type,
    cast(hire_date as date) as hire_date
from src
