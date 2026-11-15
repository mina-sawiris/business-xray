# Data Dictionary: Olist Prepared Dataset

Describes the prepared files in `data/processed/` produced by `clean.py`. Rule IDs (for example ORD-03) refer to `cleaning_rules.md`.

Conventions: UTF-8, header row, NULL is an empty field, timestamps are `YYYY-MM-DD HH:MM:SS`, booleans are `True`/`False`, zip prefixes are stored as text. The PG type column is the proposed type for `schema.sql`.

## 0. Inventory

| # | File | Rows | Columns | One row per | Primary key |
|---|---|---:|---:|---|---|
| 1 | `orders.csv` | 99,441 | 14 | order | `order_id` |
| 2 | `order_items.csv` | 112,650 | 8 | product unit in an order | (`order_id`, `order_item_id`) |
| 3 | `order_payments.csv` | 103,886 | 6 | payment row of an order | (`order_id`, `payment_sequential`) |
| 4 | `order_reviews.csv` | 98,673 | 9 | order (latest review) | `order_id` |
| 5 | `customers.csv` | 99,441 | 5 | `customer_id` (one per order) | `customer_id` |
| 6 | `sellers.csv` | 3,095 | 4 | seller | `seller_id` |
| 7 | `products.csv` | 32,951 | 11 | product | `product_id` |
| 8 | `product_category_translation.csv` | 74 | 2 | Portuguese category name | `product_category_name` |
| 9 | `geolocation.csv` | 19,011 | 6 | zip-code prefix | `geolocation_zip_code_prefix` |
| - | `order_reviews_superseded.csv` | 551 | 7 | older review of an order (not loaded) | none |

Orders span 2016-09-04 to 2018-10-17.

---

## 1. orders

Grain: one row per order.

| Column | PG type | Null | Description | Notes |
|---|---|---|---|---|
| `order_id` | VARCHAR(32) | No | Order identifier | PK |
| `customer_id` | VARCHAR(32) | No | Customer record created for the order | FK to `customers`; unique in this table |
| `order_status` | VARCHAR(20) | No | Order state | 8 values, listed below |
| `order_purchase_timestamp` | TIMESTAMP | No | Time the order was placed | |
| `order_approved_at` | TIMESTAMP | Yes (160) | Time payment was approved | ORD-10 |
| `order_delivered_carrier_date` | TIMESTAMP | Yes (1,783) | Time the carrier received the order | |
| `order_delivered_customer_date` | TIMESTAMP | Yes (2,965) | Time the customer received the order | ORD-09 |
| `order_estimated_delivery_date` | TIMESTAMP | No | Promised delivery date | Time part is always 00:00:00 |
| `flag_carrier_before_approval` | BOOLEAN | No | Carrier pickup before approval | 1,359 True (ORD-03) |
| `flag_delivery_before_carrier` | BOOLEAN | No | Customer delivery before carrier pickup | 23 True (ORD-04) |
| `flag_delivered_missing_customer_date` | BOOLEAN | No | Delivered with no customer delivery date | 8 True (ORD-05) |
| `flag_delivered_missing_carrier_date` | BOOLEAN | No | Delivered with no carrier date | 2 True (ORD-06) |
| `flag_undelivered_has_customer_date` | BOOLEAN | No | Not delivered but has a customer delivery date | 6 True (ORD-07) |
| `has_timestamp_issue` | BOOLEAN | No | Any of the five flags is True | 1,397 True (ORD-08) |

`order_status` values:

| Status | Orders |
|---|---:|
| delivered | 96,478 |
| shipped | 1,107 |
| canceled | 625 |
| unavailable | 609 |
| invoiced | 314 |
| processing | 301 |
| created | 5 |
| approved | 2 |

---

## 2. order_items

Grain: one row per product unit in an order. There is no quantity column; an order with three units of one product has three rows. 98,666 orders have items; 775 do not. Maximum 21 items per order.

