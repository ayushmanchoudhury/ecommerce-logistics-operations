-- =============================================================================
-- 03_rfm_segmentation.sql
-- E-Commerce Logistics & Customer Analytics
-- Customer RFM segmentation using customer_unique_id
-- =============================================================================
-- I decided to use customer_unique_id instead of customer_id because the
-- Olist schema assigns a new customer_id for each order placed by the same
-- person. Without that distinction, repeat buyers would look like new customers.
--
-- Monetary value here = sum of (price + freight_value) across all items in
-- all delivered orders. Freight is included because it represents the total
-- spend the customer actually paid, not just the product revenue.
-- =============================================================================

SET search_path TO ecommerce;


-- =============================================================================
-- step 1: build the base monetary table at the order level first
-- I aggregate order_items to order level before joining orders, to avoid
-- inflating row counts when joining on order_id directly.
-- =============================================================================

WITH order_revenue AS (
    -- total value per order from item-level data
    SELECT
        order_id,
        SUM(price)          AS order_product_revenue,
        SUM(freight_value)  AS order_freight_revenue,
        SUM(price + freight_value) AS order_total_value
    FROM ecommerce.order_items
    GROUP BY order_id
),

delivered_orders AS (
    -- only delivered orders count toward RFM
    SELECT
        o.order_id,
        o.customer_id,
        o.order_purchase_timestamp::DATE AS purchase_date,
        COALESCE(r.order_total_value, 0) AS order_value
    FROM ecommerce.orders o
    LEFT JOIN order_revenue r ON o.order_id = r.order_id
    WHERE o.order_status = 'delivered'
      AND o.order_purchase_timestamp IS NOT NULL
),

customer_base AS (
    -- roll up to customer_unique_id level
    SELECT
        c.customer_unique_id,
        MAX(d.purchase_date)                    AS last_purchase_date,
        COUNT(DISTINCT d.order_id)              AS frequency,
        SUM(d.order_value)                      AS monetary_value
    FROM delivered_orders d
    JOIN ecommerce.customers c ON d.customer_id = c.customer_id
    GROUP BY c.customer_unique_id
),

-- the reference date I use for recency is the max purchase date in the whole dataset
dataset_max_date AS (
    SELECT MAX(order_purchase_timestamp::DATE) AS max_date
    FROM ecommerce.orders
    WHERE order_status = 'delivered'
),

rfm_raw AS (
    SELECT
        b.customer_unique_id,
        b.last_purchase_date,
        (d.max_date - b.last_purchase_date)     AS recency_days,
        b.frequency,
        ROUND(b.monetary_value, 2)              AS monetary_value,
        d.max_date                              AS reference_date
    FROM customer_base b
    CROSS JOIN dataset_max_date d
),

rfm_scored AS (
    SELECT
        customer_unique_id,
        last_purchase_date,
        recency_days,
        frequency,
        monetary_value,
        reference_date,

        -- recency: lower days = better, so we flip the NTILE order
        NTILE(5) OVER (ORDER BY recency_days DESC)  AS r_score,

        -- frequency and monetary: higher = better
        NTILE(5) OVER (ORDER BY frequency ASC)      AS f_score,
        NTILE(5) OVER (ORDER BY monetary_value ASC) AS m_score
    FROM rfm_raw
),

rfm_final AS (
    SELECT
        customer_unique_id,
        last_purchase_date,
        recency_days,
        frequency,
        monetary_value,
        reference_date,
        r_score,
        f_score,
        m_score,
        (r_score + f_score + m_score) AS rfm_total,

        -- segment logic based on score combos
        CASE
            WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4
                THEN 'Champions'
            WHEN r_score >= 3 AND m_score >= 4
                THEN 'Loyal High-Spenders'
            WHEN r_score = 5 AND f_score <= 2
                THEN 'Recent Customers'
            WHEN r_score <= 2 AND f_score >= 3
                THEN 'At-Risk Customers'
            WHEN r_score = 1 AND f_score <= 2
                THEN 'Inactive / Lost Customers'
            ELSE 'Mid-Tier Customers'
        END AS customer_segment
    FROM rfm_scored
)

-- =============================================================================
-- final output -- save this as data/processed/rfm_segments.csv
-- =============================================================================
SELECT
    customer_unique_id,
    last_purchase_date,
    recency_days,
    frequency,
    monetary_value,
    r_score,
    f_score,
    m_score,
    rfm_total,
    customer_segment,
    reference_date
FROM rfm_final
ORDER BY rfm_total DESC, monetary_value DESC;


-- =============================================================================
-- segment summary (useful for checking the distribution)
-- =============================================================================
/*
WITH rfm_check AS (
    -- paste the full CTE chain above here if running interactively
)
SELECT
    customer_segment,
    COUNT(*)                        AS customer_count,
    ROUND(AVG(recency_days), 1)     AS avg_recency_days,
    ROUND(AVG(frequency), 2)        AS avg_frequency,
    ROUND(AVG(monetary_value), 2)   AS avg_monetary_value,
    ROUND(SUM(monetary_value), 2)   AS total_revenue
FROM rfm_final
GROUP BY customer_segment
ORDER BY total_revenue DESC;
*/


-- =============================================================================
-- psql export command
-- \COPY (paste full query here) TO 'data/processed/rfm_segments.csv'
--        WITH (FORMAT CSV, HEADER true);
-- =============================================================================
