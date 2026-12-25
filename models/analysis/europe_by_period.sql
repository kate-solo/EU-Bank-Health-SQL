-- The four health measures for all reporting banks together. Same definitions as the EBA Risk Dashboard.
with credit as (
    select
        f.period,
        sum(f.gross_loans)                                                           as gross_loans,
        sum(f.non_performing) / sum(f.gross_loans)                                   as npl_ratio,
        sum(f.provisions_on_npl) / sum(f.non_performing)                             as coverage_ratio
    from {{ ref('fct_credit') }}    as f
    join {{ ref('dim_portfolio') }} as p on p.portfolio_id = f.portfolio_id
    where p.portfolio_level = 'Main'
    group by f.period
),

stages as (
    select period, sum(amount) filter (stage = 2) / sum(amount) as stage_2_share_amortised from {{ ref('stg_stage_amount') }} group by period
),

capital as (
    select period, sum(cet1_capital) / sum(risk_exposure) as cet1_ratio, count(*) as banks_with_capital from {{ ref('fct_capital') }} group by period
)

select c.period, c.gross_loans, c.npl_ratio, c.coverage_ratio, s.stage_2_share_amortised, k.cet1_ratio, k.banks_with_capital
from credit       as c
join stages       as s on s.period = c.period
join capital      as k on k.period = c.period
