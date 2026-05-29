-- =============================================================================
-- 05_review_satisfaction_analysis.sql
-- E-Commerce Logistics & Customer Analytics
-- Delivery delays and their relationship to review scores
-- =============================================================================
-- This is one of the core business questions: does being late actually hurt
-- ratings? I found bucketing delay into 6 ranges makes the trend easy to read
-- in a bar chart without losing the nuance between "slightly late" and "very late".
-- =============================================================================

SET search_path TO ecommerce;


-- deduplicate reviews to one row per order_id before joining.
-- the Olist dataset has duplicate review_id values and some orders
-- have multiple review rows. without this, COUNT(*) below would count
-- review rows instead of orders, and AVG(review_score) would be biased
-- toward orders that happen to have more review rows.
-- I pick the review with the latest answer timestamp as the canonical one.
WITH deduped_reviews AS (
    SELECT DISTINCT ON (order_id)
        order_id,
        review_score
    FROM ecommerce.order_reviews
    WHERE review_score IS NOT NULL
    ORDER BY order_id, review_answer_timestamp DESC
),

delivery_with_review AS (
    SELECT
        o.order_id,
        c.customer_state,

        -- delay calculation
        (o.order_delivered_customer_date::DATE
         - o.order_estimated_delivery_date::DATE)   AS delay_days,

        dr.review_score

    FROM ecommerce.orders o
    JOIN ecommerce.customers c    ON o.customer_id = c.customer_id
    -- left join so orders without any review are still included in delay counts
    LEFT JOIN deduped_reviews dr  ON o.order_id = dr.order_id
    WHERE o.order_status = 'delivered'
      AND o.order_delivered_customer_date IS NOT NULL
      AND o.order_estimated_delivery_date IS NOT NULL
      AND o.order_purchase_timestamp IS NOT NULL
),

bucketed AS (
    SELECT
        order_id,
        customer_state,
        delay_days,
        review_score,

        -- delay buckets, ordered early to late
        CASE
            WHEN delay_days <= -7              THEN '1_Early 7+ Days'
            WHEN delay_days BETWEEN -6 AND -1  THEN '2_Early 1-6 Days'
            WHEN delay_days = 0                THEN '3_On Time'
            WHEN delay_days BETWEEN 1 AND 3    THEN '4_Late 1-3 Days'
            WHEN delay_days BETWEEN 4 AND 7    THEN '5_Late 4-7 Days'
            WHEN delay_days > 7                THEN '6_Late 8+ Days'
            ELSE 'Unknown'
        END AS delay_bucket
    FROM delivery_with_review
),


-- =============================================================================
-- PART A: summary by delay bucket (for bar chart and stacked bar)
-- =============================================================================
bucket_summary AS (
    SELECT
        delay_bucket,
        COUNT(*)                                            AS order_count,
        ROUND(AVG(review_score), 3)                        AS avg_review_score,
        ROUND(100.0 * SUM(CASE WHEN review_score = 1 THEN 1 ELSE 0 END)
              / NULLIF(COUNT(review_score), 0), 2)         AS pct_1_star,
        ROUND(100.0 * SUM(CASE WHEN review_score = 5 THEN 1 ELSE 0 END)
              / NULLIF(COUNT(review_score), 0), 2)         AS pct_5_star,
        ROUND(AVG(delay_days), 2)                          AS avg_delay_days
    FROM bucketed
    GROUP BY delay_bucket
),


-- =============================================================================
-- PART B: summary by customer_state (for geographic satisfaction map)
-- =============================================================================
state_summary AS (
    SELECT
        customer_state,
        COUNT(*)                                            AS order_count,
        ROUND(AVG(review_score), 3)                        AS avg_review_score,
        ROUND(100.0 * SUM(CASE WHEN review_score = 1 THEN 1 ELSE 0 END)
              / NULLIF(COUNT(review_score), 0), 2)         AS pct_1_star,
        ROUND(100.0 * SUM(CASE WHEN review_score = 5 THEN 1 ELSE 0 END)
              / NULLIF(COUNT(review_score), 0), 2)         AS pct_5_star,
        ROUND(AVG(delay_days), 2)                          AS avg_delay_days,
        SUM(CASE WHEN delay_days > 0 THEN 1 ELSE 0 END)   AS late_order_count,
        ROUND(100.0 * SUM(CASE WHEN delay_days > 0 THEN 1 ELSE 0 END)
              / NULLIF(COUNT(*), 0), 2)                    AS late_rate_pct
    FROM bucketed
    GROUP BY customer_state
)


-- =============================================================================
-- QUERY A: bucket-level output
-- save as data/processed/review_delay_buckets.csv
-- this is what feeds the bar chart and stacked bar in Tableau Dashboard 2
-- =============================================================================
SELECT
    delay_bucket,
    order_count,
    avg_review_score,
    pct_1_star,
    pct_5_star,
    avg_delay_days
FROM bucket_summary
ORDER BY delay_bucket;


-- =============================================================================
-- QUERY B: state-level output
-- save as data/processed/review_delay_states.csv
-- this feeds the scatter plot and worst-states table in Tableau Dashboard 2
-- =============================================================================
-- (comment out QUERY A above and uncomment this block when exporting)
/*
SELECT
    customer_state,
    order_count,
    avg_review_score,
    pct_1_star,
    pct_5_star,
    avg_delay_days,
    late_order_count,
    late_rate_pct
FROM state_summary
ORDER BY avg_delay_days DESC;
*/


-- =============================================================================
-- psql export commands (run each separately inside psql)
--
-- Bucket-level:
-- \COPY (SELECT delay_bucket, order_count, avg_review_score, pct_1_star,
--               pct_5_star, avg_delay_days FROM bucket_summary ORDER BY delay_bucket)
--        TO 'data/processed/review_delay_buckets.csv'
--        WITH (FORMAT CSV, HEADER true);
--
-- State-level:
-- \COPY (SELECT customer_state, order_count, avg_review_score, pct_1_star,
--               pct_5_star, avg_delay_days, late_order_count, late_rate_pct
--        FROM state_summary ORDER BY avg_delay_days DESC)
--        TO 'data/processed/review_delay_states.csv'
--        WITH (FORMAT CSV, HEADER true);
-- =============================================================================
