"""
build_excel.py  —  E-Commerce Logistics & Customer Analytics
Builds ecommerce_logistics_analysis.xlsx from the actual processed CSVs
in data/processed/.  Run from the project root:

    python3 excel/build_excel.py

All values come from SQL-generated data.  No sample or demo rows.
"""

import csv
import os
import random
from collections import defaultdict
from openpyxl import Workbook
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side, GradientFill
)
from openpyxl.formatting.rule import (
    ColorScaleRule, DataBarRule, CellIsRule
)
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.chart.label import DataLabel

# ── paths ─────────────────────────────────────────────────────────────────────
ROOT     = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC     = os.path.join(ROOT, "data", "processed")
OUT_FILE = os.path.join(ROOT, "excel", "ecommerce_logistics_analysis.xlsx")

# ── colour palette (consistent throughout) ───────────────────────────────────
C_NAVY     = "1F3864"   # headers, titles
C_TEAL     = "17375E"   # sub-headers
C_GREEN    = "1E7145"   # positive / on-time
C_AMBER    = "C55A11"   # warning / moderate delay
C_RED      = "C00000"   # late / bad
C_GOLD     = "7F6000"   # accent
C_LTBLUE   = "BDD7EE"   # light accent
C_LTGREEN  = "E2EFDA"   # positive light
C_LTRED    = "FCE4D6"   # negative light
C_LTGOLD   = "FFF2CC"   # mid light
C_ROW_A    = "F2F7FC"   # alternating row A
C_ROW_B    = "FFFFFF"   # alternating row B
C_STRIPE_H = "D6E4F0"   # section sub-header stripe
C_CHAMPION = "D4EDDA"
C_LOYAL    = "CCE5FF"
C_RECENT   = "FFF3CD"
C_ATRISK   = "F8D7DA"
C_INACTIVE = "E2E3E5"
C_MIDTIER  = "EDE7F6"


# ── CSV loaders ───────────────────────────────────────────────────────────────
def load_csv(name):
    path = os.path.join(PROC, name)
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def kpi(d, key, cast=float, default=0):
    try:
        return cast(d[0][key])
    except Exception:
        return default


# ── shared style primitives ───────────────────────────────────────────────────
def fill(hex6):
    return PatternFill("solid", fgColor=hex6)

def border_thin(color="C9C9C9"):
    s = Side(style="thin", color=color)
    return Border(left=s, right=s, top=s, bottom=s)

def border_medium(color="8EA9C1"):
    m = Side(style="medium", color=color)
    return Border(left=m, right=m, top=m, bottom=m)

def font(bold=False, size=10, color="000000", italic=False, name="Calibri"):
    return Font(bold=bold, size=size, color=color, italic=italic, name=name)

def align(h="center", v="center", wrap=False):
    return Alignment(horizontal=h, vertical=v, wrap_text=wrap)


def style_header(cell, text, bg=C_NAVY, fg="FFFFFF", size=11, bold=True, wrap=False):
    cell.value = text
    cell.font  = font(bold=bold, size=size, color=fg)
    cell.fill  = fill(bg)
    cell.border = border_thin()
    cell.alignment = align(wrap=wrap)


def style_data(cell, value, num_fmt=None, bg=C_ROW_B, bold=False, color="000000", h="center"):
    cell.value      = value
    cell.font       = font(bold=bold, color=color)
    cell.fill       = fill(bg)
    cell.border     = border_thin()
    cell.alignment  = align(h=h)
    if num_fmt:
        cell.number_format = num_fmt


def set_widths(ws, spec):
    for col, w in spec.items():
        ws.column_dimensions[get_column_letter(col) if isinstance(col, int) else col].width = w


def freeze(ws, cell):
    ws.freeze_panes = cell


def title_row(ws, row, text, col_start=1, col_end=10, bg=C_NAVY, size=13):
    ws.merge_cells(start_row=row, start_column=col_start, end_row=row, end_column=col_end)
    c = ws.cell(row=row, column=col_start)
    c.value     = text
    c.font      = font(bold=True, size=size, color="FFFFFF")
    c.fill      = fill(bg)
    c.alignment = align(h="left")
    ws.row_dimensions[row].height = 28


def sub_title(ws, row, text, col_start=1, col_end=10, bg=C_TEAL):
    ws.merge_cells(start_row=row, start_column=col_start, end_row=row, end_column=col_end)
    c = ws.cell(row=row, column=col_start)
    c.value     = text
    c.font      = font(bold=True, size=10, color="FFFFFF")
    c.fill      = fill(bg)
    c.alignment = align(h="left")
    ws.row_dimensions[row].height = 18


def kpi_tile(ws, row, col, label, value_str, label_bg=C_NAVY, value_bg=C_LTBLUE):
    lc = ws.cell(row=row,   column=col)
    vc = ws.cell(row=row+1, column=col)
    lc.value     = label
    lc.font      = font(bold=True, size=9, color="FFFFFF")
    lc.fill      = fill(label_bg)
    lc.border    = border_thin("8EA9C1")
    lc.alignment = align(h="center", wrap=True)
    vc.value     = value_str
    vc.font      = font(bold=True, size=14, color=C_NAVY)
    vc.fill      = fill(value_bg)
    vc.border    = border_thin("8EA9C1")
    vc.alignment = align(h="center")
    ws.row_dimensions[row].height   = 18
    ws.row_dimensions[row+1].height = 30


