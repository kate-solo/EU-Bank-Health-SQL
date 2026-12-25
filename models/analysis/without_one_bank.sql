-- Is a change carried by many banks or by one? Every bank is left out once and the change is measured again.
-- Grain: country (or 'Europe'), portfolio and the bank that was left out. Only banks present by name in all four quarters.
with banks as (
    select
        b.country, f.portfolio_id, f.bank_id,
        sum(f.gross_loans)    filter (f.period = {{ var('first_period') }})   as loans_first,
        sum(f.gross_loans)    filter (f.period = {{ var('last_period') }})    as loans_last,
        sum(f.stage_2)        filter (f.period = {{ var('first_period') }})   as stage_2_first,
        sum(f.stage_2)        filter (f.period = {{ var('last_period') }})    as stage_2_last,
        sum(f.non_performing) filter (f.period = {{ var('first_period') }})   as npl_first,
        sum(f.non_performing) filter (f.period = {{ var('last_period') }})    as npl_last
    from {{ ref('fct_credit') }} as f
    join {{ ref('dim_bank') }}   as b on b.bank_id = f.bank_id
    where b.is_in_every_period
    group by b.country, f.portfolio_id, f.bank_id
    having loans_first > 0 or loans_last > 0
),

scoped as (
    select country as area, * exclude (country) from banks
    union all
    select 'Europe' as area, * exclude (country) from banks
),

rest as (          -- everything in the area minus this bank
    select
        area, portfolio_id, bank_id,
        sum(loans_first)   over w - loans_first     as loans_first,
        sum(loans_last)    over w - loans_last      as loans_last,
        sum(stage_2_first) over w - stage_2_first   as stage_2_first,
        sum(stage_2_last)  over w - stage_2_last    as stage_2_last,
        sum(npl_first)     over w - npl_first       as npl_first,
        sum(npl_last)      over w - npl_last        as npl_last
    from scoped
    window w as (partition by area, portfolio_id)
)

select
    area, portfolio_id, bank_id as bank_left_out,
    100 * (stage_2_last / nullif(loans_last, 0) - stage_2_first / nullif(loans_first, 0))   as stage_2_change_points,
    100 * (npl_last / nullif(loans_last, 0) - npl_first / nullif(loans_first, 0))           as npl_change_points
from rest
