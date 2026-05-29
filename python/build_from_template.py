"""
Builds a ready-to-use Tableau workbook by extending your saved template TWB.

The template already has state_analysis connected (Tableau validated it).
This script clones that connection for the other 5 CSVs and adds blank
worksheets for each chart — you just drag fields in Tableau.

Run from project root:
    python python/build_from_template.py

Output: tableau/ecommerce_ready.twb
Open that file in Tableau Desktop — all 6 data sources will be connected.
"""

import copy
import hashlib
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
TEMPLATE     = PROJECT_ROOT / "data" / "tableau" / "tableau:template.twb"
DATA_DIR     = PROJECT_ROOT / "data" / "tableau"
OUTPUT       = PROJECT_ROOT / "tableau" / "ecommerce_ready.twb"

ADDITIONAL_SOURCES = [
    ("tableau_monthly_trend.csv",   "Monthly Trend"),
    ("tableau_delay_buckets.csv",   "Delay Buckets"),
    ("tableau_rfm_segments.csv",    "RFM Segments"),
    ("tableau_executive_kpis.csv",  "Executive KPIs"),
    ("tableau_payment_summary.csv", "Payment Summary"),
]

WORKSHEET_NAMES = [
    "Revenue by State",
    "Monthly Orders Trend",
    "Delay by State",
    "On-Time Rate by State",
    "Score by Delay Bucket",
    "State Delay vs Review",
    "Segment Customer Count",
    "Segment Revenue",
    "Recency vs Monetary",
]


def _hash(seed: str) -> str:
    return hashlib.md5(seed.encode()).hexdigest()[:28]


def _uuid() -> str:
    return "{" + str(uuid.uuid4()).upper() + "}"


def clone_datasource(template_ds: ET.Element, csv_file: str, caption: str) -> ET.Element:
    """
    Deep-copy the template datasource and update all connection references
    to point to a different CSV file. Strips the extract section so Tableau
    uses a live connection.
    """
    stem      = Path(csv_file).stem
    fed_hash  = _hash(f"fed_{stem}")
    tscan_hash = _hash(f"tscan_{stem}")
    fed_name  = f"federated.{fed_hash}"
    conn_name = f"textscan.{tscan_hash}"
    table_ref = f"[{stem}#csv]"
    csv_name  = csv_file

    ds = copy.deepcopy(template_ds)
    ds.set("caption", caption)
    ds.set("name", fed_name)

    # Remove extract — we don't have the Hyper file for other CSVs
    for ex in ds.findall("extract"):
        ds.remove(ex)

    # Update named-connection
    for nc in ds.findall(".//named-connection"):
        nc.set("caption", caption)
        nc.set("name", conn_name)

    # Update inner textscan connection
    for ic in ds.findall(".//named-connection/connection"):
        ic.set("filename", csv_name)
        ic.set("directory", str(DATA_DIR))

    # Update the relation (connection ref + table name + relation name)
    fed_conn = ds.find("connection[@class='federated']")
    if fed_conn is not None:
        for rel in fed_conn.findall("relation"):
            rel.set("connection", conn_name)
            rel.set("name", csv_name)
            rel.set("table", table_ref)
            # Clear out the old column definitions — Tableau will re-read them
            cols_el = rel.find("columns")
            if cols_el is not None:
                for c in list(cols_el):
                    cols_el.remove(c)

        # Clear old metadata-records — Tableau will regenerate from the CSV
        for mr_el in fed_conn.findall("metadata-records"):
            fed_conn.remove(mr_el)

    # Remove column definitions that reference old field names
    for col in list(ds.findall("column")):
        ds.remove(col)

    # Remove old object-graph (references old CSV name/IDs)
    for og in ds.findall("object-graph"):
        ds.remove(og)

    # Update aliases caption and internal object reference if present
    # (just remove the old internal object column — Tableau rebuilds it)
    for col in list(ds.findall("column")):
        if "__tableau_internal_object_id__" in col.get("name", ""):
            ds.remove(col)

    # Add back minimal aliases element
    if ds.find("aliases") is None:
        al = ET.SubElement(ds, "aliases")
        al.set("enabled", "yes")

    return ds


def clone_worksheet(template_ws: ET.Element, name: str) -> ET.Element:
    """Deep-copy the blank Sheet 1 and rename it."""
    ws = copy.deepcopy(template_ws)
    ws.set("name", name)
    # Give it a fresh UUID
    si = ws.find("simple-id")
    if si is not None:
        si.set("uuid", _uuid())
    return ws


