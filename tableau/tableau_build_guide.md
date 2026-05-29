# Tableau Build Guide
## E-Commerce Logistics & Customer Analytics

I found the easiest approach is to connect all five CSVs as separate data sources,
then use relationships or manual joins only where needed. Most worksheets draw from
a single source to keep things clean.

---

## Data Source Setup

### Connecting the CSVs
1. Open Tableau Desktop → Connect → Text File
2. Load each processed CSV separately:
   - `data/processed/delivery_performance.csv` → rename: **Delivery Performance**
   - `data/processed/rfm_segments.csv` → rename: **RFM Segments**
   - `data/processed/review_delay_buckets.csv` → rename: **Review Delay Buckets**
   - `data/processed/review_delay_states.csv` → rename: **Review Delay States**
   - `data/processed/payment_summary.csv` → rename: **Payment Summary**
   - `data/processed/executive_kpis.csv` → rename: **Executive KPIs**
3. No data source filter needed for review data -- buckets and states are now separate CSVs.

### Field Type Adjustments
After connecting:
- `Order Month` → change to Date type
- `Customer State` → change to Geographic Role → State/Province
- `On Time Rate Pct` → change to Number (Decimal)
- `Avg Review Score` → change to Number (Decimal)
- `Monetary Value` → change to Number (Decimal), currency format

---

## Calculated Fields

Create these calculated fields before building any worksheet.
Go to Analysis → Create Calculated Field for each one.

### In Delivery Performance data source:

**Late Order Flag**
```
IF [Avg Delay Days] > 0 THEN "Late" ELSE "On Time or Early" END
```

**On-Time Rate (formatted)**
```
[On Time Rate Pct] / 100
```
Format as Percentage.

**Late Rate Pct**
```
100 - [On Time Rate Pct]
```

**Freight Share of Revenue**
```
[Total Freight Value] / NULLIF([Total Revenue], 0)
```
Format as Percentage.

**Avg Delay Days (capped for viz)**
```
// I capped at 30 to avoid one outlier state crushing the color scale
IF [Avg Delay Days] > 30 THEN 30 ELSE [Avg Delay Days] END
```

### In Review Delay Analysis data source:

**Is Late Bucket**
```
IF LEFT([Grouping Key], 1) > "3" THEN "Late" ELSE "On Time or Early" END
```

**Delay Bucket Clean Label**
```
// strips the sort prefix from bucket names for display
MID([Grouping Key], 3, LEN([Grouping Key]) - 2)
```

### In RFM Segments data source:

**Segment Color Group**
```
IF [Customer Segment] = "Champions" THEN 1
ELSEIF [Customer Segment] = "Loyal High-Spenders" THEN 2
ELSEIF [Customer Segment] = "Recent Customers" THEN 3
ELSEIF [Customer Segment] = "Mid-Tier Customers" THEN 4
ELSEIF [Customer Segment] = "At-Risk Customers" THEN 5
ELSE 6
END
```
Use this for discrete color coding.

---

## Color Palette

I used a consistent palette across all dashboards so state and delay comparisons feel coherent.

| Meaning | Color | Hex |
|---|---|---|
| Good / On-time / Champions | Green | #2d6a4f |
| Warning / At-risk | Orange | #f77f00 |
| Bad / Late / Lost | Red | #d62828 |
| Neutral / Mid-tier | Gray | #6c757d |
| Revenue / Monetary | Steel Blue | #2196F3 |
| Freight | Teal | #0096c7 |

To set a custom palette:
1. Edit → Preferences → Color Palettes
2. Or set colors manually per mark in each worksheet.

---

## Dashboard 1: Executive Logistics Overview

**Data source:** Delivery Performance, Executive KPIs

---

### WS-1: KPI Cards
**Worksheet name:** `KPI - Total Revenue`

I recommend making 5 separate single-number worksheets (one per KPI) so you can
arrange them as tiles on the dashboard.

**For each KPI card:**
- Marks type: Text
- Text: the metric measure (e.g., SUM([Total Revenue]))
- Format: large font, no axes, no gridlines
- Title: metric name (e.g., "Total Revenue")

**KPI 1 - Total Revenue**
- Rows: (empty)
- Columns: (empty)
- Text mark: `SUM([Total Revenue])`, formatted as currency
- Worksheet name: `KPI Revenue`

