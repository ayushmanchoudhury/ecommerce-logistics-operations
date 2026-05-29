# E-Commerce Logistics & Customer Analytics

**Tools:** SQL (PostgreSQL) · Excel · Tableau  
**Dataset:** Olist Brazilian E-Commerce (public Kaggle dataset)  
**Scope:** ~99,000 orders · 2016-2018 · 27 Brazilian states

---

## Summary

End-to-end analysis of ~99K orders from Olist, a Brazilian e-commerce marketplace.
Covers delivery performance by region, how late deliveries affect review scores,
customer value segmentation via RFM, and payment behavior. Output: SQL-generated
CSVs, a structured Excel workbook, and three Tableau dashboards built for a COO,
Director of Logistics, and Marketing Analytics Manager.

---

## Tableau Dashboard

![Executive Logistics Overview](screenshots/dashboard_executive_overview.png)

| Dashboard | Purpose | Data Sources |
|-----------|---------|-------------|
| Executive Logistics Overview | Revenue, orders, freight, on-time rate | Delivery Performance, Executive KPIs |
| Delivery Delay & Customer Satisfaction | Delay buckets vs. review scores | Review Delay Analysis |
| Customer Segmentation & Revenue | RFM segment revenue and recency | RFM Segments |

---

## Key Findings

**Delivery & Logistics**
- AL, MA, and SE (Northeast) have the highest late delivery rates: 21%, 17%, and 15%
  respectively, and the lowest average review scores in the dataset (3.8-3.9 stars).
- SP has the highest order volume by far (~40K orders) and a 4.5% late rate -- better
  than the national average. High volume does not mean worse performance here.
- North states like AM and RO have late rates under 3%, but set very conservative
  estimated delivery windows -- they arrive early relative to the estimate, but the
  estimates appear significantly padded.

**Review Scores & Delay**
- There is a consistent negative relationship between delay and review score:
  early/on-time deliveries average 4.0-4.3 stars; orders late by 4-7 days drop to
  2.1 stars; orders late 8+ days average 1.7 stars.
- The 1-star rate for 8+ day late orders is 70%, compared to 9% for on-time orders --
  roughly an 8x difference.
- The steepest drop in review score occurs between the 1-3 day late bucket (3.3 stars)
  and the 4-7 day late bucket (2.1 stars). Late deliveries do not have a gradual effect;
  they fall off a cliff around day 4.

**Customer Segments**
- 97% of customers in the dataset are one-time buyers (3% repeat rate from executive KPIs).
  This is typical for a generalist marketplace where customers often buy once from a
  category and don't return.
- Champions (5.1K customers, ~5.5% of base) and Loyal High-Spenders (17.7K, ~19%)
  represent the top two tiers by recency and monetary value combined.

**Payment Behavior**
- Credit card accounts for 78.5% of total revenue and 75% of order volume.
- Average installment count for credit card orders is 3.5, reflecting common use of
  parcelamento (installment payment culture) in Brazil.

---

## Business Recommendations

1. **Focus delivery SLA improvement on AL, MA, SE.** These three states have the
   highest late rates (15-21%) and lowest review scores. Unlike the remote North
   states where estimates are padded, these are cases where deliveries actually arrive
   after the promised date at high frequency.

2. **Trigger a proactive communication at day 3 of delay.** The review score cliff
   starts between day 3 and day 4 late -- not at day 7. A status update or apology
   message before day 4 could mitigate the worst review outcomes.

3. **Protect Champion and Loyal High-Spender delivery SLAs.** High-value customers
   should be routed through the fastest available carrier. Losing a Champion to a
   poor delivery experience costs more than the freight upgrade.

4. **Investigate repeat purchase rate.** A 3% repeat customer rate indicates either
   category mix (one-time purchase categories dominate the catalog) or a retention
   gap. RFM At-Risk segment (24.9K customers) is a reasonable starting point for
   a win-back campaign.

---

## Business Problems Addressed

| # | Question | SQL File |
|---|----------|---------|
| 1 | Which regions have the worst delivery delays? | `04_delivery_performance.sql` |
| 2 | How strongly are late deliveries tied to lower review scores? | `05_review_satisfaction_analysis.sql` |
| 3 | Which states create the highest logistics burden? | `04_delivery_performance.sql` |
| 4 | Which customer segments drive the most revenue? | `03_rfm_segmentation.sql` |
| 5 | Which payment methods dominate revenue and order volume? | `06_payment_analysis.sql` |
| 6 | What operational recommendations should leadership act on? | See Key Findings above |