| Column | PG type | Null | Description | Notes |
|---|---|---|---|---|
| `order_id` | VARCHAR(32) | No | Order | PK part 1, FK to `orders` |
| `order_item_id` | SMALLINT | No | Item sequence within the order, 1 to 21 | PK part 2; contiguous from 1 |
| `product_id` | VARCHAR(32) | No | Product sold | FK to `products` |
| `seller_id` | VARCHAR(32) | No | Seller | FK to `sellers`; 1,278 orders have more than one seller |
| `shipping_limit_date` | TIMESTAMP | No | Deadline for handing the item to the carrier | |
| `price` | NUMERIC(10,2) | No | Item price in BRL | Min 0.85, median 74.99, max 6,735.00 |
| `freight_value` | NUMERIC(10,2) | No | Freight for the item in BRL | Min 0.00 (383 rows), median 16.26 |
| `flag_shipping_limit_outlier` | BOOLEAN | No | `shipping_limit_date` more than 90 days after purchase | 8 True (ITM-03) |

Totals: `price` 13,591,643.70; `freight_value` 2,251,909.54.

---

## 3. order_payments

Grain: one row per payment on an order. 99,440 orders have payments; 1 does not. Maximum 29 rows per order.

| Column | PG type | Null | Description | Notes |
|---|---|---|---|---|
| `order_id` | VARCHAR(32) | No | Order | PK part 1, FK to `orders` |
| `payment_sequential` | SMALLINT | No | Payment sequence within the order | PK part 2; 80 orders have no sequence 1 |
| `payment_type` | VARCHAR(20) | No | Payment method | credit_card 76,795; boleto 19,784; voucher 5,775; debit_card 1,529; not_defined 3 |
| `payment_installments` | SMALLINT | No | Number of installments | 0 to 24; 2 rows have 0 |
| `payment_value` | NUMERIC(10,2) | No | Payment amount in BRL | 9 rows are 0 or less; total 16,008,872.12 |
| `flag_invalid_payment` | BOOLEAN | No | Value 0 or less, type `not_defined`, or 0 installments | 11 True (PAY-02) |

`payment_value` includes freight, installment interest and vouchers, so it is not item revenue.

---

## 4. order_reviews

Grain: one row per order, after REV-01 kept the latest review of each order. 768 orders have no review.

| Column | PG type | Null | Description | Notes |
|---|---|---|---|---|
| `order_id` | VARCHAR(32) | No | Reviewed order | PK, FK to `orders` |
| `review_id` | VARCHAR(32) | No | Source review identifier | Not unique: 98,095 distinct values over 98,673 rows (REV-01b) |
| `review_score` | SMALLINT | No | Score from 1 to 5 | 5: 57,008; 4: 19,038; 3: 8,133; 2: 3,131; 1: 11,363 |
| `review_comment_title` | TEXT | Yes (87,125) | Optional title | Portuguese, trimmed |
| `review_comment_message` | TEXT | Yes (57,925) | Optional comment | Portuguese; may contain line breaks; 294 comments have 2 characters or fewer |
| `review_creation_date` | TIMESTAMP | No | Survey creation date | Midnight for all rows except 84 |
| `review_answer_timestamp` | TIMESTAMP | No | Time the customer answered | |
| `has_comment` | BOOLEAN | No | Review has a text message | 40,748 True |
| `flag_review_before_purchase` | BOOLEAN | No | Review created before the purchase time | 71 True (REV-05) |

`order_reviews_superseded.csv` holds the 551 older reviews removed by REV-01 and has the first seven columns only.

---

## 5. customers

Grain: one row per `customer_id`; a new `customer_id` is created for each order.

| Column | PG type | Null | Description | Notes |
|---|---|---|---|---|
| `customer_id` | VARCHAR(32) | No | Key used to join to `orders` | PK |
| `customer_unique_id` | VARCHAR(32) | No | Identifier of the person | 96,096 distinct; 2,997 people ordered more than once (maximum 17 orders) |
| `customer_zip_code_prefix` | VARCHAR(5) | No | First five digits of the zip code | Text; 158 distinct prefixes have no geolocation row |
| `customer_city` | VARCHAR(60) | No | City | Lower case, no accents; 4,119 distinct |
| `customer_state` | CHAR(2) | No | State code | 27 values |

