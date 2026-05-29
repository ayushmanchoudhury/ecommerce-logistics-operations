"""
Generates a complete Tableau workbook package (.twbx) based on the exact XML
schema produced by Tableau Desktop 2026.1 on macOS.

Run from project root:
    python python/generate_twbx.py

Output: tableau/ecommerce_logistics.twbx
"""

import hashlib
import re
import uuid
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR     = PROJECT_ROOT / "data" / "tableau"
OUT_TWB      = PROJECT_ROOT / "tableau" / "ecommerce_logistics.twb"
OUT_TWBX     = PROJECT_ROOT / "tableau" / "ecommerce_logistics.twbx"

# ── Column schemas ─────────────────────────────────────────────────────────────
# (field_name, datatype, role, type, caption)

STATE_COLS = [
    ("customer_state",    "string",  "dimension", "nominal",      "Customer State"),
    ("total_orders",      "integer", "measure",   "quantitative", "Total Orders"),
    ("total_revenue",     "real",    "measure",   "quantitative", "Total Revenue"),
    ("total_freight",     "real",    "measure",   "quantitative", "Total Freight"),
    ("avg_delivery_days", "real",    "measure",   "quantitative", "Avg Delivery Days"),
    ("avg_delay_days",    "real",    "measure",   "quantitative", "Avg Delay Days"),
    ("late_orders",       "integer", "measure",   "quantitative", "Late Orders"),
    ("on_time_rate_pct",  "real",    "measure",   "quantitative", "On-Time Rate Pct"),
    ("avg_review_score",  "real",    "measure",   "quantitative", "Avg Review Score"),
    ("pct_1_star",        "real",    "measure",   "quantitative", "Pct 1 Star"),
    ("pct_5_star",        "real",    "measure",   "quantitative", "Pct 5 Star"),
    ("late_rate_pct",     "real",    "measure",   "quantitative", "Late Rate Pct"),
]

MONTHLY_COLS = [
    ("order_month",       "date",    "dimension", "ordinal",      "Order Month"),
    ("total_orders",      "integer", "measure",   "quantitative", "Total Orders"),
    ("total_revenue",     "real",    "measure",   "quantitative", "Total Revenue"),
    ("late_orders",       "integer", "measure",   "quantitative", "Late Orders"),
    ("avg_delivery_days", "real",    "measure",   "quantitative", "Avg Delivery Days"),
    ("avg_delay_days",    "real",    "measure",   "quantitative", "Avg Delay Days"),
    ("on_time_rate_pct",  "real",    "measure",   "quantitative", "On-Time Rate Pct"),
]

BUCKET_COLS = [
    ("sort_order",       "integer", "dimension", "ordinal",      "Sort Order"),
    ("bucket_label",     "string",  "dimension", "nominal",      "Delay Bucket"),
    ("order_count",      "integer", "measure",   "quantitative", "Order Count"),
    ("avg_review_score", "real",    "measure",   "quantitative", "Avg Review Score"),
    ("pct_1_star",       "real",    "measure",   "quantitative", "Pct 1 Star"),
    ("pct_5_star",       "real",    "measure",   "quantitative", "Pct 5 Star"),
    ("avg_delay_days",   "real",    "measure",   "quantitative", "Avg Delay Days"),
]

RFM_COLS = [
    ("Customer ID",        "string",  "dimension", "nominal",      "Customer ID"),
    ("Last Purchase Date", "date",    "dimension", "ordinal",      "Last Purchase Date"),
    ("Recency Days",       "integer", "measure",   "quantitative", "Recency Days"),
    ("Frequency",          "integer", "measure",   "quantitative", "Frequency"),
    ("Monetary Value",     "real",    "measure",   "quantitative", "Monetary Value"),
    ("R Score",            "integer", "measure",   "quantitative", "R Score"),
    ("F Score",            "integer", "measure",   "quantitative", "F Score"),
    ("M Score",            "integer", "measure",   "quantitative", "M Score"),
    ("RFM Total",          "integer", "measure",   "quantitative", "RFM Total"),
    ("Customer Segment",   "string",  "dimension", "nominal",      "Customer Segment"),
    ("Reference Date",     "date",    "dimension", "ordinal",      "Reference Date"),
]

