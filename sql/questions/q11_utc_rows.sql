-- Raw rows stamped in UTC (ending in Z)
SELECT count(*) AS utc_rows FROM raw_orders WHERE ends_with(created_at, 'Z');
