select * from {{ ref('fct_credit') }}
where abs(performing + non_performing - gross_loans) > greatest(1, 0.0001 * gross_loans)
