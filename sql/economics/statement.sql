-- Contribution statement, night and day, since launch: GMV down to contribution
SELECT period, count(*) AS orders,
       sum(gmv) AS gmv,
       sum(discount) AS discount,
       sum(gmv - discount) AS net_merchandise,
       sum(net_revenue - delivery_fee) AS goods_margin,
       sum(delivery_fee) AS delivery_fees,
       sum(net_revenue) AS net_revenue,
       sum(rider_cost) AS rider_cost,
       sum(packaging_cost) AS packaging_cost,
       sum(allocated_store_cost) AS store_cost,
       sum(contribution) AS contribution
FROM order_contribution
GROUP BY period
ORDER BY period DESC;
