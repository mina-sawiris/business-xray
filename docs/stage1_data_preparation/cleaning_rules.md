# Cleaning Rules: Olist dataset (Business X-Ray, Stage 1)

**Owner:** Heba (Data Cleaning & Preprocessing)
**Coordinated with:** Neamat (keys/grains), Youssef (schema/loader), Shahd (KPIs)
**Implemented by:** `src/data/clean.py` (rule IDs below match the script and `docs/stage1_data_preparation/cleaning_log.md`)
**Evidence:** `docs/stage1_data_preparation/audit_report.md` (produced by `src/data/audit.py` on the raw files)

> **Status: DRAFT for team review.** Counts marked *(audit)* come from the raw-data audit. Final counts
> after cleaning are generated in `docs/stage1_data_preparation/cleaning_log.md` every time `clean.py` runs. Section 6 lists the
> decisions that need a teammate's confirmation.

---

## 1. Principles

1. **Raw files are never modified.** `clean.py` only reads `data/raw/` and writes to `data/processed/`. It refuses to run if both folders are the same.
2. **Nothing is silently lost.** Rows that are removed are written to `data/processed/excluded/`.
3. **Flag, don't delete, when a value is suspicious but possible.** Flags are boolean `flag_*` columns so analysts can choose to include or exclude them.
4. **Don't invent data.** Missing values stay NULL (no imputation), except the explicit placeholder `unknown` for missing product categories.
5. **Review text is kept as written.** Only leading/trailing spaces are trimmed. Language, spelling and punctuation are untouched because Stage 2 (NLP) needs the original wording.
6. **Repeatable.** Same raw input gives the same output. Each run rewrites `docs/stage1_data_preparation/cleaning_log.md` with rows affected per rule and sanity-check results.

## 2. Decision vocabulary

| Decision | Meaning |
|---|---|
| **Retain** | Kept as is, deliberately (the audit flagged it but it is valid) |
| **Correct** | Value changed or standardised |
| **Flag** | Row kept, boolean column added |
| **Exclude** | Row removed from the prepared table and saved in `excluded/` |

## 3. Prepared files (output contract for Youssef)

All files are UTF-8 CSV, header row, `\n` line endings, NULL = empty field, timestamps `YYYY-MM-DD HH:MM:SS`, booleans `True/False`. Text fields containing line breaks are quoted, so the loader must read them as proper CSV (for example PostgreSQL `COPY ... WITH (FORMAT csv, HEADER true)`).

| Prepared file | Source | Grain / proposed primary key | Rows expected |
|---|---|---|---|
| `orders.csv` | orders | one row per order, PK `order_id` | 99,441 |
| `order_items.csv` | order_items | one row per item, PK (`order_id`, `order_item_id`) | 112,650 |
| `order_payments.csv` | order_payments | one row per payment, PK (`order_id`, `payment_sequential`) | 103,886 |
| `order_reviews.csv` | order_reviews | **one row per order**, PK `order_id` (`review_id` is NOT unique) | 98,673 |
| `customers.csv` | customers | one row per `customer_id` (one per order), PK `customer_id` | 99,441 |
| `sellers.csv` | sellers | PK `seller_id` | 3,095 |
| `products.csv` | products | PK `product_id` | 32,951 |
| `product_category_translation.csv` | translation | PK `product_category_name` | 74 (71 + 3 added) |
| `geolocation.csv` | geolocation | **one row per zip prefix**, PK `geolocation_zip_code_prefix` | about 19,000 (see log) |
| `excluded/order_reviews_superseded.csv` | order_reviews | older duplicate reviews, **not for loading** | 551 |

**Zip code prefixes are text (`VARCHAR(5)`), not integers**, otherwise leading zeros are lost (`01001` becomes `1001`).

**Foreign keys the data supports** (zero orphans found in the audit): `orders.customer_id`, `order_items.order_id/product_id/seller_id`, `order_payments.order_id`, `order_reviews.order_id`, `products.product_category_name` to the translation table. **Do not create foreign keys from customer/seller zip prefixes to `geolocation`**; some prefixes have no geolocation row (counted in log rule INT-05).

### New and renamed columns

