# Bonus analyses

## Do night users order more during the day too?

Customers with at least one order before launch. Values are day orders per customer per week.

| group | customers | pre | post | change |
|---|---|---|---|---|
| night_user | 7775 | 0.498 | 0.473 | -0.025 |
| other | 28469 | 0.493 | 0.473 | -0.02 |

| estimate | day_orders_per_week | ci_low | ci_high |
|---|---|---|---|
| 1. Simple gap in weekly day orders since launch | -0.0 | -0.01 | 0.009 |
| 2. Same gap before night delivery existed | 0.005 | -0.004 | 0.014 |
| 3. Difference in the change (difference-in-differences) | -0.005 | -0.014 | 0.003 |
| 4. Gap between customers with similar pre-launch activity | -0.004 | -0.012 | 0.004 |

These are associations: customers chose to order at night. The only randomised evidence is the fee test, where free night delivery changed day orders per user by +0.95% (p = 0.28).

## Night demand, next 4 weeks

Backtest on unseen nights (lower is better):

| model | mae | wape_pct | bias |
|---|---|---|---|
| Exponential smoothing | 15.02 | 2.95 | 2.45 |
| Mean of last 14 nights | 16.02 | 3.14 | 6.3 |
| Same weekday last week | 20.3 | 3.98 | 0.02 |
| Weekday mean, last 4 weeks | 22.48 | 4.41 | 18.89 |
| Linear trend | 33.71 | 6.61 | -29.88 |

Chosen: **Exponential smoothing**, 14,154 night orders in 28 days. The 80% range on each night comes from past forecast errors. It covers the 28 days after the last order in the data.

| city | night_orders_28_days | night_stores | orders_per_store_night | needed_to_break_even |
|---|---|---|---|---|
| Bengaluru | 4878.4 | 4 | 43.6 | 46.6 |
| Gurugram | 2471.1 | 4 | 22.1 | 48.2 |
| Hyderabad | 2394.0 | 4 | 21.4 | 46.3 |
| Mumbai | 4410.0 | 4 | 39.4 | 47.9 |

Limits: 56 nights of history, no holidays, weather or marketing, and a launch-week spike.
