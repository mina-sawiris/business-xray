
# Olist raw data audit

Source folder: `Data\raw`  |  pandas 3.1.0

## Table: orders  (olist_orders_dataset.csv)

Rows: **99,441**   Columns: **8**

| column | dtype | nulls | null % | distinct |
|---|---|---|---|---|
| order_id | str | 0 | 0.00% | 99,441 |
| customer_id | str | 0 | 0.00% | 99,441 |
| order_status | str | 0 | 0.00% | 8 |
| order_purchase_timestamp | str | 0 | 0.00% | 98,875 |
| order_approved_at | str | 160 | 0.16% | 90,733 |
| order_delivered_carrier_date | str | 1,783 | 1.79% | 81,018 |
| order_delivered_customer_date | str | 2,965 | 2.98% | 95,664 |
| order_estimated_delivery_date | str | 0 | 0.00% | 459 |

**Duplicates**

- Exact duplicate rows: **0** (0.00%)
- Rows with a repeated key ['order_id'] (extra copies): **0** (0.00%)
- Rows with a null in key ['order_id']: **0** (0.00%)

**Leading/trailing whitespace in text columns**

- none found

## Table: items  (olist_order_items_dataset.csv)

Rows: **112,650**   Columns: **7**

| column | dtype | nulls | null % | distinct |
|---|---|---|---|---|
| order_id | str | 0 | 0.00% | 98,666 |
| order_item_id | int64 | 0 | 0.00% | 21 |
| product_id | str | 0 | 0.00% | 32,951 |
| seller_id | str | 0 | 0.00% | 3,095 |
| shipping_limit_date | str | 0 | 0.00% | 93,318 |
| price | float64 | 0 | 0.00% | 5,968 |
| freight_value | float64 | 0 | 0.00% | 6,999 |

**Duplicates**

- Exact duplicate rows: **0** (0.00%)
- Rows with a repeated key ['order_id', 'order_item_id'] (extra copies): **0** (0.00%)
- Rows with a null in key ['order_id', 'order_item_id']: **0** (0.00%)

**Leading/trailing whitespace in text columns**

- none found

## Table: payments  (olist_order_payments_dataset.csv)

Rows: **103,886**   Columns: **5**

| column | dtype | nulls | null % | distinct |
|---|---|---|---|---|
| order_id | str | 0 | 0.00% | 99,440 |
| payment_sequential | int64 | 0 | 0.00% | 29 |
| payment_type | str | 0 | 0.00% | 5 |
| payment_installments | int64 | 0 | 0.00% | 24 |
| payment_value | float64 | 0 | 0.00% | 29,077 |

**Duplicates**

- Exact duplicate rows: **0** (0.00%)
- Rows with a repeated key ['order_id', 'payment_sequential'] (extra copies): **0** (0.00%)
- Rows with a null in key ['order_id', 'payment_sequential']: **0** (0.00%)

**Leading/trailing whitespace in text columns**

- none found

## Table: reviews  (olist_order_reviews_dataset.csv)

Rows: **99,224**   Columns: **7**

| column | dtype | nulls | null % | distinct |
|---|---|---|---|---|
| review_id | str | 0 | 0.00% | 98,410 |
| order_id | str | 0 | 0.00% | 98,673 |
| review_score | int64 | 0 | 0.00% | 5 |
| review_comment_title | str | 87,656 | 88.34% | 4,527 |
| review_comment_message | str | 58,247 | 58.70% | 36,159 |
| review_creation_date | str | 0 | 0.00% | 636 |
| review_answer_timestamp | str | 0 | 0.00% | 98,248 |

**Duplicates**

- Exact duplicate rows: **0** (0.00%)
- Rows with a repeated key ['review_id'] (extra copies): **814** (0.82%)  <-- check
- Rows with a null in key ['review_id']: **0** (0.00%)

**Leading/trailing whitespace in text columns**

- review_comment_title: **1,998**  <-- check
- review_comment_message: **9,451**  <-- check

## Table: customers  (olist_customers_dataset.csv)

Rows: **99,441**   Columns: **5**

| column | dtype | nulls | null % | distinct |
|---|---|---|---|---|
| customer_id | str | 0 | 0.00% | 99,441 |
| customer_unique_id | str | 0 | 0.00% | 96,096 |
| customer_zip_code_prefix | str | 0 | 0.00% | 14,994 |
| customer_city | str | 0 | 0.00% | 4,119 |
| customer_state | str | 0 | 0.00% | 27 |

**Duplicates**

- Exact duplicate rows: **0** (0.00%)
- Rows with a repeated key ['customer_id'] (extra copies): **0** (0.00%)
- Rows with a null in key ['customer_id']: **0** (0.00%)

**Leading/trailing whitespace in text columns**

- none found

## Table: sellers  (olist_sellers_dataset.csv)

Rows: **3,095**   Columns: **4**