KPI_COLS = [
    ("total_delivered_orders",   "integer", "measure",   "quantitative", "Total Delivered Orders"),
    ("unique_customers",         "integer", "measure",   "quantitative", "Unique Customers"),
    ("total_revenue",            "real",    "measure",   "quantitative", "Total Revenue"),
    ("total_freight",            "real",    "measure",   "quantitative", "Total Freight"),
    ("avg_delivery_days",        "real",    "measure",   "quantitative", "Avg Delivery Days"),
    ("avg_delay_days",           "real",    "measure",   "quantitative", "Avg Delay Days"),
    ("late_orders",              "integer", "measure",   "quantitative", "Late Orders"),
    ("on_time_rate_pct",         "real",    "measure",   "quantitative", "On-Time Rate Pct"),
    ("avg_review_score",         "real",    "measure",   "quantitative", "Avg Review Score"),
    ("top_revenue_state",        "string",  "dimension", "nominal",      "Top Revenue State"),
    ("worst_delay_state",        "string",  "dimension", "nominal",      "Worst Delay State"),
    ("most_common_payment_type", "string",  "dimension", "nominal",      "Most Common Payment"),
    ("repeat_customer_rate_pct", "real",    "measure",   "quantitative", "Repeat Customer Rate Pct"),
]

PAYMENT_COLS = [
    ("payment_type",         "string",  "dimension", "nominal",      "Payment Type"),
    ("order_count",          "integer", "measure",   "quantitative", "Order Count"),
    ("total_payment_value",  "real",    "measure",   "quantitative", "Total Payment Value"),
    ("avg_payment_value",    "real",    "measure",   "quantitative", "Avg Payment Value"),
    ("share_of_revenue_pct", "real",    "measure",   "quantitative", "Share of Revenue Pct"),
]

# ODBC remote-type codes as Tableau actually uses them (from real TWB inspection)
REMOTE_TYPES = {"string": "129", "integer": "20", "real": "5", "date": "91"}

# Column-instance shelf expression parsing
_DERIVATION = {
    "NONE": "None", "SUM": "Sum", "AVG": "Avg", "CNT": "Count",
    "CNTD": "CountD", "MIN": "Min", "MAX": "Max",
    "YEAR": "Year", "MONTH": "Month", "DAY": "Day",
}
_KIND_TYPE = {"nk": "nominal", "ok": "quantitative", "qk": "quantitative"}


def _parse_shelf(expr: str):
    """Parse '[AGG:field name:kind]' → (agg, field, kind) or None."""
    m = re.match(r"^\[([A-Z]+):(.+):([a-z]+)\]$", expr.strip())
    return (m.group(1), m.group(2), m.group(3)) if m else None


# ── Helpers ────────────────────────────────────────────────────────────────────

def _s(el, **kw):
    for k, v in kw.items():
        el.set(k, str(v))
    return el


def _hash(seed: str) -> str:
    return hashlib.md5(seed.encode()).hexdigest()[:28]


def _obj_hash(seed: str) -> str:
    return hashlib.sha256(seed.encode()).hexdigest()[:32].upper()


def _uuid() -> str:
    return "{" + str(uuid.uuid4()).upper() + "}"


# ── Datasource XML (federated structure matching Tableau 2026.1) ───────────────