---

## Stakeholder Audience

- **Chief Operations Officer** -- delivery delay trends, on-time rate, freight costs
- **Director of Logistics** -- state-level bottlenecks, freight as % of revenue
- **Marketing Analytics Manager** -- customer segments, repeat buyers, revenue by cohort

---

## Dataset Overview

Olist is a Brazilian marketplace aggregator. The dataset covers ~100K orders from
2016 through 2018.

| File | Rows | Description |
|------|------|-------------|
| `olist_customers_dataset.csv` | 99,441 | Customer IDs, zip codes, city, state |
| `olist_orders_dataset.csv` | 99,441 | Order status and all timestamp fields |
| `olist_order_items_dataset.csv` | 112,650 | Line items per order (price, freight, seller) |
| `olist_order_payments_dataset.csv` | 103,886 | Payment rows per order |
| `olist_order_reviews_dataset.csv` | 104,719 | Review scores and comment text |
| `olist_sellers_dataset.csv` | 3,095 | Seller location data |
| `olist_products_dataset.csv` | 32,951 | Product metadata and dimensions |
| `olist_geolocation_dataset.csv` | 1,000,163 | Zip code to lat/long mappings |

Key schema note: `customer_id` is order-scoped. A customer who places three orders
gets three different `customer_id` values. The persistent identifier is
`customer_unique_id`, which is used for all customer-level analysis.

---

## Tools Used

### SQL (PostgreSQL)
All data modeling, transformation, and aggregation. PostgreSQL handles window functions
like `NTILE()` cleanly and supports CTEs well, which keeps the queries readable.

### Excel
Self-contained workbook stakeholders can use without Tableau. PivotTables,
SUMIFS/COUNTIFS/XLOOKUP, and conditional formatting for non-technical audiences.

### Tableau
Three dashboards covering executive KPIs, delivery delay vs. satisfaction, and
customer segmentation. Geographic views and segment coloring are where Tableau
earns its place over static charts.

### No Python
SQL handles the transformation, Excel handles stakeholder self-service, Tableau
handles visual communication. Python would not have added anything to this
specific problem set and would have buried the SQL/Excel work that operations
and analytics roles care about.

---

## Technical Workflow

```
data/raw/ (8 Olist CSVs)
    |
    v
01_schema_setup.sql         -- create tables, load CSVs via COPY
    |
    v
02_data_quality_checks.sql  -- audit rows, duplicates, missing dates, known quirks
    |
    v
03_rfm_segmentation.sql     --> data/processed/rfm_segments.csv
04_delivery_performance.sql --> data/processed/delivery_performance.csv
05_review_satisfaction.sql  --> data/processed/review_delay_buckets.csv
                               data/processed/review_delay_states.csv
06_payment_analysis.sql     --> data/processed/payment_summary.csv
07_executive_kpis.sql       --> data/processed/executive_kpis.csv
    |
    v
Excel workbook              -- PivotTables + formulas on processed CSVs
    |
    v
Tableau dashboards          -- connected to processed CSVs
```

---

## SQL Analysis

### 01 - Schema Setup
Creates the `ecommerce` schema with 8 tables. VARCHAR for hash IDs, TIMESTAMP for
all date fields, NUMERIC(10,2) for prices, CHAR(2) for state codes. Foreign keys
added where orders reference customers, items reference orders, etc.

### 02 - Data Quality Checks
11 categories of checks before writing any analysis:
- `order_items` and `order_payments` both have multiple rows per `order_id` (by design)
- Some `review_id` values are duplicated (a known Olist data quirk)
- A subset of delivered orders have no matching review -- kept in delivery analysis
  but excluded from review score aggregations
- `customer_id` and `customer_unique_id` are different things

### 03 - RFM Segmentation
Uses `customer_unique_id` to prevent a repeat buyer from appearing as multiple new
customers. Monetary value sums both `price` and `freight_value` because that reflects
actual customer spend. NTILE(5) scores are assigned, and six segments are derived
from score combination rules.

### 04 - Delivery Performance
Three date-difference fields per order: `actual_delivery_days`,
`estimated_delivery_days`, and `delay_days`. Positive `delay_days` means the order
arrived later than promised. Aggregated by month and customer state.

### 05 - Review Satisfaction Analysis
`delay_days` bucketed into six ranges from "Early 7+ Days" to "Late 8+ Days".
Calculates average review score, 1-star rate, and 5-star rate per bucket.
Also aggregates at the state level.

### 06 - Payment Analysis
Focused on delivered orders. Tracks both `order_count` (distinct orders) and
`payment_row_count` (total rows, which counts split payments separately).

