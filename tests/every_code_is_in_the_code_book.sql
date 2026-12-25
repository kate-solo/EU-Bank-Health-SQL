-- A code that the EBA code book does not explain would silently disappear from the results.
with used as (
    select distinct 'Exposure' as dimension, exposure as code from read_parquet('{{ var("data_dir") }}/tr_cre.parquet')
    union all
    select distinct 'Perf_status', perf_status from read_parquet('{{ var("data_dir") }}/tr_cre.parquet')
    union all
    select distinct 'ASSETS_Stages', assets_stages from read_parquet('{{ var("data_dir") }}/tr_oth.parquet')
)

select u.*
from used as u
left join read_csv('{{ var("data_dir") }}/code.csv', header = true, all_varchar = true) as c
       on c.dimension = u.dimension and c.code::int = u.code
where c.code is null
