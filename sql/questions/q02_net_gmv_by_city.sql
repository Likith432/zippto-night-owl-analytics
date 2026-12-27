-- Net GMV (GMV minus refunds) by city since launch, ranked
SELECT rank() OVER (ORDER BY sum(net_gmv) DESC) AS city_rank, city, sum(net_gmv) AS net_gmv
FROM fact_orders
WHERE is_post_launch
GROUP BY city
ORDER BY city_rank;
