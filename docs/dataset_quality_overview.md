# Dataset and Data-Quality Overview

Sources: `audit_report.md` (raw data), `cleaning_log.md` and `cleaning_rules.md` (prepared data), and a re-check of the prepared and raw CSV files.

## 1. Dataset summary

- About 100,000 orders from a Brazilian marketplace across 9 tables: orders, items, payments, reviews, customers, sellers, products, category translation and geolocation.
- Orders span 2016-09-04 to 2018-10-17. Amounts are in BRL: item prices total 13.59M, freight 2.25M, payments 16.01M.
- Order status: delivered 97.0%, shipped 1.1%, canceled 0.6%, unavailable 0.6%, invoiced 0.3%, processing 0.3%.
- Reviews: 98,673 reviewed orders. Score 5: 57.8%, 4: 19.3%, 3: 8.2%, 2: 3.2%, 1: 11.5%. 41.3% have a text comment (Portuguese).
- Customers: 96,096 unique people; 2,997 (3.1%) ordered more than once.
- Prepared data: all 9 primary keys are unique and not null, and all 7 foreign keys have 0 orphans.

## 2. Quality issues and handling

| # | Issue | Size | Handling | Impact |
|---|---|---|---|---|
| 1 | Inconsistent order timestamps | 1,397 orders (1.4%) | Flagged with `has_timestamp_issue` (ORD-03 to ORD-08) | Exclude from delivery-time metrics |
| 2 | Orders with no items | 775 (603 unavailable, 164 canceled, 5 created, 2 invoiced, 1 shipped) | Retained (INT-01) | Item value is NULL |
| 3 | Several reviews per order | 551 extra rows | Latest kept, others moved to `excluded/` (REV-01) | Average score is per order |
| 4 | `review_id` shared by different orders | 561 ids over 1,139 rows | Retained; not a key (REV-01b) | Do not join on `review_id` |
| 5 | Payments differ from items plus freight by more than 1.00 | 249 orders | Retained (INT-04) | Use `price` for revenue |
| 6 | Several payment rows per order | 2,961 orders | Retained (PAY-03) | Aggregate before joining |
| 7 | Invalid payment rows | 11 | Flagged (PAY-02) | Optional exclusion |
| 8 | Products with missing category and listing attributes | 610 (1.85%) | Category set to `unknown`, other fields NULL (PRD-02, PRD-06) | `unknown` appears as a category |
| 9 | Products with missing weight or dimensions | 6 | Flagged (PRD-03, PRD-04) | None for Stage 1 |
| 10 | Categories without English translation | 2 | Added to the translation table (TRN-01) | None |
| 11 | Geolocation duplicates, wrong coordinates, inconsistent city spelling | 1,000,163 rows reduced to 19,011 | One row per zip prefix (GEO-01 to GEO-04) | Not used by Stage 1 KPIs |
| 12 | Customer zip prefixes without a geolocation row | 158 prefixes (279 customers) | No foreign key (INT-05) | Missing from map views |
| 13 | Review text with whitespace, line breaks and very short comments | thousands | Trimmed only (REV-03, REV-06, REV-07) | CSV must be read as quoted |
| 14 | Misspelled column names | 2 | Renamed to `..._length` (PRD-01) | Use the new names |

## 3. Additional observations

| # | Observation | Impact | Recommendation |
|---|---|---|---|
| N1 | Uneven time coverage. 2016 has 4 orders in September, 324 in October, none in November and 1 in December. 2018-09 has 16 orders and 2018-10 has 4. The complete period is 2017-01 to 2018-08. | Monthly trends show a false drop at both ends | Limit trend charts to 2017-01 to 2018-08 |
| N2 | `payment_sequential` does not always start at 1; 80 orders have no sequence 1. | `WHERE payment_sequential = 1` drops these orders | Aggregate payments per order |
| N3 | 4 zip prefixes (`78131`, `95130`, `83252`, `18243`) are absent from the prepared geolocation file because all their raw rows were outside Brazil. This explains 19,015 raw prefixes versus 19,011 prepared. One customer uses one of them. | Geolocation cannot be a strict foreign key | Record in the cleaning log |
| N4 | 7 distinct seller zip prefixes have no geolocation row; INT-05 covers customers only. | Seller map views | Add a rule for sellers |
| N5 | Geolocation counts differ between audit and log. The audit reports 261,831 duplicate rows and 29 out-of-Brazil rows; the log reports 279,667 duplicates dropped and 25 out-of-Brazil rows dropped. City text is normalised before de-duplication, and 4 of the 29 outliers were already duplicates. | None | Note in `cleaning_rules.md` |
| N6 | `review_creation_date` has a time part in 84 rows; `order_estimated_delivery_date` is always midnight. | None | Keep as TIMESTAMP |
| N7 | 39 zip prefixes appear with more than one city name in `customers`. | City charts can split one city | Use state or zip prefix for geography |
| N8 | Raw versus prepared comparison. `orders`: same 99,441 ids and identical original columns. `order_items` and `order_payments`: same keys and row counts, identical `price`, `freight_value` and `payment_value`. `order_reviews`: 99,224 raw rows equal 98,673 kept plus 551 in `order_reviews_superseded.csv`. Translation table: 71 raw rows, 74 prepared. | Prepared data matches the documented rules | None |
| N9 | `olist_order_reviews_dataset_translated.csv` has 100,000 rows. It contains all 99,224 original (review_id, order_id) pairs with the same score, plus 776 rows that are not in the original reviews, all with text. 770 of them belong to orders that have no review in the original. 28 original comments have no translation, and some orders have up to 3 rows. | Mixing it with Stage 1 review KPIs would add reviews that the original data does not contain | Do not load in Stage 1; for Stage 2 use only the matching pairs or define a rule |