| column | dtype | nulls | null % | distinct |
|---|---|---|---|---|
| seller_id | str | 0 | 0.00% | 3,095 |
| seller_zip_code_prefix | str | 0 | 0.00% | 2,246 |
| seller_city | str | 0 | 0.00% | 611 |
| seller_state | str | 0 | 0.00% | 23 |

**Duplicates**

- Exact duplicate rows: **0** (0.00%)
- Rows with a repeated key ['seller_id'] (extra copies): **0** (0.00%)
- Rows with a null in key ['seller_id']: **0** (0.00%)

**Leading/trailing whitespace in text columns**

- none found

## Table: products  (olist_products_dataset.csv)

Rows: **32,951**   Columns: **9**

| column | dtype | nulls | null % | distinct |
|---|---|---|---|---|
| product_id | str | 0 | 0.00% | 32,951 |
| product_category_name | str | 610 | 1.85% | 73 |
| product_name_lenght | float64 | 610 | 1.85% | 66 |
| product_description_lenght | float64 | 610 | 1.85% | 2,960 |
| product_photos_qty | float64 | 610 | 1.85% | 19 |
| product_weight_g | float64 | 2 | 0.01% | 2,204 |
| product_length_cm | float64 | 2 | 0.01% | 99 |
| product_height_cm | float64 | 2 | 0.01% | 102 |
| product_width_cm | float64 | 2 | 0.01% | 95 |

**Duplicates**

- Exact duplicate rows: **0** (0.00%)
- Rows with a repeated key ['product_id'] (extra copies): **0** (0.00%)
- Rows with a null in key ['product_id']: **0** (0.00%)

**Leading/trailing whitespace in text columns**

- none found

**Misspelled column names** (consider renaming in clean.py, agree with Youssef): `['product_name_lenght', 'product_description_lenght']`

## Table: geolocation  (olist_geolocation_dataset.csv)

Rows: **1,000,163**   Columns: **5**

| column | dtype | nulls | null % | distinct |
|---|---|---|---|---|
| geolocation_zip_code_prefix | str | 0 | 0.00% | 19,015 |
| geolocation_lat | float64 | 0 | 0.00% | 717,372 |
| geolocation_lng | float64 | 0 | 0.00% | 717,615 |
| geolocation_city | str | 0 | 0.00% | 8,011 |
| geolocation_state | str | 0 | 0.00% | 27 |

**Duplicates**

- Exact duplicate rows: **261,831** (26.18%)  <-- check

**Leading/trailing whitespace in text columns**

- geolocation_city: **1**  <-- check

## Table: translation  (product_category_name_translation.csv)

Rows: **71**   Columns: **2**

| column | dtype | nulls | null % | distinct |
|---|---|---|---|---|
| product_category_name | str | 0 | 0.00% | 71 |
| product_category_name_english | str | 0 | 0.00% | 71 |

**Duplicates**

- Exact duplicate rows: **0** (0.00%)
- Rows with a repeated key ['product_category_name'] (extra copies): **0** (0.00%)
- Rows with a null in key ['product_category_name']: **0** (0.00%)

**Leading/trailing whitespace in text columns**

- none found

## Timestamps


### orders

| column | non-null | unparseable | min | max |
|---|---|---|---|---|
| order_purchase_timestamp | 99,441 | 0 | 2016-09-04 21:15:19 | 2018-10-17 17:30:18 |
| order_approved_at | 99,281 | 0 | 2016-09-15 12:16:38 | 2018-09-03 17:40:06 |
| order_delivered_carrier_date | 97,658 | 0 | 2016-10-08 10:34:01 | 2018-09-11 19:48:28 |
| order_delivered_customer_date | 96,476 | 0 | 2016-10-11 13:46:32 | 2018-10-17 13:22:46 |
| order_estimated_delivery_date | 99,441 | 0 | 2016-09-30 00:00:00 | 2018-11-12 00:00:00 |


### items

| column | non-null | unparseable | min | max |
|---|---|---|---|---|
| shipping_limit_date | 112,650 | 0 | 2016-09-19 00:15:34 | 2020-04-09 22:35:08 |


### reviews

| column | non-null | unparseable | min | max |
|---|---|---|---|---|
| review_creation_date | 99,224 | 0 | 2016-10-02 00:00:00 | 2018-08-31 00:00:00 |
| review_answer_timestamp | 99,224 | 0 | 2016-10-07 18:32:28 | 2018-10-29 12:27:35 |


### orders: lifecycle sequence

- approved BEFORE purchase: **0** (0.00%)
- carrier pickup BEFORE approval: **1,359** (1.37%)  <-- check
- customer delivery BEFORE carrier pickup: **23** (0.02%)  <-- check
- customer delivery BEFORE purchase: **0** (0.00%)
- estimated delivery BEFORE purchase: **0** (0.00%)

**Order status vs delivery dates**

