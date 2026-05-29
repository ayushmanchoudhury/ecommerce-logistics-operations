# Data Quality Checks Documentation
## E-Commerce Logistics & Customer Analytics

This document explains the data quality assumptions I made before writing
any analysis queries, and why I made them. It also covers known limitations.

---

## Row Count Expectations

I found these row counts from the raw CSVs. The DuckDB-generated CSVs confirmed
the delivered-order subset. The database COPY should match the raw CSV counts.

| Table | Raw CSV Rows | Notes |
|-------|-------------|-------|
| customers | 99,441 | One row per `customer_id` |
| orders | 99,441 | One row per `order_id` |
| order_items | 112,650 | Multiple rows per order (one per line item) |
| order_payments | 103,886 | Multiple rows per order (split payments allowed) |
| order_reviews | 99,224 | DuckDB read count; raw file header quotes vary. Duplicate `review_id` values present. |
| sellers | 3,095 | One row per `seller_id` |
| products | 32,951 | One row per `product_id` |
| geolocation | 1,000,163 | Multiple lat/lng per zip prefix -- not deduplicated |

**Processed CSV row counts (from `scripts/generate_csvs.py`):**

| Processed File | Rows | What Each Row Represents |
|----------------|------|--------------------------|
| rfm_segments.csv | 93,358 | One per unique customer (delivered orders only) |
| delivery_performance.csv | 556 | One per month × state combination |
| review_delay_buckets.csv | 6 | One per delay severity bucket |
| review_delay_states.csv | 27 | One per Brazilian state |
| payment_summary.csv | 4 | One per payment type (credit_card, boleto, voucher, debit_card) |
| executive_kpis.csv | 1 | Single-row KPI summary |

**Key actual figures:**
- Total delivered orders: **96,470**
- Total revenue (price + freight): **R$ 15,418,394.83**
- On-time delivery rate: **93.23%**
- Avg review score: **4.156 / 5.0**
- Top revenue state: **SP** (São Paulo)
- Worst delay state (highest avg delay): **AP** (Amapá)

If loaded counts differ significantly from these, check:
1. COPY command used the correct delimiter and HEADER option
2. File was not truncated on download
3. No encoding issues with special characters in city names

---

## Primary Key Assumptions

| Table | Primary Key | Notes |
|-------|-------------|-------|
| customers | `customer_id` | Unique. Does NOT represent a unique person. |
| orders | `order_id` | Unique. |
| order_items | `(order_id, order_item_id)` | Composite. Multiple items per order expected. |
| order_payments | `(order_id, payment_sequential)` | Composite. Split payments give multiple rows. |
| order_reviews | `review_row_id` (SERIAL surrogate) | `review_id` is NOT the PK — Olist has duplicate review_ids. Surrogate added in `01_schema_setup.sql`. |
| sellers | `seller_id` | Unique. |
| products | `product_id` | Unique. |
| geolocation | None | No natural key -- multiple coords per zip prefix. |

---

## Why customer_unique_id Is Used for RFM

This was the most important data modeling decision in the project.

In the Olist dataset, each time a customer places an order, they are assigned
a new `customer_id`. The same person making three purchases will have three
different `customer_id` values in the customers table.

The `customer_unique_id` field is the persistent identifier for the actual person.

If I had used `customer_id` for RFM:
- Every customer would appear as a first-time buyer
- Frequency would always be 1 for everyone
- The "Loyal High-Spenders" and "Champions" segments would be empty or meaningless
- Repeat purchase rate would appear to be 0%

I used `customer_unique_id` by joining through the customers table:
```
orders.customer_id -> customers.customer_id -> customers.customer_unique_id
```

Then I grouped at the `customer_unique_id` level to count orders correctly.

---

## Why Delivered Orders Are Filtered for Logistics Analysis

I filtered to `order_status = 'delivered'` for delivery performance, review analysis,
and payment analysis. I decided this for three reasons:

1. **Date completeness.** Non-delivered orders often have NULL values in
   `order_delivered_customer_date`, which would break delay calculations.

2. **Business meaning.** Delay days only make sense for orders that actually completed
   the delivery process. A cancelled order never had a delivery -- including it in delay
   averages would distort the metric.

3. **Revenue completeness.** Cancelled or unavailable orders may have partial or
   reversed payment records. I wanted payment analysis to reflect completed commerce.

Orders with statuses like `shipped`, `processing`, `invoiced`, `in_transit`, and
`approved` were excluded. Their share of total orders is visible in the DQ checks output.

---

## How Missing Delivery Dates Are Handled

I found two types of missing delivery dates:
- Orders with `order_status = 'delivered'` but NULL `order_delivered_customer_date`
  (a data quality issue -- a small number of orders)
- Orders with non-delivered statuses (expected to have no delivery date)

For both cases, I used `WHERE order_delivered_customer_date IS NOT NULL` in
analysis queries. This excludes them from delay and delivery day calculations
rather than imputing a value I couldn't reliably estimate.

The DQ checks file shows the count of these cases by order status so the scale
of the exclusion is visible.

---

## How Multi-Item Orders Are Handled

