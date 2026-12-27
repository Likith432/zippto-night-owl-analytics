-- On time means delivered_minutes <= promised_minutes
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
       round(100 * avg(is_on_time::INT), 2) AS on_time_pct
FROM fact_orders
WHERE is_post_launch
GROUP BY ALL
ORDER BY period DESC;
