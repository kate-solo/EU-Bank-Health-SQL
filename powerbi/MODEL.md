# Power BI model

Status: built and checked. The report is in [`report/`](report/), all 84 comparisons with `expected.json` match ([check_results.csv](check_results.csv)), and [REPORT_NOTES.md](REPORT_NOTES.md) lists what changed.

## Tables (`data/`, Parquet, amounts in million euro)

| Table | One row per | Rows matter for |
|---|---|---|
| Credit | bank, quarter and portfolio | loans, stage 2, non-performing, provisions |
| Capital | bank and quarter | core capital (CET1) and risk exposure |
| Bank | bank, plus one anonymous group | country, bank, "named in every quarter" |
| Portfolio | portfolio | main portfolio or "of which" |
| Period | quarter end (4 rows) | the only date dimension |

## Relationships (all one to many, single direction, filter flows to the fact tables)

- Bank[Bank Key] 1 → * Credit[Bank Key] and Capital[Bank Key]
- Period[Period End] 1 → * Credit[Period End] and Capital[Period End]
- Portfolio[Portfolio Key] 1 → * Credit[Portfolio Key]

Capital has no portfolio: the CET1 ratio does not react to a portfolio filter, and that is correct. Hide all key columns. Sort Portfolio[Portfolio] by Portfolio[Sort Order] and Period[Quarter] by Period[Quarter Number]. Period has four dates only, so do not use time intelligence functions. Hierarchy on Bank: Country → Bank, then Portfolio as the third drill level.

## Measures

| Measure | Business meaning |
|---|---|
| Loans | loans to customers, banks and governments, without cash at central banks |
| Stage 2 Share | share of loans with a significant increase in risk since they were given, the early warning |
| Non-Performing Ratio | share of loans that are bad; like the EBA, cash at central banks counts in the denominator |
| Coverage Ratio | provisions held against non-performing loans |
| CET1 Ratio | core capital divided by risk exposure |
| Stage 2 Change (points) | Stage 2 Share now minus September 2024, in percentage points |
| Non-Performing Change (points) | same for the Non-Performing Ratio |
| Worse on Both Signs | 1 when both changes are at least 0.1 points |

```dax
-- "Of which" portfolios are part of a main portfolio. Without a portfolio filter only the main ones may be added up.
-- KEEPFILTERS matters: a visual by Portfolio then shows every row correctly, and the total uses the main portfolios.
Selected Amount Rule =      -- helper, returns TRUE when the user picked portfolios
ISFILTERED(Portfolio[Portfolio]) || ISFILTERED(Portfolio[Portfolio Level])

Loans =
IF([Selected Amount Rule],
   CALCULATE(SUM(Credit[Gross Loans]), KEEPFILTERS(Portfolio[Is Cash] = FALSE())),
   CALCULATE(SUM(Credit[Gross Loans]), Portfolio[Portfolio Level] = "Main", Portfolio[Is Cash] = FALSE()))

Stage 2 Loans =
IF([Selected Amount Rule],
   CALCULATE(SUM(Credit[Stage 2 Loans]), KEEPFILTERS(Portfolio[Is Cash] = FALSE())),
   CALCULATE(SUM(Credit[Stage 2 Loans]), Portfolio[Portfolio Level] = "Main", Portfolio[Is Cash] = FALSE()))

Stage 2 Share = DIVIDE([Stage 2 Loans], [Loans])

Non-Performing Loans =
IF([Selected Amount Rule], SUM(Credit[Non-Performing Loans]),
   CALCULATE(SUM(Credit[Non-Performing Loans]), Portfolio[Portfolio Level] = "Main"))

Loans and Cash =
IF([Selected Amount Rule], SUM(Credit[Gross Loans]),
   CALCULATE(SUM(Credit[Gross Loans]), Portfolio[Portfolio Level] = "Main"))

Non-Performing Ratio = DIVIDE([Non-Performing Loans], [Loans and Cash])

Coverage Ratio =
DIVIDE(
    IF([Selected Amount Rule], SUM(Credit[Provisions on Non-Performing]),
       CALCULATE(SUM(Credit[Provisions on Non-Performing]), Portfolio[Portfolio Level] = "Main")),
    [Non-Performing Loans])

CET1 Ratio = DIVIDE(SUM(Capital[CET1 Capital]), SUM(Capital[Risk Exposure]))

Stage 2 Change (points) =
100 * ([Stage 2 Share] - CALCULATE([Stage 2 Share], REMOVEFILTERS(Period), Period[Quarter Number] = 1))

Non-Performing Change (points) =
100 * ([Non-Performing Ratio] - CALCULATE([Non-Performing Ratio], REMOVEFILTERS(Period), Period[Quarter Number] = 1))

Worse on Both Signs =
IF([Stage 2 Change (points)] >= 0.1 && [Non-Performing Change (points)] >= 0.1, 1, 0)
```

Watch out:

- Every page needs exactly one quarter selected (default Jun 2025). Balances of two quarters must never be added.
- If the user picks two overlapping portfolios (for example small companies and commercial property), the sum counts some loans twice. Use single select on the portfolio slicer.
- Changes by country need the filter Bank[Is In Every Quarter] = TRUE. Otherwise three Dutch banks appear in two quarters and vanish in the other two.
- The stage 2 share here covers all loans. The EBA prints it for loans at amortised cost, which is about half a point higher.

`expected.json` holds the correct value of every measure for two quarters, in total and under five filters. A difference above 0.000001 in a ratio means the measure is wrong.
