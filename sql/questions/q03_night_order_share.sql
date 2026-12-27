-- Night orders as a share of all delivered orders since launch
SELECT round(100.0 * count(*) FILTER (is_night) / count(*), 2) AS night_share_pct
FROM fact_orders
WHERE is_post_launch;