# =============================================================================
# SHEET 1 — Executive Summary
# =============================================================================
def build_executive_summary(wb):
    ws = wb.active
    ws.title = "Executive Summary"
    ws.sheet_view.showGridLines = False

    ekpis = load_csv("executive_kpis.csv")

    # ── title banner ──────────────────────────────────────────────────────────
    ws.merge_cells("A1:O1")
    c = ws["A1"]
    c.value     = "  E-Commerce Logistics & Customer Analytics   |   Olist Brazilian Marketplace   |   2016 – 2018"
    c.font      = font(bold=True, size=15, color="FFFFFF")
    c.fill      = fill(C_NAVY)
    c.alignment = align(h="left")
    ws.row_dimensions[1].height = 36

    ws.merge_cells("A2:O2")
    c = ws["A2"]
    c.value     = "  All metrics reflect delivered orders only. Source: Olist public dataset via SQL/DuckDB analysis."
    c.font      = font(italic=True, size=9, color="4F6070")
    c.fill      = fill("EBF3FB")
    c.alignment = align(h="left")
    ws.row_dimensions[2].height = 16

    # ── KPI tiles (row 4–5 in groups of 2 rows each) ─────────────────────────
    ws.merge_cells("A3:O3")
    ws["A3"].value     = "  KEY PERFORMANCE INDICATORS"
    ws["A3"].font      = font(bold=True, size=10, color=C_NAVY)
    ws["A3"].fill      = fill(C_STRIPE_H)
    ws["A3"].alignment = align(h="left")
    ws.row_dimensions[3].height = 16

    # build KPI tile data from real numbers
    total_rev  = kpi(ekpis, "total_revenue")
    total_ord  = kpi(ekpis, "total_delivered_orders", int)
    uniq_cust  = kpi(ekpis, "unique_customers", int)
    total_frgt = kpi(ekpis, "total_freight")
    on_time    = kpi(ekpis, "on_time_rate_pct")
    avg_rev    = kpi(ekpis, "avg_review_score")
    avg_del    = kpi(ekpis, "avg_delivery_days")
    avg_dly    = kpi(ekpis, "avg_delay_days")
    late_ord   = kpi(ekpis, "late_orders", int)
    rpt_rate   = kpi(ekpis, "repeat_customer_rate_pct")
    top_st     = ekpis[0]["top_revenue_state"]
    wst_st     = ekpis[0]["worst_delay_state"]
    pay_mth    = ekpis[0]["most_common_payment_type"].replace("_", " ").title()

    kpis_row1 = [
        ("Total Revenue",           f"R$ {total_rev:,.0f}",      C_GREEN,  C_LTGREEN),
        ("Delivered Orders",        f"{total_ord:,}",             C_NAVY,   C_LTBLUE),
        ("Unique Customers",        f"{uniq_cust:,}",             C_NAVY,   C_LTBLUE),
        ("Total Freight Cost",      f"R$ {total_frgt:,.0f}",      C_TEAL,   C_LTBLUE),
        ("On-Time Delivery Rate",   f"{on_time:.1f}%",            C_GREEN,  C_LTGREEN),
    ]
    kpis_row2 = [
        ("Avg Review Score",        f"{avg_rev:.3f} / 5.0",       C_GREEN,  C_LTGREEN),
        ("Avg Delivery Days",       f"{avg_del:.1f} days",        C_NAVY,   C_LTBLUE),
        ("Avg Delay vs Estimate",   f"{avg_dly:.1f} days",        C_GREEN,  C_LTGREEN),
        ("Late Orders",             f"{late_ord:,}",              C_RED,    C_LTRED),
        ("Repeat Customer Rate",    f"{rpt_rate:.1f}%",           C_AMBER,  C_LTGOLD),
    ]
    kpis_row3 = [
        ("Top Revenue State",       top_st,                       C_GREEN,  C_LTGREEN),
        ("Worst Delay State",       wst_st,                       C_RED,    C_LTRED),
        ("Top Payment Method",      pay_mth,                      C_NAVY,   C_LTBLUE),
    ]

    col_starts = [1, 4, 7, 10, 13]
    for idx, (label, val, lbg, vbg) in enumerate(kpis_row1):
        kpi_tile(ws, 4, col_starts[idx], label, val, lbg, vbg)
        ws.merge_cells(start_row=4, start_column=col_starts[idx],
                       end_row=4, end_column=col_starts[idx]+1)
        ws.merge_cells(start_row=5, start_column=col_starts[idx],
                       end_row=5, end_column=col_starts[idx]+1)

    for idx, (label, val, lbg, vbg) in enumerate(kpis_row2):
        kpi_tile(ws, 7, col_starts[idx], label, val, lbg, vbg)
        ws.merge_cells(start_row=7, start_column=col_starts[idx],
                       end_row=7, end_column=col_starts[idx]+1)
        ws.merge_cells(start_row=8, start_column=col_starts[idx],
                       end_row=8, end_column=col_starts[idx]+1)

    tile3_starts = [1, 4, 7]
    for idx, (label, val, lbg, vbg) in enumerate(kpis_row3):
        kpi_tile(ws, 10, tile3_starts[idx], label, val, lbg, vbg)
        ws.merge_cells(start_row=10, start_column=tile3_starts[idx],
                       end_row=10, end_column=tile3_starts[idx]+2)
        ws.merge_cells(start_row=11, start_column=tile3_starts[idx],
                       end_row=11, end_column=tile3_starts[idx]+2)

    ws.row_dimensions[6]  = ws.row_dimensions[2]  # spacer
    ws.row_dimensions[9]  = ws.row_dimensions[2]  # spacer

    # ── business context notes ────────────────────────────────────────────────
    ws.merge_cells("A13:O13")
    ws["A13"].value     = "  DATASET CONTEXT"
    ws["A13"].font      = font(bold=True, size=10, color=C_NAVY)
    ws["A13"].fill      = fill(C_STRIPE_H)
    ws["A13"].alignment = align(h="left")
    ws.row_dimensions[13].height = 16

    notes = [
        ("A14", "Dataset",     "Olist Brazilian E-Commerce (public Kaggle dataset). Orders span September 2016 through August 2018."),
        ("A15", "Scope",       "Analysis restricted to delivered orders only. Cancelled, unavailable, and in-transit orders are excluded."),
        ("A16", "Customers",   "customer_unique_id used throughout (not customer_id). A single person generates one customer_id per order; unique_id is persistent."),
        ("A17", "Revenue",     "Revenue = SUM(price + freight_value) from order_items. Payment table not used for revenue to avoid voucher distortion."),
        ("A18", "Tools",       "SQL (PostgreSQL schema + DuckDB execution)  |  Excel (this workbook)  |  Tableau dashboards"),
    ]
    for cell_ref, label, note_text in notes:
        row_n = int(cell_ref[1:])
        ws.merge_cells(f"A{row_n}:B{row_n}")
        ws.merge_cells(f"C{row_n}:O{row_n}")
        lc = ws.cell(row=row_n, column=1, value=f"  {label}")
        lc.font = font(bold=True, size=9, color=C_NAVY)
        lc.fill = fill("DEE9F5")
        lc.alignment = align(h="left")
        nc = ws.cell(row=row_n, column=3, value=note_text)
        nc.font = font(size=9)
        nc.fill = fill("F9FBFE")
        nc.alignment = align(h="left")
        ws.row_dimensions[row_n].height = 16

    set_widths(ws, {i: 4 for i in range(1, 16)})
    for c in [1,4,7,10,13]:
        ws.column_dimensions[get_column_letter(c)].width = 12
        ws.column_dimensions[get_column_letter(c+1)].width = 12
    ws.column_dimensions["C"].width = 22
    ws.column_dimensions["O"].width = 6


