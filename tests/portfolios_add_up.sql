-- If the codes are decoded correctly, the main portfolios add up to the EBA's own total for every bank, quarter and measure.
-- Tolerance: 1 million euro or 0.01%.
with total as (
    select bank_id, period, measure, sum(amount) as amount from {{ ref('stg_credit_amount') }} where portfolio_id = 0 group by all
),

parts as (
    select s.bank_id, s.period, s.measure, sum(s.amount) as amount
    from {{ ref('stg_credit_amount') }} as s
    join {{ ref('dim_portfolio') }}     as p on p.portfolio_id = s.portfolio_id
    where p.portfolio_level = 'Main' and s.portfolio_id <> 900
    group by all
)

select t.*, p.amount as sum_of_parts
from total      as t
left join parts as p on (p.bank_id, p.period, p.measure) = (t.bank_id, t.period, t.measure)
where p.amount is null or abs(t.amount - p.amount) > greatest(1, 0.0001 * abs(t.amount))