def datasource_xml(seed, caption, directory: Path, csv_filename: str,
                   columns, calcs=None):
    """
    Build a <datasource> using Tableau 2026.1's federated connection structure.
    Returns (element, federated_name) so worksheets can reference the name.
    """
    stem     = Path(csv_filename).stem
    csv_name = csv_filename if csv_filename.endswith(".csv") else csv_filename + ".csv"
    table_ref   = f"[{stem}#csv]"
    parent_name = f"[{csv_name}]"
    obj_id_str  = f"{csv_name}_{_obj_hash(seed)}"
    object_id   = f"[{obj_id_str}]"

    fed_name  = f"federated.{_hash('fed_' + seed)}"
    conn_name = f"textscan.{_hash('tscan_' + seed)}"

    ds = ET.Element("datasource")
    _s(ds, caption=caption, inline="true", name=fed_name, version="18.1")

    # ── Federated connection ──────────────────────────────────────────────────
    fed = ET.SubElement(ds, "connection")
    fed.set("class", "federated")

    nc_list = ET.SubElement(fed, "named-connections")
    nc = ET.SubElement(nc_list, "named-connection")
    _s(nc, caption=caption, name=conn_name)
    inner = ET.SubElement(nc, "connection")
    _s(inner, **{"class": "textscan"},
       directory=str(directory), filename=csv_name, password="", server="")

    # relation with schema columns
    rel = ET.SubElement(fed, "relation")
    _s(rel, connection=conn_name, name=csv_name, table=table_ref, type="table")
    cols_el = ET.SubElement(rel, "columns")
    _s(cols_el, **{"character-set": "UTF-8"}, header="yes",
       locale="en_US", separator=",")
    for i, (col, dtype, *_rest) in enumerate(columns):
        _s(ET.SubElement(cols_el, "column"), datatype=dtype, name=col, ordinal=str(i))

    # metadata-records
    meta = ET.SubElement(fed, "metadata-records")

    cap_rec = ET.SubElement(meta, "metadata-record")
    cap_rec.set("class", "capability")
    ET.SubElement(cap_rec, "remote-name")
    ET.SubElement(cap_rec, "remote-type").text = "0"
    ET.SubElement(cap_rec, "parent-name").text = parent_name
    ET.SubElement(cap_rec, "remote-alias")
    ET.SubElement(cap_rec, "aggregation").text = "Count"
    ET.SubElement(cap_rec, "contains-null").text = "true"
    attrs = ET.SubElement(cap_rec, "attributes")
    for aname, aval in [("character-set", '"UTF-8"'), ("collation", '"en_US"'),
                        ("field-delimiter", '","'), ("header-row", '"true"'),
                        ("locale", '"en_US"'), ("single-char", '""')]:
        a = ET.SubElement(attrs, "attribute")
        _s(a, datatype="string", name=aname)
        a.text = aval

    for i, (col, dtype, role, *_rest) in enumerate(columns):
        mr = ET.SubElement(meta, "metadata-record")
        mr.set("class", "column")
        ET.SubElement(mr, "remote-name").text = col
        ET.SubElement(mr, "remote-type").text = REMOTE_TYPES.get(dtype, "129")
        ET.SubElement(mr, "local-name").text = f"[{col}]"
        ET.SubElement(mr, "parent-name").text = parent_name
        ET.SubElement(mr, "remote-alias").text = col
        ET.SubElement(mr, "ordinal").text = str(i)
        ET.SubElement(mr, "local-type").text = dtype
        ET.SubElement(mr, "aggregation").text = "Sum" if role == "measure" else "Count"
        ET.SubElement(mr, "contains-null").text = "true"
        ET.SubElement(mr, "object-id").text = object_id

    # ── Datasource-level elements ─────────────────────────────────────────────
    ET.SubElement(ds, "aliases").set("enabled", "yes")

    # field columns (no calculated fields — avoids 2805CF18 internal crash)
    for col, dtype, role, vtype, cap in columns:
        c = ET.SubElement(ds, "column")
        _s(c, caption=cap, datatype=dtype, name=f"[{col}]", role=role, type=vtype)

    _s(ET.SubElement(ds, "layout"),
       **{"dim-ordering": "alphabetic", "measure-ordering": "alphabetic",
          "show-structure": "true"})

    return ds, fed_name


# ── Worksheet XML ──────────────────────────────────────────────────────────────