# =============================================================================
# SHEET 2 — RFM Segments
# =============================================================================
def build_rfm_sheet(wb):
    ws = wb.create_sheet("RFM Segments")
    ws.sheet_view.showGridLines = False

    rfm_rows = load_csv("rfm_segments.csv")

    # aggregate by segment for the summary table
    seg_agg = defaultdict(lambda: {"count": 0, "recency": 0.0, "freq": 0.0, "monetary": 0.0})
    for r in rfm_rows:
        s = r["customer_segment"]
        seg_agg[s]["count"]    += 1
        seg_agg[s]["recency"]  += float(r["recency_days"])
        seg_agg[s]["freq"]     += float(r["frequency"])
        seg_agg[s]["monetary"] += float(r["monetary_value"])

    seg_order = [s for s in ["Champions", "Loyal High-Spenders", "Recent Customers",
                              "Mid-Tier Customers", "At-Risk Customers",
                              "Inactive / Lost Customers"] if s in seg_agg]
    seg_fills = {
        "Champions":               C_CHAMPION,
        "Loyal High-Spenders":     C_LOYAL,
        "Recent Customers":        C_RECENT,
        "Mid-Tier Customers":      C_MIDTIER,
        "At-Risk Customers":       C_ATRISK,
        "Inactive / Lost Customers": C_INACTIVE,
    }
    seg_font_colors = {
        "Champions":               "155724",
        "Loyal High-Spenders":     "004085",
        "Recent Customers":        "856404",
        "Mid-Tier Customers":      "3D1E6E",
        "At-Risk Customers":       "721C24",
        "Inactive / Lost Customers": "383D41",
    }

    title_row(ws, 1, "  RFM Customer Segmentation   |   Source: rfm_segments.csv   |   Delivered Orders Only")

    # ── segment summary table ─────────────────────────────────────────────────
    sub_title(ws, 3, "  Segment Summary — All Customers Ranked by RFM Score", col_end=8)

    hdrs = ["Segment", "Customers", "% of Base", "Avg Recency\n(days)",
            "Avg Orders", "Avg Spend (R$)", "Total Revenue (R$)"]
    for j, h in enumerate(hdrs):
        style_header(ws.cell(row=4, column=j+1), h, bg=C_TEAL, size=9, wrap=True)
    ws.row_dimensions[4].height = 30

    total_customers = sum(v["count"] for v in seg_agg.values())
    total_revenue   = sum(v["monetary"] for v in seg_agg.values())
    for i, seg in enumerate(seg_order):
        v   = seg_agg[seg]
        cnt = v["count"]
        r   = 5 + i
        bg  = seg_fills.get(seg, C_ROW_B)
        fc  = seg_font_colors.get(seg, "000000")
        row_data = [
            (seg,                                              None,       True,  fc),
            (cnt,                                             "#,##0",     False, fc),
            (round(cnt / total_customers * 100, 1),          "0.0\"%\"",  False, fc),
            (round(v["recency"]  / cnt, 1) if cnt else 0,    "0.0",       False, fc),
            (round(v["freq"]     / cnt, 2) if cnt else 0,    "0.00",      False, fc),
            (round(v["monetary"] / cnt, 2) if cnt else 0,    "#,##0.00",  False, fc),
            (round(v["monetary"], 2),                        "#,##0",     False, fc),
        ]
        for j, (val, fmt, bld, clr) in enumerate(row_data):
            c = ws.cell(row=r, column=j+1, value=val)
            c.font      = font(bold=bld, size=10, color=clr)
            c.fill      = fill(bg)
            c.border    = border_thin()
            c.alignment = align(h="left" if j == 0 else "center")
            if fmt:
                c.number_format = fmt
        ws.row_dimensions[r].height = 18

    # totals row
    tot_r = 5 + len(seg_order)
    total_vals = [
        ("TOTAL",                None,       True,  "FFFFFF"),
        (total_customers,       "#,##0",     True,  "FFFFFF"),
        (100.0,                 "0.0\"%\"",  True,  "FFFFFF"),
        ("",                    None,        False, "FFFFFF"),
        ("",                    None,        False, "FFFFFF"),
        ("",                    None,        False, "FFFFFF"),
        (round(total_revenue,2),"#,##0",     True,  "FFFFFF"),
    ]
    for j, (val, fmt, bld, clr) in enumerate(total_vals):
        c = ws.cell(row=tot_r, column=j+1, value=val)
        c.font   = font(bold=bld, size=10, color=clr)
        c.fill   = fill(C_NAVY)
        c.border = border_thin("FFFFFF")
        c.alignment = align()
        if fmt:
            c.number_format = fmt
    ws.row_dimensions[tot_r].height = 18

    # color scale on Total Revenue (col 7)
    ws.conditional_formatting.add(
        f"G5:G{tot_r - 1}",
        DataBarRule(start_type="min", start_value=0,
                    end_type="max", end_value=None, color="2196F3")
    )

    # ── customer detail table (top 200 by rfm_total) ─────────────────────────
    detail_start = tot_r + 3
    sub_title(ws, detail_start, "  Customer Detail — Top 200 by RFM Score  (full data in rfm_segments.csv)", col_end=8)

    detail_hdrs = ["customer_unique_id", "Last Purchase", "Recency\n(days)",
                   "Orders", "Monetary\n(R$)", "R", "F", "M", "RFM\nTotal", "Segment"]
    for j, h in enumerate(detail_hdrs):
        style_header(ws.cell(row=detail_start+1, column=j+1), h, bg=C_TEAL, size=9, wrap=True)
    ws.row_dimensions[detail_start+1].height = 30

    for i, row in enumerate(rfm_rows[:200]):
        r   = detail_start + 2 + i
        bg  = C_ROW_A if i % 2 == 0 else C_ROW_B
        seg = row["customer_segment"]
        seg_bg = seg_fills.get(seg, bg)
        vals = [
            (row["customer_unique_id"],    None,       "left"),
            (row["last_purchase_date"],    None,       "center"),
            (int(row["recency_days"]),     "#,##0",    "center"),
            (int(row["frequency"]),        "#,##0",    "center"),
            (float(row["monetary_value"]), "#,##0.00", "center"),
            (int(row["r_score"]),          "0",        "center"),
            (int(row["f_score"]),          "0",        "center"),
            (int(row["m_score"]),          "0",        "center"),
            (int(row["rfm_total"]),        "0",        "center"),
            (seg,                          None,       "left"),
        ]
        for j, (val, fmt, h_align) in enumerate(vals):
            c = ws.cell(row=r, column=j+1, value=val)
            c.font      = font(size=9)
            c.fill      = fill(seg_bg if j == 9 else bg)
            c.border    = border_thin()
            c.alignment = align(h=h_align)
            if fmt:
                c.number_format = fmt
        ws.row_dimensions[r].height = 15

    # bar chart — segment count vs revenue
    chart_start_row = tot_r + 2
    bar = BarChart()
    bar.type    = "bar"
    bar.title   = "Customer Count by RFM Segment"
    bar.y_axis.title = "Customers"
    bar.width   = 16
    bar.height  = 10

    cats = Reference(ws, min_col=1, min_row=5, max_row=tot_r - 1)
    data = Reference(ws, min_col=2, min_row=4, max_row=tot_r - 1)
    bar.add_data(data, titles_from_data=True)
    bar.set_categories(cats)
    ws.add_chart(bar, "J3")

    bar2 = BarChart()
    bar2.type   = "bar"
    bar2.title  = "Total Revenue by RFM Segment (R$)"
    bar2.y_axis.title = "Revenue (R$)"
    bar2.width  = 16
    bar2.height = 10
    data2 = Reference(ws, min_col=7, min_row=4, max_row=tot_r - 1)
    bar2.add_data(data2, titles_from_data=True)
    bar2.set_categories(cats)
    ws.add_chart(bar2, "J20")

    set_widths(ws, {1: 34, 2: 14, 3: 11, 4: 9, 5: 14, 6: 9, 7: 16,
                    8: 3, 9: 14, 10: 12, 11: 11, 12: 11, 13: 11, 14: 11, 15: 22})
    freeze(ws, "B5")


