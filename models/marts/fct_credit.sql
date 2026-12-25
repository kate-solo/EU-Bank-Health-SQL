-- One row per bank, quarter and portfolio, in million euro.
select
    bank_id,
    period,
    portfolio_id,
    coalesce(sum(amount) filter (measure = 'gross_loans'), 0)           as gross_loans,
    coalesce(sum(amount) filter (measure = 'performing'), 0)            as performing,
    coalesce(sum(amount) filter (measure = 'non_performing'), 0)        as non_performing,
    coalesce(sum(amount) filter (measure = 'stage_2'), 0)               as stage_2,
    coalesce(sum(amount) filter (measure = 'provisions_on_npl'), 0)     as provisions_on_npl
from {{ ref('stg_credit_amount') }}
where portfolio_id <> 0
group by bank_id, period, portfolio_id
