-- Capital in million euro. Items: 2520102 = CET1 capital, 2520138 = total risk exposure, 2520140 = CET1 ratio as reported.
select
    lei                                             as bank_id,
    period,
    max(amount) filter (item = 2520102)             as cet1_capital,
    max(amount) filter (item = 2520138)             as risk_exposure,
    max(amount) filter (item = 2520140)             as cet1_ratio_reported
from read_parquet('{{ var("data_dir") }}/tr_oth.parquet')
where sheet = 'Capital'
group by lei, period
