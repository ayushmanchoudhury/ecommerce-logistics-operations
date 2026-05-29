-- =============================================================================
-- 02_data_quality_checks.sql
-- E-Commerce Logistics & Customer Analytics
-- Audit the raw data before analysis begins
-- =============================================================================
-- I ran these checks to understand what I was working with before writing
-- any analysis queries. Results informed the filter decisions downstream.
-- =============================================================================

SET search_path TO ecommerce;


-- =============================================================================
-- SECTION 1: row counts
-- =============================================================================

SELECT 'customers'      AS table_name, COUNT(*) AS row_count FROM ecommerce.customers
UNION ALL
SELECT 'orders',         COUNT(*) FROM ecommerce.orders
UNION ALL
SELECT 'order_items',    COUNT(*) FROM ecommerce.order_items
UNION ALL
SELECT 'order_payments', COUNT(*) FROM ecommerce.order_payments
UNION ALL
SELECT 'order_reviews',  COUNT(*) FROM ecommerce.order_reviews
UNION ALL
SELECT 'sellers',        COUNT(*) FROM ecommerce.sellers
UNION ALL
SELECT 'products',       COUNT(*) FROM ecommerce.products
UNION ALL
SELECT 'geolocation',    COUNT(*) FROM ecommerce.geolocation
ORDER BY table_name;


-- =============================================================================
-- SECTION 2: duplicate primary key checks
-- =============================================================================

-- customers: customer_id should be unique (it is)
SELECT
    'customers.customer_id' AS check_name,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END AS result,
    COUNT(*) AS duplicate_count
FROM (
    SELECT customer_id
    FROM ecommerce.customers
    GROUP BY customer_id
    HAVING COUNT(*) > 1
) dupes;


-- orders: order_id should be unique
SELECT
    'orders.order_id' AS check_name,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END AS result,
    COUNT(*) AS duplicate_count
FROM (
    SELECT order_id
    FROM ecommerce.orders
    GROUP BY order_id
    HAVING COUNT(*) > 1
) dupes;


-- order_reviews: review_id may have duplicates (known Olist quirk)
SELECT
    'order_reviews.review_id duplicates' AS check_name,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'WARN' END AS result,
    COUNT(*) AS duplicate_count
FROM (
    SELECT review_id
    FROM ecommerce.order_reviews
    GROUP BY review_id
    HAVING COUNT(*) > 1
) dupes;

-- multiple reviews per order_id?
SELECT
    'orders with multiple reviews' AS check_name,
    COUNT(*) AS order_count
FROM (
    SELECT order_id
    FROM ecommerce.order_reviews
    GROUP BY order_id
    HAVING COUNT(*) > 1
) multi;


-- order_items: multiple rows per order are expected (one per item)
-- just flag the distribution
SELECT
    'order_items per order - distribution' AS check_name,
    item_count,
    COUNT(*) AS orders_with_this_count
FROM (
    SELECT order_id, COUNT(*) AS item_count
    FROM ecommerce.order_items
    GROUP BY order_id
) t
GROUP BY item_count
ORDER BY item_count;


-- order_payments: multiple rows per order are expected (split payments)
SELECT
    'order_payments per order - distribution' AS check_name,
    payment_count,
    COUNT(*) AS orders_with_this_count
FROM (
    SELECT order_id, COUNT(*) AS payment_count
    FROM ecommerce.order_payments
    GROUP BY order_id
) t
GROUP BY payment_count
ORDER BY payment_count;


-- =============================================================================
-- SECTION 3: missing delivery dates
-- =============================================================================

SELECT
    order_status,
    COUNT(*)                                                            AS total_orders,
    COUNT(order_delivered_customer_date)                                AS has_delivery_date,
    COUNT(*) - COUNT(order_delivered_customer_date)                     AS missing_delivery_date,
    ROUND(100.0 * (COUNT(*) - COUNT(order_delivered_customer_date))
          / COUNT(*), 2)                                                AS pct_missing
FROM ecommerce.orders
GROUP BY order_status
ORDER BY total_orders DESC;


-- =============================================================================
-- SECTION 4: cancelled and unavailable orders
-- =============================================================================

SELECT
    order_status,
    COUNT(*) AS order_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_total
FROM ecommerce.orders
GROUP BY order_status
ORDER BY order_count DESC;


-- =============================================================================
-- SECTION 5: orders without a review
-- =============================================================================

