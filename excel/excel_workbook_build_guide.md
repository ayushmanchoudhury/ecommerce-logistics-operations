# Excel Workbook Build Guide
## E-Commerce Logistics & Customer Analytics
### File: `excel/ecommerce_logistics_analysis.xlsx`

I built this guide to walk through each sheet manually -- no Python or openpyxl needed.
You load the processed CSVs as separate Excel tables and build each sheet from there.

---

## Setup: Loading the Processed CSVs

Before building any sheet, import each processed CSV as a named Table in Excel.

**Steps for each CSV:**
1. Open Excel → Data → Get Data → From Text/CSV
2. Select the file from `data/processed/`
3. Click Load → Load To → Table
4. Name the table in the Table Design tab (e.g., `tbl_rfm`, `tbl_delivery`, etc.)

| Table Name         | Source File                              |
|--------------------|------------------------------------------|
| `tbl_rfm`          | `data/processed/rfm_segments.csv`        |
| `tbl_delivery`     | `data/processed/delivery_performance.csv`|
| `tbl_reviews`      | `data/processed/review_delay_analysis.csv`|
| `tbl_payments`     | `data/processed/payment_summary.csv`     |
| `tbl_kpis`         | `data/processed/executive_kpis.csv`      |

---

## Sheet 1: Executive Summary

**Source:** `tbl_kpis` + manual KPI cards

**Purpose:** Give leadership a one-glance view of performance.

### Layout
Place KPI cards in rows 2-10, columns B-D. Each card has:
- B: metric name (bold, right-aligned)
- C: value pulled from `tbl_kpis`
- D: unit label (%, days, $, etc.)

### KPI Values to Pull
Use structured table references like `=tbl_kpis[total_revenue]` for single-row tables.

| Cell | Metric | Formula |
|------|--------|---------|
| C3 | Total Revenue | `=tbl_kpis[total_revenue]` |
| C4 | Delivered Orders | `=tbl_kpis[total_delivered_orders]` |
| C5 | Unique Customers | `=tbl_kpis[unique_customers]` |
| C6 | On-Time Delivery Rate | `=tbl_kpis[on_time_rate_pct]&"%"` |
| C7 | Avg Review Score | `=tbl_kpis[avg_review_score]` |
| C8 | Avg Delivery Days | `=tbl_kpis[avg_delivery_days]` |
| C9 | Late Orders | `=tbl_kpis[late_orders]` |
| C10 | Repeat Customer Rate | `=tbl_kpis[repeat_customer_rate_pct]&"%"` |
| C11 | Top Revenue State | `=tbl_kpis[top_revenue_state]` |
| C12 | Worst Delay State | `=tbl_kpis[worst_delay_state]` |
| C13 | Most Common Payment | `=tbl_kpis[most_common_payment_type]` |

### Conditional Formatting
- C6 (on-time rate): 3-color scale -- red for <85%, yellow for 85-93%, green for 93%+
- C7 (review score): red below 3.5, yellow 3.5-4.2, green above 4.2
- C9 (late orders): red fill if above 10,000

### Chart: Sparkline trend (optional)
- Insert a sparkline in column E next to on-time rate referencing `tbl_delivery[on_time_rate_pct]`
  to show whether performance is improving month over month.

---

## Sheet 2: RFM Segments

**Source:** `tbl_rfm`

**Purpose:** Show customer distribution by value segment.

### Recommended Columns to Show
`customer_unique_id`, `recency_days`, `frequency`, `monetary_value`,
`r_score`, `f_score`, `m_score`, `rfm_total`, `customer_segment`