def worksheet_xml(name, fed_name, ds_caption, rows_expr, cols_expr,
                  mark_class="Bar"):
    """
    Structure confirmed from Tableau 2026.1 template:
      table > view (datasources + datasource-dependencies + aggregation)
            > style
            > panes > pane (selection-relaxation-option)
                         > view > breakdown
                         > mark (class)
            > rows
            > cols
      simple-id
    """
    ws = ET.Element("worksheet")
    ws.set("name", name)

    table = ET.SubElement(ws, "table")

    view = ET.SubElement(table, "view")
    dsources = ET.SubElement(view, "datasources")
    _s(ET.SubElement(dsources, "datasource"), caption=ds_caption, name=fed_name)

    # datasource-dependencies: column-instances resolve [AGG:field:kind] shelf refs.
    # Without these, Tableau crashes internally when rendering the view.
    deps = ET.SubElement(view, "datasource-dependencies")
    deps.set("datasource", fed_name)
    seen: set = set()
    for expr in [cols_expr, rows_expr]:
        if not expr or not expr.strip() or expr in seen:
            continue
        seen.add(expr)
        parsed = _parse_shelf(expr.strip())
        if not parsed:
            continue
        agg, field, kind = parsed
        ci = ET.SubElement(deps, "column-instance")
        _s(ci,
           column=f"[{field}]",
           derivation=_DERIVATION.get(agg, "None"),
           name=expr.strip(),
           pivot="key",
           type=_KIND_TYPE.get(kind, "quantitative"))

    _s(ET.SubElement(view, "aggregation"), value="true")

    ET.SubElement(table, "style")

    panes_el = ET.SubElement(table, "panes")
    pane = ET.SubElement(panes_el, "pane")
    pane.set("selection-relaxation-option", "selection-relaxation-allow")

    pane_view = ET.SubElement(pane, "view")
    _s(ET.SubElement(pane_view, "breakdown"), value="auto")

    ET.SubElement(pane, "mark").set("class", mark_class)

    ET.SubElement(table, "rows").text = rows_expr
    ET.SubElement(table, "cols").text = cols_expr

    ET.SubElement(ws, "simple-id").set("uuid", _uuid())
    return ws


# ── Dashboard XML ──────────────────────────────────────────────────────────────

def dashboard_xml(name, sheets):
    """
    sheets: list of (ws_name, x_frac, y_frac, w_frac, h_frac) — fractions 0.0–1.0
    """
    db = ET.Element("dashboard")
    db.set("name", name)

    ET.SubElement(db, "style")
    _s(ET.SubElement(db, "size"),
       maxheight="900", maxwidth="1400", minheight="900", minwidth="1400")
    ET.SubElement(db, "datasources")

    zones_el = ET.SubElement(db, "zones")
    root = ET.SubElement(zones_el, "zone")
    _s(root, h="1000000", id="1", type="layout-flow", w="1000000", x="0", y="0")

    for i, (ws_name, x, y, w, h) in enumerate(sheets, start=2):
        z = ET.SubElement(root, "zone")
        _s(z, h=str(int(h * 1000000)), id=str(i), name=ws_name,
           w=str(int(w * 1000000)), x=str(int(x * 1000000)), y=str(int(y * 1000000)))

    dlayouts = ET.SubElement(db, "devicelayouts")
    phone = ET.SubElement(dlayouts, "devicelayout")
    phone.set("name", "Phone")
    _s(ET.SubElement(phone, "size"),
       maxheight="-1", maxwidth="375", minheight="-1", minwidth="320",
       **{"sizing-mode": "vscroll"})
    pz = ET.SubElement(ET.SubElement(phone, "zones"), "zone")
    _s(pz, h="1000000", id="99", type="layout-flow", w="1000000", x="0", y="0")

    # simple-id is required at the end of every dashboard
    ET.SubElement(db, "simple-id").set("uuid", _uuid())

    return db


def window_xml(name, win_class="worksheet"):
    win = ET.Element("window")
    _s(win, **{"class": win_class}, maximized="true", name=name)
    cards = ET.SubElement(win, "cards")

    left = ET.SubElement(cards, "edge")
    left.set("name", "left")
    ls = ET.SubElement(left, "strip")
    ls.set("size", "160")
    for ct in ["pages", "filters", "marks"]:
        ET.SubElement(ls, "card").set("type", ct)

    top = ET.SubElement(cards, "edge")
    top.set("name", "top")
    for size, ct in [("2147483647", "columns"), ("2147483647", "rows"), ("31", "title")]:
        s = ET.SubElement(top, "strip")
        s.set("size", size)
        ET.SubElement(s, "card").set("type", ct)

    ET.SubElement(win, "simple-id").set("uuid", _uuid())
    return win


# ── Build workbook ─────────────────────────────────────────────────────────────