## 4. Proposed validation checks

### A. Structure

| ID | Check | Expected |
|---|---|---|
| V-01 | All 9 prepared files exist with the columns in `data_dictionary.md` | exact match |
| V-02 | Row counts: orders 99,441; order_items 112,650; order_payments 103,886; order_reviews 98,673; customers 99,441; sellers 3,095; products 32,951; translation 74; geolocation 19,011 | exact match |
| V-03 | Primary keys unique and not null in all tables | 0 violations |
| V-04 | Foreign keys R1 to R7 | 0 orphans |
| V-05 | Zip prefix columns are 5-character text | 0 violations |
| V-06 | Flag columns contain only True or False | 0 other values |

### B. Domain

| ID | Check | Expected |
|---|---|---|
| V-07 | `order_status` is one of the 8 known values | 0 unknown |
| V-08 | `payment_type` is one of the 5 known values | 0 unknown |
| V-09 | `review_score` is between 1 and 5 | 0 outside |
| V-10 | `price > 0` and `freight_value >= 0` | 0 violations |
| V-11 | `customer_state` and `seller_state` are 2 upper-case letters | 0 violations |
| V-12 | `order_purchase_timestamp` between 2016-09-01 and 2018-10-31 | 0 outside |
| V-13 | `has_comment` equals `review_comment_message IS NOT NULL` | 0 mismatches |
| V-14 | `has_timestamp_issue` equals the OR of the five flags | 0 mismatches |
| V-15 | `order_item_id` runs from 1 to n without gaps in each order | 0 orders with gaps |

### C. Reconciliation after the database load

| ID | Check | Expected |
|---|---|---|
| V-16 | Row count of each table equals its CSV row count | match |
| V-17 | `SUM(price)` 13,591,643.70; `SUM(freight_value)` 2,251,909.54; `SUM(payment_value)` 16,008,872.12 | match |
| V-18 | Delivered orders 96,478; canceled orders 625 | match |
| V-19 | `AVG(review_score)` and the score distribution equal the CSV result | match |
| V-20 | The aggregated join in `erd.md` section 4 returns 99,441 rows | match |
| V-21 | Comments containing a line break equal the CSV count (2,686) | match |
| V-22 | Zip prefixes starting with `0` have the same count in the CSV and the database | match |

### D. Warnings

| ID | Check | Current value |
|---|---|---|
| V-23 | Orders with `has_timestamp_issue = True` | 1,397 |
| V-24 | Orders where the absolute difference between items plus freight and payments exceeds 1.00 | 249 |
| V-25 | Customer prefixes without geolocation | 158 |
| V-26 | Seller prefixes without geolocation | 7 |
| V-27 | Orders purchased outside 2017-01 to 2018-08 | about 350 |

```sql
SELECT COUNT(*) FROM orders o
LEFT JOIN (SELECT order_id, SUM(price) AS v FROM order_items GROUP BY order_id) i USING (order_id)
LEFT JOIN (SELECT order_id, SUM(payment_value) AS p FROM order_payments GROUP BY order_id) pay USING (order_id)
LEFT JOIN order_reviews r USING (order_id);

SELECT COUNT(*) FROM (
  SELECT order_id FROM order_items GROUP BY order_id
  HAVING MAX(order_item_id) <> COUNT(*)
) t;
```

The first query is V-20 and returns 99,441. The second is V-15 and returns 0.

## 5. KPI definitions

| KPI | Definition | Value |
|---|---|---:|
| Total orders | `COUNT(DISTINCT order_id)` in `orders`, all statuses | 99,441 |
| Sales order | Order with at least one item and status other than `canceled` or `unavailable` | 98,199 |
| Gross item value | `SUM(price)` over sales orders; freight excluded; not profit and not `payment_value` | 13,494,400.74 BRL |
| Average order value | Gross item value divided by sales orders | 137.42 BRL |
| Average review score | `AVG(review_score)` over reviewed orders (98,673 of 99,441) | 4.09 |
| Late delivery rate | Delivered orders with a customer delivery date whose delivery date is after the estimated date (dates compared, not times) | 6.77% |
| Average delivery days | Delivered orders, excluding `has_timestamp_issue = True` | 12.62 days |

Notes:

1. `SUM(price)` over all items is 13,591,643.70 BRL; the difference of 97,242.96 BRL comes from 467 orders that have items but are `canceled` or `unavailable`.
2. The late delivery rate is 6.84% when orders with `has_timestamp_issue = True` are also excluded.
3. Trend charts use 2017-01 to 2018-08.
4. Customers are counted with `customer_unique_id`.
