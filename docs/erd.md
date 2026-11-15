# Entity Relationship Diagram: Olist Prepared Dataset

## 1. Diagram

```mermaid
erDiagram
    CUSTOMERS ||--|| ORDERS : places
    ORDERS ||--o{ ORDER_ITEMS : contains
    ORDERS ||--o{ ORDER_PAYMENTS : "paid by"
    ORDERS ||--o| ORDER_REVIEWS : "reviewed in"
    PRODUCTS ||--o{ ORDER_ITEMS : "sold as"
    SELLERS ||--o{ ORDER_ITEMS : sells
    PRODUCT_CATEGORY_TRANSLATION ||--o{ PRODUCTS : labels
    GEOLOCATION |o..o{ CUSTOMERS : "zip prefix"
    GEOLOCATION |o..o{ SELLERS : "zip prefix"

    CUSTOMERS {
        varchar customer_id PK
        varchar customer_unique_id
        varchar customer_zip_code_prefix
        varchar customer_city
        char customer_state
    }
    ORDERS {
        varchar order_id PK
        varchar customer_id FK
        varchar order_status
        timestamp order_purchase_timestamp
        timestamp order_approved_at
        timestamp order_delivered_carrier_date
        timestamp order_delivered_customer_date
        timestamp order_estimated_delivery_date
        boolean has_timestamp_issue
    }
    ORDER_ITEMS {
        varchar order_id PK, FK
        smallint order_item_id PK
        varchar product_id FK
        varchar seller_id FK
        timestamp shipping_limit_date
        numeric price
        numeric freight_value
        boolean flag_shipping_limit_outlier
    }
    ORDER_PAYMENTS {
        varchar order_id PK, FK
        smallint payment_sequential PK
        varchar payment_type
        smallint payment_installments
        numeric payment_value
        boolean flag_invalid_payment
    }
    ORDER_REVIEWS {
        varchar order_id PK, FK
        varchar review_id
        smallint review_score
        text review_comment_title
        text review_comment_message
        timestamp review_creation_date
        timestamp review_answer_timestamp
        boolean has_comment
        boolean flag_review_before_purchase
    }
    PRODUCTS {
        varchar product_id PK
        varchar product_category_name FK
        varchar product_category_name_english
        smallint product_name_length
        int product_description_length
        smallint product_photos_qty
        int product_weight_g
        smallint product_length_cm
        smallint product_height_cm
        smallint product_width_cm
        boolean flag_missing_dimensions
    }
    SELLERS {
        varchar seller_id PK
        varchar seller_zip_code_prefix
        varchar seller_city
        char seller_state
    }
    PRODUCT_CATEGORY_TRANSLATION {
        varchar product_category_name PK
        varchar product_category_name_english
    }
    GEOLOCATION {
        varchar geolocation_zip_code_prefix PK
        double geolocation_lat
        double geolocation_lng
        varchar geolocation_city
        char geolocation_state
        int n_points
    }
```

Notation: `||` exactly one, `o|` zero or one, `o{` zero or many. Dotted lines are relationships without a foreign key.

## 2. Table grains

| Table | One row per | Rows | Primary key |
|---|---|---:|---|
| customers | customer_id (created per order) | 99,441 | `customer_id` |
| orders | order | 99,441 | `order_id` |
| order_items | product unit in an order | 112,650 | (`order_id`, `order_item_id`) |
| order_payments | payment row of an order | 103,886 | (`order_id`, `payment_sequential`) |
| order_reviews | order (latest review) | 98,673 | `order_id` |
| products | product | 32,951 | `product_id` |
| sellers | seller | 3,095 | `seller_id` |
| product_category_translation | Portuguese category | 74 | `product_category_name` |
| geolocation | zip prefix | 19,011 | `geolocation_zip_code_prefix` |

## 3. Relationships and cardinalities

| # | Parent | Child | Join columns | Cardinality | Measured |
|---|---|---|---|---|---|
| R1 | customers | orders | `customer_id` | 1 : 1 | 99,441 customers and 99,441 orders; 0 orphans |
| R2 | orders | order_items | `order_id` | 1 : 0..N | 98,666 orders have items, 775 have none; maximum 21 items; 0 orphans |
| R3 | orders | order_payments | `order_id` | 1 : 0..N | 99,440 orders have payments, 1 has none; maximum 29 rows; 0 orphans |
| R4 | orders | order_reviews | `order_id` | 1 : 0..1 | 98,673 orders have a review, 768 have none; 0 orphans |
| R5 | products | order_items | `product_id` | 1 : 1..N | all 32,951 products are used; 0 orphans |
| R6 | sellers | order_items | `seller_id` | 1 : 1..N | all 3,095 sellers are used; 0 orphans |
| R7 | product_category_translation | products | `product_category_name` | 1 : 1..N | all 74 categories are used; 0 orphans |
| R8 | geolocation | customers | zip prefix | 1 : 0..N, no FK | 158 distinct customer prefixes (279 customers) have no geolocation row |
| R9 | geolocation | sellers | zip prefix | 1 : 0..N, no FK | 7 distinct seller prefixes have no geolocation row |

Derived relationships:

- `customer_unique_id` to `customer_id` is 1 : N. 96,096 people own 99,441 `customer_id` values; 2,997 people ordered more than once.
- orders to sellers is many-to-many through `order_items`. 1,278 orders contain items from more than one seller (maximum 5).
- orders to products is many-to-many through `order_items`.

## 4. Join rules

Items, payments and reviews have different grains, so joining them directly to `orders` multiplies rows.

| Join | Rows |
|---|---:|
| `orders` | 99,441 |
| `orders` JOIN `order_items` | 112,650 |
| `orders` JOIN `order_payments` | 103,886 |
| `orders` JOIN `order_reviews` | 98,673 (inner), 99,441 (left) |
| `orders` JOIN `order_items` JOIN `order_payments` | 117,601 |

Rules:

1. Aggregate `order_items` and `order_payments` to one row per order before joining them to `orders`.

   ```sql
   WITH i AS (
     SELECT order_id, SUM(price) AS item_value, SUM(freight_value) AS freight, COUNT(*) AS n_items
     FROM order_items GROUP BY order_id
   ), p AS (
     SELECT order_id, SUM(payment_value) AS paid, COUNT(*) AS n_payments
     FROM order_payments GROUP BY order_id
   )
   SELECT o.order_id, i.item_value, i.freight, p.paid, r.review_score
   FROM orders o
   LEFT JOIN i USING (order_id)
   LEFT JOIN p USING (order_id)
   LEFT JOIN order_reviews r USING (order_id);
   ```

2. Use `LEFT JOIN` from `orders` when counting orders: 775 orders have no items, 1 has no payment and 768 have no review.
3. For category, seller and product analysis, start from `order_items` and join `products`, `product_category_translation` and `sellers`.
4. Do not join `order_reviews` on `review_id`; it is shared by different orders.
5. Join `geolocation` only on the zip prefix, with a `LEFT JOIN`.
6. Count customers with `customer_unique_id`.

## 5. Foreign keys for `schema.sql`

Create R1 to R7. Do not create R8 and R9.

Load order: `product_category_translation`, `customers`, `sellers`, `products`, `geolocation`, `orders`, `order_items`, `order_payments`, `order_reviews`.
