-- =============================================================================
-- 01_schema_setup.sql
-- E-Commerce Logistics & Customer Analytics
-- Olist dataset - PostgreSQL schema and data loading
-- =============================================================================
-- I decided to put everything in a dedicated schema so it doesn't pollute
-- the public namespace and makes it easier to drop/recreate cleanly.
-- =============================================================================

-- create the schema
CREATE SCHEMA IF NOT EXISTS ecommerce;

SET search_path TO ecommerce;


-- =============================================================================
-- customers
-- Each row is a unique order-customer link. customer_id ties to orders,
-- but customer_unique_id is the actual person across multiple orders.
-- =============================================================================
CREATE TABLE IF NOT EXISTS ecommerce.customers (
    customer_id             VARCHAR(32)     PRIMARY KEY,
    customer_unique_id      VARCHAR(32)     NOT NULL,
    customer_zip_code_prefix VARCHAR(8),
    customer_city           VARCHAR(100),
    customer_state          CHAR(2)
);


-- =============================================================================
-- orders
-- One row per order. Not all orders are delivered -- status can be
-- cancelled, unavailable, shipped, processing, etc.
-- =============================================================================
CREATE TABLE IF NOT EXISTS ecommerce.orders (
    order_id                        VARCHAR(32)     PRIMARY KEY,
    customer_id                     VARCHAR(32)     NOT NULL REFERENCES ecommerce.customers(customer_id),
    order_status                    VARCHAR(20)     NOT NULL,
    order_purchase_timestamp        TIMESTAMP,
    order_approved_at               TIMESTAMP,
    order_delivered_carrier_date    TIMESTAMP,
    order_delivered_customer_date   TIMESTAMP,
    order_estimated_delivery_date   TIMESTAMP
);


-- =============================================================================
-- order_items
-- Multiple rows per order (one per product line). The PK is composite:
-- (order_id, order_item_id). order_item_id is a sequential integer per order.
-- =============================================================================
CREATE TABLE IF NOT EXISTS ecommerce.order_items (
    order_id            VARCHAR(32)     NOT NULL REFERENCES ecommerce.orders(order_id),
    order_item_id       SMALLINT        NOT NULL,
    product_id          VARCHAR(32),
    seller_id           VARCHAR(32),
    shipping_limit_date TIMESTAMP,
    price               NUMERIC(10,2),
    freight_value       NUMERIC(10,2),
    PRIMARY KEY (order_id, order_item_id)
);


-- =============================================================================
-- order_payments
-- Multiple rows per order (multiple payment methods or installment splits).
-- No single-column PK -- I'm using a composite of order_id + payment_sequential.
-- =============================================================================
CREATE TABLE IF NOT EXISTS ecommerce.order_payments (
    order_id                VARCHAR(32)     NOT NULL REFERENCES ecommerce.orders(order_id),
    payment_sequential      SMALLINT        NOT NULL,
    payment_type            VARCHAR(30),
    payment_installments    SMALLINT,
    payment_value           NUMERIC(10,2),
    PRIMARY KEY (order_id, payment_sequential)
);


-- =============================================================================
-- order_reviews
-- Olist has duplicate review_id values and some orders have multiple review
-- rows, so review_id cannot safely be the primary key. I added a surrogate
-- review_row_id (SERIAL) as the true PK so the COPY loads without errors.
-- review_id is kept as a regular indexed column for lookups; any dedup logic
-- runs at query time (see 05_review_satisfaction_analysis.sql).
-- =============================================================================
CREATE TABLE IF NOT EXISTS ecommerce.order_reviews (
    review_row_id           SERIAL          PRIMARY KEY,
    review_id               VARCHAR(32),
    order_id                VARCHAR(32)     NOT NULL REFERENCES ecommerce.orders(order_id),
    review_score            SMALLINT        CHECK (review_score BETWEEN 1 AND 5),
    review_comment_title    TEXT,
    review_comment_message  TEXT,
    review_creation_date    TIMESTAMP,
    review_answer_timestamp TIMESTAMP
);

-- index to support per-order lookups and dedup ordering
CREATE INDEX IF NOT EXISTS idx_order_reviews_order_id
    ON ecommerce.order_reviews (order_id, review_answer_timestamp DESC);


-- =============================================================================
-- sellers
-- =============================================================================
CREATE TABLE IF NOT EXISTS ecommerce.sellers (
    seller_id               VARCHAR(32)     PRIMARY KEY,
    seller_zip_code_prefix  VARCHAR(8),
    seller_city             VARCHAR(100),
    seller_state            CHAR(2)
);


