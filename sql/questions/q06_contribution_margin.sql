-- Net revenue = 22% x (GMV - discount) + delivery fee.
-- Store cost is summed over ALL store-nights and charged to night only.
WITH orders AS (
  SELECT is_night, count(*) AS orders, sum(net_revenue) AS net_revenue,
         sum(rider_cost) AS rider_cost, sum(packaging_cost) AS packaging_cost
  FROM order_economics
  WHERE is_post_launch
  GROUP BY is_night),
store AS (SELECT sum(store_cost) AS store_cost FROM store_nights)
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, orders,
       round(net_revenue, 2) AS net_revenue, rider_cost, packaging_cost,
       CASE WHEN is_night THEN store_cost ELSE 0 END AS store_cost,
       round((net_revenue - rider_cost - packaging_cost
              - CASE WHEN is_night THEN store_cost ELSE 0 END) / orders, 2) AS cm_per_order
FROM orders CROSS JOIN store
ORDER BY period DESC;
