# Free delivery experiment (M4)

42,000 customers, randomised one by one, followed for 8 weeks from 28 September 2026. Metrics are per assigned customer. Contribution is before the fixed night store cost.

## Verdict

Free delivery changed night orders per user by +14.9% and night contribution per user by Rs -12.48 (95% interval -14.16 to -10.80). There was no significant change in conversion, so the extra orders look to come from buyers ordering more often. The lift was 31.9% in weeks 1-2 and 7.5% in weeks 5-8.

**Recommendation: do not roll out free delivery in this form.** It buys orders and loses money.

## Was the randomisation sound?

| measure | smd | p_value |
|---|---|---|
| Sample ratio 50/50 |  | 0.34 |
| pre_orders | -0.0021 | 0.83 |
| pre_gmv | -0.0061 | 0.53 |
| city mix |  | 0.49 |
| signup_month mix |  | 0.089 |

## Effects

| metric | role | control | free_delivery | difference | ci_low | ci_high | p_value | lift_pct | p_holm |
|---|---|---|---|---|---|---|---|---|---|
| Night conversion | primary | 0.2118 | 0.2153 | 0.0035 | -0.0043 | 0.0114 | 0.38 | 1.6675 | 0.75 |
| Night orders per user | primary | 0.6501 | 0.7467 | 0.0966 | 0.067 | 0.1262 | 1.7e-10 | 14.855 | 5e-10 |
| Night AOV (Rs) | primary | 474.5427 | 475.5359 | 0.9932 | -4.0341 | 6.2439 | 0.71 | 0.2093 | 0.75 |
| Night contribution per user (Rs) | primary | 40.2984 | 27.8211 | -12.4774 | -14.1554 | -10.7993 | 5.5e-48 | -30.9625 | 2.2e-47 |
| Day orders per user | guardrail | 3.4213 | 3.4539 | 0.0326 | -0.026 | 0.0912 | 0.28 | 0.9537 |  |
| All-hours contribution per user (Rs) | guardrail | 371.8357 | 364.3706 | -7.465 | -13.7721 | -1.158 | 0.02 | -2.0076 |  |

p_holm corrects for testing four primary metrics. AOV is measured only on buyers, and who buys could itself be affected by the fee, so read it with care.

## Does pre-launch behaviour change the estimate?

| estimate | control | free_delivery | difference | ci_low | ci_high | p_value |
|---|---|---|---|---|---|---|
| Unadjusted | 0.6501 | 0.7467 | 0.0966 | 0.067 | 0.1262 | 1.7e-10 |
| CUPED adjusted | 0.6501 | 0.7467 | 0.0966 | 0.067 | 0.1262 | 1.6e-10 |

## Novelty effect

![Weekly lift](figures/weekly_lift.png)

| week | lift_pct | ci_low_pct | ci_high_pct |
|---|---|---|---|
| 1 | 36.5735 | 28.016 | 45.131 |
| 2 | 27.1882 | 18.898 | 35.4784 |
| 3 | 12.0466 | 4.2907 | 19.8025 |
| 4 | 14.4234 | 6.4705 | 22.3763 |
| 5 | 10.1906 | 2.3129 | 18.0683 |
| 6 | 12.5093 | 4.6776 | 20.341 |
| 7 | 7.4668 | -0.3734 | 15.3071 |
| 8 | -0.0289 | -7.4976 | 7.4399 |

| period | control | free_delivery | difference | ci_low | ci_high | p_value |
|---|---|---|---|---|---|---|
| weeks 1-2 | 0.0791 | 0.1044 | 0.0252 | 0.02 | 0.0305 | 7.3e-21 |
| weeks 5-8 | 0.0819 | 0.088 | 0.0061 | 0.002 | 0.0102 | 0.0036 |
| late minus early | 0.0028 | -0.0163 | -0.0191 | -0.0241 | -0.0141 | 5.9e-14 |

## What the waived fee bought

| period | free_group_night_orders | extra_orders | fees_waived_rs | waived_fee_per_extra_order_rs |
|---|---|---|---|---|
| Weeks 1-8 | 15,754 | 2,037.5747 | 393,850 | 193.2935 |
| Weeks 5-8 | 7,430 | 515.7669 | 185,750 | 360.1433 |

## By city (exploratory)

| city | control | free_delivery | difference | ci_low | ci_high | p_value | p_cities_differ |
|---|---|---|---|---|---|---|---|
| Bengaluru | 0.6646 | 0.7359 | 0.0713 | 0.0208 | 0.1219 | 0.0057 | 0.32 |
| Gurugram | 0.628 | 0.7654 | 0.1374 | 0.0665 | 0.2083 | 0.00015 | 0.32 |
| Hyderabad | 0.6449 | 0.7124 | 0.0675 | -0.0017 | 0.1367 | 0.056 | 0.32 |
| Mumbai | 0.6503 | 0.7681 | 0.1178 | 0.0636 | 0.172 | 2.1e-05 | 0.32 |

## How could this result be wrong?

- **Short window.** The lift was still moving at week 8, so the long-run effect is unknown.
- **Shared stores and riders.** Both groups use them, so extra orders in one group could slow delivery for the other.
- **One season, four cities.** No festival or holiday period is covered.
- **Habit is not tested.** The fee was never switched back on, so we cannot tell whether free-delivery users would keep ordering at night while paying.
- **City results** split the sample and were not the planned test.