### 07 - Executive KPIs
Single-row summary using scalar subqueries. Each metric is independently editable
without touching the others.

---

## Excel Workbook

`excel/ecommerce_logistics_analysis.xlsx`

| Sheet | Purpose |
|-------|---------|
| Executive Summary | KPI cards pulled from `executive_kpis.csv` |
| RFM Segments | Segment distribution and revenue breakdown |
| Delivery Performance | Monthly trend and state-level delay pivot |
| Review Delay Analysis | Delay bucket impact on review scores |
| Regional Logistics | State-level freight burden and on-time rates |
| Payment Summary | Payment method revenue and installment breakdown |
| Formula Examples | Live formula reference sheet |

---

## Data Quality Notes

- All analysis filtered to `order_status = 'delivered'`. Cancelled/unavailable orders
  would distort delay metrics.
- ~3% of delivered orders have no matching review. Excluded from review score averages,
  kept in delivery counts.
- Multi-item orders: `order_items` aggregated to order level before joining to `orders`
  to prevent double-counting revenue and freight.
- Missing `order_delivered_customer_date` in delivered orders excluded from delay
  calculations rather than imputed.

---

## Interview Talking Points

**On the technical approach:**
"I kept this entirely in SQL, Excel, and Tableau to show that you don't need Python
to answer real business questions. SQL handles the transformation, Excel handles
stakeholder self-service, Tableau handles visual communication."

**On the schema design:**
"Olist has a non-obvious `customer_id` vs `customer_unique_id` distinction. A customer
who places multiple orders gets a different `customer_id` each time. If I had used
`customer_id` for RFM, every customer would look like a first-time buyer. Running DQ
checks before analysis caught that."

**On the RFM segmentation:**
"NTILE(5) for the scoring, with explicit rules for each segment rather than a composite
score formula, because the combination rules give more meaningful labels for business
stakeholders."

**On the delivery delay finding:**
"The data shows the steepest drop in review score happens between 1-3 days late and
4-7 days late -- the average score goes from 3.3 to 2.1 stars there. The 8+ day bucket
averages 1.7 stars with a 70% 1-star rate. The practical recommendation is a proactive
communication at day 3, not day 7."

**On regional performance:**
"AL, MA, and SE have the highest late delivery rates -- 15-21% -- and the worst review
scores. States like AM and RO in the North actually have late rates under 3% because
the estimated delivery windows are set conservatively. So the logistics problem is
concentrated in the Northeast, not the North."

---

## Project Structure

```
ecommerce-logistics-operations/
├── data/
│   ├── raw/                    # original Olist CSVs (not tracked -- download from Kaggle)
│   └── processed/              # SQL-exported CSVs for Excel and Tableau
├── sql/
│   ├── 01_schema_setup.sql
│   ├── 02_data_quality_checks.sql
│   ├── 03_rfm_segmentation.sql
│   ├── 04_delivery_performance.sql
│   ├── 05_review_satisfaction_analysis.sql
│   ├── 06_payment_analysis.sql
│   └── 07_executive_kpis.sql
├── excel/
│   └── ecommerce_logistics_analysis.xlsx
├── tableau/
│   └── ecommerce_logistics.twbx
├── docs/
│   └── qa_checks.md
├── screenshots/
│   └── dashboard_executive_overview.png
└── README.md
```

---

## How to Reproduce

### Prerequisites
- PostgreSQL 13+, psql, Excel, Tableau Desktop

### Steps
```bash
# 1. create and load the database
createdb ecommerce_olist
psql -d ecommerce_olist -f sql/01_schema_setup.sql
# edit COPY paths to point at data/raw/ before running

# 2. run quality checks
psql -d ecommerce_olist -f sql/02_data_quality_checks.sql

# 3. run analysis scripts
psql -d ecommerce_olist -f sql/03_rfm_segmentation.sql
psql -d ecommerce_olist -f sql/04_delivery_performance.sql
psql -d ecommerce_olist -f sql/05_review_satisfaction_analysis.sql
psql -d ecommerce_olist -f sql/06_payment_analysis.sql
psql -d ecommerce_olist -f sql/07_executive_kpis.sql
```

Export each analysis to `data/processed/` using `\copy` in psql (see the `\copy`
blocks at the bottom of each SQL file). Then open the Excel workbook and connect
Tableau to the processed CSVs.

Raw CSVs are not tracked in this repo (too large). Download from
[Kaggle -- Olist Brazilian E-Commerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).