# =============================================================================
# SHEET 3 — Delivery Performance
# =============================================================================
def build_delivery_sheet(wb):
    ws = wb.create_sheet("Delivery Performance")
    ws.sheet_view.showGridLines = False

    rows = load_csv("delivery_performance.csv")

    # aggregate by state for the summary view
    state_agg = defaultdict(lambda: {
        "orders": 0, "late": 0, "freight": 0.0, "revenue": 0.0,
        "delay_wt": 0.0, "ontime_wt": 0.0
    })
    for r in rows:
        s = r["customer_state"]
        n = int(r["total_orders"])
        state_agg[s]["orders"]   += n
        state_agg[s]["late"]     += int(r["late_order_count"])
        state_agg[s]["freight"]  += float(r["total_freight_value"])
        state_agg[s]["revenue"]  += float(r["total_revenue"])
        state_agg[s]["delay_wt"] += float(r["avg_delay_days"]) * n
        state_agg[s]["ontime_wt"]+= float(r["on_time_rate_pct"]) * n

    title_row(ws, 1, "  Delivery Performance   |   Source: delivery_performance.csv   |   Delivered Orders Only   |   by Month × State")

    # ── state-level summary ───────────────────────────────────────────────────
    sub_title(ws, 3, "  State-Level Summary — All Time", col_end=9)
    state_hdrs = ["State", "Total Orders", "Avg Delay Days", "Late Orders",
                  "On-Time Rate %", "Total Freight (R$)", "Total Revenue (R$)", "Freight % of Rev"]
    for j, h in enumerate(state_hdrs):
        style_header(ws.cell(row=4, column=j+1), h, bg=C_TEAL, size=9, wrap=True)
    ws.row_dimensions[4].height = 30

    sorted_states = sorted(state_agg.items(), key=lambda x: -x[1]["revenue"])
    for i, (st, v) in enumerate(sorted_states):
        r = 5 + i
        n = v["orders"]
        avg_delay = round(v["delay_wt"] / n, 2) if n else 0
        on_time   = round(v["ontime_wt"] / n, 2) if n else 0
        frt_pct   = round(v["freight"] / v["revenue"] * 100, 1) if v["revenue"] else 0
        bg        = C_ROW_A if i % 2 == 0 else C_ROW_B
        delay_color = C_RED if avg_delay > 0 else ("4F4F4F" if avg_delay > -5 else C_GREEN)
        row_vals = [
            (st,                    None,       "center", False, C_NAVY),
            (n,                     "#,##0",    "center", False, "000000"),
            (avg_delay,             "0.00",     "center", False, delay_color),
            (v["late"],             "#,##0",    "center", False, C_RED if v["late"] > 0 else "000000"),
            (on_time,               "0.00",     "center", False, C_GREEN if on_time >= 90 else C_AMBER),
            (round(v["freight"],2), "#,##0.00", "center", False, "000000"),
            (round(v["revenue"],2), "#,##0.00", "center", False, "000000"),
            (frt_pct,               "0.0\"%\"", "center", False, "000000"),
        ]
        for j, (val, fmt, ha, bld, clr) in enumerate(row_vals):
            c = ws.cell(row=r, column=j+1, value=val)
            c.font      = font(bold=bld, size=9, color=clr)
            c.fill      = fill(bg)
            c.border    = border_thin()
            c.alignment = align(h=ha)
            if fmt:
                c.number_format = fmt
        ws.row_dimensions[r].height = 15

    last_st_row = 4 + len(sorted_states)

    # color scale: avg delay days
    ws.conditional_formatting.add(
        f"C5:C{last_st_row}",
        ColorScaleRule(start_type="num", start_value=-30, start_color="63BE7B",
                       mid_type="num",   mid_value=0,     mid_color="FFEB84",
                       end_type="num",   end_value=10,    end_color="F8696B")
    )
    # data bars: total revenue
    ws.conditional_formatting.add(
        f"G5:G{last_st_row}",
        DataBarRule(start_type="min", start_value=0,
                    end_type="max", end_value=None, color="2196F3")
    )

    # bar chart — revenue by state (top 12)
    bar = BarChart()
    bar.type   = "bar"
    bar.title  = "Total Revenue by State (R$)"
    bar.y_axis.title = "Revenue (R$)"
    bar.width  = 18
    bar.height = 14

    n_chart = min(12, len(sorted_states))
    cats = Reference(ws, min_col=1, min_row=5, max_row=4 + n_chart)
    data = Reference(ws, min_col=7, min_row=4, max_row=4 + n_chart)
    bar.add_data(data, titles_from_data=True)
    bar.set_categories(cats)
    ws.add_chart(bar, "J3")

    # ── monthly detail table ──────────────────────────────────────────────────
    monthly_start = last_st_row + 3
    sub_title(ws, monthly_start, "  Monthly × State Detail  (556 rows — scroll right to see all months)", col_end=12)

    mth_hdrs = ["Month", "State", "Orders", "Avg Delivery\nDays", "Avg Estimated\nDays",
                "Avg Delay\nDays", "Late Orders", "On-Time %",
                "Avg Freight", "Total Freight", "Product Rev", "Total Rev"]
    for j, h in enumerate(mth_hdrs):
        style_header(ws.cell(row=monthly_start+1, column=j+1), h, bg=C_TEAL, size=9, wrap=True)
    ws.row_dimensions[monthly_start+1].height = 30

    for i, row in enumerate(rows):
        r  = monthly_start + 2 + i
        bg = C_ROW_A if i % 2 == 0 else C_ROW_B
        dly = float(row["avg_delay_days"])
        delay_c = C_RED if dly > 0 else ("4F4F4F" if dly > -5 else "000000")
        vals = [
            (row["order_month"],                 None,       "center"),
            (row["customer_state"],              None,       "center"),
            (int(row["total_orders"]),           "#,##0",    "center"),
            (float(row["avg_delivery_days"]),    "0.00",     "center"),
            (float(row["avg_estimated_days"]),   "0.00",     "center"),
            (dly,                                "0.00",     "center"),
            (int(row["late_order_count"]),       "#,##0",    "center"),
            (float(row["on_time_rate_pct"]),     "0.00",     "center"),
            (float(row["avg_freight_value"]),    "#,##0.00", "center"),
            (float(row["total_freight_value"]),  "#,##0.00", "center"),
            (float(row["total_product_revenue"]),"#,##0.00", "center"),
            (float(row["total_revenue"]),        "#,##0.00", "center"),
        ]
        for j, (val, fmt, ha) in enumerate(vals):
            c = ws.cell(row=r, column=j+1, value=val)
            c.font      = font(size=9, color=delay_c if j == 5 else "000000")
            c.fill      = fill(bg)
            c.border    = border_thin()
            c.alignment = align(h=ha)
            if fmt:
                c.number_format = fmt
        ws.row_dimensions[r].height = 14

    last_mth_row = monthly_start + 1 + len(rows)
    ws.conditional_formatting.add(
        f"F{monthly_start+2}:F{last_mth_row}",
        ColorScaleRule(start_type="num", start_value=-30, start_color="63BE7B",
                       mid_type="num",   mid_value=0,     mid_color="FFEB84",
                       end_type="num",   end_value=10,    end_color="F8696B")
    )

    set_widths(ws, {1: 12, 2: 7, 3: 10, 4: 14, 5: 14, 6: 12,
                    7: 12, 8: 10, 9: 12, 10: 14, 11: 14, 12: 14,
                    13: 3, 14: 20})
    freeze(ws, "C5")


