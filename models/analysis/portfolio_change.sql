-- Change from the first to the last quarter in percentage points, and the rank among customer portfolios by size of change.
with first_last as (
    select
        bank_group,
        portfolio_id,
        max(gross_loans)    filter (period = {{ var('last_period') }})      as gross_loans,
        max(stage_2_share)  filter (period = {{ var('first_period') }})     as stage_2_first,
        max(stage_2_share)  filter (period = {{ var('last_period') }})      as stage_2_last,
        max(npl_ratio)      filter (period = {{ var('first_period') }})     as npl_first,
        max(npl_ratio)      filter (period = {{ var('last_period') }})      as npl_last,
        max(coverage_ratio) filter (period = {{ var('last_period') }})      as coverage_last
    from {{ ref('portfolio_by_period') }}
    group by bank_group, portfolio_id
)

select
    f.*,
    p.portfolio,
    p.is_customer_lending,
    100 * (stage_2_last - stage_2_first)                                                                                as stage_2_change_points,
    100 * (npl_last - npl_first)                                                                                        as npl_change_points,
    rank() over (partition by bank_group, p.is_customer_lending order by abs(stage_2_last - stage_2_first) desc)        as change_rank
from first_last                 as f
join {{ ref('dim_portfolio') }} as p on p.portfolio_id = f.portfolio_id
