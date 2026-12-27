# Data quality audit

## Issues and fixes (M1)

| issue | raw_rows_affected | fix | count_before | count_after |
|---|---|---|---|---|
| Duplicate order rows | 3702 | Keep one row per order_id | 340249 | 336547 |
| UTC timestamps (raw rows) | 102224 | Add 5h30m | 102224 | 0 |
| Non-standard city spellings (raw rows) | 102359 | Map to 4 cities | 13 | 4 |
| Test orders (raw rows) | 917 | Exclude | 900 | 0 |
| Refund rows, negative GMV (raw rows) | 10128 | Separate and link to the sale | 10005 | 0 |
| Cancelled rows, non-test (raw rows) | 8762 | Exclude from delivered | 8661 | 0 |

## Raw rows to delivered orders

| step | rows_removed | rows_left |
|---|---|---|
| Raw rows | 0 | 340249 |
| Remove duplicate copies | 3702 | 336547 |
| Remove test orders | 900 | 335647 |
| Separate refunds | 10005 | 325642 |
| Separate cancelled | 8661 | 316981 |

## Missing values

| column | CANCELLED | DELIVERED | REFUNDED | how_handled |
|---|---|---|---|---|
| promo_code | 7183 | 263588 | 10128 | No promo used. Left blank. |
| delivered_minutes | 8793 | 0 | 10128 | Never delivered (cancelled) or a refund row. Not imputed. |

## Duplicate detection methods

| method | duplicate_rows_found |
|---|---|
| drop_duplicates() on every column | 1133 |
| Ignore timestamp and source, cities as typed | 1908 |
| One row per order_id, after checking copies agree | 3702 |

## City spellings

| raw_label | raw_rows | maps_to |
|---|---|---|
| 'Bengaluru' | 80300 | Bengaluru |
| 'bengaluru ' | 11624 | Bengaluru |
| 'Bangalore' | 11578 | Bengaluru |
| 'BLR' | 11501 | Bengaluru |
| 'Gurugram' | 42640 | Gurugram |
| 'Gurgaon' | 9228 | Gurugram |
| 'gurugram' | 9088 | Gurugram |
| 'Hyderabad' | 42111 | Hyderabad |
| 'hyderabad ' | 9041 | Hyderabad |
| 'Hyd' | 9035 | Hyderabad |
| 'Mumbai' | 72839 | Mumbai |
| 'Bombay' | 15687 | Mumbai |
| 'mumbai' | 15577 | Mumbai |

## Validation checks

| check | result |
|---|---|
| order_id is unique | PASS |
| rows reconcile to the raw file | PASS |
| money reconciles to the raw file | PASS |
| no test orders in delivered | PASS |
| no missing delivery time on delivered orders | PASS |
| exactly four cities | PASS |
| every refund has a delivered sale | PASS |
| no refund exceeds its sale | PASS |
| no night orders before launch | PASS |

## Integrity checks (0 means clean)

| check | bad_rows |
|---|---|
| store_id missing from stores.csv | 0 |
| order city differs from store city | 0 |
| rider_id missing from riders.csv | 0 |
| order city differs from rider city | 0 |
| customer_id missing from customers.csv | 0 |
| order city differs from customer city | 0 |
| order placed before customer signup | 0 |
| night order at a store not enabled for night | 0 |
| same customer, store, value and time under two order_ids | 0 |
| delivered order with GMV of zero or less | 0 |
| delivered order with discount above GMV | 0 |

## What changes if a fix is skipped

| scenario | delivered_orders | night_share_pct | night_aov | day_aov |
|---|---|---|---|---|
| All fixes applied | 316981 | 16.89 | 475.08 | 575.3 |
| UTC not converted to IST | 316981 | 13.73 | 489.43 | 569.45 |
| Duplicates kept | 320442 | 16.9 | 475.11 | 575.39 |
| Test orders kept | 317851 | 16.89 | 473.8 | 573.82 |
