-- Night economics per store: orders per night against the break-even level
WITH orders AS (
  SELECT store_id, count(*) AS night_orders,
         sum(net_revenue - rider_cost - packaging_cost) AS before_store
  FROM order_contribution WHERE is_night GROUP BY store_id),
cost AS (
  SELECT store_id, city, count(*) AS nights, sum(store_cost) AS store_cost
  FROM store_nights GROUP BY store_id, city)
SELECT store_id, city,
       round(night_orders / nights, 1) AS orders_per_night,
       round(store_cost / nights / (before_store / night_orders), 1) AS breakeven_orders_per_night,
       round((before_store - store_cost) / night_orders, 2) AS cm_per_order,
       round(before_store - store_cost, 0) AS total_contribution
FROM orders JOIN cost USING (store_id)
ORDER BY total_contribution;
