-- =============================================================================
-- 06_payment_analysis.sql
-- E-Commerce Logistics & Customer Analytics
-- Payment behavior by payment type
-- =============================================================================
-- I decided to filter to delivered orders only so the revenue figures reflect
-- completed transactions. Including cancelled or in-progress orders would
-- overstate actual payment volumes.
--
-- Note on payment_count vs order_count: a single order can have multiple
-- payment rows (e.g. gift card + credit card). I track both separately.
-- =============================================================================

SET search_path TO ecommerce;


WITH delivered_payments AS (
    SELECT
        p.order_id,
        p.payment_sequential,
        p.payment_type,
        p.payment_installments,
        p.payment_value
    FROM ecommerce.order_payments p
    JOIN ecommerce.orders o ON p.order_id = o.order_id
    WHERE o.order_status = 'delivered'
),

-- total revenue across all delivered orders (denominator for share calc)
total_revenue AS (
    SELECT SUM(payment_value) AS grand_total
    FROM delivered_payments
)

-- =============================================================================
-- final output -- save as data/processed/payment_summary.csv
-- =============================================================================
SELECT
    dp.payment_type,

    -- distinct orders that used this payment type at least once
    COUNT(DISTINCT dp.order_id)                     AS order_count,

    -- total payment rows (accounts for split payments)
    COUNT(*)                                        AS payment_row_count,

    ROUND(SUM(dp.payment_value), 2)                 AS total_payment_value,
    ROUND(AVG(dp.payment_value), 2)                 AS avg_payment_value,
    ROUND(AVG(dp.payment_installments), 2)          AS avg_installments,

    -- share of total revenue
    ROUND(100.0 * SUM(dp.payment_value)
          / NULLIF(tr.grand_total, 0), 2)           AS share_of_revenue_pct

FROM delivered_payments dp
CROSS JOIN total_revenue tr
GROUP BY dp.payment_type, tr.grand_total
ORDER BY total_payment_value DESC;


-- =============================================================================
-- BONUS: installment distribution for credit card orders
-- Useful for understanding buy-now-pay-later behavior
-- =============================================================================
/*
SELECT
    payment_installments,
    COUNT(DISTINCT order_id)    AS order_count,
    ROUND(AVG(payment_value), 2) AS avg_order_value
FROM delivered_payments
WHERE payment_type = 'credit_card'
GROUP BY payment_installments
ORDER BY payment_installments;
*/


-- =============================================================================
-- psql export
-- \COPY (paste final SELECT here) TO 'data/processed/payment_summary.csv'
--        WITH (FORMAT CSV, HEADER true);
-- =============================================================================
