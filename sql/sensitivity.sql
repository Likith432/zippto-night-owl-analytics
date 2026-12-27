-- Would a different reading of a question change the answer?
WITH s AS (SELECT * FROM order_economics WHERE is_post_launch),
store AS (SELECT sum(store_cost) AS c FROM store_nights),
buyers AS (SELECT customer_id, count(*) AS k FROM s WHERE is_night GROUP BY customer_id),
per_buyer AS (SELECT experiment_group, avg(k) AS v FROM buyers JOIN experiment USING (customer_id) GROUP BY ALL),
all_orders AS (
  SELECT is_night FROM s
  UNION ALL SELECT is_night_order FROM cancelled_orders WHERE is_post_launch)
SELECT 'Q3 night share % if cancelled orders are counted' AS reading,
       (SELECT round(100.0 * count(*) FILTER (is_night) / count(*), 2) FROM all_orders) AS value
UNION ALL SELECT 'Q4 night AOV (Rs) after discount', (SELECT round(avg(gmv - discount), 2) FROM s WHERE is_night)
UNION ALL SELECT 'Q4 day AOV (Rs) after discount', (SELECT round(avg(gmv - discount), 2) FROM s WHERE NOT is_night)
UNION ALL SELECT 'Q6 night margin (Rs) if refunds are deducted',
       (SELECT round((sum(net_revenue - rider_cost - packaging_cost - refund_amount) - any_value(c)) / count(*), 2)
        FROM s, store WHERE is_night)
UNION ALL SELECT 'Q6 night margin (Rs) before store cost',
       (SELECT round(avg(net_revenue - rider_cost - packaging_cost), 2) FROM s WHERE is_night)
UNION ALL SELECT 'Q12 lift % counting only night buyers (biased)',
       (SELECT round(100 * (max(v) FILTER (experiment_group = 'free_delivery')
                          / max(v) FILTER (experiment_group = 'control') - 1), 2) FROM per_buyer);
