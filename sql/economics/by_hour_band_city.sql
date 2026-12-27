-- Contribution per order by hour band and city (requirement M2)
SELECT city, hour_band, count(*) AS orders,
       round(avg(gmv), 2) AS aov,
       round(avg(net_revenue), 2) AS net_revenue_per_order,
       round(avg(rider_cost), 2) AS rider_per_order,
       round(avg(packaging_cost), 2) AS packaging_per_order,
       round(avg(allocated_store_cost), 2) AS store_per_order,
       round(avg(contribution), 2) AS cm_per_order,
       round(sum(contribution), 0) AS total_contribution
FROM order_contribution
GROUP BY city, hour_band
ORDER BY city, hour_band;
