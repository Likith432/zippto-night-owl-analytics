-- DuckDB tables and views. Run from the project root, after run_pipeline.py.

CREATE TABLE raw_orders AS
SELECT * FROM read_csv('data/raw/orders.csv', types={'created_at': 'VARCHAR'});

CREATE TABLE rider_cost AS SELECT * FROM read_csv('data/raw/cost_rider_by_hour.csv');

CREATE TABLE cost_sheet AS
SELECT gross_margin_on_goods, packaging_cost_per_order, night_store_cost_per_store_per_night_inr
FROM read_json('data/raw/cost_sheet.json');

CREATE TABLE experiment AS
SELECT customer_id, experiment_group FROM read_csv('data/processed/experiment_assignment_clean.csv');

-- Delivered, non-test orders: one row per order, money as exact decimals
CREATE TABLE fact_orders AS
SELECT order_id, customer_id, store_id, city,
       order_date_ist AS order_date, order_hour_ist AS order_hour,
       is_night_order AS is_night, is_post_launch,
       gmv::DECIMAL(12,2) AS gmv, discount::DECIMAL(12,2) AS discount,
       delivery_fee::DECIMAL(12,2) AS delivery_fee,
       refund_amount::DECIMAL(12,2) AS refund_amount, net_gmv::DECIMAL(12,2) AS net_gmv,
       is_on_time
FROM read_csv('data/processed/delivered_orders.csv', sample_size=-1);

CREATE TABLE cancelled_orders AS
SELECT * FROM read_csv('data/processed/cancelled_orders.csv', sample_size=-1);

-- Built by the pipeline: every night store x every night since launch, empty nights included
CREATE TABLE store_nights AS SELECT * FROM read_csv('data/processed/store_nights.csv');

-- Order-level economics before the fixed night store cost
CREATE VIEW order_economics AS
SELECT o.*,
       k.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
       r.rider_cost_per_order AS rider_cost,
       k.packaging_cost_per_order AS packaging_cost
FROM fact_orders o
JOIN rider_cost r ON r.hour = o.order_hour
CROSS JOIN cost_sheet k;
