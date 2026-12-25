-- One row per bank, plus one row for the EBA's anonymous group "all other banks".
-- Three Dutch banks publish by name only twice a year. In the other two quarters their loans sit inside that group,
-- so a comparison over time needs either everybody or only the banks that are present by name in every period.
with reported as (
    select bank_id, count(distinct period) as periods_with_loans from {{ ref('stg_credit_amount') }} group by bank_id
)

select
    c.bank_id,
    coalesce(b.bank, 'All other banks (group)')                                     as bank,
    coalesce(b.country, 'Not disclosed')                                            as country,
    b.bank_id is null                                                               as is_group,
    coalesce(r.periods_with_loans, 0)                                               as periods_with_loans,
    b.bank_id is not null and coalesce(r.periods_with_loans, 0) = 4                 as is_in_every_period
from (select distinct bank_id from {{ ref('stg_capital_amount') }})                 as c
left join (select lei as bank_id, bank, country from read_csv('{{ var("data_dir") }}/bank.csv', header = true, all_varchar = true)) as b
       on b.bank_id = c.bank_id
left join reported as r on r.bank_id = c.bank_id
