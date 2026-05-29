-- =============================================================================
-- 07_executive_kpis.sql
-- E-Commerce Logistics & Customer Analytics
-- Single-row executive KPI summary
-- =============================================================================
-- I built this as a set of scalar subqueries assembled into one output row.
-- It keeps the query readable and each metric independent -- so if one
-- subquery needs updating later it doesn't affect the others.
-- =============================================================================

SET search_path TO ecommerce;


WITH

-- order revenue at order level (avoids double-counting from items)
order_revenue AS (
    SELECT
        order_id,
        SUM(price)              AS product_revenue,
        SUM(freight_value)      AS freight_total,
        SUM(price + freight_value) AS total_value
    FROM ecommerce.order_items
    GROUP BY order_id
),

delivered AS (
    SELECT
        o.order_id,
        o.customer_id,
        o.order_purchase_timestamp,
        o.order_delivered_customer_date,
        o.order_estimated_delivery_date,
        c.customer_state,
        c.customer_unique_id,
        COALESCE(r.total_value, 0)    AS order_value,
        COALESCE(r.freight_total, 0)  AS freight_value,

        -- delay
        (o.order_delivered_customer_date::DATE
         - o.order_estimated_delivery_date::DATE)   AS delay_days,
        (o.order_delivered_customer_date::DATE
         - o.order_purchase_timestamp::DATE)        AS delivery_days

    FROM ecommerce.orders o
    JOIN ecommerce.customers c ON o.customer_id = c.customer_id
    LEFT JOIN order_revenue r ON o.order_id = r.order_id
    WHERE o.order_status = 'delivered'
      AND o.order_delivered_customer_date IS NOT NULL
      AND o.order_estimated_delivery_date IS NOT NULL
      -- purchase_timestamp required for delivery_days subtraction
      AND o.order_purchase_timestamp IS NOT NULL
),

-- top revenue state
top_revenue_state AS (
    SELECT customer_state
    FROM delivered
    GROUP BY customer_state
    ORDER BY SUM(order_value) DESC
    LIMIT 1
),

-- worst delay state (highest average delay among late orders)
worst_delay_state AS (
    SELECT customer_state
    FROM delivered
    WHERE delay_days > 0
    GROUP BY customer_state
    ORDER BY AVG(delay_days) DESC
    LIMIT 1
),

-- most common payment method
top_payment AS (
    SELECT p.payment_type
    FROM ecommerce.order_payments p
    JOIN ecommerce.orders o ON p.order_id = o.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY p.payment_type
    ORDER BY COUNT(DISTINCT p.order_id) DESC
    LIMIT 1
),

-- repeat customer rate
repeat_customers AS (
    SELECT
        COUNT(CASE WHEN order_count > 1 THEN 1 END)     AS repeat_count,
        COUNT(*)                                         AS total_customers
    FROM (
        SELECT customer_unique_id, COUNT(DISTINCT order_id) AS order_count
        FROM delivered
        GROUP BY customer_unique_id
    ) t
),

-- avg review score across delivered orders
avg_review AS (
    SELECT ROUND(AVG(r.review_score), 3) AS avg_score
    FROM ecommerce.order_reviews r
    JOIN ecommerce.orders o ON r.order_id = o.order_id
    WHERE o.order_status = 'delivered'
)


-- =============================================================================
-- final single-row KPI output -- save as data/processed/executive_kpis.csv
-- =============================================================================
SELECT
    -- volume
    COUNT(DISTINCT d.order_id)                          AS total_delivered_orders,
    COUNT(DISTINCT d.customer_unique_id)                AS unique_customers,

    -- revenue
    ROUND(SUM(d.order_value), 2)                        AS total_revenue,
    ROUND(SUM(d.freight_value), 2)                      AS total_freight,

    -- delivery performance
    ROUND(AVG(d.delivery_days), 2)                      AS avg_delivery_days,
    ROUND(AVG(d.delay_days), 2)                         AS avg_delay_days,
    SUM(CASE WHEN d.delay_days > 0 THEN 1 ELSE 0 END)  AS late_orders,
    ROUND(100.0 * SUM(CASE WHEN d.delay_days <= 0 THEN 1 ELSE 0 END)
          / NULLIF(COUNT(*), 0), 2)                     AS on_time_rate_pct,

    -- quality
    ar.avg_score                                        AS avg_review_score,

    -- top performers
    (SELECT customer_state FROM top_revenue_state)      AS top_revenue_state,
    (SELECT customer_state FROM worst_delay_state)      AS worst_delay_state,
    (SELECT payment_type    FROM top_payment)           AS most_common_payment_type,

    -- repeat customers
    ROUND(100.0 * rc.repeat_count
          / NULLIF(rc.total_customers, 0), 2)           AS repeat_customer_rate_pct

FROM delivered d
CROSS JOIN avg_review ar
CROSS JOIN repeat_customers rc
GROUP BY ar.avg_score, rc.repeat_count, rc.total_customers;


-- =============================================================================
-- psql export
-- \COPY (paste final SELECT here) TO 'data/processed/executive_kpis.csv'
--        WITH (FORMAT CSV, HEADER true);
-- =============================================================================
