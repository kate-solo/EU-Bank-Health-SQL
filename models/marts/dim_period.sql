select
    period,
    last_day(strptime(period::varchar, '%Y%m')::date)                   as period_end,
    strftime(strptime(period::varchar, '%Y%m')::date, '%b %Y')          as period_name,
    row_number() over (order by period)                                 as period_number
from (select distinct period from {{ ref('stg_credit_amount') }})
