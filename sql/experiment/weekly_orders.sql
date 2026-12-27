-- Night orders per customer per experiment week (week 1 starts on launch day)
SELECT customer_id, datediff('day', DATE '2026-09-28', order_date) // 7 + 1 AS week, count(*) AS orders
FROM order_economics
WHERE is_night AND is_post_launch
GROUP BY ALL
ORDER BY ALL;
