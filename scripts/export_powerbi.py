"""Write the small star schema for the Power BI report and the values every DAX measure has to reproduce."""
import json
import pathlib

import duckdb

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "powerbi" / "data"
OUT.mkdir(parents=True, exist_ok=True)
con = duckdb.connect(str(ROOT / "bank_health.duckdb"), read_only=True)

TABLES = {
    "Bank": """select row_number() over (order by is_group, country, bank)::int as "Bank Key", bank_id as "LEI", bank as "Bank", country as "Country",
                      is_group as "Is Anonymous Group", is_in_every_period as "Is In Every Quarter" from dim_bank""",
    "Portfolio": """select portfolio_id::int as "Portfolio Key", portfolio as "Portfolio", portfolio_level as "Portfolio Level", main_portfolio as "Main Portfolio",
                           is_customer_lending as "Is Customer Lending", portfolio_id = 900 as "Is Cash", sort_order::int as "Sort Order" from dim_portfolio order by sort_order""",
    "Period": """select period_end as "Period End", period_name as "Quarter", period_number::int as "Quarter Number" from dim_period order by 1""",
}
KEYS = f"join ({TABLES['Bank']}) as b on b.\"LEI\" = f.bank_id join dim_period as p on p.period = f.period"
TABLES |= {
    "Credit": f"""select b."Bank Key", p.period_end as "Period End", f.portfolio_id::int as "Portfolio Key", f.gross_loans as "Gross Loans", f.stage_2 as "Stage 2 Loans",
                         f.non_performing as "Non-Performing Loans", f.provisions_on_npl as "Provisions on Non-Performing" from fct_credit as f {KEYS} order by 1, 2, 3""",
    "Capital": f"""select b."Bank Key", p.period_end as "Period End", f.cet1_capital as "CET1 Capital", f.risk_exposure as "Risk Exposure" from fct_capital as f {KEYS} order by 1, 2""",
}
for name, sql in TABLES.items():
    con.execute(f"copy ({sql}) to '{OUT / (name + '.parquet')}' (compression zstd)")

# label: (filter on banks, filter on portfolio; without one only the main portfolios may be added up)
FILTERS = {
    "total": ("true", None),
    "Portfolio = Commercial property": ("true", "Commercial property"),
    "Country = France and Portfolio = Small and medium companies": ("country = 'France'", "Small and medium companies"),
    "Country = Germany and Portfolio = Consumer credit": ("country = 'Germany'", "Consumer credit"),
    "Country = Spain": ("country = 'Spain'", None),
    "Is In Every Quarter = TRUE and Portfolio = Residential mortgages": ("is_in_every_period", "Residential mortgages"),
}


def measures(banks, portfolio, period):
    pick = f"portfolio = '{portfolio}'" if portfolio else "portfolio_level = 'Main'"
    row = con.execute(f"""
        with credit as (
            select period, sum(gross_loans) filter (portfolio_id <> 900) as loans, sum(gross_loans) as loans_and_cash,
                   sum(stage_2) filter (portfolio_id <> 900) as stage_2, sum(non_performing) as npl, sum(provisions_on_npl) as provisions
            from fct_credit join dim_bank using (bank_id) join dim_portfolio using (portfolio_id) where {banks} and {pick} group by period),
        capital as (select period, sum(cet1_capital) / sum(risk_exposure) as cet1 from fct_capital join dim_bank using (bank_id) where {banks} group by period)
        select n.loans                                                       as "Loans",
               n.stage_2 / n.loans                                           as "Stage 2 Share",
               n.npl / n.loans_and_cash                                      as "Non-Performing Ratio",
               n.provisions / n.npl                                          as "Coverage Ratio",
               k.cet1                                                        as "CET1 Ratio",
               100 * (n.stage_2 / n.loans - o.stage_2 / o.loans)             as "Stage 2 Change (points)",
               100 * (n.npl / n.loans_and_cash - o.npl / o.loans_and_cash)   as "Non-Performing Change (points)"
        from credit as n join capital as k on k.period = n.period join credit as o on o.period = 202409 where n.period = {period}""")
    return dict(zip([d[0] for d in row.description], row.fetchone()))


expected = {quarter: {label: measures(*where, period) for label, where in FILTERS.items()} for quarter, period in (("Jun 2025", 202506), ("Dec 2024", 202412))}
(ROOT / "powerbi" / "expected.json").write_text(json.dumps(expected, indent=2) + "\n")
print(sum(f.stat().st_size for f in OUT.iterdir()) / 1e6, "MB", {f.stem: con.execute(f"select count(*) from '{f}'").fetchone()[0] for f in OUT.iterdir()})
print(json.dumps(expected["Jun 2025"], indent=1))