def build_workbook(data_dir: Path) -> ET.Element:
    wb = ET.Element("workbook")
    _s(wb, **{
        "original-version":  "18.1",
        "source-build":      "2026.1.2 (20261.26.0512.1636)",
        "source-platform":   "mac",
        "version":           "18.1",
        "xmlns:user":        "http://www.tableausoftware.com/xml/user",
    })

    # document-format-change-manifest (matches Tableau 2026.1)
    mf = ET.SubElement(wb, "document-format-change-manifest")
    for tag in ["AnimationOnByDefault", "MarkAnimation", "ObjectModelEncapsulateLegacy",
                "ObjectModelExtractV2", "ObjectModelTableType", "SchemaViewerObjectModel",
                "SheetIdentifierTracking", "WindowsPersistSimpleIdentifiers",
                "_.fcp.VConnDownstreamExtractsWithWarnings.true..."
                "VConnDownstreamExtractsWithWarnings"]:
        ET.SubElement(mf, tag)

    prefs = ET.SubElement(wb, "preferences")
    _s(ET.SubElement(prefs, "preference"), name="ui.encoding.shelf.height", value="24")
    _s(ET.SubElement(prefs, "preference"), name="ui.shelf.height", value="26")

    # ── Data sources ───────────────────────────────────────────────────────────
    ds_el = ET.SubElement(wb, "datasources")

    # No calculated fields — keeps datasources clean and avoids internal errors
    state_ds, state_fed = datasource_xml(
        "state", "State Analysis",
        data_dir, "tableau_state_analysis.csv", STATE_COLS)
    ds_el.append(state_ds)

    monthly_ds, monthly_fed = datasource_xml(
        "monthly", "Monthly Trend",
        data_dir, "tableau_monthly_trend.csv", MONTHLY_COLS)
    ds_el.append(monthly_ds)

    bucket_ds, bucket_fed = datasource_xml(
        "buckets", "Delay Buckets",
        data_dir, "tableau_delay_buckets.csv", BUCKET_COLS)
    ds_el.append(bucket_ds)

    rfm_ds, rfm_fed = datasource_xml(
        "rfm", "RFM Segments",
        data_dir, "tableau_rfm_segments.csv", RFM_COLS)
    ds_el.append(rfm_ds)

    kpi_ds, kpi_fed = datasource_xml(
        "kpis", "Executive KPIs",
        data_dir, "tableau_executive_kpis.csv", KPI_COLS)
    ds_el.append(kpi_ds)

    pay_ds, pay_fed = datasource_xml(
        "payment", "Payment Summary",
        data_dir, "tableau_payment_summary.csv", PAYMENT_COLS)
    ds_el.append(pay_ds)

    # ── Worksheets ─────────────────────────────────────────────────────────────
    ws_el  = ET.SubElement(wb, "worksheets")
    ws_names = []

    def add_ws(name, fed, caption, rows, cols, mark="Bar"):
        ws_el.append(worksheet_xml(name, fed, caption, rows, cols, mark))
        ws_names.append(name)

    # Shelf expressions use Tableau's column-instance format: [AGG:field:kind]
    # where kind is nk (nominal/string) or ok (ordered/numeric/date)
    add_ws("Monthly Orders Trend", monthly_fed, "Monthly Trend",
           "[SUM:total_orders:ok]",       "[NONE:order_month:ok]",        "Line")
    add_ws("Revenue by State",     state_fed,   "State Analysis",
           "[NONE:customer_state:nk]",    "[SUM:total_revenue:ok]")
    add_ws("Delay by State",       state_fed,   "State Analysis",
           "[NONE:customer_state:nk]",    "[AVG:avg_delay_days:ok]")
    add_ws("On-Time Rate by State",state_fed,   "State Analysis",
           "[NONE:customer_state:nk]",    "[AVG:on_time_rate_pct:ok]")
    add_ws("Score by Delay Bucket",bucket_fed,  "Delay Buckets",
           "[AVG:avg_review_score:ok]",   "[NONE:bucket_label:nk]")
    add_ws("State Delay vs Review",state_fed,   "State Analysis",
           "[AVG:avg_review_score:ok]",   "[AVG:avg_delay_days:ok]",      "Circle")
    add_ws("Segment Customer Count",rfm_fed,    "RFM Segments",
           "[NONE:Customer Segment:nk]",  "[CNT:Customer ID:ok]")
    add_ws("Segment Revenue",      rfm_fed,     "RFM Segments",
           "[NONE:Customer Segment:nk]",  "[SUM:Monetary Value:ok]")
    add_ws("Recency vs Monetary",  rfm_fed,     "RFM Segments",
           "[AVG:Monetary Value:ok]",     "[AVG:Recency Days:ok]",        "Circle")

    # ── Dashboards ─────────────────────────────────────────────────────────────
    db_el = ET.SubElement(wb, "dashboards")
    db_names = []

    def add_db(name, sheets):
        db_el.append(dashboard_xml(name, sheets))
        db_names.append(name)

    # Each dashboard uses sheets from ONE datasource only — avoids cross-source
    # action path mapping issues (error 2805CF18).
    # Dashboard 1: all state_analysis sheets
    add_db("State Delivery Analysis", [
        ("Revenue by State",       0.0,  0.0,  0.5,  0.5),
        ("Delay by State",         0.5,  0.0,  0.5,  0.5),
        ("On-Time Rate by State",  0.0,  0.5,  0.5,  0.5),
        ("State Delay vs Review",  0.5,  0.5,  0.5,  0.5),
    ])
    # Dashboard 2: all rfm_segments sheets
    add_db("Customer Segmentation", [
        ("Segment Customer Count", 0.0,  0.0,  0.5,  0.5),
        ("Segment Revenue",        0.5,  0.0,  0.5,  0.5),
        ("Recency vs Monetary",    0.0,  0.5,  1.0,  0.5),
    ])
    # Dashboard 3: monthly_trend only (Score by Delay Bucket stays as a worksheet tab)
    add_db("Monthly Trend", [
        ("Monthly Orders Trend",   0.0,  0.0,  1.0,  1.0),
    ])

    # ── Windows ────────────────────────────────────────────────────────────────
    wins_el = ET.SubElement(wb, "windows")
    wins_el.set("source-height", "30")
    for n in ws_names:
        wins_el.append(window_xml(n, "worksheet"))
    for n in db_names:
        wins_el.append(window_xml(n, "dashboard"))

    return wb


