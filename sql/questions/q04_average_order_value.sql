-- Average order value (GMV), night and day, since launch
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(avg(gmv), 2) AS aov
FROM fact_orders
WHERE is_post_launch
GROUP BY ALL
ORDER BY period DESC;