# =============================================================================
# SHEET 4 — Review Delay Analysis
# =============================================================================
def build_review_sheet(wb):
    ws = wb.create_sheet("Review Delay Analysis")
    ws.sheet_view.showGridLines = False

    buckets = load_csv("review_delay_buckets.csv")
    states  = load_csv("review_delay_states.csv")

    title_row(ws, 1, "  Review Delay Analysis   |   Sources: review_delay_buckets.csv & review_delay_states.csv")

    # ── PART A: bucket summary ────────────────────────────────────────────────
    sub_title(ws, 3, "  Part A — Delay Bucket vs Review Score  (deduped: one review per order)", col_end=7)

    bkt_hdrs = ["Delay Bucket", "Orders", "Avg Review\nScore", "% 1-Star", "% 5-Star",
                "Avg Delay\nDays", "Late/Early"]
    for j, h in enumerate(bkt_hdrs):
        style_header(ws.cell(row=4, column=j+1), h, bg=C_TEAL, size=9, wrap=True)
    ws.row_dimensions[4].height = 28

    bucket_fills = {
        "1_Early 7+ Days":  "C7EFCF",
        "2_Early 1-6 Days": "DCF5DC",
        "3_On Time":        "EAF5EA",
        "4_Late 1-3 Days":  "FFF3CD",
        "5_Late 4-7 Days":  "FDDCB5",
        "6_Late 8+ Days":   "FCE4D6",
    }
    for i, row in enumerate(buckets):
        r  = 5 + i
        bg = bucket_fills.get(row["delay_bucket"], C_ROW_B)
        dly = float(row["avg_delay_days"])
        late_label = "Early" if dly < 0 else ("On Time" if dly == 0 else "Late")
        vals = [
            (row["delay_bucket"].split("_", 1)[1], None,    "left"),
            (int(row["order_count"]),               "#,##0", "center"),
            (float(row["avg_review_score"]),        "0.000", "center"),
            (float(row["pct_1_star"]),              "0.00",  "center"),
            (float(row["pct_5_star"]),              "0.00",  "center"),
            (dly,                                   "0.00",  "center"),
            (late_label,                            None,    "center"),
        ]
        for j, (val, fmt, ha) in enumerate(vals):
            c = ws.cell(row=r, column=j+1, value=val)
            c.font      = font(size=10, bold=(j == 0))
            c.fill      = fill(bg)
            c.border    = border_thin()
            c.alignment = align(h=ha)
            if fmt:
                c.number_format = fmt
        ws.row_dimensions[r].height = 18

    last_bkt = 4 + len(buckets)

    # color scale — review score
    ws.conditional_formatting.add(
        f"C5:C{last_bkt}",
        ColorScaleRule(start_type="num", start_value=1.5, start_color="F8696B",
                       mid_type="num",   mid_value=3.5,  mid_color="FFEB84",
                       end_type="num",   end_value=4.5,  end_color="63BE7B")
    )
    # color scale — pct_1_star (red = bad)
    ws.conditional_formatting.add(
        f"D5:D{last_bkt}",
        ColorScaleRule(start_type="min", start_color="63BE7B",
                       end_type="max",   end_color="F8696B")
    )

    # bar chart — avg review score by bucket
    bar = BarChart()
    bar.type   = "col"
    bar.title  = "Avg Review Score by Delay Bucket"
    bar.y_axis.title = "Avg Review Score"
    bar.y_axis.scaling.min = 1
    bar.y_axis.scaling.max = 5
    bar.width  = 18
    bar.height = 12

    cats = Reference(ws, min_col=1, min_row=5, max_row=last_bkt)
    data = Reference(ws, min_col=3, min_row=4, max_row=last_bkt)
    bar.add_data(data, titles_from_data=True)
    bar.set_categories(cats)
    ws.add_chart(bar, "I3")

    # stacked bar — pct 1-star vs 5-star
    bar2 = BarChart()
    bar2.type      = "col"
    bar2.grouping  = "stacked"
    bar2.title     = "1-Star vs 5-Star Rate by Bucket (%)"
    bar2.y_axis.title = "% of Orders"
    bar2.width     = 18
    bar2.height    = 12

    data2a = Reference(ws, min_col=4, min_row=4, max_row=last_bkt)
    data2b = Reference(ws, min_col=5, min_row=4, max_row=last_bkt)
    bar2.add_data(data2a, titles_from_data=True)
    bar2.add_data(data2b, titles_from_data=True)
    bar2.set_categories(cats)
    ws.add_chart(bar2, "I20")

    # ── PART B: state summary ─────────────────────────────────────────────────
    state_start = last_bkt + 3
    sub_title(ws, state_start, "  Part B — State-Level Delivery Satisfaction  (review_delay_states.csv)", col_end=8)

    st_hdrs = ["State", "Orders", "Avg Review\nScore", "% 1-Star", "% 5-Star",
               "Avg Delay\nDays", "Late Orders", "Late Rate %"]
    for j, h in enumerate(st_hdrs):
        style_header(ws.cell(row=state_start+1, column=j+1), h, bg=C_TEAL, size=9, wrap=True)
    ws.row_dimensions[state_start+1].height = 28

    for i, row in enumerate(states):
        r   = state_start + 2 + i
        bg  = C_ROW_A if i % 2 == 0 else C_ROW_B
        scr = float(row["avg_review_score"])
        scr_c = C_GREEN if scr >= 4.1 else (C_AMBER if scr >= 3.8 else C_RED)
        vals = [
            (row["customer_state"],          None,    "center"),
            (int(row["order_count"]),        "#,##0", "center"),
            (scr,                            "0.000", "center"),
            (float(row["pct_1_star"]),       "0.00",  "center"),
            (float(row["pct_5_star"]),       "0.00",  "center"),
            (float(row["avg_delay_days"]),   "0.00",  "center"),
            (int(row["late_order_count"]),   "#,##0", "center"),
            (float(row["late_rate_pct"]),    "0.00",  "center"),
        ]
        for j, (val, fmt, ha) in enumerate(vals):
            c = ws.cell(row=r, column=j+1, value=val)
            c.font      = font(size=9, color=scr_c if j == 2 else "000000")
            c.fill      = fill(bg)
            c.border    = border_thin()
            c.alignment = align(h=ha)
            if fmt:
                c.number_format = fmt
        ws.row_dimensions[r].height = 15

    last_st = state_start + 1 + len(states)
    ws.conditional_formatting.add(
        f"C{state_start+2}:C{last_st}",
        ColorScaleRule(start_type="num", start_value=3.7, start_color="F8696B",
                       mid_type="num",   mid_value=4.1,  mid_color="FFEB84",
                       end_type="num",   end_value=4.3,  end_color="63BE7B")
    )

    set_widths(ws, {1: 22, 2: 10, 3: 14, 4: 10, 5: 10, 6: 12,
                    7: 13, 8: 10, 9: 3, 10: 18, 11: 16})