| order_status | orders | share |
|---|---|---|
| delivered | 96,478 | 97.02% |
| shipped | 1,107 | 1.11% |
| canceled | 625 | 0.63% |
| unavailable | 609 | 0.61% |
| invoiced | 314 | 0.32% |
| processing | 301 | 0.30% |
| created | 5 | 0.01% |
| approved | 2 | 0.00% |

- status=delivered but no customer delivery date: **8**  <-- check
- status=delivered but no carrier date: **2**  <-- check
- status<>delivered but HAS a customer delivery date: **6**  <-- check
- status<>delivered and no delivery date (expected, not errors): **2,957**  <-- check

### reviews: sequence

- review answered BEFORE it was created: **0** (0.00%)
- review created BEFORE order purchase: **74** (0.07%)  <-- check

## Table-specific value checks


### items: values

- price <= 0: **0** (0.00%)
- freight_value < 0: **0** (0.00%)
- freight_value = 0: **383** (0.34%)  <-- check
- price: min 0.85, median 74.99, p99 890.00, max 6735.00
- freight_value: min 0.00, median 16.26, p99 84.52, max 409.68
- items per order: mean 1.14, max 21; orders with >1 item: 9,803

### payments: values

- payment_value <= 0: **9** (0.01%)  <-- check
- payment_installments = 0: **2** (0.00%)  <-- check
- payment_type = 'not_defined': **3** (0.00%)  <-- check

| payment_type | rows |
|---|---|
| credit_card | 76,795 |
| boleto | 19,784 |
| voucher | 5,775 |
| debit_card | 1,529 |
| not_defined | 3 |

- orders with >1 payment row: **2,961** (joining payments to orders multiplies rows - aggregate first)

### reviews: values

- review_score outside 1-5: **0** (0.00%)

| review_score | reviews | share |
|---|---|---|
| 1 | 11,424 | 11.51% |
| 2 | 3,151 | 3.18% |
| 3 | 8,179 | 8.24% |
| 4 | 19,142 | 19.29% |
| 5 | 57,328 | 57.78% |

- empty review_comment_message: **58,247** (58.70%)  <-- check
- empty review_comment_title: **87,656** (88.34%)  <-- check
- orders with MORE THAN ONE review: **547** (0.55%)  <-- check
- review_ids that appear on more than one row: **789**  <-- check
- review_ids shared by DIFFERENT orders: **789**  <-- check
- comments with <= 2 characters (likely noise): **321** (0.78%)  <-- check
- comments containing line breaks / carriage returns: **3,852** (9.40%)  <-- check

### products: values

- missing product_category_name: **610** (1.85%)  <-- check
- missing weight/length/height/width: **2** (0.01%)  <-- check
- product_weight_g = 0: **4** (0.01%)  <-- check
- any dimension <= 0: **0** (0.00%)
- product_photos_qty missing: **610** (1.85%)  <-- check
- distinct categories with NO English translation: **2**  <-- check
  - ['pc_gamer', 'portateis_cozinha_e_preparadores_de_alimentos']

### geolocation: values

- distinct zip prefixes: **19,015** vs rows **1,000,163**  (avg 52.6 rows per prefix)
- coordinates outside Brazil bounding box: **29** (0.00%)  <-- check
- zip prefixes not 5 digits: **0** (0.00%)
- zip prefixes mapped to more than one state: **8**  <-- check
- zip prefixes mapped to more than one city spelling: **8,556**  <-- check

### customers: values

- customer_id (one per order): 99,441
- customer_unique_id (real person): 96,096
- customers placing repeat orders: 2,997
- zip prefixes not 5 digits: **0** (0.00%)
- state codes not 2 letters: **0** (0.00%)

## Cross-table integrity (orphans and cardinality)

- orders whose customer_id is not in customers: **0** (0.00%)
- items whose order_id is not in orders: **0** (0.00%)
- items whose product_id is not in products: **0** (0.00%)
- items whose seller_id is not in sellers: **0** (0.00%)
- payments whose order_id is not in orders: **0** (0.00%)
- reviews whose order_id is not in orders: **0** (0.00%)

- orders with NO items: **775** (0.78%)  <-- check
- orders with NO payment: **1** (0.00%)  <-- check
- orders with NO review: **768** (0.77%)  <-- check

Status of orders with no items:

| order_status | orders |
|---|---|
| unavailable | 603 |
| canceled | 164 |
| created | 5 |
| invoiced | 2 |
| shipped | 1 |


**Payments vs items value (price + freight)**

- orders where |items total - payments total| > 0.01: **380** (0.39%)  <-- check
- orders where |items total - payments total| > 1.00: **249** (0.25%)  <-- check
  (small differences are normal: installment interest, vouchers. Do not treat payment_value as item revenue.)

**Join cardinality (why aggregate before joining)**

| join | rows |
|---|---|
| orders | 99,441 |
| orders JOIN items | 112,650 |
| orders JOIN payments | 103,886 |
| orders JOIN reviews | 99,224 |
| orders JOIN items JOIN payments (naive) | 117,601 |
