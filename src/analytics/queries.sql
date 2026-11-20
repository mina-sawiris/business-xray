-- Dashboard cards. late_delivery_rate is a fraction; format as a percentage in the UI.
SELECT * FROM dashboard_kpis;

-- Q1. Total orders, all statuses
SELECT total_orders FROM dashboard_kpis;

-- Q2. Sales orders only; item value excludes freight
SELECT COALESCE(SUM(item_value), 0) AS gross_item_value, COALESCE(SUM(freight), 0) AS total_freight
FROM order_metrics WHERE is_sale;

-- Q3. Average review score
SELECT ROUND(average_review_score, 2) AS avg_review_score FROM dashboard_kpis;

-- Q4. Late deliveries as a percentage, comparing calendar dates
SELECT ROUND(100 * late_delivery_rate, 2) AS late_delivery_pct FROM dashboard_kpis;

-- Q5. Complete purchase months: count every order, sum only eligible sales
SELECT DATE_TRUNC('month', order_purchase_timestamp)::date AS month, COUNT(*) AS orders,
       COALESCE(SUM(item_value) FILTER (WHERE is_sale), 0) AS gross_item_value
FROM order_metrics
WHERE order_purchase_timestamp >= DATE '2017-01-01' AND order_purchase_timestamp < DATE '2018-09-01'
GROUP BY 1 ORDER BY 1;

-- Q6. Top categories, calculated at item grain
SELECT p.product_category_name_english AS category, COUNT(*) AS items_sold,
       SUM(i.price) AS gross_item_value
FROM order_items i
JOIN products p USING (product_id)
JOIN orders o USING (order_id)
WHERE o.order_status NOT IN ('canceled', 'unavailable')
GROUP BY 1 ORDER BY gross_item_value DESC LIMIT 10;

-- Q7. Average review score among reviewed deliveries with comparable dates
SELECT delay_days > 0 AS is_late, COUNT(*) AS orders, ROUND(AVG(review_score), 2) AS avg_score
FROM order_metrics WHERE delay_days IS NOT NULL AND review_score IS NOT NULL
GROUP BY 1;

-- Q8. Payment value by type
SELECT payment_type, COUNT(DISTINCT order_id) AS orders, SUM(payment_value) AS payment_value
FROM order_payments GROUP BY 1 ORDER BY payment_value DESC;