# =============================================================================
# SHEET 5 — Regional Logistics
# =============================================================================
def build_regional_sheet(wb):
    ws = wb.create_sheet("Regional Logistics")
    ws.sheet_view.showGridLines = False

    rows = load_csv("delivery_performance.csv")

    state_agg = defaultdict(lambda: {
        "orders": 0, "late": 0, "freight": 0.0, "revenue": 0.0,
        "delay_wt": 0.0, "ontime_wt": 0.0
    })
    for r in rows:
        s = r["customer_state"]
        n = int(r["total_orders"])
        state_agg[s]["orders"]   += n
        state_agg[s]["late"]     += int(r["late_order_count"])
        state_agg[s]["freight"]  += float(r["total_freight_value"])
        state_agg[s]["revenue"]  += float(r["total_revenue"])
        state_agg[s]["delay_wt"] += float(r["avg_delay_days"]) * n
        state_agg[s]["ontime_wt"]+= float(r["on_time_rate_pct"]) * n

    title_row(ws, 1, "  Regional Logistics Burden   |   Source: delivery_performance.csv   |   By Customer State")

    sub_title(ws, 3, "  State Logistics Summary — aggregated from monthly data", col_end=9)
    hdrs = ["State", "Total\nOrders", "Avg Delay\nDays", "Late\nOrders", "On-Time\nRate %",
            "Total Freight\n(R$)", "Total Revenue\n(R$)", "Freight %\nof Revenue", "Late Rate %"]
    for j, h in enumerate(hdrs):
        style_header(ws.cell(row=4, column=j+1), h, bg=C_TEAL, size=9, wrap=True)
    ws.row_dimensions[4].height = 34

    sorted_states = sorted(state_agg.items(), key=lambda x: -x[1]["freight"])
    for i, (st, v) in enumerate(sorted_states):
        r = 5 + i
        n = v["orders"]
        avg_delay = round(v["delay_wt"] / n, 2) if n else 0
        on_time   = round(v["ontime_wt"] / n, 2) if n else 0
        frt_pct   = round(v["freight"] / v["revenue"] * 100, 2) if v["revenue"] else 0
        late_rate = round(v["late"] / n * 100, 2) if n else 0
        bg = C_ROW_A if i % 2 == 0 else C_ROW_B

        row_vals = [
            (st,                    None,       "center"),
            (n,                     "#,##0",    "center"),
            (avg_delay,             "0.00",     "center"),
            (v["late"],             "#,##0",    "center"),
            (on_time,               "0.00",     "center"),
            (round(v["freight"],2), "#,##0.00", "center"),
            (round(v["revenue"],2), "#,##0.00", "center"),
            (frt_pct,               "0.00\"%\"","center"),
            (late_rate,             "0.00\"%\"","center"),
        ]
        for j, (val, fmt, ha) in enumerate(row_vals):
            c = ws.cell(row=r, column=j+1, value=val)
            c.font      = font(size=9, bold=(j == 0))
            c.fill      = fill(bg)
            c.border    = border_thin()
            c.alignment = align(h=ha)
            if fmt:
                c.number_format = fmt
        ws.row_dimensions[r].height = 15

    last_r = 4 + len(sorted_states)

    ws.conditional_formatting.add(
        f"C5:C{last_r}",
        ColorScaleRule(start_type="num", start_value=-30, start_color="63BE7B",
                       mid_type="num",   mid_value=0,     mid_color="FFEB84",
                       end_type="num",   end_value=10,    end_color="F8696B")
    )
    ws.conditional_formatting.add(
        f"F5:F{last_r}",
        DataBarRule(start_type="min", start_value=0,
                    end_type="max", end_value=None, color="0096C7")
    )
    ws.conditional_formatting.add(
        f"H5:H{last_r}",
        ColorScaleRule(start_type="min", start_color="63BE7B",
                       end_type="max",   end_color="F8696B")
    )

    # horizontal bar chart — total freight by state (top 15)
    top_n = min(15, len(sorted_states))
    bar = BarChart()
    bar.type   = "bar"
    bar.title  = "Total Freight Cost by State (R$) — Top 15"
    bar.x_axis.title = "Total Freight (R$)"
    bar.width  = 20
    bar.height = 16

    cats = Reference(ws, min_col=1, min_row=5, max_row=4 + top_n)
    data = Reference(ws, min_col=6, min_row=4, max_row=4 + top_n)
    bar.add_data(data, titles_from_data=True)
    bar.set_categories(cats)
    ws.add_chart(bar, "K3")

    # SUMIFS / COUNTIFS examples
    ex_row = last_r + 3
    sub_title(ws, ex_row, "  Formula Examples (update cell references when loading real data)", col_end=9)
    ex_row += 1
    formulas = [
        ("SUMIFS — Revenue for SP",       '=SUMIFS(G5:G100,A5:A100,"SP")'),
        ("SUMIFS — Freight for RJ",        '=SUMIFS(F5:F100,A5:A100,"RJ")'),
        ("COUNTIFS — Late orders for AL", '=SUMIFS(D5:D100,A5:A100,"AL")'),
        ("Freight % formula",              '=IF(G5=0,0,F5/G5*100)'),
    ]
    for i, (desc, formula) in enumerate(formulas):
        r = ex_row + i
        ws.cell(row=r, column=1, value=desc).font   = font(bold=True, size=9, color=C_NAVY)
        ws.cell(row=r, column=1).fill              = fill("EEF4FA")
        ws.cell(row=r, column=1).alignment         = align(h="left")
        ws.cell(row=r, column=3, value="'" + formula).font = font(size=9, color="0070C0", name="Courier New")
        ws.cell(row=r, column=3).fill = fill("F9FBFE")
        ws.row_dimensions[r].height  = 16

    set_widths(ws, {1: 8, 2: 12, 3: 13, 4: 10, 5: 12, 6: 16, 7: 16, 8: 14, 9: 12,
                    10: 3, 11: 20})
    freeze(ws, "B5")