| Table | Column | Type | Meaning |
|---|---|---|---|
| orders | `flag_carrier_before_approval` | boolean | carrier pickup timestamp earlier than approval |
| orders | `flag_delivery_before_carrier` | boolean | customer delivery earlier than carrier pickup |
| orders | `flag_delivered_missing_customer_date` | boolean | status `delivered` but no customer delivery date |
| orders | `flag_delivered_missing_carrier_date` | boolean | status `delivered` but no carrier date |
| orders | `flag_undelivered_has_customer_date` | boolean | status is not `delivered` but a delivery date exists |
| orders | `has_timestamp_issue` | boolean | any of the five flags above |
| order_items | `flag_shipping_limit_outlier` | boolean | `shipping_limit_date` more than 90 days after purchase |
| order_payments | `flag_invalid_payment` | boolean | `payment_value <= 0`, type `not_defined`, or 0 installments |
| order_reviews | `has_comment` | boolean | review has a text message |
| order_reviews | `flag_review_before_purchase` | boolean | review created before the order was purchased |
| products | `product_category_name_english` | text | English category name (joined from translation) |
| products | `flag_missing_dimensions` | boolean | weight or any dimension is NULL |
| products | `product_name_length`, `product_description_length` | int | renamed from the misspelled `..._lenght` columns |
| geolocation | `n_points` | int | raw coordinate rows merged into this zip prefix |

---

## 4. Rules by table

### 4.1 orders (99,441 rows)

| ID | Issue *(audit)* | Decision | Rule | Rationale |
|---|---|---|---|---|
| ORD-01 | 8 statuses; 97.02% delivered; 2.98% other | **Retain** all rows | No order is removed, whatever its status | Total Orders, cancellation analysis and funnel metrics need every order. Filtering to `delivered` is an analysis choice for Shahd, not a cleaning choice |
| ORD-02 | Timestamps stored as text; 0 unparseable | **Correct** | Parse the five timestamp columns; unparseable values become NULL (count logged) | Correct types for PostgreSQL and date maths |
| ORD-03 | Carrier pickup before approval: 1,359 (1.37%) | **Flag** | `flag_carrier_before_approval` | Plausibly real (seller ships before payment approval is recorded). Not clearly an error, so values are kept |
| ORD-04 | Customer delivery before carrier pickup: 23 | **Flag** | `flag_delivery_before_carrier` | Impossible sequence; delivery duration for these rows is unreliable. Not deleted because order value and review are still valid |
| ORD-05 | Delivered but no customer delivery date: 8 | **Flag** | `flag_delivered_missing_customer_date` | Cannot be repaired without guessing; excluded only from delivery-time and late-rate metrics |
| ORD-06 | Delivered but no carrier date: 2 | **Flag** | `flag_delivered_missing_carrier_date` | Same reason |
| ORD-07 | Not delivered but has a customer delivery date: 6 | **Flag** | `flag_undelivered_has_customer_date` | Status and date disagree; we do not know which is right |
| ORD-08 | Any of the above | **Flag** | `has_timestamp_issue` (convenience column) | One-column filter for analysts |
| ORD-09 | Not delivered and no delivery date: 2,957 | **Retain** NULL | No change | Expected: canceled/unavailable/in-transit orders have no delivery date by design. **Not errors** |
| ORD-10 | `order_approved_at` NULL: 160 | **Retain** NULL | No change | Mostly canceled or not yet approved orders |

*No purchase-after-approval, delivery-before-purchase or estimate-before-purchase problems were found.*

### 4.2 order_items (112,650 rows)

| ID | Issue *(audit)* | Decision | Rule | Rationale |
|---|---|---|---|---|
| ITM-01 | 0 duplicate keys, 0 orphans | **Retain** all rows | None | Clean key (`order_id`, `order_item_id`) |
| ITM-02 | `shipping_limit_date` is text; max year 2020 | **Correct** | Parse to timestamp | Correct type |
| ITM-03 | Implausible future shipping-limit dates (max 2020-04-09 while orders end Oct 2018) | **Flag** | `flag_shipping_limit_outlier` when more than 90 days after purchase | Date is not used in Stage 1 KPIs; flag only. **The 90-day threshold is provisional** (count in the log) |
| ITM-04 | `freight_value = 0`: 383 | **Retain** | None | Plausibly free shipping |
| ITM-05 | Price max 6,735, p99 890 | **Retain** | None | No price is zero or negative; high prices are valid products. Outlier handling is an EDA decision |

### 4.3 order_payments (103,886 rows)

| ID | Issue *(audit)* | Decision | Rule | Rationale |
|---|---|---|---|---|
| PAY-01 | No duplicate keys | **Retain** all rows | None | |
| PAY-02 | `payment_value <= 0`: 9; installments = 0: 2; type `not_defined`: 3 | **Flag** | `flag_invalid_payment` | Invalid but harmless; kept so every order retains its payment history. Analysts decide whether to ignore them |
| PAY-03 | 2,961 orders have more than one payment row | **Retain** | None | Real (voucher plus card, multiple instalments). **Always aggregate payments per order before joining** |
| PAY-04 | 1 order has no payment row | **Retain** | None | Logged as INT-02 |

