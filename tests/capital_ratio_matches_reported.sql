-- Our CET1 ratio per bank against the ratio the bank itself reported.
select * from {{ ref('fct_capital') }}
where abs(cet1_capital / risk_exposure - cet1_ratio_reported) > 0.0001
