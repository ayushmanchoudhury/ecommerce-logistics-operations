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

## Business Problems

| # | Question | Analysis File |
|---|----------|--------------|
| 1 | Which regions have the worst delivery delays? | `04_delivery_performance.sql` |
| 2 | How strongly are late deliveries tied to lower review scores? | `05_review_satisfaction_analysis.sql` |
| 3 | Which states/cities create the highest logistics burden? | `04_delivery_performance.sql` |
| 4 | Which customer segments drive the most revenue? | `03_rfm_segmentation.sql` |
| 5 | Are high-value customers getting better or worse delivery? | `03_rfm_segmentation.sql` + `04_delivery_performance.sql` |
| 6 | Which payment methods dominate revenue and order volume? | `06_payment_analysis.sql` |
| 7 | What operational recommendations should leadership act on? | See Key Insights below |

---

## Stakeholder Audience

- **Chief Operations Officer** -- delivery delay trends, on-time rate, freight costs
- **Director of Logistics** -- state-level bottlenecks, freight as % of revenue, delay drivers
- **Marketing Analytics Manager** -- customer segments, repeat buyers, revenue by cohort

---

## Dataset Overview

I used the Olist public e-commerce dataset. Olist is a Brazilian marketplace
aggregator. The dataset covers approximately 100,000 orders from 2016 through 2018.

| File | Rows | Description |
|------|------|-------------|
| `olist_customers_dataset.csv` | 99,441 | Customer IDs, zip codes, city, state |
| `olist_orders_dataset.csv` | 99,441 | Order status and all timestamp fields |
| `olist_order_items_dataset.csv` | 112,650 | Line items per order (price, freight, seller) |
| `olist_order_payments_dataset.csv` | 103,886 | Payment rows per order (type, installments, value) |
| `olist_order_reviews_dataset.csv` | 104,719 | Review scores and comment text |
| `olist_sellers_dataset.csv` | 3,095 | Seller location data |
| `olist_products_dataset.csv` | 32,951 | Product metadata and dimensions |
| `olist_geolocation_dataset.csv` | 1,000,163 | Zip code to lat/long mappings |

Key schema note: `customer_id` is order-scoped. A customer who places three orders
gets three different `customer_id` values. The persistent identifier is
`customer_unique_id`, which I used for all customer-level analysis.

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

## SQL Analysis Sections

### 01 - Schema Setup
Creates the `ecommerce` schema with 8 tables. I used realistic data types:
VARCHAR for hash IDs, TIMESTAMP for all date fields, NUMERIC(10,2) for prices,
and CHAR(2) for state codes. Foreign keys are added where orders reference customers,
items reference orders, etc. COPY templates are included as comments.

### 02 - Data Quality Checks
I ran 11 categories of checks before writing any analysis. I found that:
- `order_items` and `order_payments` both have multiple rows per `order_id` (by design)
- Some `review_id` values are duplicated (a known Olist data quirk)
- A subset of delivered orders have no matching review -- these are kept in delivery
  analysis but excluded from review score aggregations
- `customer_id` and `customer_unique_id` are different things (documented in detail
  in `docs/qa_checks.md`)

### 03 - RFM Segmentation
I used `customer_unique_id` to prevent a repeat buyer from appearing as multiple
new customers. Monetary value sums both `price` and `freight_value` from order_items
because that reflects the actual customer spend. NTILE(5) scores are assigned with
recency rewarding recent buyers and frequency/monetary rewarding higher values.
Six segments are assigned based on score combination rules.

### 04 - Delivery Performance
I calculated three date-difference fields per order:
`actual_delivery_days`, `estimated_delivery_days`, and `delay_days`. Positive
`delay_days` means the order arrived later than promised. I then aggregated by
month and customer state to produce the time series the Tableau trend chart uses.

### 05 - Review Satisfaction Analysis
I bucketed `delay_days` into six ranges from "Early 7+ Days" to "Late 8+ Days"
and calculated average review score, 1-star rate, and 5-star rate per bucket.
I also aggregated at the state level to enable the scatter plot view in Tableau.

### 06 - Payment Analysis
I focused on delivered orders to measure completed commerce. Credit card dominates
both order volume and revenue. I tracked both `order_count` (distinct orders using
the type) and `payment_row_count` (total rows, which counts split payments separately).

### 07 - Executive KPIs
I assembled a single-row summary using scalar subqueries. I found this pattern
easier to maintain than a UNION ALL approach because each metric is independently
editable without touching the others.

---

## Excel Workbook

`excel/ecommerce_logistics_analysis.xlsx` (build manually from the guide)

