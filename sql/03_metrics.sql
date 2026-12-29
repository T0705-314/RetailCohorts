-- One total row per segment and window plus a breakdown by month of first purchase.
-- Keep counts so that a consumer can weight a group without averaging percentages.
WITH buckets AS (
    SELECT 'total' AS period, * FROM windows
    UNION ALL
    SELECT cohort AS period, * FROM windows
)
SELECT segment, period, horizon,
       count(*) AS buyers, sum(observed) AS observed_hits,
       count(mature_hit) AS eligible, sum(mature_hit) AS hits,
       count(panel_hit) AS panel, sum(panel_hit) AS panel_hits,
       sum(first_day_bills > 1) AS same_day_multi,
       round(100.0 * avg(observed), 4) AS observed_pct,
       round(100.0 * avg(mature_hit), 4) AS mature_pct,
       round(100.0 * avg(panel_hit), 4) AS panel_pct
FROM buckets
GROUP BY segment, period, horizon
ORDER BY segment, period, horizon;
