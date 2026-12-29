-- 0 for no observed repeat, NULL for insufficient follow-up in the mature metric.
CREATE TEMP VIEW windows AS
WITH horizons(horizon) AS (VALUES(30), (60), (90)),
population AS (
    SELECT 'all' AS segment, * FROM buyers
    UNION ALL
    SELECT market AS segment, * FROM buyers
)
SELECT segment, customer, cohort, horizon, seen_days, first_day_bills,
       coalesce(days_to_repeat BETWEEN 1 AND horizon, 0) AS observed,
       CASE WHEN seen_days >= horizon
            THEN coalesce(days_to_repeat BETWEEN 1 AND horizon, 0) END AS mature_hit,
       CASE WHEN seen_days >= 90
            THEN coalesce(days_to_repeat BETWEEN 1 AND horizon, 0) END AS panel_hit
FROM population CROSS JOIN horizons;
