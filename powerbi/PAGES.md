# Report pages

An examiner should be able to read all three pages in five minutes. Banks are listed in alphabetical order, never ranked.

**Page 1. Europe.** Message: *on average the banks look healthy and stable.*
- Four cards: [Non-Performing Ratio], [Stage 2 Share], [Coverage Ratio], [CET1 Ratio], each with a small line over the four quarters.
- Bar chart: [Stage 2 Change (points)] by Portfolio, customer lending only. Commercial property moved most.
- Slicer: Quarter (single select).

**Page 2. Where is it getting worse?** Message: *behind the average, small company loans in France got worse every quarter; consumer credit in France and Germany needs a second look.*
- Scatter: horizontal [Stage 2 Change (points)], vertical [Non-Performing Change (points)], size [Loans], one dot per Country and Portfolio ("of which" only). Page filter: Is In Every Quarter = TRUE.
- Matrix: Country by Portfolio, value [Stage 2 Change (points)], marked by [Worse on Both Signs]. Hide cells with fewer than 3 banks or 5 billion euro.

**Page 3. Drill down.** Message: *is it a trend across banks or one bank?*
- Matrix with drill down Country → Bank → Portfolio: [Loans], [Stage 2 Share], [Stage 2 Change (points)], [Non-Performing Ratio], [Coverage Ratio].
- Line chart: [Stage 2 Share] of the selected country and portfolio over four quarters.
- Text box: how to read stage 2, and that a jump can come from a new method.
