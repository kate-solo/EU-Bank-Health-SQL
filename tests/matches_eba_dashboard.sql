-- Every headline number has to round to the value the EBA printed in its Risk Dashboard (Q2 2025).
{{ config(tags=['full_data']) }}
with ours as (
    unpivot (select period, npl_ratio, coverage_ratio, cet1_ratio, stage_2_share_amortised from {{ ref('europe_by_period') }})
    on npl_ratio, coverage_ratio, cet1_ratio, stage_2_share_amortised into name metric value ratio
)

select e.metric, e.period, e.published_percent, 100 * o.ratio as our_percent
from {{ ref('eba_published') }} as e
left join ours                  as o on o.metric = e.metric and o.period = e.period
where e.portfolio_id is null
  and (o.ratio is null or round(100 * o.ratio, 1) <> round(e.published_percent, 1))