# ── Output ─────────────────────────────────────────────────────────────────────

def indent_xml(elem, level=0):
    pad = "\n" + "  " * level
    if len(elem):
        if not elem.text or not elem.text.strip():
            elem.text = pad + "  "
        if not elem.tail or not elem.tail.strip():
            elem.tail = pad
        for child in elem:
            indent_xml(child, level + 1)
        if not child.tail or not child.tail.strip():
            child.tail = pad
    else:
        if level and (not elem.tail or not elem.tail.strip()):
            elem.tail = pad


def main():
    if not DATA_DIR.exists() or not list(DATA_DIR.glob("*.csv")):
        print("ERROR: data/tableau/ missing or empty — run prepare_tableau_data.py first")
        return

    print("Building workbook (Tableau 2026.1 schema)...")
    wb = build_workbook(DATA_DIR)
    indent_xml(wb)

    twb_text = "<?xml version='1.0' encoding='utf-8' ?>\n" + \
               ET.tostring(wb, encoding="unicode")

    OUT_TWB.parent.mkdir(exist_ok=True)
    OUT_TWB.write_text(twb_text, encoding="utf-8")
    print(f"  TWB written: {OUT_TWB}")

    # Package as TWBX: update directory paths to TWBX-internal paths
    twbx_text = twb_text
    for csv in DATA_DIR.glob("*.csv"):
        # Replace absolute directory with the TWBX internal Data/Datasources path
        abs_dir = str(DATA_DIR).replace("\\", "/")
        twbx_text = twbx_text.replace(
            f'directory="{abs_dir}"',
            'directory="./Data/Datasources"'
        )
        twbx_text = twbx_text.replace(
            f"directory='{abs_dir}'",
            "directory='./Data/Datasources'"
        )

    print(f"\nPackaging {OUT_TWBX}...")
    with zipfile.ZipFile(OUT_TWBX, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(OUT_TWB.name, twbx_text)
        for csv in sorted(DATA_DIR.glob("*.csv")):
            zf.write(csv, f"Data/Datasources/{csv.name}")
            print(f"  + {csv.name}")

    size_mb = OUT_TWBX.stat().st_size / 1024 / 1024
    print(f"\nDone! {OUT_TWBX}  ({size_mb:.1f} MB)")
    print("\n  1. Open tableau/ecommerce_logistics.twbx in Tableau Desktop")
    print("  2. Three dashboards, 9 charts pre-built")
    print("  3. Export screenshots → screenshots/ folder")


if __name__ == "__main__":
    main()
