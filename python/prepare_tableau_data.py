"""
Prepares merged, Tableau-ready CSV files from processed data.
Output goes to data/tableau/ — connect these files in Tableau instead of the raw processed ones.
Run from project root: python python/prepare_tableau_data.py
"""

import pandas as pd
import os

PROCESSED = "data/processed"
OUT = "data/tableau"
os.makedirs(OUT, exist_ok=True)


def load():
    delivery = pd.read_csv(f"{PROCESSED}/delivery_performance.csv", parse_dates=["order_month"])
    rfm = pd.read_csv(f"{PROCESSED}/rfm_segments.csv", parse_dates=["last_purchase_date"])
    buckets = pd.read_csv(f"{PROCESSED}/review_delay_buckets.csv")
    states = pd.read_csv(f"{PROCESSED}/review_delay_states.csv")
    payment = pd.read_csv(f"{PROCESSED}/payment_summary.csv")
    kpis = pd.read_csv(f"{PROCESSED}/executive_kpis.csv")
    return delivery, rfm, buckets, states, payment, kpis


def make_state_analysis(delivery, states):
    """
    One row per state with all delivery + review metrics combined.
    Used by: Revenue by State, Delay Map, Late Rate by State, Scatter plots.
    """
    agg = delivery.groupby("customer_state").agg(
        total_orders=("total_orders", "sum"),
        total_revenue=("total_revenue", "sum"),
        total_freight=("total_freight_value", "sum"),
        avg_delivery_days=("avg_delivery_days", "mean"),
        avg_delay_days=("avg_delay_days", "mean"),
        late_orders=("late_order_count", "sum"),
        on_time_rate_pct=("on_time_rate_pct", "mean"),
    ).reset_index()

    review_cols = ["customer_state", "avg_review_score", "pct_1_star", "pct_5_star", "late_rate_pct"]
    merged = agg.merge(states[review_cols], on="customer_state", how="left")

    merged = merged.round(2)
    merged.to_csv(f"{OUT}/tableau_state_analysis.csv", index=False)
    print(f"  tableau_state_analysis.csv  — {len(merged)} rows (one per state)")


def make_monthly_trend(delivery):
    """
    National monthly totals — delivery_performance collapsed across states.
    Used by: Monthly Orders & On-Time Rate trend line.
    """
    monthly = delivery.groupby("order_month").agg(
        total_orders=("total_orders", "sum"),
        total_revenue=("total_revenue", "sum"),
        late_orders=("late_order_count", "sum"),
        avg_delivery_days=("avg_delivery_days", "mean"),
        avg_delay_days=("avg_delay_days", "mean"),
        on_time_rate_pct=("on_time_rate_pct", "mean"),
    ).reset_index()

    monthly = monthly.round(2)
    monthly.to_csv(f"{OUT}/tableau_monthly_trend.csv", index=False)
    print(f"  tableau_monthly_trend.csv   — {len(monthly)} rows (one per month)")


def make_delay_buckets(buckets):
    """
    Review scores by delay bucket with a clean display label and explicit sort order.
    Used by: Review Score by Delay Bucket bar chart, stacked bar chart.
    """
    out = buckets.copy()
    out["sort_order"] = out["delay_bucket"].str.extract(r"^(\d+)").astype(int)
    out["bucket_label"] = out["delay_bucket"].str.replace(r"^\d+_", "", regex=True)
    out = out.drop(columns=["delay_bucket"]).sort_values("sort_order")
    out = out[["sort_order", "bucket_label", "order_count", "avg_review_score",
               "pct_1_star", "pct_5_star", "avg_delay_days"]]
    out.to_csv(f"{OUT}/tableau_delay_buckets.csv", index=False)
    print(f"  tableau_delay_buckets.csv   — {len(out)} rows (one per delay bucket)")


def make_rfm(rfm):
    """
    RFM segments — rename columns to display-friendly names for Tableau.
    Used by: all three Dashboard 3 worksheets.
    """
    out = rfm.rename(columns={
        "customer_unique_id": "Customer ID",
        "last_purchase_date": "Last Purchase Date",
        "recency_days": "Recency Days",
        "frequency": "Frequency",
        "monetary_value": "Monetary Value",
        "r_score": "R Score",
        "f_score": "F Score",
        "m_score": "M Score",
        "rfm_total": "RFM Total",
        "customer_segment": "Customer Segment",
        "reference_date": "Reference Date",
    })
    out.to_csv(f"{OUT}/tableau_rfm_segments.csv", index=False)
    print(f"  tableau_rfm_segments.csv    — {len(out):,} rows (one per customer)")


def make_kpi_payment(kpis, payment):
    """
    KPIs and payment breakdown — both small tables, kept as-is.
    Used by: KPI cards, Payment breakdown chart.
    """
    kpis.to_csv(f"{OUT}/tableau_executive_kpis.csv", index=False)
    payment.to_csv(f"{OUT}/tableau_payment_summary.csv", index=False)
    print(f"  tableau_executive_kpis.csv  — {len(kpis)} row")
    print(f"  tableau_payment_summary.csv — {len(payment)} rows")


if __name__ == "__main__":
    print("Loading processed data...")
    delivery, rfm, buckets, states, payment, kpis = load()

    print(f"\nWriting Tableau-ready files to {OUT}/")
    make_state_analysis(delivery, states)
    make_monthly_trend(delivery)
    make_delay_buckets(buckets)
    make_rfm(rfm)
    make_kpi_payment(kpis, payment)

    print("\nDone. Connect these 6 files in Tableau from data/tableau/")
    print("State analysis and monthly trend replace delivery_performance + review_delay_states.")
