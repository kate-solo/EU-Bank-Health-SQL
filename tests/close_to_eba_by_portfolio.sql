-- The EBA prints portfolio ratios for loans at amortised cost only; ours also include loans at fair value.
-- The two may differ a little, never by more than 0.2 percentage points.
{{ config(tags=['full_data']) }}
select e.portfolio_id, e.period, e.published_percent, 100 * p.npl_ratio as our_percent
from {{ ref('eba_published') }}            as e
left join {{ ref('portfolio_by_period') }} as p
       on p.portfolio_id = e.portfolio_id and p.period = e.period and p.bank_group = 'everybody'
where e.portfolio_id is not null
  and (p.npl_ratio is null or abs(100 * p.npl_ratio - e.published_percent) > 0.2)