### Pivot Table 1: Segment Summary
1. Insert → PivotTable → use `tbl_rfm` as source
2. Rows: `customer_segment`
3. Values:
   - Count of `customer_unique_id` (rename: "Customers")
   - Average of `monetary_value` (rename: "Avg Spend", number format $#,##0.00)
   - Average of `recency_days` (rename: "Avg Recency Days")
   - Average of `frequency` (rename: "Avg Orders")
   - Sum of `monetary_value` (rename: "Total Revenue", format $#,##0)
4. Sort by "Total Revenue" descending

### Chart 1: Customer Count by Segment (from Pivot Table 1)
- Type: Clustered Bar
- X-axis: segment names
- Values: customer count
- Color code bars:
  - Champions: dark green (#1a7340)
  - Loyal High-Spenders: medium green (#52b788)
  - Recent Customers: blue (#2196F3)
  - Mid-Tier Customers: gray (#9E9E9E)
  - At-Risk Customers: orange (#FF9800)
  - Inactive / Lost Customers: red (#D32F2F)
- Title: "Customer Count by RFM Segment"

### Chart 2: Revenue by Segment (from Pivot Table 1)
- Type: Clustered Bar (separate from Chart 1)
- Values: Total Revenue
- Same color coding as Chart 1
- Title: "Total Revenue by RFM Segment"

### Formulas to Add in Helper Column
In column K (header: "Segment Label Color"):
```
=IF([@customer_segment]="Champions","High Value",
 IF(OR([@customer_segment]="Loyal High-Spenders",[@customer_segment]="Recent Customers"),"Growing",
 IF([@customer_segment]="At-Risk Customers","Monitor","Low Priority")))
```

### Conditional Formatting on monetary_value column
- Data bars: gradient fill showing relative spend within the table

---

## Sheet 3: Delivery Performance

**Source:** `tbl_delivery`

**Purpose:** Show monthly delivery trends and state-level delay breakdown.

### Recommended Columns
`order_month`, `customer_state`, `total_orders`, `avg_delivery_days`,
`avg_delay_days`, `late_order_count`, `on_time_rate_pct`, `total_freight_value`, `total_revenue`

### Pivot Table 1: Monthly On-Time Rate
1. Rows: `order_month` (group by month if dates)
2. Values:
   - Sum of `total_orders`
   - Average of `on_time_rate_pct`
   - Average of `avg_delay_days`
3. Sort by `order_month` ascending

### Chart 1: Monthly Delivered Orders (Line)
- Type: Line with markers
- X-axis: `order_month`
- Y-axis: `total_orders`
- Secondary axis: `on_time_rate_pct` (add as second line)
- Title: "Monthly Orders and On-Time Rate"

### Pivot Table 2: State-Level Delay Summary
1. Rows: `customer_state`
2. Values:
   - Sum of `total_orders`
   - Average of `avg_delay_days`
   - Sum of `late_order_count`
   - Average of `on_time_rate_pct`
   - Sum of `total_freight_value`
3. Sort by "Average of avg_delay_days" descending
4. Add a filter: only show states with total_orders > 100

### Chart 2: Late Order Rate by State (Bar)
- Type: Horizontal bar
- Values: `late_order_count` or `on_time_rate_pct`
- Sort: longest bars at top
- Color: gradient from green (low delay) to red (high delay)
- Title: "Late Orders by State"

### SUMIFS Formula for State Revenue
In a helper table below the main table (row 200+), add:
```excel
=SUMIFS(tbl_delivery[total_revenue], tbl_delivery[customer_state], "SP")
```
Replace "SP" with a cell reference to make it dynamic. This gives revenue for any state.

### COUNTIFS Formula for Late Orders by State
```excel
=COUNTIFS(tbl_delivery[customer_state], "SP", tbl_delivery[late_order_count], ">"&0)
```

### Conditional Formatting on avg_delay_days
- 3-color scale: green for <= 0, yellow for 1-5, red for >5

---

## Sheet 4: Review Delay Analysis

**Source:** `tbl_reviews` (filter `analysis_level = 'bucket_level'`)

**Purpose:** Show how delays drive down review scores.

### Recommended Columns
`delay_bucket`, `order_count`, `avg_review_score`, `pct_1_star`, `pct_5_star`, `avg_delay_days`

### Pivot Table 1: Review Score by Delay Bucket
1. Rows: `delay_bucket`
2. Values:
   - Sum of `order_count`
   - Average of `avg_review_score`
   - Average of `pct_1_star`
   - Average of `pct_5_star`
3. Sort by `delay_bucket` ascending (the bucket names start with numbers so they sort correctly)

### Chart 1: Avg Review Score by Delay Bucket (Bar)
- Type: Clustered Bar
- X-axis: delay bucket labels
- Y-axis: avg_review_score (scale 1-5)
- Color: green for early/on-time buckets, orange for late 1-7, red for late 8+
- Add a reference line at 4.0 (average target)
- Title: "Average Review Score by Delivery Delay Bucket"

### Chart 2: 1-Star vs 5-Star Rate by Delay Bucket (Stacked Bar)
- Type: Stacked Bar
- Series 1: `pct_1_star` (red)
- Series 2: `pct_5_star` (green)
- Title: "1-Star and 5-Star Review Distribution by Delay Bucket"

### AVERAGEIFS Formula for Review Score by Delay Bucket
```excel
=AVERAGEIFS(tbl_reviews[avg_review_score],
            tbl_reviews[analysis_level], "bucket_level",
            tbl_reviews[grouping_key], "4_Late 1-3 Days")
```

### IF Formula: Late Flag Label
In a helper column:
```excel
=IF(LEFT([@delay_bucket],1)>"3","Late","On Time or Early")
```

### Conditional Formatting on avg_review_score
- Color scale: red at 1.0, yellow at 3.0, green at 5.0

---

## Sheet 5: Regional Logistics

**Source:** `tbl_delivery` aggregated by `customer_state`

**Purpose:** State-level logistics burden -- freight cost, order volume, delay.

### Pivot Table: State Logistics Summary
1. Rows: `customer_state`
2. Values:
   - Sum of `total_orders`
   - Sum of `total_freight_value` (formatted $#,##0)
   - Sum of `total_revenue` (formatted $#,##0)
   - Average of `avg_delay_days` (formatted 0.00)
   - Average of `on_time_rate_pct` (formatted 0.00%)
3. Add calculated field: `Freight % of Revenue`
   - Formula: `total_freight_value / total_revenue * 100`
4. Sort by `Sum of total_freight_value` descending

### Chart 1: Total Freight by State (Bar)
- Type: Horizontal clustered bar
- Top 10 states by freight volume
- Title: "Total Freight Cost by Customer State"

### Chart 2: On-Time Rate vs Avg Delay (Scatter)
- X: `avg_delay_days`
- Y: `on_time_rate_pct`
- Each point = one state
- Add state labels to points
- Title: "On-Time Rate vs Average Delay by State"
- Reference lines at delay=0 and on-time=90%

### Conditional Formatting: Freight % of Revenue
- Data bar formatting on the freight % column
- Red when freight > 15% of revenue

---

## Sheet 6: Payment Summary

**Source:** `tbl_payments`

**Purpose:** Payment method breakdown by order volume and revenue.

### Recommended Columns
`payment_type`, `order_count`, `payment_row_count`, `total_payment_value`,
`avg_payment_value`, `avg_installments`, `share_of_revenue_pct`

### Pivot Table: Payment Type Summary
1. Rows: `payment_type`
2. Values:
   - Sum of `order_count`
   - Sum of `total_payment_value`
   - Average of `avg_payment_value`
   - Average of `avg_installments`
   - Sum of `share_of_revenue_pct`
3. Sort by `Sum of total_payment_value` descending

### Chart 1: Revenue Share by Payment Type (Pie or Donut)
- Type: Donut chart
- Values: `total_payment_value` by `payment_type`
- Show percentage labels
- Color: credit_card = blue, boleto = gray, voucher = yellow, debit_card = green
- Title: "Revenue Share by Payment Method"

### Chart 2: Order Count by Payment Type (Bar)
- Type: Clustered bar
- Values: `order_count`
- Title: "Order Volume by Payment Method"

### Formula: Boleto Share
```excel
=XLOOKUP("boleto", tbl_payments[payment_type], tbl_payments[share_of_revenue_pct])
```

### Conditional Formatting
- `share_of_revenue_pct` column: data bars in blue gradient
- `avg_installments` column: highlight values > 5 in yellow (indicates financing behavior)

---

## Sheet 7: Formula Examples

**Purpose:** Reference sheet documenting all key formulas used in the workbook.

### Formulas to Document

| Formula Name | Formula | What It Does |
|---|---|---|
| State Revenue | `=SUMIFS(tbl_delivery[total_revenue], tbl_delivery[customer_state], E2)` | Total revenue for the state in E2 |
| Late Order Count | `=COUNTIFS(tbl_delivery[customer_state], E2, tbl_delivery[late_order_count], ">"&0)` | Late orders for a given state |
| Avg Review by Bucket | `=AVERAGEIFS(tbl_reviews[avg_review_score], tbl_reviews[grouping_key], H2)` | Avg review score for a delay bucket |
| Segment Lookup | `=XLOOKUP(B2, tbl_rfm[customer_unique_id], tbl_rfm[customer_segment], "Not Found")` | Find segment for a customer ID |
| Late Flag | `=IF([@delay_days]>0, "Late", "On Time")` | Label for delay status |
| Freight % | `=[@total_freight_value]/[@total_revenue]*100` | Freight as % of revenue for a row |
| YoY Orders | `=SUMIFS(tbl_delivery[total_orders], tbl_delivery[order_month], ">="&DATE(2018,1,1))` | Orders in 2018 or later |

### Add a small test table
Create a test table in B3:D15 where:
- Column B: metric name
- Column C: computed value using each formula
- Column D: expected range or description

This gives recruiters and reviewers a live demo of the formulas working.