**KPI 2 - Delivered Orders**
- Text mark: `SUM([Total Orders])`
- Worksheet name: `KPI Orders`

**KPI 3 - On-Time Delivery Rate**
- Text mark: `AVG([On-Time Rate (formatted)])`
- Formatted as %
- Worksheet name: `KPI On-Time Rate`

**KPI 4 - Avg Review Score** (from Review Delay Analysis)
- Text mark: `AVG([Avg Review Score])`
- Worksheet name: `KPI Review Score`

**KPI 5 - Avg Delivery Days**
- Text mark: `AVG([Avg Delivery Days])`
- Formatted as 0.0 days
- Worksheet name: `KPI Delivery Days`

---

### WS-2: Monthly Delivered Orders (Line Chart)
**Worksheet name:** `Monthly Orders Trend`
**Data source:** Delivery Performance

- Columns shelf: `Order Month` (continuous, exact date, month/year format)
- Rows shelf: `SUM([Total Orders])`
- Marks type: Line
- Add a second line on the same axis: `AVG([On Time Rate Pct])` on a dual axis
  - Right-click the second pill → Dual Axis → Synchronize Axis
- Color: orders line = steel blue, on-time line = green
- Title: "Monthly Delivered Orders and On-Time Rate"
- Sort: by date ascending (automatic for continuous date)
- Format: remove gridlines, keep axis labels, add year labels to x-axis

---

### WS-3: Revenue by State (Bar Chart)
**Worksheet name:** `Revenue by State`
**Data source:** Delivery Performance

- Columns shelf: `SUM([Total Revenue])`
- Rows shelf: `Customer State`
- Marks type: Bar
- Color: steel blue
- Sort: rows by `SUM([Total Revenue])` descending
- Label: show value on bar ends, format as $#,##0
- Title: "Total Revenue by Customer State"
- Filter: include only states with `SUM([Total Orders]) > 200`

---

### WS-4: Avg Delay by State (Filled Map)
**Worksheet name:** `Delay Map`
**Data source:** Delivery Performance

- Marks type: Map (Filled Map)
- Color: `AVG([Avg Delay Days (capped)])`
  - Color palette: Diverging Red-Green, reversed (so red = high delay)
  - Set center at 0
- Tooltip: Customer State, Avg Delay Days, On-Time Rate Pct, Total Orders
- Title: "Average Delivery Delay by State (Days)"
- Note: Tableau will recognize Brazilian state abbreviations if the geographic role is set.
  If it doesn't, use Lat/Long from the geolocation CSV and plot as circle marks instead.

**Fallback if map doesn't work:**
Use a filled bar chart as a heatmap substitute:
- Rows: `Customer State`
- Columns: `AVG([Avg Delay Days])`
- Color: same red-green diverging scale

---

### WS-5: Late Order Rate by State (Bar)
**Worksheet name:** `Late Rate by State`
**Data source:** Delivery Performance

- Columns shelf: `AVG([Late Rate Pct])`
- Rows shelf: `Customer State`
- Marks type: Bar
- Color: `AVG([Late Rate Pct])` with orange-red palette (higher = more red)
- Sort: by `AVG([Late Rate Pct])` descending
- Reference line: at the overall average late rate (right-click axis → Add Reference Line)
- Label: show percentage on bar
- Title: "Late Order Rate by State (%)"

---

### Dashboard 1 Assembly
1. New Dashboard → set size to 1400 x 900
2. Layout:
   - Row 1 (top, height 120px): 5 KPI cards side by side (WS KPI Revenue, Orders, On-Time, Review, Days)
   - Row 2 (left 60%, height 350px): Monthly Orders Trend
   - Row 2 (right 40%, height 350px): Revenue by State
   - Row 3 (left 55%, height 350px): Delay Map
   - Row 3 (right 45%, height 350px): Late Rate by State
3. Filters (add as dashboard-level filters):
   - Customer State: show as multi-select dropdown
   - Order Month: show as relative date filter or slider
4. Title: "Executive Logistics Overview"
5. Add a text box at top with: "Olist E-Commerce | 2016-2018 | Delivered Orders Only"

---

## Dashboard 2: Delivery Delay & Customer Satisfaction

**Data source:** Review Delay Analysis, Delivery Performance

---

### WS-6: Avg Review Score by Delay Bucket (Bar)
**Worksheet name:** `Review Score by Delay Bucket`
**Data source:** Review Delay Analysis (filtered to `analysis_level = 'bucket_level'`)