---

## 6. sellers

Grain: one row per seller.

| Column | PG type | Null | Description | Notes |
|---|---|---|---|---|
| `seller_id` | VARCHAR(32) | No | Seller identifier | PK |
| `seller_zip_code_prefix` | VARCHAR(5) | No | First five digits of the zip code | 7 distinct prefixes have no geolocation row |
| `seller_city` | VARCHAR(60) | No | City | 611 distinct |
| `seller_state` | CHAR(2) | No | State code | 23 values; SP 59.7%, PR 11.3%, MG 7.9% |

---

## 7. products

Grain: one row per product. All 32,951 products appear in `order_items`.

| Column | PG type | Null | Description | Notes |
|---|---|---|---|---|
| `product_id` | VARCHAR(32) | No | Product identifier | PK |
| `product_category_name` | VARCHAR(80) | No | Category in Portuguese | FK to `product_category_translation`; 610 missing values set to `unknown` (PRD-02) |
| `product_category_name_english` | VARCHAR(80) | No | Category in English | PRD-05 |
| `product_name_length` | SMALLINT | Yes (610) | Characters in the product name | Renamed from `product_name_lenght` (PRD-01) |
| `product_description_length` | INTEGER | Yes (610) | Characters in the description | Renamed from `product_description_lenght` |
| `product_photos_qty` | SMALLINT | Yes (610) | Number of photos | |
| `product_weight_g` | INTEGER | Yes (6) | Weight in grams | 4 zero values set to NULL (PRD-03) |
| `product_length_cm` | SMALLINT | Yes (2) | Package length | |
| `product_height_cm` | SMALLINT | Yes (2) | Package height | |
| `product_width_cm` | SMALLINT | Yes (2) | Package width | |
| `flag_missing_dimensions` | BOOLEAN | No | Weight or a dimension is NULL | 6 True (PRD-04) |

---

## 8. product_category_translation

Grain: one row per Portuguese category name. The 71 Kaggle rows plus 3 added by TRN-01.

| Column | PG type | Null | Description | Notes |
|---|---|---|---|---|
| `product_category_name` | VARCHAR(80) | No | Category in Portuguese | PK |
| `product_category_name_english` | VARCHAR(80) | No | Category in English | Added rows: `pc_gamer`, `portateis_cozinha_e_preparadores_de_alimentos` (portable_kitchen_and_food_preparers), `unknown` |

All 74 categories are used by at least one product.

---

## 9. geolocation

Grain: one row per zip-code prefix, aggregated from 1,000,163 raw rows.

| Column | PG type | Null | Description | Notes |
|---|---|---|---|---|
| `geolocation_zip_code_prefix` | VARCHAR(5) | No | First five digits of the zip code | PK |
| `geolocation_lat` | DOUBLE PRECISION | No | Latitude | Median of the raw points |
| `geolocation_lng` | DOUBLE PRECISION | No | Longitude | Median of the raw points |
| `geolocation_city` | VARCHAR(60) | No | Most frequent city for the prefix | Lower case, no accents |
| `geolocation_state` | CHAR(2) | No | Most frequent state for the prefix | |
| `n_points` | INTEGER | No | Raw rows merged into this prefix | |

---

## 10. Usage guide

| Question | Use |
|---|---|
| Number of orders | `COUNT(DISTINCT order_id)` from `orders` |
| Number of customers | `COUNT(DISTINCT customer_unique_id)` |
| Sales value | `SUM(price)` from `order_items`, for orders that are not `canceled` or `unavailable` |
| Freight | `SUM(freight_value)` from `order_items` |
| Average review score | `AVG(review_score)` from `order_reviews` |
| Category label | `product_category_name_english` |
