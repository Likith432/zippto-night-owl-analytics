-- Refunded GMV as % of GMV. A refund counts in the period of its original sale.
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
       round(100 * sum(refund_amount) / sum(gmv), 3) AS refund_rate_pct
FROM fact_orders
WHERE is_post_launch
GROUP BY ALL
ORDER BY period DESC;
