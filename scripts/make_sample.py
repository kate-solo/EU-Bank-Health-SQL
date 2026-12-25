"""Cut a small sample (14 banks, names and LEI codes replaced) so the pipeline can run in CI without the download."""
import pathlib

import duckdb

DATA = pathlib.Path(__file__).resolve().parents[1] / "data"
OUT = DATA / "sample"
OUT.mkdir(exist_ok=True)
con = duckdb.connect()
con.execute(f"""
    create table chosen as
    with ranked as (
        select b.*, row_number() over (partition by country order by hash(lei)) as r
        from read_csv('{DATA}/bank.csv', header = true, all_varchar = true) as b
        where country in ('France', 'Germany', 'Italy', 'Spain', 'Sweden', 'Austria', 'Netherlands')
          and lei in (select lei from read_parquet('{DATA}/tr_cre.parquet') where sheet = 'NPE'))
    select lei, country_code, country, reporting, year_end, 'BANK' || lpad((row_number() over (order by hash(lei)))::varchar, 16, '0') as new_id
    from ranked where r <= 2""")
con.execute(f"""copy (select country_code, country, new_id as lei, 'Bank ' || right(new_id, 2) as bank, reporting, year_end from chosen order by new_id)
                to '{OUT}/bank.csv' (header)""")
for name, sheets in {"tr_cre": "('NPE')", "tr_oth": "('Capital', 'Assets')"}.items():
    con.execute(f"""copy (select t.* replace (c.new_id as lei) from read_parquet('{DATA}/{name}.parquet') as t join chosen as c on c.lei = t.lei
                          where t.sheet in {sheets} order by all) to '{OUT}/{name}.parquet' (compression zstd)""")
(OUT / "code.csv").write_text((DATA / "code.csv").read_text())
