-- The EBA file has one row per number. What a number means depends on two codes together: the item (what is measured)
-- and the performing status (which part of it). The seed credit_measure turns that pair into one readable name.
-- Portfolio 0 is the EBA's own total and is only used for checks. Amounts are million euro.
select
    a.lei                                                                    as bank_id,
    a.period,
    case when a.item in (2520608, 2520618) then 900 else a.exposure end      as portfolio_id,
    m.measure,
    a.amount
from read_parquet('{{ var("data_dir") }}/tr_cre.parquet') as a
join {{ ref('credit_measure') }}                          as m on m.item = a.item and m.perf_status = a.perf_status
where a.sheet = 'NPE'
  and a.amount is not null
