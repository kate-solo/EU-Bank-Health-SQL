# Report notes

**Checks**
- All measures in `expected.json` match in every filter context: 84 of 84 comparisons, run as real DAX queries. Details: `check_results.csv`.
- Negative control: with the relationship from Credit to Portfolio switched off 72 of 84 comparisons fail; with another base quarter in Stage 2 Change (points) 12 fail. Both undone, 0 fail.
- Every cell of the country matrix (49) and the five cells marked "worse on both signs" equal a separate SQL query on the same files.

**Differences from MODEL.md and PAGES.md**
- All measures sit in the table Key Measures. Short name columns (Bank Short, Portfolio Short), the column Country and Portfolio for the scatter chart, and display measures (rounding, colours, notes, minimum size of a cell) were added; they are not in `expected.json`.
- Selected Amount Rule also reacts to the short portfolio name, because the pages filter on it.
- Europe has a second bar chart (stage 2 share by portfolio) next to the change by portfolio.
- The quarter filter offers Sep 2024 too. It is the starting point, so every change is 0, and the page says so.
- The first message on "Getting worse" is about June 2025 against September 2024 and does not move with the quarter filter.

**Open it**
- `EUBankHealth.pbip` is the project. Set the `DataFolder` parameter to your own `powerbi/data/` path (with a final backslash) and refresh.

**Not tested**
- Filters were tested by presetting three combinations of quarter, country and portfolio, and reloading, not by mouse clicks.
- Screen reader reading order, Power BI Service, mobile layout, and versions of Power BI Desktop other than 2.161.
