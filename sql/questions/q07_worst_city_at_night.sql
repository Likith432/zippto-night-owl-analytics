-- Night contribution margin per order by city, most negative first
WITH orders AS (
  SELECT city, count(*) AS orders, sum(net_revenue - rider_cost - packaging_cost) AS before_store
  FROM order_economics
  WHERE is_night AND is_post_launch
  GROUP BY city),
store AS (SELECT city, sum(store_cost) AS store_cost FROM store_nights GROUP BY city)
SELECT city, orders, round((before_store - store_cost) / orders, 2) AS cm_per_night_order
FROM orders JOIN store USING (city)
ORDER BY cm_per_night_order;
