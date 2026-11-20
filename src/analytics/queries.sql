-- Business X-Ray | tested KPI queries (PostgreSQL)
-- Rule: aggregate items / payments / reviews to ORDER grain BEFORE joining.

-- Q1. Total Orders
SELECT COUNT(*) AS total_orders FROM orders;

-- Q2. Gross Item Value (sum of item prices; NOT profit) and freight
SELECT SUM(price) AS gross_item_value, SUM(freight_value) AS total_freight
FROM order_items;

-- Q3. Average Review Score
SELECT ROUND(AVG(review_score), 2) AS avg_review_score FROM order_reviews;

-- Q4. Late Delivery Rate (delivered orders that arrived after the estimate)
SELECT ROUND(100.0 * AVG((order_delivered_customer_date > order_estimated_delivery_date)::int), 2) AS late_delivery_pct
FROM orders
WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NOT NULL;

-- Q5. Monthly orders and gross item value
SELECT DATE_TRUNC('month', o.order_purchase_timestamp)::date AS month,
       COUNT(DISTINCT o.order_id) AS orders,
       SUM(i.price) AS gross_item_value
FROM orders o
JOIN order_items i USING (order_id)
GROUP BY 1
ORDER BY 1;

-- Q6. Top 10 categories by gross item value
SELECT COALESCE(p.product_category_name_english, p.product_category_name, 'unknown') AS category,
       COUNT(*) AS items_sold,
       SUM(i.price) AS gross_item_value
FROM order_items i
JOIN products p USING (product_id)
GROUP BY 1
ORDER BY gross_item_value DESC
LIMIT 10;

-- Q7. Average review score by delivery status (late vs on time)
WITH r AS (
    SELECT order_id, AVG(review_score) AS score FROM order_reviews GROUP BY order_id
)
SELECT (o.order_delivered_customer_date > o.order_estimated_delivery_date) AS is_late,
       COUNT(*) AS orders,
       ROUND(AVG(r.score), 2) AS avg_score
FROM orders o
JOIN r USING (order_id)
WHERE o.order_status = 'delivered' AND o.order_delivered_customer_date IS NOT NULL
GROUP BY 1;

-- Q8. Revenue by payment type (payments grain, not item grain)
SELECT payment_type, COUNT(DISTINCT order_id) AS orders, SUM(payment_value) AS payment_value
FROM order_payments
GROUP BY 1
ORDER BY payment_value DESC;
