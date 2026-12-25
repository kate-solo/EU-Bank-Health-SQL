-- Where is credit quality getting worse? Country of the bank by customer portfolio, same banks in every quarter.
-- "Worse" needs two signs at once: more loans in stage 2 AND more loans that are non-performing. A fall in stage 2 alone
-- can be bad news, because loans also leave stage 2 by becoming non-performing.
with cells as (
    select
        b.country, f.portfolio_id,
        count(distinct f.bank_id) filter (f.gross_loans > 0)                                                                    as banks,
        sum(f.gross_loans) filter (f.period = {{ var('last_period') }})                                                         as gross_loans,
        sum(f.stage_2) filter (f.period = {{ var('first_period') }}) / nullif(sum(f.gross_loans) filter (f.period = {{ var('first_period') }}), 0)        as stage_2_first,
        sum(f.stage_2) filter (f.period = {{ var('last_period') }}) / nullif(sum(f.gross_loans) filter (f.period = {{ var('last_period') }}), 0)          as stage_2_last,
        sum(f.non_performing) filter (f.period = {{ var('first_period') }}) / nullif(sum(f.gross_loans) filter (f.period = {{ var('first_period') }}), 0) as npl_first,
        sum(f.non_performing) filter (f.period = {{ var('last_period') }}) / nullif(sum(f.gross_loans) filter (f.period = {{ var('last_period') }}), 0)   as npl_last
    from {{ ref('fct_credit') }}    as f
    join {{ ref('dim_bank') }}      as b on b.bank_id = f.bank_id
    join {{ ref('dim_portfolio') }} as p on p.portfolio_id = f.portfolio_id
    where b.is_in_every_period and p.is_customer_lending
    group by b.country, f.portfolio_id
),

one_out as (
    select area, portfolio_id, min(stage_2_change_points) as stage_2_change_lowest, min(npl_change_points) as npl_change_lowest
    from {{ ref('without_one_bank') }}
    group by area, portfolio_id
)

select
    c.*,
    p.portfolio,
    p.portfolio_level,
    100 * (c.stage_2_last - c.stage_2_first)                            as stage_2_change_points,
    100 * (c.npl_last - c.npl_first)                                    as npl_change_points,
    100 * (c.stage_2_last - c.stage_2_first) >= {{ var('min_change_points') }}
        and 100 * (c.npl_last - c.npl_first) >= {{ var('min_change_points') }}                              as is_worse,
    -- Still worse on both signs when any single bank is left out.
    is_worse and o.stage_2_change_lowest > 0 and o.npl_change_lowest > 0                                    as is_worse_without_any_bank
from cells                      as c
join {{ ref('dim_portfolio') }} as p on p.portfolio_id = c.portfolio_id
join one_out                    as o on o.area = c.country and o.portfolio_id = c.portfolio_id
where c.banks >= {{ var('min_banks') }} and c.gross_loans >= 1000 * {{ var('min_loans_bn') }}