### 4.4 order_reviews (99,224 rows to 98,673 rows)

| ID | Issue *(audit)* | Decision | Rule | Rationale |
|---|---|---|---|---|
| REV-01 | 547 orders have more than one review (551 extra rows) | **Exclude** older ones | Keep one review per order: the one with the latest `review_answer_timestamp` (ties: latest `review_creation_date`, then last file position). Removed rows go to `excluded/order_reviews_superseded.csv` | Joining reviews to orders would otherwise duplicate orders and distort Average Review Score. The latest is the customer's final opinion |
| REV-01b | `review_id` repeats: 789 ids appear on more than one row, each time on **different orders** | **Retain** `review_id` as a plain column | `review_id` is not unique, so **it cannot be the primary key**. PK is `order_id` | The same id was reused across orders in the source. Merging them would destroy real reviews. The remaining repeats after REV-01 are counted in the log |
| REV-02 | Timestamps stored as text; 0 answered-before-created | **Correct** | Parse both timestamps | Correct types |
| REV-03 | Leading/trailing whitespace: 1,998 titles, 9,451 messages | **Correct** | Trim ends only; blank strings become NULL; inner text untouched | Cosmetic; the wording is preserved |
| REV-04 | 58.70% of messages and 88.34% of titles empty | **Retain** NULL, add `has_comment` | No placeholder text | The score is still valid. Most reviews have no comment, which is normal |
| REV-05 | Review created before order purchase: 74 | **Flag** | `flag_review_before_purchase` | Impossible; retained because the score may still be informative. Exclude from review-timing analysis |
| REV-06 | Comments with 2 or fewer characters: 321 | **Retain** | None | Possibly "ok" or "." noise. Filtering is an NLP decision for Stage 2 |
| REV-07 | Comments containing line breaks: 3,852 | **Retain** | None (CSV quoting preserves them) | Do not alter the text; the loader must read quoted CSV |

*Review language is Portuguese. Translation is out of scope for Stage 1.*

### 4.5 customers (99,441 rows)

| ID | Issue *(audit)* | Decision | Rule | Rationale |
|---|---|---|---|---|
| CUS-01 | No nulls, duplicates or whitespace | **Retain** all rows | Zip prefix kept as 5-character text; state upper-cased | Preserves leading zeros |
| CUS-02 | `customer_id` is per order; `customer_unique_id` is the real person (96,096 people, 2,997 repeat buyers) | **Retain** both | None | **Use `customer_unique_id` to count customers, `customer_id` to join to orders** |

### 4.6 sellers (3,095 rows)

| ID | Issue *(audit)* | Decision | Rule | Rationale |
|---|---|---|---|---|
| SEL-01 | No problems found | **Retain** | Zip kept as text; state upper-cased | |

### 4.7 products (32,951 rows) and product_category_translation

| ID | Issue *(audit)* | Decision | Rule | Rationale |
|---|---|---|---|---|
| PRD-01 | Misspelled columns `product_name_lenght`, `product_description_lenght` | **Correct** | Rename to `..._length` | Avoid carrying typos into the database. **Confirm with Youssef** |
| PRD-02 | Missing category: 610 (1.85%) | **Correct** | Set to `unknown` | Keeps the products in category charts instead of silently dropping them. The same 610 rows also lack name length, description length and photo count |
| PRD-03 | `product_weight_g = 0`: 4 | **Correct** | Set to NULL | A product cannot weigh 0 g; NULL is more honest than a wrong number |
| PRD-04 | Missing weight/dimensions: 2 (plus the 4 above) | **Flag** | `flag_missing_dimensions`, no imputation | Dimensions are not needed for Stage 1 KPIs |
| PRD-05 | Category names are in Portuguese | **Correct** | Add `product_category_name_english` from the translation table | Dashboard labels in English |
| PRD-06 | 610 NULLs in name/description length and photo count | **Retain** NULL | Cast to integer (nullable) | Cannot be recovered |
| TRN-01 | 2 categories used by products have no translation: `pc_gamer`, `portateis_cozinha_e_preparadores_de_alimentos` | **Correct** | Add rows `pc_gamer` and `portable_kitchen_and_food_preparers`, plus `unknown` | Makes a clean foreign key possible. **English names are my suggestion, please confirm** |
| TRN-02 | Safety net | **Correct** | Any other category found later is added with its own name (expected 0) | Keeps the script from breaking if the data changes |

### 4.8 geolocation (1,000,163 rows to about 19,000 rows)