- Columns shelf: `Delay Bucket Clean Label` (discrete, sorted by bucket number)
- Rows shelf: `AVG([Avg Review Score])`
- Marks type: Bar
- Color: manual assignment
  - Early 7+ Days: #2d6a4f (dark green)
  - Early 1-6 Days: #74c69d (light green)
  - On Time: #52b788 (medium green)
  - Late 1-3 Days: #f77f00 (orange)
  - Late 4-7 Days: #e63946 (red)
  - Late 8+ Days: #d62828 (dark red)
- Reference line: add constant line at y=4.0
- Sort: manual order by delay severity (early to late)
- Label: show avg score on top of each bar
- Y-axis: fixed range 1.0 to 5.0
- Title: "Average Review Score by Delivery Delay"

---

### WS-7: Scatter Plot -- Delay vs Review Score by State
**Worksheet name:** `State Delay vs Review Scatter`
**Data source:** Review Delay Analysis (filtered to `analysis_level = 'state_level'`)

- Columns shelf: `AVG([Avg Delay Days])`
- Rows shelf: `AVG([Avg Review Score])`
- Marks type: Circle
- Detail: `Grouping Key` (customer state)
- Label: `Grouping Key` (show label on marks)
- Color: `AVG([Avg Delay Days])` -- diverging orange-red
- Size: `SUM([Order Count])`
- Reference lines: add at x=0 (on-time boundary) and y=4.0 (avg target)
- Tooltip: State, Avg Delay Days, Avg Review Score, Order Count
- Title: "Delivery Delay vs Review Score by State"

---

### WS-8: Stacked Bar -- Review Distribution by Delay Bucket
**Worksheet name:** `Review Distribution Stacked`
**Data source:** Review Delay Analysis (bucket_level)

- Columns shelf: `Delay Bucket Clean Label` (sorted early to late)
- Rows shelf: `AVG([Pct 1 Star])` stacked with `AVG([Pct 5 Star])`

