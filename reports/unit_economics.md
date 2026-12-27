# Unit economics (M2)

Since 28 September 2026, delivered orders. Contribution = 22% x (GMV - discount) + delivery fee - rider - packaging - night store cost.

## Are night orders margin-positive?

**No.** A night order contributes −₹21.52 and a day order ₹97.17. Before the store cost a night order earns ₹48.71, so night covers its variable costs but not the cost of keeping stores open. 1 of 16 night stores made money. Weekly night margin per order moved from −₹18.96 in the first week to −₹22.73 in the last.

## Contribution per order by hour band and city (Rs)

| city | Afternoon (12-17) | Evening (17-24) | Morning (06-12) | Night (00-04) |
|---|---|---|---|---|
| Bengaluru | 99.5 | 95.38 | 97.7 | -1.77 |
| Gurugram | 99.33 | 96.5 | 98.12 | -50.65 |
| Hyderabad | 98.11 | 96.69 | 96.94 | -52.14 |
| Mumbai | 98.39 | 96.29 | 97.62 | -9.41 |

Store cost is charged to the night band only; the cost sheet gives no day store cost, so day and night margins are not like for like.

## Why a night order earns less than a day order

| line | day_per_order | night_per_order | effect_on_night_vs_day |
|---|---|---|---|
| goods_margin | 123.99 | 102.13 | -21.85 |
| delivery_fees | 15.0 | 11.58 | -3.42 |
| rider_cost | 34.81 | 58.0 | -23.19 |
| packaging_cost | 7.0 | 7.0 | 0.0 |
| store_cost | 0.0 | 70.23 | -70.23 |

![Day to night](figures/day_to_night_waterfall.png)

![By hour](figures/margin_by_hour.png)

## What it would take to break even

Each lever on its own, everything else unchanged.

| lever | today | needed_to_break_even |
|---|---|---|
| Night orders per store-night | 32.75 | 47.22 |
| Rider cost per night order (Rs) | 58.0 | 36.48 |
| Delivery fee per night order (Rs) | 11.58 | 33.1 |
| Gross margin on goods (%) | 22.0 | 26.64 |
| Average order value, GMV (Rs) | 475.08 | 572.9 |
| Store cost per store-night (Rs) | 2300.0 | 1595.19 |

## Scenarios

| scenario | night_contribution_8_weeks |
|---|---|
| Actual | -631513.0 |
| Free-delivery group also pays Rs 25 (no orders lost, so an upper bound) | -237663.0 |
| No night delivery in Gurugram and Hyderabad (those orders lost) | -102236.0 |
| Close the 15 loss-making night stores (those orders lost) | 639.0 |

## How sure are we?

| city | night_cm_per_order | ci_low | ci_high | pct_of_resamples_loss_making |
|---|---|---|---|---|
| All cities | -21.52 | -22.74 | -20.29 | 100.0 |
| Bengaluru | -1.77 | -3.43 | -0.07 | 97.9 |
| Gurugram | -50.65 | -53.18 | -48.24 | 100.0 |
| Hyderabad | -52.14 | -56.48 | -47.93 | 100.0 |
| Mumbai | -9.41 | -11.08 | -7.83 | 100.0 |

## Night stores

| store_id | city | orders_per_night | breakeven_orders_per_night | cm_per_order | total_contribution |
|---|---|---|---|---|---|
| SHYD00 | Hyderabad | 22.5 | 47.5 | -53.82 | -67813.0 |
| SGUR01 | Gurugram | 23.9 | 50.2 | -50.33 | -67437.0 |
| SGUR00 | Gurugram | 22.7 | 47.5 | -53.13 | -67417.0 |
| SHYD02 | Hyderabad | 22.1 | 46.2 | -54.05 | -67021.0 |
| SGUR03 | Gurugram | 23.6 | 48.6 | -50.14 | -66292.0 |
| SHYD01 | Hyderabad | 22.6 | 46.3 | -52.31 | -66070.0 |
| SGUR02 | Gurugram | 23.4 | 46.6 | -49.11 | -64235.0 |
| SHYD03 | Hyderabad | 23.2 | 45.4 | -48.53 | -62992.0 |
| SMUM03 | Mumbai | 40.1 | 50.3 | -11.61 | -26061.0 |
| SMUM01 | Mumbai | 40.1 | 48.4 | -9.78 | -21990.0 |
| SMUM00 | Mumbai | 38.7 | 46.6 | -10.07 | -21833.0 |
| SMUM02 | Mumbai | 41.3 | 46.5 | -6.29 | -14538.0 |
| SBEN02 | Bengaluru | 44.5 | 47.0 | -2.75 | -6856.0 |
| SBEN00 | Bengaluru | 44.9 | 47.1 | -2.36 | -5953.0 |
| SBEN03 | Bengaluru | 44.1 | 46.1 | -2.28 | -5644.0 |
| SBEN01 | Bengaluru | 46.2 | 46.0 | 0.25 | 637.0 |

## Limits

- Eight weeks of data with no holiday season.
- Refunds are not deducted here; see the sensitivity in answers.md.
- Scenarios are arithmetic, not forecasts: they ignore how customers would react and any day orders lost when a store stops night delivery.
