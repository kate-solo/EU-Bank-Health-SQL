-- One row per bank and quarter, in million euro. Banks that did not report in a quarter have no row.
select bank_id, period, cet1_capital, risk_exposure, cet1_ratio_reported
from {{ ref('stg_capital_amount') }}
where cet1_capital is not null and risk_exposure > 0
