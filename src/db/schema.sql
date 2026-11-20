-- Business X-Ray | Stage 1 | PostgreSQL schema
-- Built from data/processed/*.csv (cleaned Olist data).
-- Re-runnable: drops and recreates everything.

DROP TABLE IF EXISTS order_reviews CASCADE;
DROP TABLE IF EXISTS order_payments CASCADE;
DROP TABLE IF EXISTS order_items CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS sellers CASCADE;
DROP TABLE IF EXISTS customers CASCADE;
DROP TABLE IF EXISTS product_category_translation CASCADE;
DROP TABLE IF EXISTS geolocation CASCADE;

-- One row per zip prefix (n_points = raw points collapsed into it)
CREATE TABLE geolocation (
    geolocation_zip_code_prefix VARCHAR(5) CHECK (geolocation_zip_code_prefix ~ '^[0-9]{5}$') PRIMARY KEY,
    geolocation_lat             DOUBLE PRECISION,
    geolocation_lng             DOUBLE PRECISION,
    geolocation_city            TEXT,
    geolocation_state           CHAR(2),
    n_points                    INTEGER
);

CREATE TABLE product_category_translation (
    product_category_name         TEXT PRIMARY KEY,
    product_category_name_english TEXT
);

-- Grain: one row per customer_id (one per order). Same person = customer_unique_id.
-- No FK to geolocation on purpose: some zip prefixes have no geolocation row.
CREATE TABLE customers (
    customer_id              TEXT PRIMARY KEY,
    customer_unique_id       TEXT NOT NULL,
    customer_zip_code_prefix VARCHAR(5) CHECK (customer_zip_code_prefix ~ '^[0-9]{5}$'),
    customer_city            TEXT,
    customer_state           CHAR(2)
);

CREATE TABLE sellers (
    seller_id              TEXT PRIMARY KEY,
    seller_zip_code_prefix VARCHAR(5) CHECK (seller_zip_code_prefix ~ '^[0-9]{5}$'),
    seller_city            TEXT,
    seller_state           CHAR(2)
);

-- NUMERIC for the length/qty columns so values like '58.0' load safely.
CREATE TABLE products (
    product_id                    TEXT PRIMARY KEY,
    product_category_name         TEXT NOT NULL REFERENCES product_category_translation(product_category_name),
    product_category_name_english TEXT,
    product_name_length           NUMERIC,
    product_description_length    NUMERIC,
    product_photos_qty            NUMERIC,
    product_weight_g              NUMERIC,
    product_length_cm             NUMERIC,
    product_height_cm             NUMERIC,
    product_width_cm              NUMERIC,
    flag_missing_dimensions       BOOLEAN
);

CREATE TABLE orders (
    order_id                              TEXT PRIMARY KEY,
    customer_id                           TEXT NOT NULL REFERENCES customers(customer_id),
    order_status                          TEXT NOT NULL,
    order_purchase_timestamp              TIMESTAMP,
    order_approved_at                     TIMESTAMP,
    order_delivered_carrier_date          TIMESTAMP,
    order_delivered_customer_date         TIMESTAMP,
    order_estimated_delivery_date         TIMESTAMP,
    flag_carrier_before_approval          BOOLEAN,
    flag_delivery_before_carrier          BOOLEAN,
    flag_delivered_missing_customer_date  BOOLEAN,
    flag_delivered_missing_carrier_date   BOOLEAN,
    flag_undelivered_has_customer_date    BOOLEAN,
    has_timestamp_issue                   BOOLEAN
);

-- Grain: one row per item in an order
CREATE TABLE order_items (
    order_id                     TEXT    NOT NULL REFERENCES orders(order_id),
    order_item_id                INTEGER NOT NULL,
    product_id                   TEXT    NOT NULL REFERENCES products(product_id),
    seller_id                    TEXT    NOT NULL REFERENCES sellers(seller_id),
    shipping_limit_date          TIMESTAMP,
    price                        NUMERIC(12,2),
    freight_value                NUMERIC(12,2),
    flag_shipping_limit_outlier  BOOLEAN,
    PRIMARY KEY (order_id, order_item_id)
);

-- Grain: one row per payment part of an order
CREATE TABLE order_payments (
    order_id              TEXT    NOT NULL REFERENCES orders(order_id),
    payment_sequential    INTEGER NOT NULL,
    payment_type          TEXT,
    payment_installments  INTEGER,
    payment_value         NUMERIC(12,2),
    flag_invalid_payment  BOOLEAN,
    PRIMARY KEY (order_id, payment_sequential)
);

-- Cleaned reviews contain at most one row per order; review_id can be shared.
CREATE TABLE order_reviews (
    order_id                    TEXT    NOT NULL REFERENCES orders(order_id),
    review_id                   TEXT    NOT NULL,
    review_score                SMALLINT CHECK (review_score BETWEEN 1 AND 5),
    review_comment_title        TEXT,
    review_comment_message      TEXT,
    review_creation_date        TIMESTAMP,
    review_answer_timestamp     TIMESTAMP,
    has_comment                 BOOLEAN,
    flag_review_before_purchase BOOLEAN,
    PRIMARY KEY (order_id)
);

CREATE INDEX idx_orders_customer     ON orders(customer_id);
CREATE INDEX idx_orders_purchase_ts  ON orders(order_purchase_timestamp);
CREATE INDEX idx_orders_status       ON orders(order_status);
CREATE INDEX idx_items_product       ON order_items(product_id);
CREATE INDEX idx_items_seller        ON order_items(seller_id);
CREATE INDEX idx_customers_unique    ON customers(customer_unique_id);


-- Match the order grain and sales filter in src/analytics/metrics.py.
CREATE VIEW order_metrics AS
WITH items AS (
    SELECT order_id, SUM(price) AS item_value, SUM(freight_value) AS freight
    FROM order_items GROUP BY order_id
)
SELECT o.order_id, o.order_purchase_timestamp,
       i.order_id IS NOT NULL AND o.order_status NOT IN ('canceled', 'unavailable') AS is_sale,
       i.item_value, i.freight, r.review_score,
       CASE WHEN o.order_status = 'delivered' THEN
           o.order_delivered_customer_date::date - o.order_estimated_delivery_date::date
       END AS delay_days,
       CASE WHEN o.order_status = 'delivered' AND NOT o.has_timestamp_issue THEN
           EXTRACT(EPOCH FROM (o.order_delivered_customer_date - o.order_purchase_timestamp)) / 86400
       END AS delivery_days
FROM orders o
LEFT JOIN items i USING (order_id)
LEFT JOIN order_reviews r USING (order_id);

CREATE VIEW dashboard_kpis AS
SELECT COUNT(*) AS total_orders,
       COALESCE(SUM(item_value) FILTER (WHERE is_sale), 0) AS gross_item_value,
       AVG(item_value) FILTER (WHERE is_sale) AS average_order_value,
       AVG(review_score) AS average_review_score,
       AVG((delay_days > 0)::int) AS late_delivery_rate,
       AVG(delivery_days) AS average_delivery_days
FROM order_metrics;