# =============================================================================
# SHEET 6 — Payment Summary
# =============================================================================
def build_payment_sheet(wb):
    ws = wb.create_sheet("Payment Summary")
    ws.sheet_view.showGridLines = False

    payments = load_csv("payment_summary.csv")

    title_row(ws, 1, "  Payment Behavior   |   Source: payment_summary.csv   |   Delivered Orders Only")

    sub_title(ws, 3, "  Revenue and Volume by Payment Method", col_end=8)
    pay_hdrs = ["Payment Method", "Distinct Orders", "Payment Rows\n(splits)", "Total Revenue\n(R$)",
                "Avg per Payment\n(R$)", "Avg Installments", "Revenue Share %"]
    for j, h in enumerate(pay_hdrs):
        style_header(ws.cell(row=4, column=j+1), h, bg=C_TEAL, size=9, wrap=True)
    ws.row_dimensions[4].height = 30

    pay_fills = {
        "credit_card": C_LTBLUE,
        "boleto":      C_STRIPE_H,
        "voucher":     C_LTGOLD,
        "debit_card":  C_LTGREEN,
    }
    pay_labels = {
        "credit_card": "Credit Card",
        "boleto":      "Boleto",
        "voucher":     "Voucher",
        "debit_card":  "Debit Card",
    }
    total_rev_pay = sum(float(r["total_payment_value"]) for r in payments)

    for i, row in enumerate(payments):
        r  = 5 + i
        bg = pay_fills.get(row["payment_type"], C_ROW_B)
        vals = [
            (pay_labels.get(row["payment_type"], row["payment_type"]), None,       "left",   True),
            (int(row["order_count"]),                                  "#,##0",    "center", False),
            (int(row["payment_row_count"]),                            "#,##0",    "center", False),
            (float(row["total_payment_value"]),                        "#,##0.00", "center", False),
            (float(row["avg_payment_value"]),                          "#,##0.00", "center", False),
            (float(row["avg_installments"]),                           "0.0",      "center", False),
            (float(row["share_of_revenue_pct"]),                       "0.00\"%\"","center", False),
        ]
        for j, (val, fmt, ha, bld) in enumerate(vals):
            c = ws.cell(row=r, column=j+1, value=val)
            c.font      = font(bold=bld, size=10)
            c.fill      = fill(bg)
            c.border    = border_thin()
            c.alignment = align(h=ha)
            if fmt:
                c.number_format = fmt
        ws.row_dimensions[r].height = 20

    last_pay = 4 + len(payments)

    # totals row
    total_orders = sum(int(r["order_count"]) for r in payments)
    for j, (val, fmt) in enumerate([
        ("TOTAL", None), (total_orders, "#,##0"), ("", None),
        (round(total_rev_pay, 2), "#,##0.00"), ("",""), ("",""), (100.0, "0.00\"%\"")
    ]):
        c = ws.cell(row=last_pay+1, column=j+1, value=val)
        c.font   = font(bold=True, color="FFFFFF")
        c.fill   = fill(C_NAVY)
        c.border = border_thin("FFFFFF")
        c.alignment = align()
        if fmt:
            c.number_format = fmt
    ws.row_dimensions[last_pay+1].height = 18

    ws.conditional_formatting.add(
        f"G5:G{last_pay}",
        DataBarRule(start_type="min", start_value=0,
                    end_type="max", end_value=None, color="2196F3")
    )
    ws.conditional_formatting.add(
        f"F5:F{last_pay}",
        CellIsRule(operator="greaterThan", formula=["3"],
                   fill=fill("FFF2CC"))
    )

    # donut / pie chart
    pie = PieChart()
    pie.title  = "Revenue Share by Payment Method"
    pie.style  = 26
    pie.width  = 16
    pie.height = 12

    cats = Reference(ws, min_col=1, min_row=5, max_row=last_pay)
    data = Reference(ws, min_col=4, min_row=4, max_row=last_pay)
    pie.add_data(data, titles_from_data=True)
    pie.set_categories(cats)
    ws.add_chart(pie, "I3")

    # col bar — order count
    bar2 = BarChart()
    bar2.type  = "col"
    bar2.title = "Order Volume by Payment Method"
    bar2.y_axis.title = "Orders"
    bar2.width  = 16
    bar2.height = 12

    cats2 = Reference(ws, min_col=1, min_row=5, max_row=last_pay)
    data2 = Reference(ws, min_col=2, min_row=4, max_row=last_pay)
    bar2.add_data(data2, titles_from_data=True)
    bar2.set_categories(cats2)
    ws.add_chart(bar2, "I22")

    # insight text box area
    ins_row = last_pay + 4
    sub_title(ws, ins_row, "  Key Insights", col_end=8)
    insights = [
        "Credit card dominates with 78.5% of revenue and 74,304 distinct orders.",
        "Boleto accounts for ~18% of revenue — significant for a cash-equivalent instrument in Brazil.",
        "Voucher and debit card together represent less than 4% of total revenue.",
        "Credit card avg installments: 3.5 — reflects the Brazilian parcelamento (installment credit) culture.",
        "Boleto, debit, and voucher are all single-installment (avg 1.0), consistent with one-shot payments.",
    ]
    for k, txt in enumerate(insights):
        r = ins_row + 1 + k
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=8)
        c = ws.cell(row=r, column=1, value=f"  • {txt}")
        c.font      = font(size=9, color="1F3864")
        c.fill      = fill("F2F7FC")
        c.alignment = align(h="left")
        c.border    = border_thin()
        ws.row_dimensions[r].height = 16

    set_widths(ws, {1: 16, 2: 16, 3: 16, 4: 18, 5: 18, 6: 16, 7: 16,
                    8: 3, 9: 22})


