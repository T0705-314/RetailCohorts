-- Assign exactly one reason to each excluded line, in the order shown.
CREATE TEMP TABLE classified AS
SELECT *,
       CASE
         WHEN date(issued) > (SELECT cutoff FROM params) THEN 'incomplete_day'
         WHEN upper(substr(invoice, 1, 1)) = 'C' THEN 'cancellation'
         WHEN qty <= 0 OR price <= 0 THEN 'non_positive'
         WHEN customer IS NULL OR customer = '' THEN 'unknown_customer'
         WHEN sku NOT GLOB '[0-9][0-9][0-9][0-9][0-9]*' THEN 'non_standard_sku'
         ELSE 'kept'
       END AS disposition
FROM lines;

-- An invoice has many lines. A customer may have multiple invoices on one day.
CREATE TEMP TABLE invoices AS
SELECT customer, invoice, min(issued) AS issued, min(country) AS country
FROM classified
WHERE disposition = 'kept'
GROUP BY customer, invoice;

CREATE TEMP TABLE purchase_days AS
WITH ordered AS (
    SELECT customer, date(issued) AS purchased, country,
           row_number() OVER (
             PARTITION BY customer, date(issued) ORDER BY issued, invoice
           ) AS position_in_day,
           count(*) OVER (PARTITION BY customer, date(issued)) AS bills
    FROM invoices
)
SELECT customer, purchased, country, bills
FROM ordered WHERE position_in_day = 1;

CREATE TEMP TABLE buyers AS
WITH timeline AS (
    SELECT customer, purchased, country, bills,
           row_number() OVER history AS purchase_number,
           lead(purchased) OVER history AS second_day
    FROM purchase_days
    WINDOW history AS (PARTITION BY customer ORDER BY purchased)
)
SELECT customer, purchased AS first_day, substr(purchased, 1, 7) AS cohort,
       CASE WHEN country = 'United Kingdom' THEN 'uk' ELSE 'other' END AS market,
       bills AS first_day_bills,
       CAST(julianday(second_day) - julianday(purchased) AS INTEGER) AS days_to_repeat,
       CAST(julianday(cutoff) - julianday(purchased) AS INTEGER) AS seen_days
FROM timeline CROSS JOIN params
WHERE purchase_number = 1;
