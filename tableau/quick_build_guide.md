# Tableau Quick Build Guide
## E-Commerce Logistics Analytics — Fast Track

**Before opening Tableau, run these two scripts from the project root:**
```
python python/prepare_tableau_data.py
python python/package_twbx.py   ← run this AFTER saving your workbook
```

---

## Step 1 — Prep Data (Python, ~10 seconds)

```bash
python python/prepare_tableau_data.py
```

This creates `data/tableau/` with 6 clean, pre-merged files. Connect only these files in Tableau.

---

## Step 2 — Connect Data in Tableau

Open Tableau Desktop → Connect → Text File → navigate to `data/tableau/`

Connect in this order:
1. `tableau_state_analysis.csv` — rename: **State Analysis**
2. `tableau_monthly_trend.csv` — rename: **Monthly Trend**
3. `tableau_delay_buckets.csv` — rename: **Delay Buckets**
4. `tableau_rfm_segments.csv` — rename: **RFM Segments**
5. `tableau_executive_kpis.csv` — rename: **Executive KPIs**
6. `tableau_payment_summary.csv` — rename: **Payment Summary**

No joins needed. Each file is already at the right grain.

**One-time field fixes (do these right after connecting each file):**
- `order_month` → change to Date
- `Customer State` → Geographic Role → State/Province
- `Monetary Value` → Number (Decimal), currency format
- `on_time_rate_pct`, `avg_review_score` → Number (Decimal)

---

## Step 3 — Dashboard 1: Executive Overview

**Data source for all sheets:** State Analysis + Monthly Trend

---

### Sheet 1A — KPI Banner
*Worksheet name: `KPI Banner`*

- Marks: Text
- Drag to Text: `SUM(total_revenue)` — format as $#,##0
- Open a text box on the dashboard instead if you want all 5 KPIs in one row:
  - Pull KPI values from `Executive KPIs` data source
  - **Easier approach:** just make 1 sheet per KPI, 5 total, using Marks=Text

---

### Sheet 1B — Monthly Orders + On-Time Rate
*Worksheet name: `Monthly Trend`*

- Columns: `order_month` (continuous, Month/Year)
- Rows: `SUM(total_orders)`
- Marks: Line
- Drag `on_time_rate_pct` → Rows → right-click → Dual Axis → Synchronize Axis
- Color orders line steel blue, on-time line green

---

### Sheet 1C — Revenue by State (Bar)
*Worksheet name: `Revenue by State`*

- Columns: `SUM(total_revenue)`
- Rows: `customer_state`
- Marks: Bar, color steel blue
- Sort rows by revenue descending
- Filter: `total_orders >= 200`

---

### Sheet 1D — Delay by State (Map or Bar)
*Worksheet name: `Delay Map`*

**Map version (try first):**
- Double-click `customer_state` — Tableau auto-plots a map
- Drag `avg_delay_days` to Color
- Color: Diverging Red-Green, reversed, center at 0

**If map doesn't work** (Brazilian state codes sometimes don't auto-resolve):
- Columns: `avg_delay_days`, Rows: `customer_state`
- Marks: Bar, color by `avg_delay_days` with same diverging scale

---

### Dashboard 1 Assembly
- New Dashboard → 1400 x 900
- Row 1 (height 100px): KPI cards side by side
- Row 2 left 60%: Monthly Trend | right 40%: Revenue by State
- Row 3 left 55%: Delay Map | right 45%: (optional) Late Rate by State bar from State Analysis
- Title: "Executive Logistics Overview"
- Add subtitle text box: "Olist E-Commerce | 2016–2018 | Delivered Orders Only"

---

## Step 4 — Dashboard 2: Delay & Satisfaction

**Data sources:** Delay Buckets + State Analysis

---

### Sheet 2A — Review Score by Delay Bucket
*Worksheet name: `Score by Bucket`*

- Columns: `bucket_label` (sorted by `sort_order` ascending)
- Rows: `AVG(avg_review_score)`
- Marks: Bar
- Color: manual per bucket label:
  - Early 7+ Days → #2d6a4f | Early 1-6 Days → #74c69d | On Time → #52b788
  - Late 1-3 Days → #f77f00 | Late 4-7 Days → #e63946 | Late 8+ Days → #d62828
- Y-axis: fixed 1.0–5.0
- Add reference line at y = 4.0

**Sorting bucket_label:** Right-click the field → Sort → Manual → drag into early-to-late order.

---

### Sheet 2B — State Scatter: Delay vs Review Score
*Worksheet name: `State Scatter`*

- Columns: `avg_delay_days`, Rows: `avg_review_score`
- Marks: Circle
- Label: `customer_state`
- Size: `total_orders`
- Color: `avg_delay_days` (orange-red scale)
- Add reference lines at x=0 and y=4.0

---

### Dashboard 2 Assembly
- 1400 x 900
- Left 55%: Score by Bucket | Right 45%: State Scatter
- Title: "Delivery Delay and Customer Satisfaction"

---

## Step 5 — Dashboard 3: Customer Segmentation

**Data source:** RFM Segments

---

### Sheet 3A — Customer Count by Segment
*Worksheet name: `Segment Count`*

- Columns: `COUNT(Customer ID)`, Rows: `Customer Segment`
- Marks: Bar, color by `Customer Segment`:
  - Champions → #2d6a4f | Loyal High-Spenders → #52b788
  - Recent Customers → #2196F3 | Mid-Tier → #6c757d
  - At-Risk → #f77f00 | Inactive/Lost → #d62828
- Sort by COUNT descending, show label on bars

---

### Sheet 3B — Revenue by Segment
*Worksheet name: `Segment Revenue`*

- Columns: `SUM(Monetary Value)`, Rows: `Customer Segment`
- Same color scheme as 3A
- Label: format as $#,##0

---

### Sheet 3C — Recency vs Monetary Scatter
*Worksheet name: `Recency Scatter`*

- Columns: `Recency Days`, Rows: `Monetary Value`
- Marks: Circle, Detail: `Customer ID`
- Color: `Customer Segment` (same palette)
- Size: `Frequency`
- Filter out top 1% outliers on Monetary Value (right-click field → Filter → Top → bottom 99%)

**If this is slow:** Right-click on the view → Aggregate Measures. This reduces to segment-level dots.

---

### Dashboard 3 Assembly
- 1400 x 900
- Row 1 left 50%: Segment Count | right 50%: Segment Revenue
- Row 2: Recency Scatter (full width or left 65%)
- Title: "Customer Segmentation and Revenue"

---

## Step 6 — Export & Package

### Save screenshots
Dashboard → Export → Image → save to `screenshots/`:
- `dashboard_01_executive.png`
- `dashboard_02_satisfaction.png`
- `dashboard_03_segmentation.png`

### Create the TWBX file
1. In Tableau: File → Save As → `tableau/ecommerce_logistics.twb` (save as .twb, NOT .twbx)
2. Back in terminal, from project root:
   ```bash
   python python/package_twbx.py
   ```
3. This creates `tableau/ecommerce_logistics.twbx` — the portable file you can share

---

## Color Reference

| Use | Hex |
|---|---|
| Good / On-time / Champions | `#2d6a4f` |
| Warning / At-Risk | `#f77f00` |
| Bad / Late / Lost | `#d62828` |
| Revenue / Monetary | `#2196F3` |
| Neutral / Mid-Tier | `#6c757d` |