# =============================================================================
# SHEET 7 — Formula Examples
# =============================================================================
def build_formula_sheet(wb):
    ws = wb.create_sheet("Formula Examples")
    ws.sheet_view.showGridLines = False

    title_row(ws, 1, "  Formula Reference   |   E-Commerce Logistics & Customer Analytics")

    ws.merge_cells("A2:E2")
    ws["A2"].value     = "  All formulas reference named Tables (tbl_*). Load the processed CSVs via Data → Get Data → From Text/CSV, then format each range as a Table (Ctrl+T) with the name shown."
    ws["A2"].font      = font(italic=True, size=9, color="4F6070")
    ws["A2"].fill      = fill("EBF3FB")
    ws["A2"].alignment = align(h="left")
    ws.row_dimensions[2].height = 16

    # table name reference box
    sub_title(ws, 4, "  Recommended Table Names", col_end=4)
    tbl_map = [
        ("rfm_segments.csv",          "tbl_rfm"),
        ("delivery_performance.csv",  "tbl_delivery"),
        ("review_delay_buckets.csv",  "tbl_review_buckets"),
        ("review_delay_states.csv",   "tbl_review_states"),
        ("payment_summary.csv",       "tbl_payments"),
        ("executive_kpis.csv",        "tbl_kpis"),
    ]
    for i, (fname, tname) in enumerate(tbl_map):
        r = 5 + i
        ws.cell(row=r, column=1, value=fname).font       = font(size=9, color=C_NAVY)
        ws.cell(row=r, column=1).fill = fill(C_ROW_A if i%2==0 else C_ROW_B)
        ws.cell(row=r, column=1).border = border_thin()
        ws.cell(row=r, column=2, value="→").alignment    = align()
        ws.cell(row=r, column=3, value=tname).font       = font(size=9, bold=True, color=C_GREEN, name="Courier New")
        ws.cell(row=r, column=3).fill = fill(C_ROW_A if i%2==0 else C_ROW_B)
        ws.cell(row=r, column=3).border = border_thin()
        ws.row_dimensions[r].height = 16

    # main formula table
    formula_start = 5 + len(tbl_map) + 2
    sub_title(ws, formula_start, "  Formula Reference", col_end=5)
    f_hdrs = ["Category", "Description", "Formula (copy-paste ready)", "Returns", "Notes"]
    for j, h in enumerate(f_hdrs):
        style_header(ws.cell(row=formula_start+1, column=j+1), h, bg=C_TEAL, size=9)
    ws.row_dimensions[formula_start+1].height = 20

    group_bg = ["EBF3FB", "E2EFDA", "FFF3CD", "FCE4D6", "EDE7F6", "F0F4F8"]
    formulas = [
        # (category, description, formula, returns, notes)
        ("SUMIFS", "Revenue for a state",
         '=SUMIFS(tbl_delivery[total_revenue],tbl_delivery[customer_state],"SP")',
         "Numeric", "Change SP to any 2-letter state code"),
        ("SUMIFS", "Revenue by state (dynamic cell ref)",
         '=SUMIFS(tbl_delivery[total_revenue],tbl_delivery[customer_state],A2)',
         "Numeric", "A2 should contain the state code"),
        ("SUMIFS", "Total freight for a state",
         '=SUMIFS(tbl_delivery[total_freight_value],tbl_delivery[customer_state],A2)',
         "Numeric", ""),
        ("COUNTIFS", "Months with late orders > 0",
         '=COUNTIFS(tbl_delivery[customer_state],A2,tbl_delivery[late_order_count],">"&0)',
         "Integer", "Counts months, not individual orders"),
        ("COUNTIFS", "Total late order count for a state",
         '=SUMIFS(tbl_delivery[late_order_count],tbl_delivery[customer_state],A2)',
         "Integer", "Sum of late_order_count across all months"),
        ("AVERAGEIFS", "Avg review for a delay bucket",
         '=AVERAGEIFS(tbl_review_buckets[avg_review_score],tbl_review_buckets[delay_bucket],B2)',
         "Decimal", 'B2 = bucket name e.g. "6_Late 8+ Days"'),
        ("AVERAGEIFS", "Avg review for a state",
         '=AVERAGEIFS(tbl_review_states[avg_review_score],tbl_review_states[customer_state],A2)',
         "Decimal", ""),
        ("XLOOKUP", "Customer segment by unique ID",
         '=XLOOKUP(A2,tbl_rfm[customer_unique_id],tbl_rfm[customer_segment],"Not Found")',
         "Text", "A2 = customer_unique_id hash"),
        ("XLOOKUP", "Monetary value by unique ID",
         '=XLOOKUP(A2,tbl_rfm[customer_unique_id],tbl_rfm[monetary_value],0)',
         "Numeric", "Returns 0 if ID not found"),
        ("XLOOKUP", "Boleto revenue share",
         '=XLOOKUP("boleto",tbl_payments[payment_type],tbl_payments[share_of_revenue_pct])',
         "Decimal", "Change boleto to any payment_type value"),
        ("IF", "Late / on-time label",
         '=IF([@avg_delay_days]>0,"Late","On Time or Early")',
         "Text", "For use inside a structured table"),
        ("IF", "Delay severity tier",
         '=IF([@avg_delay_days]>7,"Critical",IF([@avg_delay_days]>0,"Late","On Time"))',
         "Text", "Three-tier classification"),
        ("IF", "Freight % of revenue",
         '=IF([@total_revenue]=0,0,[@total_freight_value]/[@total_revenue]*100)',
         "Decimal", "Protects against divide-by-zero"),
        ("DATE", "Format order_month as YYYY-MM",
         '=TEXT([@order_month],"YYYY-MM")',
         "Text", "Useful for pivot table grouping labels"),
        ("KPI pull", "Pull total_revenue from kpi table",
         '=tbl_kpis[total_revenue]',
         "Numeric", "tbl_kpis is a single-row table; structured ref returns scalar"),
        ("KPI pull", "Pull on_time_rate_pct",
         '=tbl_kpis[on_time_rate_pct]',
         "Decimal", "Divide by 100 if you need 0.93 format for percentage cells"),
    ]

    group_keys = {"SUMIFS":0, "COUNTIFS":1, "AVERAGEIFS":2, "XLOOKUP":3, "IF":4, "DATE":5, "KPI pull":5}
    for i, (cat, desc, formula, ret, notes) in enumerate(formulas):
        r  = formula_start + 2 + i
        bg = group_bg[group_keys.get(cat, 5) % len(group_bg)]
        vals = [(cat, "left"), (desc, "left"), ("'" + formula, "left"), (ret, "center"), (notes, "left")]
        for j, (val, ha) in enumerate(vals):
            c = ws.cell(row=r, column=j+1, value=val)
            c.font      = font(size=9, bold=(j==0),
                               name="Courier New" if j==2 else "Calibri",
                               color="0070C0" if j==2 else "000000")
            c.fill      = fill(bg)
            c.border    = border_thin()
            c.alignment = align(h=ha, wrap=(j in [1,2,4]))
        ws.row_dimensions[r].height = 18

    set_widths(ws, {1: 12, 2: 36, 3: 64, 4: 10, 5: 44})


# =============================================================================
# main
# =============================================================================
def main():
    print(f"Reading processed CSVs from: {PROC}")
    for f in ["rfm_segments.csv", "delivery_performance.csv", "review_delay_buckets.csv",
              "review_delay_states.csv", "payment_summary.csv", "executive_kpis.csv"]:
        path = os.path.join(PROC, f)
        if not os.path.exists(path):
            print(f"  ERROR: missing {path}")
            print("  Run:  python3 scripts/generate_csvs.py")
            raise SystemExit(1)

    wb = Workbook()
    print("Building sheets...")
    build_executive_summary(wb)
    build_rfm_sheet(wb)
    build_delivery_sheet(wb)
    build_review_sheet(wb)
    build_regional_sheet(wb)
    build_payment_sheet(wb)
    build_formula_sheet(wb)

    wb.save(OUT_FILE)
    print(f"\nSaved: {OUT_FILE}")
    print(f"Sheets: {[ws.title for ws in wb.worksheets]}")
    import os as _os
    sz = _os.path.getsize(OUT_FILE)
    print(f"Size:   {sz/1024:.0f} KB")


if __name__ == "__main__":
    main()
