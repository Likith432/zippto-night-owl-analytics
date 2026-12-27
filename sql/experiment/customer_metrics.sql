-- One row per ASSIGNED customer. Customers with no orders stay in, with zeros.
-- Store cost is left out: it is fixed, so it does not change with the fee a customer pays.
WITH m AS (
  SELECT customer_id,
         count(*) FILTER (NOT is_post_launch) AS pre_orders,
         sum(gmv) FILTER (NOT is_post_launch) AS pre_gmv,
         count(*) FILTER (is_post_launch AND is_night) AS night_orders,
         sum(gmv) FILTER (is_post_launch AND is_night) AS night_gmv,
         sum(net_revenue - rider_cost - packaging_cost) FILTER (is_post_launch AND is_night) AS night_contribution,
         count(*) FILTER (is_post_launch AND NOT is_night) AS day_orders,
         sum(net_revenue - rider_cost - packaging_cost) FILTER (is_post_launch) AS all_contribution
  FROM order_economics
  GROUP BY customer_id)
SELECT e.customer_id, e.experiment_group, c.city,
       strftime(c.signup_date, '%Y-%m') AS signup_month,
       coalesce(pre_orders, 0) AS pre_orders, coalesce(pre_gmv, 0)::DOUBLE AS pre_gmv,
       coalesce(night_orders, 0) AS night_orders, coalesce(night_gmv, 0)::DOUBLE AS night_gmv,
       coalesce(night_contribution, 0)::DOUBLE AS night_contribution,
       coalesce(day_orders, 0) AS day_orders,
       coalesce(all_contribution, 0)::DOUBLE AS all_contribution,
       (coalesce(night_orders, 0) > 0)::INT AS converted
FROM experiment e
JOIN read_csv('data/processed/customers_clean.csv') c USING (customer_id)
LEFT JOIN m USING (customer_id)
ORDER BY e.customer_id;
