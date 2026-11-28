# Stage 2 Handoff: Delivery Outcomes

Owner: Neamat. Receiver: Mina.
Inputs: `data/processed/orders.csv` and `data/processed/order_items.csv` (unchanged).

## What was done

- Compared the promised and actual delivery date for every order and marked it `on_time`, `late` or `unknown`.
- Checked the carrier pickup time against the item shipping deadline, only where one seller and one deadline make the attribution clear.
- Flagged missing and inconsistent dates.
- Aggregated everything to one row per order (99,441 rows).

## Where the results are

| Item | Path |
|---|---|
| Order-level results | `data/stage2/delivery/order_delivery.csv` |
| Summary counts with denominators | `data/stage2/delivery/delivery_summary.csv` |
| Analysis code | `src/analytics/stage2/analyze_delivery.py` |
| Loader (safe to run twice) | `src/db/load_stage2_delivery.py` |
| Tests | `tests/test_delivery.py` |

Run from the repo root:

```
python -m src.analytics.stage2.analyze_delivery
python -m src.db.load_stage2_delivery
python -m pytest tests/test_delivery.py
```

The loader creates `order_delivery` and `delivery_summary` if they do not exist and upserts on `order_id`, so a second run updates the same rows. It needs the Stage 1 `orders` table to be loaded first.

## Rules

| Column | Rule |
|---|---|
| `delay_days` | customer delivery date minus estimated date, dates compared, not times; positive is late |
| `delivery_outcome` | `on_time` if `delay_days <= 0`, `late` if `> 0`, `unknown` if the order is not `delivered` or has no customer delivery date |
| `delivery_unknown_reason` | `in_progress`, `canceled_or_unavailable`, `delivered_missing_date`, `status_conflict` |
| `handoff_status` | carrier pickup time vs `shipping_limit_date`: `on_time`, `late` or `unknown` |
| `handoff_unknown_reason` | `multiple_sellers`, `no_items`, `no_carrier_date`, `deadline_outlier`, `multiple_deadlines` |
| `flag_*`, `has_date_issue`, `date_issues` | missing or inconsistent dates; `date_issues` lists the flags of the order |

These rules give the same `delay_days`, late flag and delay buckets as `metrics.py` (Shahd) and the `order_metrics` view.

## Key numbers

| Measure | Orders | Denominator | Share |
|---|---:|---:|---:|
| Late delivery rate | 6,534 | 96,470 delivered orders with a delivery date | 6.77% |
| Late rate without orders that have a date flag | 6,509 | 95,093 | 6.84% |
| Unknown outcome | 2,971 | 99,441 all orders | 2.99% |
| Late handoff | 8,797 | 96,376 orders with a clear check | 9.13% |
| Late delivery when the handoff was late | 1,812 | 8,659 | 20.93% |
| Late delivery when the handoff was on time | 4,708 | 86,532 | 5.44% |
| Orders with at least one date flag | 1,404 | 99,441 | 1.41% |

Unknown outcomes: 1,729 in progress, 1,228 canceled or unavailable, 8 delivered without a date, 6 canceled with a delivery date.
Handoff not checked for 3,065 orders: 1,278 with several sellers, 1,005 without a carrier date, 775 without items, 7 with an outlier deadline.

## Notes for the join

- Join on `order_id`; each order appears once.
- Use `on_time + late` as the denominator for rates. `unknown` is not late.
- A late order with `handoff_status = late` missed the seller deadline; with `on_time` the seller met it, so the delay came after the handoff.
- Orders with several sellers have one carrier date, so their handoff is not attributed to a seller.
