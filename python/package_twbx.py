"""
Packages a Tableau workbook (.twb) + data files into a .twbx file.

Usage:
  1. Build your dashboards in Tableau Desktop
  2. File → Save As → save as "ecommerce_logistics.twb" in the tableau/ folder
  3. Run: python python/package_twbx.py
  4. Open tableau/ecommerce_logistics.twbx on any machine

The script fixes the absolute data source paths inside the TWB so Tableau
can find the data files after extraction — that's the main cause of TWBX errors.
"""

import zipfile
import os
import re
import sys
from pathlib import Path

TWB_INPUT = Path("tableau/ecommerce_logistics.twb")
DATA_DIR = Path("data/tableau")
TWBX_OUTPUT = Path("tableau/ecommerce_logistics.twbx")

FALLBACK_DATA_DIRS = [
    Path("data/processed"),
    Path("data"),
]


def find_data_files():
    """Collect all CSV files from data/tableau/ (and fallbacks if needed)."""
    files = {}
    for search_dir in [DATA_DIR] + FALLBACK_DATA_DIRS:
        if search_dir.exists():
            for csv in search_dir.glob("*.csv"):
                if csv.name not in files:
                    files[csv.name] = csv
    return files


def fix_twb_paths(twb_content: str, available_files: dict) -> str:
    """
    Replace absolute or relative data source paths in the TWB XML with
    the path format Tableau expects inside a TWBX package.
    """
    def replace_path(match):
        full_match = match.group(0)
        filepath = match.group(1)
        filename = Path(filepath).name

        if filename in available_files or filename.lower().endswith(".csv"):
            # Use the internal TWBX path that Tableau resolves on extraction
            attr_name = match.group(0).split("=")[0]
            quote = match.group(0)[len(attr_name) + 1]
            return f'{attr_name}={quote}./Data/Datasources/{filename}{quote}'
        return full_match

    # Match filename="..." or filename='...' attributes
    pattern = r'filename=["\']([^"\']+\.csv)["\']'
    fixed = re.sub(pattern, replace_path, twb_content, flags=re.IGNORECASE)

    # Also fix directory attributes that appear alongside filename
    dir_pattern = r'directory=["\']([^"\']*)["\']'
    fixed = re.sub(dir_pattern, 'directory=""', fixed)

    return fixed


def package(twb_path: Path, data_files: dict, output_path: Path):
    if not twb_path.exists():
        print(f"\nERROR: {twb_path} not found.")
        print(f"In Tableau Desktop: File → Save As → save as '{twb_path.name}' in the tableau/ folder.")
        sys.exit(1)

    if not data_files:
        print("\nERROR: No CSV files found in data/tableau/ or data/processed/")
        print("Run python/prepare_tableau_data.py first.")
        sys.exit(1)

    print(f"Reading {twb_path}...")
    twb_content = twb_path.read_text(encoding="utf-8")

    print("Fixing data source paths...")
    fixed_content = fix_twb_paths(twb_content, data_files)

    changes = twb_content.count("filename=")
    print(f"  Found {changes} data source connection(s) in workbook")

    print(f"\nPackaging {output_path}...")
    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
        # Write the TWB with fixed paths
        twb_arcname = twb_path.stem + ".twb"
        zf.writestr(twb_arcname, fixed_content)

        # Write all data files into Data/Datasources/
        for filename, filepath in data_files.items():
            arcname = f"Data/Datasources/{filename}"
            zf.write(filepath, arcname)
            size_kb = filepath.stat().st_size / 1024
            print(f"  + {filename} ({size_kb:,.0f} KB)")

    size_mb = output_path.stat().st_size / 1024 / 1024
    print(f"\nCreated: {output_path}  ({size_mb:.1f} MB)")
    print("Share this file — it works on any machine with Tableau Desktop or Tableau Reader.")


if __name__ == "__main__":
    data_files = find_data_files()
    package(TWB_INPUT, data_files, TWBX_OUTPUT)