SELECT
    'orders missing reviews' AS check_name,
    COUNT(*) AS missing_count
FROM ecommerce.orders o
LEFT JOIN ecommerce.order_reviews r ON o.order_id = r.order_id
WHERE o.order_status = 'delivered'
  AND r.review_id IS NULL;


-- =============================================================================
-- SECTION 6: orders without a payment record
-- =============================================================================

SELECT
    'delivered orders missing payments' AS check_name,
    COUNT(*) AS missing_count
FROM ecommerce.orders o
LEFT JOIN ecommerce.order_payments p ON o.order_id = p.order_id
WHERE o.order_status = 'delivered'
  AND p.order_id IS NULL;


-- =============================================================================
-- SECTION 7: missing customer state or city
-- =============================================================================

SELECT
    'customers missing state' AS check_name,
    COUNT(*) AS missing_count
FROM ecommerce.customers
WHERE customer_state IS NULL OR TRIM(customer_state) = ''
UNION ALL
SELECT
    'customers missing city',
    COUNT(*)
FROM ecommerce.customers
WHERE customer_city IS NULL OR TRIM(customer_city) = '';


-- =============================================================================
-- SECTION 8: missing price or freight_value in order_items
-- =============================================================================

SELECT
    'order_items missing price' AS check_name,
    COUNT(*) AS missing_count
FROM ecommerce.order_items
WHERE price IS NULL OR price <= 0
UNION ALL
SELECT
    'order_items missing freight_value',
    COUNT(*)
FROM ecommerce.order_items
WHERE freight_value IS NULL OR freight_value < 0;


-- =============================================================================
-- SECTION 9: invalid date logic
-- delivered_customer_date should never be before purchase_timestamp
-- =============================================================================

SELECT
    'delivered before purchase (invalid)' AS check_name,
    COUNT(*) AS bad_row_count
FROM ecommerce.orders
WHERE order_delivered_customer_date < order_purchase_timestamp
  AND order_delivered_customer_date IS NOT NULL
  AND order_purchase_timestamp IS NOT NULL;

-- also check estimated < purchase
SELECT
    'estimated delivery before purchase (invalid)' AS check_name,
    COUNT(*) AS bad_row_count
FROM ecommerce.orders
WHERE order_estimated_delivery_date < order_purchase_timestamp
  AND order_estimated_delivery_date IS NOT NULL
  AND order_purchase_timestamp IS NOT NULL;


-- =============================================================================
-- SECTION 10: customer_id vs customer_unique_id
-- This is important for RFM. customer_id changes per order for the same person.
-- customer_unique_id stays constant and is what I'll use for customer analytics.
-- =============================================================================

-- how many unique customer_unique_ids vs customer_ids?
SELECT
    COUNT(DISTINCT customer_id)         AS distinct_customer_ids,
    COUNT(DISTINCT customer_unique_id)  AS distinct_customer_unique_ids,
    COUNT(*)                            AS total_rows
FROM ecommerce.customers;

-- customers who placed more than one order
-- (only visible when joining through orders)
SELECT
    'customers with more than 1 order' AS check_name,
    COUNT(*) AS customer_count
FROM (
    SELECT c.customer_unique_id
    FROM ecommerce.orders o
    JOIN ecommerce.customers c ON o.customer_id = c.customer_id
    GROUP BY c.customer_unique_id
    HAVING COUNT(DISTINCT o.order_id) > 1
) repeat_buyers;


-- =============================================================================
-- SECTION 11: summary of key concerns
-- Run this last as a quick-glance summary
-- =============================================================================

SELECT check_description, result_value FROM (
    VALUES
        ('Total orders',            (SELECT COUNT(*)::text FROM ecommerce.orders)),
        ('Delivered orders',        (SELECT COUNT(*)::text FROM ecommerce.orders WHERE order_status = 'delivered')),
        ('Cancelled orders',        (SELECT COUNT(*)::text FROM ecommerce.orders WHERE order_status = 'cancelled')),
        ('Orders missing delivery', (SELECT COUNT(*)::text FROM ecommerce.orders WHERE order_status = 'delivered' AND order_delivered_customer_date IS NULL)),
        ('Distinct customers (unique_id)', (SELECT COUNT(DISTINCT customer_unique_id)::text FROM ecommerce.customers))
) AS summary(check_description, result_value);
