-- Night orders per ASSIGNED user since launch (users with no night orders count as zero)
WITH night AS (
  SELECT customer_id, count(*) AS orders
  FROM fact_orders
  WHERE is_night AND is_post_launch
  GROUP BY customer_id),
groups AS (
  SELECT e.experiment_group, count(*) AS users,
         sum(coalesce(n.orders, 0)) AS night_orders,
         sum(coalesce(n.orders, 0)) / count(*) AS per_user
  FROM experiment e LEFT JOIN night n USING (customer_id)
  GROUP BY ALL)
SELECT experiment_group, users, night_orders, round(per_user, 4) AS night_orders_per_user,
       round(100 * (per_user / max(per_user) FILTER (experiment_group = 'control') OVER () - 1), 2) AS lift_pct
FROM groups
ORDER BY experiment_group;
