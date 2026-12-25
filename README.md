# European bank health in SQL

**Business question:** where is credit quality getting worse in European banks?

## Answer: not on average, but in small company loans in France

From September 2024 to June 2025, commercial property moved most among loans to companies and households: its share of loans with an early warning sign ("stage 2") fell by **1.47 percentage points**, from 17.6% to 16.1%. Europe as a whole also looks healthy. But I looked at 49 combinations of country and portfolio, and in 3 of them both the early warnings and the non-performing loans went up, whichever single bank is left out. The 3 are not equally strong:

| Banks from, portfolio | Loans, bn EUR | Stage 2 share | Non-performing | How solid |
|---|---|---|---|---|
| France, small and medium companies | 899 | 14.8% → 15.7% | 4.71% → 4.95% | **a trend:** up in every quarter |
| France, consumer credit | 360 | 7.5% → 8.1% | 5.52% → 5.69% | weaker: small changes, stage 2 flat since March |
| Germany, consumer credit | 107 | 32.1% → 35.1% | 3.45% → 3.85% | one jump in stage 2, late 2024 |

![Change in stage 2 share and in non-performing share by country and portfolio](docs/worse_or_better.png)

## What I would recommend

1. **Start with small company loans in France.** Stage 2 rose every quarter (14.8%, 15.2%, 15.4%, 15.7%), and the result is the same from whichever quarter I start.
   - *Consumer credit in France* is second: worse when I start in September or December, no longer when I start in March.
   - *Consumer credit in Germany* needs a question before an alarm. Stage 2 jumped from 32.1% to 35.4% in one quarter and was no higher in June, while non-performing loans still rose a little. One bank holds 51% of these loans, so a change of method is possible.
   - *Small companies in Germany and Austria* also got worse, but there the result depends on one bank.
2. **Never read a falling stage 2 share alone.** In German commercial property it fell from 33.3% to 32.0%, which looks good. In the same months non-performing loans rose from 5.5% to 6.4%. A loan also leaves the warning list when it goes bad, so read both numbers together.
3. **Leave one bank out before you call something a trend.** In commercial property one bank explains more than a third of the fall: 1.52 points for the banks named in every quarter, 0.92 without it.

| All banks together | Sep 2024 | Jun 2025 |
|---|---|---|
| Non-performing loans | 1.88% | 1.84% |
| Stage 2 share | 9.6% | 9.4% |
| Coverage (provisions on non-performing loans) | 41.7% | 41.7% |
| Core capital ratio (CET1) | 16.0% | 16.3% |

## The hard part: the code book

The EBA file is one long list of numbers. A row says `item 2520605, status 12, exposure 312` and nothing else. The meaning needs two codes together, and some portfolios are part of others.

```sql
-- WRONG: "of which" portfolios are counted twice
select sum(amount) from tr_cre where item = 2520605 and perf_status = 0;

-- RIGHT: decoded names, and only portfolios that may be added up
select sum(gross_loans) from fct_credit join dim_portfolio using (portfolio_id)
where portfolio_level = 'Main';
```

A second trap is time. Three banks publish by name only twice a year; in the other quarters they sit in an anonymous group. Residential mortgages show +0.26 points with all banks, but −0.26 points for the 104 banks named in every quarter. Country results here use only those 104.

## Data model

```
fct_credit      bank × quarter × portfolio: loans, stage 2, non-performing, provisions
fct_capital     bank × quarter: core capital, risk exposure
├─ dim_bank       country, named in every quarter or not
├─ dim_period     four quarter ends
└─ dim_portfolio  main portfolio or "of which"
```

Queries worth opening: [`stg_credit_amount.sql`](models/staging/stg_credit_amount.sql) (decoding), [`country_portfolio_change.sql`](models/analysis/country_portfolio_change.sql) (the answer), [`without_one_bank.sql`](models/analysis/without_one_bank.sql) (is it a trend or one bank?).

## Power BI report

[![First page of the Power BI report for four quarters; in June 2025 1.84% of loans are non-performing and 8.9% carry an early warning sign](docs/powerbi-demo.gif)](docs/powerbi-1.png)

Open `powerbi/report/EUBankHealth.pbix` in Power BI Desktop: the data is inside. To use the project version, open `powerbi/report/EUBankHealth.pbip`, set the `DataFolder` parameter to your local `powerbi/data/` folder and refresh.

More pages: [getting worse](docs/powerbi-2.png), [drill down](docs/powerbi-3.png). Model, measures and checks: [`powerbi/`](powerbi/MODEL.md), [notes](powerbi/REPORT_NOTES.md).

## How it was checked

| Check | Result |
|---|---|
| Non-performing, coverage, capital and stage 2 ratios against the [EBA Risk Dashboard](https://www.eba.europa.eu/sites/default/files/2025-09/0b362777-be60-43a4-a8dd-3287500d7cc6/EBA%20Dashboard%20-%20Q2%202025.pdf) | all 14 published values match to the last printed digit |
| Non-performing ratio of five portfolios against the same dashboard | 10 values, largest gap 0.18 points (the EBA leaves out loans at fair value) |
| Core capital ratio per bank against the ratio each bank reported | 469 of 469 match |
| Main portfolios add up to the EBA's own total, for every bank and quarter | yes |
| Country results against the country table of the same dashboard (June 2024, March and June 2025) | same direction: non-performing small company loans in France 4.6% → 4.8% → 5.0%, commercial property in Germany 5.3% → 5.8% → 6.2% |
| Every "worse" result measured again from each possible first quarter | only French and German small companies stay worse from all three ([`start_quarter_check.sql`](models/analysis/start_quarter_check.sql)) |
| 1% of rows repeated, and two codes swapped, on purpose | the tests fail, as they should (`scripts/negative_control.sh`) |

## Limits

- Nine months is short. This shows direction, not a cycle.
- Country means the home country of the bank, not of the borrower.
- Loans to central banks moved even more (2.15 points down), but that comes from very few banks and says nothing about customers.
- Stage 2 depends on each bank's own model. A jump can be a new method and not new risk.
- "Worse" means at least 0.1 points up on both signs, at least 3 banks and 5 billion euro of loans. I set these limits after a first look at the data. With 0.2 points, French consumer credit drops out.
- The 49 combinations use four portfolios: small companies, commercial property, mortgages and consumer credit. With all companies and all households added there are 76. Then companies in Austria and Ireland are also worse on both signs, but each depends on one bank.
- With 49 combinations, a few would move up by chance. 20 of them got better on both signs, 5 got worse.

This describes published figures. It is not a rating of any bank and not investment advice.

## Run it

```bash
pip install -r requirements.txt
python scripts/download.py && dbt build --profiles-dir .
python scripts/report.py && python scripts/export_powerbi.py
```

The download streams 138 MB and keeps 2 MB.

## Data and licence

[EBA 2025 EU-wide transparency exercise](https://www.eba.europa.eu/risk-and-data-analysis/risk-analysis/eu-wide-transparency-exercise), European Banking Authority: 107 banks with loan data, 20.3 trillion euro of loans including cash at central banks. The EBA [allows reproduction](https://www.eba.europa.eu/legal-notice) when the source is acknowledged. The sample in `data/sample` has bank names and codes replaced. Code: MIT.

Independent portfolio project. It does not use any employer's data or systems.
