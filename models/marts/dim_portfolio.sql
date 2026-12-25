-- "Of which" portfolios are part of a main portfolio and can overlap (a small company with a property loan is in two).
-- Only the main portfolios may be added up.
select portfolio_id, portfolio, portfolio_level, main_portfolio, is_customer_lending, sort_order
from {{ ref('portfolio') }}