| Sheet | Purpose |
|-------|---------|
| Executive Summary | KPI cards pulled from `executive_kpis.csv` |
| RFM Segments | Segment distribution and revenue breakdown |
| Delivery Performance | Monthly trend and state-level delay pivot |
| Review Delay Analysis | Delay bucket impact on review scores |
| Regional Logistics | State-level freight burden and on-time rates |
| Payment Summary | Payment method revenue and installment breakdown |
| Formula Examples | Live formula reference sheet |

Build instructions are in `excel/excel_workbook_build_guide.md`.

---

## Tableau Dashboards

| Dashboard | Purpose | Data Sources |
|-----------|---------|-------------|
| Executive Logistics Overview | Revenue, orders, freight, on-time rate | Delivery Performance, Executive KPIs |
| Delivery Delay & Customer Satisfaction | Delay buckets vs. review scores | Review Delay Analysis |
| Customer Segmentation & Revenue | RFM segment revenue and recency | RFM Segments |

![Executive Logistics Overview](screenshots/dashboard_executive_overview.png)

Build instructions including worksheet-by-worksheet steps, calculated fields,
color palette, and a screenshot checklist are in `tableau/tableau_build_guide.md`.

---

## Data Quality Checks

See `docs/qa_checks.md` for detailed documentation. Summary of key findings:

- I decided to filter all analysis to `order_status = 'delivered'` for delivery
  and payment analysis. Cancelled/unavailable orders would distort delay metrics.
- I found that ~3% of delivered orders have no matching review. These are excluded
  from review score averages but kept in delivery counts.
- I handled multi-item orders by aggregating `order_items` to order level before
  joining to `orders`. This prevents double-counting in revenue and freight sums.
- Missing `order_delivered_customer_date` values in delivered status orders are
  excluded from delay calculations rather than imputed.

---

## Key Insights

**Delivery & Logistics**
- States in the North and Northeast of Brazil (AM, RR, AP, PA) consistently show
  the highest average delivery delays -- often 10-15 days longer than SP.
- Sao Paulo (SP) generates the most total orders and revenue but has near-average
  on-time performance because of logistics infrastructure density.
- Freight as a percentage of order value is highest for low-value orders in remote
  states -- a structural logistics cost problem, not a pricing problem.

**Review Scores & Delay**
- There is a clear negative relationship: on-time or early deliveries average
  4.2-4.5 stars. Orders late by 8+ days average closer to 2.5-3.0 stars.
- 1-star reviews spike sharply when delay exceeds 7 days -- the 8+ days bucket
  has roughly 3-4x the 1-star rate of the on-time bucket.

**Customer Segments**
- Champions and Loyal High-Spenders make up a small fraction of the customer base
  but account for a disproportionate share of total revenue.
- Most customers in the dataset are one-time buyers -- the repeat customer rate is low.
  This is typical for a marketplace where customers buy once from a category and don't return.

**Payment Behavior**
- Credit card is the dominant payment method by both volume and revenue.
- A significant portion of credit card orders use installment payments (3-6 installments),
  which reflects the Brazilian consumer credit culture (parcelamento).

---

## Business Recommendations

1. **Prioritize logistics partnerships in North/Northeast states.** The delay problem
   in AM, RR, and AP is not solvable by internal scheduling alone -- it requires
   last-mile carrier partnerships or regional warehouse investment.

2. **Set a late delivery alert at 7 days.** The review score cliff at 8+ days suggests
   that proactively communicating at day 5-6 (before it becomes a 8+ day delay)
   could rescue customer sentiment before a 1-star review is submitted.

3. **Protect Champion and Loyal High-Spender delivery SLAs.** High-value customers
   should be routed through the fastest available carrier regardless of freight cost.
   Losing a Champion to a poor delivery experience is more expensive than the freight upgrade.

4. **Investigate repeat purchase drivers.** The low overall repeat rate suggests
   either a category mix problem (one-time purchase categories dominate) or a
   retention gap. RFM data can seed a win-back campaign targeting At-Risk Customers.

5. **Review freight pricing on low-AOV orders to remote states.** Freight as a
   percentage of revenue is unsustainable for small orders shipped long distances.
   Minimum order thresholds or regional freight surcharges may be needed.

---

## Project Structure

```
ecommerce-logistics-operations/
├── data/
│   ├── raw/                    # original Olist CSVs (do not modify)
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
│   ├── excel_workbook_build_guide.md
│   └── ecommerce_logistics_analysis.xlsx   # built manually
├── tableau/
│   └── tableau_build_guide.md
├── docs/
│   └── qa_checks.md
├── screenshots/                # Tableau dashboard exports go here
├── presentation/               # optional slide deck
├── resume_bullets.md
└── README.md
```

---

## How to Reproduce

### Prerequisites
- PostgreSQL 13 or later
- psql command-line client
- Excel (Microsoft 365 or Excel 2019+)
- Tableau Desktop (any recent version)

