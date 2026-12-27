# Data dictionary: data/processed

| Table | One row is |
|---|---|
| orders_clean | one order_id after deduplication, test orders included and flagged |
| delivered_orders | one delivered, non-test order |
| refund_orders | one refund (negative GMV), linked by parent_order_id |
| cancelled_orders | one cancelled, non-test order |
| store_nights | one night-enabled store on one night since launch, even with no orders |
| customers_clean, stores_clean, riders_clean | dimension rows with standard city names |
| experiment_assignment_clean | one customer and their group |

## Columns added by the pipeline

| Column | Meaning |
|---|---|
| created_at_ist | created_at in IST |
| analysis_time_ist | Time used for analysis. A refund takes the time of its sale |
| order_date_ist, week_start, order_hour_ist, hour_band | Calendar fields from analysis_time_ist (week starts Monday) |
| is_night_order | Hour 0 to 3 IST |
| is_post_launch | On or after 28 September 2026, 00:00 IST |
| parent_order_id | On refunds, the order being refunded |
| refund_amount | On delivered orders, total refunded (positive) |
| net_gmv | gmv minus refund_amount. Do not subtract the refund rows again |
| delivery_delay_minutes, is_on_time | delivered minus promised minutes; on time if zero or less |
| experiment_group | free_delivery or control |
| store_cost | Night store cost per store per night, from cost_sheet.json |