`order_items` has one row per product per order. An order with 3 products
has 3 rows in order_items, all sharing the same `order_id`.

If I joined orders directly to order_items without pre-aggregating, I would:
- Count the order 3 times in order counts
- Triple-count freight and revenue

My fix was to always aggregate order_items to the order level first in a CTE:
```sql
WITH order_revenue AS (
    SELECT order_id, SUM(price + freight_value) AS total_value
    FROM order_items
    GROUP BY order_id
)
```
Then join this aggregated result to the orders table. I used this pattern in
RFM (03), delivery performance (04), and executive KPIs (07).

---

## How Freight and Revenue Are Calculated

**Revenue** = `SUM(price)` from `order_items`
This is the product revenue only.

**Freight** = `SUM(freight_value)` from `order_items`
This is the shipping cost charged to the customer, split across items when
an order has multiple products.

**Total Order Value** = `SUM(price + freight_value)` from `order_items`
This is what the customer actually paid.

I used **Total Order Value** for RFM monetary calculation because it represents
the true customer spend. Using only product price would understate what
high-freight-cost customers (typically in remote states) actually paid.

I did NOT use `order_payments.payment_value` for revenue in most analyses because:
- Payments can include vouchers that reduce the final paid amount
- The payment value reflects what was charged, which may differ from item prices
  due to discounts not captured in the items table
- For logistics analysis, the item-level cost breakdown is more useful

---

## How Duplicate and Multiple Reviews Are Handled

The Olist `order_reviews` CSV contains two distinct problems:

**Problem 1 — duplicate `review_id` values.**
The same `review_id` hash appears more than once in the raw file. This is a
known quirk of the public dataset. The schema was updated to use a surrogate
`review_row_id SERIAL PRIMARY KEY` so COPY loads without a unique-constraint
violation. `review_id` is kept as a plain indexed column.

**Problem 2 — multiple review rows per `order_id`.**
Some orders have two or more rows in the reviews table. If we join naively with
`LEFT JOIN order_reviews ON order_id`, an order with 3 review rows produces 3
output rows. This inflates `COUNT(*)` (which counts review rows, not orders)
and skews `AVG(review_score)` toward orders that happen to have more rows.

**Fix used in `05_review_satisfaction_analysis.sql`:**
```sql
WITH deduped_reviews AS (
    SELECT DISTINCT ON (order_id)
        order_id,
        review_score
    FROM order_reviews
    WHERE review_score IS NOT NULL
    ORDER BY order_id, review_answer_timestamp DESC
)
```
`DISTINCT ON (order_id)` keeps exactly one row per order — the one with the
latest `review_answer_timestamp`. The resulting table is then LEFT-joined to
orders so that orders with no review record are still included in delivery
counts but excluded from score averages (their `review_score` is NULL, and
`AVG()` ignores NULLs).

**Actual numbers from the DuckDB-generated CSVs:**
- 96,470 delivered orders used for delay analysis
- Review buckets cover 96,470 orders total across 6 delay buckets
- ~3-5% of delivered orders have no matching review row (kept in delay counts,
  excluded from score averages)

## How Review Scores Are Joined

```sql
LEFT JOIN deduped_reviews dr ON o.order_id = dr.order_id
```

I used LEFT JOIN (not INNER JOIN) so that delivered orders with no review still
appear in delay counts. INNER JOIN would silently drop review-less orders from
`order_count`, making the delay bucket totals inconsistent with the order-level
delivery metrics.

Orders with no review are:
- Counted in `order_count` (delay bucket totals)
- Excluded from `avg_review_score`, `pct_1_star`, `pct_5_star` (AVG/SUM ignore NULLs)

---

## Known Limitations

1. **Geolocation is approximate.** The geolocation table maps zip prefixes to
   coordinates, not exact addresses. I used it for reference but not in core
   analysis. City name matching between tables is unreliable (capitalization and
   accent inconsistencies in the raw data).

2. **The dataset ends in 2018.** Trends I identify may not reflect current Olist
   operations. This is a historical analysis, not a real-time monitoring tool.

3. **Seller vs. customer state.** I analyzed delays by customer state (where the
   order was delivered to) rather than seller state (where it shipped from).
   This answers the question "where do customers experience delays?" but not
   "which sellers are causing delays?" A seller-side analysis would require
   joining order_items to sellers and is worth doing as a follow-on.

4. **No product category in RFM.** I segmented customers by spend behavior but
   not by product category. Champions in electronics behave differently from
   Champions in health/beauty. Category-level segmentation would require
   joining to products, which adds complexity beyond this analysis scope.

5. **Review duplicate handling.** Duplicate `review_id` values in the Olist raw
   data are handled by the surrogate key in `01_schema_setup.sql` (all rows load
   without constraint errors). Per-order deduplication is done at query time in
   `05_review_satisfaction_analysis.sql` using `DISTINCT ON (order_id)` ordered
   by `review_answer_timestamp DESC` — the most recent review per order wins.

6. **Payment value vs. item revenue mismatch.** In some orders, the sum of
   payment values does not exactly equal the sum of item prices + freight.
   This is likely due to vouchers or rounding. I used item-level revenue for
   consistency and noted this in the payment analysis query.