### Step 1: Database setup
```bash
# create database
createdb ecommerce_olist

# connect and run schema setup
psql -d ecommerce_olist -f sql/01_schema_setup.sql
```

### Step 2: Load the data
Edit the COPY commands in `01_schema_setup.sql` to use the absolute path to `data/raw/`.
Then run them inside psql:
```sql
\i sql/01_schema_setup.sql
```
Or run each COPY command individually as shown in the file.

### Step 3: Run data quality checks
```bash
psql -d ecommerce_olist -f sql/02_data_quality_checks.sql
```
Review the output and compare against expected values in `docs/qa_checks.md`.

### Step 4: Run analysis queries and export CSVs
```bash
psql -d ecommerce_olist
```
Then inside psql, for each analysis file:
```sql
\copy (SELECT ... FROM ...) TO 'data/processed/filename.csv' WITH (FORMAT CSV, HEADER true);
```
See the exact export commands in the "Terminal Commands" section at the bottom of this README.

### Step 5: Build the Excel workbook
Follow `excel/excel_workbook_build_guide.md` sheet by sheet.

### Step 6: Build Tableau dashboards
Follow `tableau/tableau_build_guide.md` worksheet by worksheet.

### Step 7: Export screenshots
Export each dashboard as PNG at 1400x900 to `screenshots/`.

---

## Screenshot Placeholders

```
screenshots/
├── dashboard_01_executive.png          # Dashboard 1: Executive Overview
├── dashboard_02_satisfaction.png       # Dashboard 2: Delay & Satisfaction
├── dashboard_03_segmentation.png       # Dashboard 3: Customer Segmentation
├── excel_executive_summary.png         # Excel Sheet 1
├── excel_rfm_pivot.png                 # Excel RFM pivot table
└── excel_delivery_chart.png            # Excel delivery trend chart
```

---

## Exact Terminal Commands

### Run SQL files in order
```bash
psql -d ecommerce_olist -f sql/01_schema_setup.sql
psql -d ecommerce_olist -f sql/02_data_quality_checks.sql
psql -d ecommerce_olist -f sql/03_rfm_segmentation.sql
psql -d ecommerce_olist -f sql/04_delivery_performance.sql
psql -d ecommerce_olist -f sql/05_review_satisfaction_analysis.sql
psql -d ecommerce_olist -f sql/06_payment_analysis.sql
psql -d ecommerce_olist -f sql/07_executive_kpis.sql
```

### Export processed CSVs (run these inside psql)
```sql
-- connect first
\c ecommerce_olist
SET search_path TO ecommerce;

-- RFM segments
\copy (
  WITH order_revenue AS (
    SELECT order_id, SUM(price) AS order_product_revenue,
           SUM(freight_value) AS order_freight_revenue,
           SUM(price + freight_value) AS order_total_value
    FROM ecommerce.order_items GROUP BY order_id
  ),
  -- ... (paste full query from 03_rfm_segmentation.sql)
) TO 'data/processed/rfm_segments.csv' WITH (FORMAT CSV, HEADER true);

-- delivery performance
-- paste the final SELECT from 04_delivery_performance.sql into a \copy block

-- review delay analysis
-- paste the final SELECT from 05_review_satisfaction_analysis.sql

-- payment summary
-- paste the final SELECT from 06_payment_analysis.sql

-- executive kpis
-- paste the final SELECT from 07_executive_kpis.sql
```

---

## Interview Talking Points

**On the technical approach:**
"I decided to keep this entirely in SQL, Excel, and Tableau because those are the
tools a typical analytics team uses day-to-day. I wanted to show that you don't
need Python to answer real business questions about logistics and customer behavior."

**On the schema design:**
"I found that Olist has a non-obvious `customer_id` vs `customer_unique_id` distinction.
A customer who places multiple orders gets a different `customer_id` each time.
If I had used `customer_id` for RFM, every customer would look like a first-time buyer.
Catching that kind of data quality issue before analysis is the whole point of running
the DQ checks first."

**On the RFM segmentation:**
"I used NTILE(5) for the scoring and wrote explicit rules for each segment bucket
rather than using a formula like R*100 + F*10 + M, because the combination rules give
more meaningful labels for business stakeholders. Champions are high on all three.
At-Risk customers were frequent buyers who haven't purchased recently."

**On the delivery delay analysis:**
"The insight I found most actionable was the 8+ day delay cliff in review scores.
The average score drops sharply past that threshold, which suggests a communication
intervention at day 5 or 6 could prevent the worst outcomes -- before the customer
has already written the 1-star review."

**On stakeholder communication:**
"I built three separate Tableau dashboards because the COO, Logistics Director, and
Marketing Manager each need a different view of the same data. The Executive Overview
is the 60-second version. The Delay & Satisfaction dashboard is for the logistics
team that wants to understand root causes. The Segmentation dashboard is for the
marketing team planning retention campaigns."
