-- Weekly contribution per order, night and day
SELECT strftime(date_trunc('week', order_date), '%Y-%m-%d') AS week_start, period, count(*) AS orders,
       round(avg(gmv), 2) AS aov,
       round(avg(net_revenue), 2) AS net_revenue_per_order,
       round(avg(rider_cost), 2) AS rider_per_order,
       round(avg(packaging_cost), 2) AS packaging_per_order,
       round(avg(allocated_store_cost), 2) AS store_per_order,
       round(avg(contribution), 2) AS cm_per_order,
       round(sum(contribution), 0) AS total_contribution
FROM order_contribution
GROUP BY week_start, period
ORDER BY week_start, period DESC;
