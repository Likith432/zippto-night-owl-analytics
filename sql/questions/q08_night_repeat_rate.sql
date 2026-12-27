-- Of customers with a night order since launch, share with 2 or more
WITH per_customer AS (
  SELECT customer_id, count(*) AS n
  FROM fact_orders
  WHERE is_night AND is_post_launch
  GROUP BY customer_id)
SELECT count(*) AS night_customers,
       count(*) FILTER (n >= 2) AS repeat_customers,
       round(100.0 * count(*) FILTER (n >= 2) / count(*), 2) AS night_repeat_rate_pct
FROM per_customer;
