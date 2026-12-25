-- Loans at amortised cost by accounting stage. Only used to compare with the stage 2 share the EBA publishes.
select lei as bank_id, period, assets_stages as stage, amount
from read_parquet('{{ var("data_dir") }}/tr_oth.parquet')
where sheet = 'Assets' and item = 2521019 and assets_stages > 0
