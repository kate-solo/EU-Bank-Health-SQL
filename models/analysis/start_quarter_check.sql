-- Is a "worse" result a steady trend or one jump? The change to the last quarter is measured again from every possible
-- first quarter. A trend is worse from each of them. A jump disappears once the start lies after it.
-- Also: how much of the portfolio sits in the largest bank. Same banks in every quarter.
with quarters as (
    select
        b.country, f.portfolio_id, f.period,
        sum(f.stage_2) / nullif(sum(f.gross_loans), 0)                      as stage_2_share,
        sum(f.non_performing) / nullif(sum(f.gross_loans), 0)               as npl_ratio,
        max(f.gross_loans) / nullif(sum(f.gross_loans), 0)                  as largest_bank_share
    from {{ ref('fct_credit') }} as f
    join {{ ref('dim_bank') }}   as b on b.bank_id = f.bank_id
    where b.is_in_every_period
    group by b.country, f.portfolio_id, f.period
)

select
    c.country, c.portfolio, c.portfolio_level, c.is_worse_without_any_bank,
    q.period, q.stage_2_share, q.npl_ratio, q.largest_bank_share,
    100 * (c.stage_2_last - q.stage_2_share)                                                as stage_2_change_to_last,
    100 * (c.npl_last - q.npl_ratio)                                                        as npl_change_to_last,
    q.period < {{ var('last_period') }}
        and 100 * (c.stage_2_last - q.stage_2_share) >= {{ var('min_change_points') }}
        and 100 * (c.npl_last - q.npl_ratio) >= {{ var('min_change_points') }}              as is_worse_from_here
from quarters                                   as q
join {{ ref('country_portfolio_change') }}      as c on c.country = q.country and c.portfolio_id = q.portfolio_id
where c.is_worse