-- =============================================================================
-- products
-- =============================================================================
CREATE TABLE IF NOT EXISTS ecommerce.products (
    product_id                      VARCHAR(32)     PRIMARY KEY,
    product_category_name           VARCHAR(100),
    product_name_lenght             SMALLINT,
    product_description_lenght      INT,
    product_photos_qty              SMALLINT,
    product_weight_g                INT,
    product_length_cm               SMALLINT,
    product_height_cm               SMALLINT,
    product_width_cm                SMALLINT
);


-- =============================================================================
-- product_category_name_translation
-- =============================================================================
CREATE TABLE IF NOT EXISTS ecommerce.product_category_name_translation (
    product_category_name           VARCHAR(100)    PRIMARY KEY,
    product_category_name_english   VARCHAR(100)
);


-- =============================================================================
-- geolocation
-- This table has ~1 million rows and multiple coords per zip prefix.
-- I found it easiest to load as-is and aggregate on zip when needed.
-- =============================================================================
CREATE TABLE IF NOT EXISTS ecommerce.geolocation (
    geolocation_zip_code_prefix VARCHAR(8),
    geolocation_lat             DOUBLE PRECISION,
    geolocation_lng             DOUBLE PRECISION,
    geolocation_city            VARCHAR(100),
    geolocation_state           CHAR(2)
);


-- =============================================================================
-- COPY commands
-- Replace /path/to/ with the absolute path to your data/raw directory.
-- Run these as a superuser or with appropriate file permissions.
-- Olist CSVs use double-quote quoting and comma delimiters.
-- =============================================================================

-- \COPY ecommerce.customers
--   FROM '/path/to/data/raw/olist_customers_dataset.csv'
--   WITH (FORMAT CSV, HEADER true, QUOTE '"');

-- \COPY ecommerce.sellers
--   FROM '/path/to/data/raw/olist_sellers_dataset.csv'
--   WITH (FORMAT CSV, HEADER true, QUOTE '"');

-- \COPY ecommerce.products
--   FROM '/path/to/data/raw/olist_products_dataset.csv'
--   WITH (FORMAT CSV, HEADER true, QUOTE '"');

-- \COPY ecommerce.product_category_name_translation
--   FROM '/path/to/data/raw/product_category_name_translation.csv'
--   WITH (FORMAT CSV, HEADER true);

-- \COPY ecommerce.orders
--   FROM '/path/to/data/raw/olist_orders_dataset.csv'
--   WITH (FORMAT CSV, HEADER true, QUOTE '"');

-- \COPY ecommerce.order_items
--   FROM '/path/to/data/raw/olist_order_items_dataset.csv'
--   WITH (FORMAT CSV, HEADER true, QUOTE '"');

-- \COPY ecommerce.order_payments
--   FROM '/path/to/data/raw/olist_order_payments_dataset.csv'
--   WITH (FORMAT CSV, HEADER true, QUOTE '"');

-- \COPY ecommerce.order_reviews
--   FROM '/path/to/data/raw/olist_order_reviews_dataset.csv'
--   WITH (FORMAT CSV, HEADER true, QUOTE '"');

-- \COPY ecommerce.geolocation
--   FROM '/path/to/data/raw/olist_geolocation_dataset.csv'
--   WITH (FORMAT CSV, HEADER true, QUOTE '"');


-- =============================================================================
-- validation queries (run after loading to confirm row counts)
-- =============================================================================

SELECT 'customers'     AS table_name, COUNT(*) AS row_count FROM ecommerce.customers
UNION ALL
SELECT 'orders',        COUNT(*) FROM ecommerce.orders
UNION ALL
SELECT 'order_items',   COUNT(*) FROM ecommerce.order_items
UNION ALL
SELECT 'order_payments',COUNT(*) FROM ecommerce.order_payments
UNION ALL
SELECT 'order_reviews', COUNT(*) FROM ecommerce.order_reviews
UNION ALL
SELECT 'sellers',       COUNT(*) FROM ecommerce.sellers
UNION ALL
SELECT 'products',      COUNT(*) FROM ecommerce.products
UNION ALL
SELECT 'geolocation',   COUNT(*) FROM ecommerce.geolocation
ORDER BY table_name;

-- expected approximate counts:
--   customers       99,441
--   geolocation  1,000,163
--   order_items    112,650
--   order_payments 103,886
--   order_reviews  104,719 (may include duplicate review_ids)
--   orders          99,441
--   products        32,951
--   sellers          3,095