def clone_window(template_win: ET.Element, name: str) -> ET.Element:
    """Deep-copy a window element and rename it."""
    win = copy.deepcopy(template_win)
    win.set("name", name)
    si = win.find("simple-id")
    if si is not None:
        si.set("uuid", _uuid())
    return win


def main():
    if not TEMPLATE.exists():
        print(f"ERROR: Template not found at {TEMPLATE}")
        print("Save a workbook from Tableau Desktop as data/tableau/template.twb first.")
        return

    print(f"Reading template: {TEMPLATE}")
    ET.register_namespace("user", "http://www.tableausoftware.com/xml/user")
    tree = ET.parse(TEMPLATE)
    root = tree.getroot()

    # ── Grab template building blocks ─────────────────────────────────────────
    datasources_el = root.find("datasources")
    template_ds = datasources_el.find("datasource[@inline='true']")
    if template_ds is None:
        print("ERROR: Could not find inline datasource in template.")
        return

    # Strip extract from the template datasource too.
    # Tableau Public requires extracts, but it needs to create fresh ones — the
    # temp .hyper file from the original save no longer exists. Removing it here
    # lets Tableau Public prompt "Create Extract" for all 6 sources at once.
    for ex in template_ds.findall("extract"):
        template_ds.remove(ex)
    print("Stripped stale extract from template datasource (state_analysis)")

    worksheets_el = root.find("worksheets")
    template_ws = worksheets_el.find("worksheet")
    if template_ws is None:
        print("ERROR: Could not find worksheet in template.")
        return

    windows_el = root.find("windows")
    template_win = windows_el.find("window") if windows_el is not None else None

    # ── Add additional data sources ───────────────────────────────────────────
    print("\nAdding data sources:")
    for csv_file, caption in ADDITIONAL_SOURCES:
        csv_path = DATA_DIR / csv_file
        if not csv_path.exists():
            print(f"  SKIP {caption} — {csv_file} not found (run prepare_tableau_data.py)")
            continue
        new_ds = clone_datasource(template_ds, csv_file, caption)
        datasources_el.append(new_ds)
        print(f"  + {caption}")

    # ── Add worksheets ─────────────────────────────────────────────────────────
    # Rename the existing "Sheet 1" to our first worksheet name
    template_ws.set("name", WORKSHEET_NAMES[0])
    si = template_ws.find("simple-id")
    if si is not None:
        si.set("uuid", _uuid())
    print(f"\nWorksheets:")
    print(f"  (renamed) {WORKSHEET_NAMES[0]}")

    for ws_name in WORKSHEET_NAMES[1:]:
        new_ws = clone_worksheet(template_ws, ws_name)
        worksheets_el.append(new_ws)
        print(f"  + {ws_name}")

    # ── Update windows ─────────────────────────────────────────────────────────
    if windows_el is not None and template_win is not None:
        template_win.set("name", WORKSHEET_NAMES[0])
        si = template_win.find("simple-id")
        if si is not None:
            si.set("uuid", _uuid())
        for ws_name in WORKSHEET_NAMES[1:]:
            new_win = clone_window(template_win, ws_name)
            windows_el.append(new_win)

    # Remove thumbnails — stale and regenerated by Tableau on open
    for thumb in root.findall("thumbnails"):
        root.remove(thumb)

    # ── Write output ───────────────────────────────────────────────────────────
    OUTPUT.parent.mkdir(exist_ok=True)
    twb_text = "<?xml version='1.0' encoding='utf-8' ?>\n" + \
               ET.tostring(root, encoding="unicode")
    OUTPUT.write_text(twb_text, encoding="utf-8")

    print(f"\nWritten: {OUTPUT}")
    print(f"\nNext steps (Tableau Public):")
    print(f"  1. Open tableau/ecommerce_ready.twb in Tableau Public")
    print(f"  2. Tableau will say 'data source is not an extract'")
    print(f"     → For EACH data source tab at the bottom: click the tab,")
    print(f"       then Data menu → Extract Data → Extract → save to data/tableau/")
    print(f"     → Do this for all 6 sources (state_analysis, monthly_trend, etc.)")
    print(f"  3. Once all 6 are extracts, you'll see {len(WORKSHEET_NAMES)} blank worksheet tabs")
    print(f"  4. Follow quick_build_guide.md to drag fields onto each sheet (~20 min)")
    print(f"  5. Server → Tableau Public → Save to Tableau Public → get shareable URL")
    print(f"  6. That URL goes on your resume and portfolio — no TWBX needed")


if __name__ == "__main__":
    main()
