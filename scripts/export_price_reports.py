"""Ekspor laporan perubahan harga pengguna dari SQLite ke file CSV."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from repo.cart_repo import list_all_price_reports
from repo.db import open_connection
from scripts.init_db import resolve_db_path

CSV_FIELDS = (
    "id",
    "visitor_id",
    "menu_item_id",
    "menu_name",
    "vendor_name",
    "area_name",
    "price_min",
    "price_max",
    "catatan",
    "created_at",
)


def export_price_reports(db_path: str | Path | None = None, output_path: str | Path | None = None) -> Path:
    resolved_db = resolve_db_path(db_path)
    target = Path(output_path) if output_path else ROOT_DIR / "data" / "price_reports.csv"
    target.parent.mkdir(parents=True, exist_ok=True)

    conn = open_connection(resolved_db)
    try:
        rows = list_all_price_reports(conn)
    finally:
        conn.close()

    with target.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in CSV_FIELDS})

    return target


def main() -> int:
    parser = argparse.ArgumentParser(description="Ekspor tabel price_report ke CSV.")
    parser.add_argument("--db", default=None, help="Path database SQLite (opsional)")
    parser.add_argument("--output", default=None, help="Path file CSV keluaran (bawaan: data/price_reports.csv)")
    args = parser.parse_args()

    out = export_price_reports(db_path=args.db, output_path=args.output)
    print(f"Laporan harga diekspor ke: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
