-- =============================================================================
-- 04_delivery_performance.sql
-- E-Commerce Logistics & Customer Analytics
-- Delivery performance and logistics delay analysis
-- =============================================================================
-- I found that looking at delay by customer state is more useful than seller
-- state because the COO cares about where customers experience pain, not
-- where the product shipped from. Both are valid angles but this one maps
-- directly to the business question about regional delays.
-- =============================================================================

SET search_path TO ecommerce;


-- =============================================================================
-- PART A: order-level delivery metrics
-- Used as the base for all aggregations below
-- =============================================================================

WITH order_items_agg AS (
    -- aggregate item data to order level first
    SELECT
        order_id,
        SUM(price)              AS total_product_revenue,
        SUM(freight_value)      AS total_freight_value,
        SUM(price + freight_value) AS total_order_value,
        COUNT(*)                AS item_count
    FROM ecommerce.order_items
    GROUP BY order_id
),

delivery_base AS (
    SELECT
        o.order_id,
        o.customer_id,
        c.customer_state,
        c.customer_city,
        DATE_TRUNC('month', o.order_purchase_timestamp)::DATE   AS order_month,
        o.order_purchase_timestamp::DATE                        AS purchase_date,
        o.order_delivered_customer_date::DATE                   AS delivered_date,
        o.order_estimated_delivery_date::DATE                   AS estimated_date,

        -- core delivery metrics
        (o.order_delivered_customer_date::DATE
            - o.order_purchase_timestamp::DATE)                 AS actual_delivery_days,
        (o.order_estimated_delivery_date::DATE
            - o.order_purchase_timestamp::DATE)                 AS estimated_delivery_days,
        (o.order_delivered_customer_date::DATE
            - o.order_estimated_delivery_date::DATE)            AS delay_days,

        CASE
            WHEN (o.order_delivered_customer_date::DATE
                  - o.order_estimated_delivery_date::DATE) > 0
            THEN true ELSE false
        END AS is_late,

        COALESCE(i.total_product_revenue, 0)  AS total_product_revenue,
        COALESCE(i.total_freight_value, 0)    AS total_freight_value,
        COALESCE(i.total_order_value, 0)      AS total_order_value,
        COALESCE(i.item_count, 0)             AS item_count

    FROM ecommerce.orders o
    JOIN ecommerce.customers c ON o.customer_id = c.customer_id
    LEFT JOIN order_items_agg i ON o.order_id = i.order_id
    WHERE o.order_status = 'delivered'
      AND o.order_delivered_customer_date IS NOT NULL
      AND o.order_purchase_timestamp IS NOT NULL
      AND o.order_estimated_delivery_date IS NOT NULL
),


-- =============================================================================
-- PART B: aggregation by month and state (this is the main output)
-- =============================================================================
monthly_state_agg AS (
    SELECT
        order_month,
        customer_state,
        COUNT(DISTINCT order_id)                        AS total_orders,
        ROUND(AVG(actual_delivery_days), 2)             AS avg_delivery_days,
        ROUND(AVG(estimated_delivery_days), 2)          AS avg_estimated_days,
        ROUND(AVG(delay_days), 2)                       AS avg_delay_days,
        SUM(CASE WHEN is_late THEN 1 ELSE 0 END)        AS late_order_count,
        ROUND(100.0 * SUM(CASE WHEN is_late THEN 0 ELSE 1 END)
              / NULLIF(COUNT(*), 0), 2)                 AS on_time_rate_pct,
        ROUND(AVG(total_freight_value), 2)              AS avg_freight_value,
        ROUND(SUM(total_freight_value), 2)              AS total_freight_value,
        ROUND(SUM(total_product_revenue), 2)            AS total_product_revenue,
        ROUND(SUM(total_order_value), 2)                AS total_revenue
    FROM delivery_base
    GROUP BY order_month, customer_state
)

-- =============================================================================
-- final output -- save as data/processed/delivery_performance.csv
-- =============================================================================
SELECT
    order_month,
    customer_state,
    total_orders,
    avg_delivery_days,
    avg_estimated_days,
    avg_delay_days,
    late_order_count,
    on_time_rate_pct,
    avg_freight_value,
    total_freight_value,
    total_product_revenue,
    total_revenue
FROM monthly_state_agg
ORDER BY order_month, customer_state;


-- =============================================================================
-- BONUS: state-level summary (useful for Tableau regional views)
-- This rolled-up version can also be used for the regional logistics sheet
-- =============================================================================
/*
SELECT
    customer_state,
    COUNT(DISTINCT order_id)                        AS total_orders,
    ROUND(AVG(actual_delivery_days), 2)             AS avg_delivery_days,
    ROUND(AVG(delay_days), 2)                       AS avg_delay_days,
    SUM(CASE WHEN is_late THEN 1 ELSE 0 END)        AS late_order_count,
    ROUND(100.0 * SUM(CASE WHEN is_late THEN 0 ELSE 1 END)
          / NULLIF(COUNT(*), 0), 2)                 AS on_time_rate_pct,
    ROUND(SUM(total_freight_value), 2)              AS total_freight_value,
    ROUND(SUM(total_order_value), 2)                AS total_revenue
FROM delivery_base
GROUP BY customer_state
ORDER BY avg_delay_days DESC;
*/


-- =============================================================================
-- psql export command
-- \COPY (paste final SELECT here) TO 'data/processed/delivery_performance.csv'
--        WITH (FORMAT CSV, HEADER true);
-- =============================================================================