| ID | Issue *(audit)* | Decision | Rule | Rationale |
|---|---|---|---|---|
| GEO-01 | 261,831 exact duplicate rows (26.18%) | **Exclude** | Drop exact duplicates | No information lost |
| GEO-02 | 29 coordinate rows outside Brazil | **Exclude** | Drop rows outside lat -35 to 6, lng -75 to -30 | Impossible coordinates would distort any map or average |
| GEO-03 | City spelled differently within the same prefix (8,556 prefixes), 1 city with whitespace | **Correct** | Trim, lower-case, remove accents (geolocation only) | Needed to choose one city name per prefix |
| GEO-00a | 8 zip prefixes appear in more than one state | **Correct** | Keep the most frequent state | Ties are broken alphabetically; count in the log |
| GEO-04 | About 52 rows per prefix (19,015 distinct prefixes) | **Correct** | One row per prefix: median lat/lng, most frequent city/state, `n_points` | The table has no natural key. Joining on prefix would multiply every order row about 50 times |

*`geolocation` is not used by the Stage 1 KPIs; it is kept for later map views.* City names in `customers` and `sellers` are **not** accent-normalised, so do not join geolocation to them on city name. Join on zip prefix only.

### 4.9 Cross-table observations (no change made, documented for analysts)

| ID | Observation *(audit)* | Decision | Impact on analysis |
|---|---|---|---|
| INT-01 | 775 orders have no items (603 unavailable, 164 canceled, 5 created, 2 invoiced, 1 shipped) | **Retain** | Gross Item Value for these is 0 / NULL. Do not treat them as lost sales data |
| INT-02 | 1 order has no payment row | **Retain** | Left joins to payments will show NULL |
| INT-03 | 768 orders have no review | **Retain** | Average Review Score uses only reviewed orders |
| INT-04 | 249 orders where payments differ from items + freight by more than 1.00 (380 by more than 0.01) | **Retain**, not corrected | Vouchers/interest explain part of this. **Do not use payment value as item revenue.** Define Gross Item Value as the sum of item prices |
| INT-05 | Some customer/seller zip prefixes have no geolocation row | **Retain** | No FK to geolocation |

---

## 5. Cautions for KPI definitions (for Shahd and Mina)

- **Join cardinality.** `orders JOIN items` gives 112,650 rows, `JOIN payments` gives 103,886, and the naive three-way join gives 117,601 rows from 99,441 orders. Aggregate items and payments to one row per order before joining.
- **Review table is already one row per order**, so the order-to-review join is safe.
- **Delivery metrics** (average delivery days, Late Delivery Rate): use orders with `order_status = 'delivered'` and a non-NULL `order_delivered_customer_date`. Excluding `has_timestamp_issue = True` is recommended for delivery duration (about 1.4% of orders).
- **Sales value is not profit.** Cost data are not included in the dataset.
- Define each metric precisely, for example Total Orders, Gross Item Value (sum of item `price`), Average Review Score, Late Delivery Rate.

## 6. Open decisions (need a teammate's answer)

| # | Question | Who | My proposed default |
|---|---|---|---|
| 1 | Is `order_id` the primary key of `order_reviews` (with `review_id` as a non-unique column)? | Youssef, Neamat | Yes |
| 2 | Rename the two `..._lenght` columns to `..._length`? | Youssef | Yes |
| 3 | Boolean `flag_*` columns loaded as PostgreSQL `BOOLEAN`; zip prefixes as `VARCHAR(5)`; output file names as in section 3? | Youssef | Yes |
| 4 | Confirm the English names for the 2 untranslated categories and the `unknown` placeholder | Neamat, team | As in TRN-01 |
| 5 | Should dashboards exclude `has_timestamp_issue` rows from delivery metrics, and flagged payments from payment totals? | Shahd | Exclude from delivery-duration metrics only |
| 6 | Is the 90-day shipping-limit threshold (ITM-03) acceptable, or should the column be dropped from the flag set? | Shahd | Keep as a flag only |
| 7 | Is keeping only the latest review per order acceptable for Stage 2 NLP? The older reviews stay available in `excluded/` | Team | Yes |
| 8 | Keep `geolocation` at one row per zip prefix, or leave it out of the database for Stage 1? | Youssef, Mina | Load it, one row per prefix |


## 7. Known limitations

- Impossible-but-flagged timestamps are not corrected because the true values are unknown.
- Geolocation is aggregated to a prefix centroid (median), so it is not street-level.
- Review text is not translated, spell-checked or language-detected in Stage 1.
- Review `has_comment` counts a message of any length as a comment, including very short ones (REV-06).