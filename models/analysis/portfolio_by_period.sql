-- Stage 2 share, NPL ratio and coverage per portfolio and quarter, for three groups of banks:
--   everybody      all banks, including the anonymous group (the headline)
--   same banks     only banks present by name in all four quarters
--   named banks    every bank with a name, whoever that is in the quarter (WRONG for a comparison over time)
with labelled as (
    select f.*, b.is_group, b.is_in_every_period
    from {{ ref('fct_credit') }} as f
    join {{ ref('dim_bank') }}   as b on b.bank_id = f.bank_id
),

grouped as (
    select 'everybody'   as bank_group, * from labelled
    union all
    select 'same banks'  as bank_group, * from labelled where is_in_every_period
    union all
    select 'named banks' as bank_group, * from labelled where not is_group
)

select
    bank_group,
    portfolio_id,
    period,
    count(distinct bank_id) filter (gross_loans > 0)            as banks,
    sum(gross_loans)                                            as gross_loans,
    sum(stage_2) / nullif(sum(gross_loans), 0)                  as stage_2_share,
    sum(non_performing) / nullif(sum(gross_loans), 0)           as npl_ratio,
    sum(provisions_on_npl) / nullif(sum(non_performing), 0)     as coverage_ratio
from grouped
group by bank_group, portfolio_id, period