**Steps:**
1. Drag `Pct 1 Star` to Rows
2. Drag `Pct 5 Star` to Rows → right-click → Dual Axis
3. Under Marks card, change both to Bar
4. Synchronize axes
5. Color: 1-star = red (#d62828), 5-star = green (#2d6a4f)
6. Sort columns by delay order
7. Title: "1-Star and 5-Star Review Rate by Delay Bucket"

---

### WS-9: Worst States Table
**Worksheet name:** `Worst States Table`
**Data source:** Review Delay Analysis (state_level)

- Rows shelf: `Grouping Key` (customer state)
- Columns shelf: Measure Names
- Measure Values: `Avg Delay Days`, `Avg Review Score`, `Pct 1 Star`, `Order Count`
- Sort: by `Avg Delay Days` descending
- Format: show as a text table (Marks type = Text)
- Conditional formatting on `Avg Delay Days`: color the cell red if > 5
  (In Tableau, use a calculated field for color, then set on marks color)
- Title: "States with Worst Delay and Review Score"
- Show top 10 only (add a Top N filter on `Avg Delay Days`)

---

### Dashboard 2 Assembly
1. New Dashboard → 1400 x 900
2. Layout:
   - Row 1 (left 50%): Review Score by Delay Bucket (WS-6)
   - Row 1 (right 50%): Review Distribution Stacked (WS-8)
   - Row 2 (left 60%): State Delay vs Review Scatter (WS-7)
   - Row 2 (right 40%): Worst States Table (WS-9)
3. Dashboard filter: Customer State (cascades to all worksheets)
4. Filter action: clicking a state in the scatter highlights it in the table
   - Dashboard → Actions → Add Action → Filter
   - Source: WS-7 (scatter)
   - Target: WS-9 (table)
   - Run on: Select
5. Title: "Delivery Delay and Customer Satisfaction"

---

## Dashboard 3: Customer Segmentation & Revenue

**Data source:** RFM Segments

---

### WS-10: Customer Count by Segment (Bar)
**Worksheet name:** `Segment Customer Count`
**Data source:** RFM Segments

- Columns shelf: `COUNT([Customer Unique Id])`
- Rows shelf: `Customer Segment`
- Marks type: Bar
- Color: `Customer Segment` (manual color assignment using Segment Color Group)
  - Champions: #2d6a4f
  - Loyal High-Spenders: #52b788
  - Recent Customers: #2196F3
  - Mid-Tier Customers: #6c757d
  - At-Risk Customers: #f77f00
  - Inactive / Lost Customers: #d62828
- Sort: by COUNT descending
- Label: show count on bar
- Title: "Customer Count by RFM Segment"

---

### WS-11: Revenue by Segment (Bar)
**Worksheet name:** `Segment Revenue`
**Data source:** RFM Segments

- Columns shelf: `SUM([Monetary Value])`
- Rows shelf: `Customer Segment`
- Marks type: Bar
- Color: same segment color scheme as WS-10
- Sort: by SUM descending
- Label: show total revenue on bars, formatted as $#,##0
- Title: "Total Revenue by RFM Segment"

---

### WS-12: Recency vs Monetary Scatter
**Worksheet name:** `Recency vs Monetary Scatter`
**Data source:** RFM Segments

- Columns shelf: `Recency Days`
- Rows shelf: `Monetary Value`
- Marks type: Circle
- Color: `Customer Segment` (same palette)
- Size: `Frequency` (more frequent = larger circle)
- Detail: `Customer Unique Id`
- Tooltip: Customer Unique Id, Segment, Recency Days, Frequency, Monetary Value
- Filter: exclude top 1% monetary value outliers
  (Right-click Monetary Value → Filter → by range, exclude top percentile)
- Title: "Recency vs Monetary Value by Segment"
- Note: with 90k+ customers this will be dense -- I recommend sampling or aggregating
  to segment level if performance is slow (right-click → Aggregate Measures)

---

### WS-13: Segment Summary Table
**Worksheet name:** `Segment Summary Table`
**Data source:** RFM Segments

- Rows shelf: `Customer Segment`
- Columns shelf: Measure Names
- Measure Values:
  - COUNT([Customer Unique Id]) → "Customers"
  - AVG([Frequency]) → "Avg Orders"
  - AVG([Monetary Value]) → "Avg Spend"
  - AVG([Recency Days]) → "Avg Recency (days)"
  - SUM([Monetary Value]) → "Total Revenue"
- Marks type: Text
- Sort: by Total Revenue descending
- Title: "RFM Segment Summary"
- Conditional formatting:
  - Color `Total Revenue` column by value (blue gradient)
  - Color `Avg Recency Days` column: green for low recency, red for high

---

### Dashboard 3 Assembly
1. New Dashboard → 1400 x 900
2. Layout:
   - Row 1 (left 50%): Segment Customer Count (WS-10)
   - Row 1 (right 50%): Segment Revenue (WS-11)
   - Row 2 (left 55%): Recency vs Monetary Scatter (WS-12)
   - Row 2 (right 45%): Segment Summary Table (WS-13)
3. Filters:
   - Customer Segment (multi-select)
4. Filter action: click a segment bar in WS-10 to filter scatter in WS-12
   - Dashboard → Actions → Filter → Source WS-10 → Target WS-12
5. Title: "Customer Segmentation and Revenue"

---

## Screenshot Checklist

Use this before submitting the project.

### Dashboard 1 (Executive Logistics Overview)
- [ ] All 5 KPI cards visible with real values
- [ ] Monthly trend line shows multiple months
- [ ] Revenue bar chart shows all major states (SP, RJ, MG visible)
- [ ] Map shows color variation across Brazil
- [ ] Late rate chart sorted correctly
- [ ] Both filters working (click a state, map updates)

### Dashboard 2 (Delay & Satisfaction)
- [ ] Bar chart shows clear downward trend from early to late buckets
- [ ] Scatter shows negative correlation visible between delay and score
- [ ] Stacked bar shows 1-star increasing as delay increases
- [ ] Table shows worst 10 states with correct sort
- [ ] Filter action works (click state in scatter, table updates)

### Dashboard 3 (Customer Segmentation)
- [ ] Segment bars use correct color scheme
- [ ] Scatter is not entirely white/blank (check for aggregation setting)
- [ ] Summary table values match bar chart totals
- [ ] Filter by segment works across all sheets

### Export
- [ ] Each dashboard exported as PNG at 1400 x 900
- [ ] Saved to `screenshots/` folder
- [ ] Screenshot filenames: `dashboard_01_executive.png`, `dashboard_02_satisfaction.png`, `dashboard_03_segmentation.png`
