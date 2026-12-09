"""Ekspor laporan perubahan harga pengguna dari database ke file CSV."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys

from sqlalchemy.orm import Session

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from db.engine import create_db_engine, init_db
from db.repositories.cart_repo import list_all_price_reports

CSV_FIELDS = (
    "id",
    "user_id",
    "menu_item_id",
    "menu_name",
    "vendor_name",
    "area_name",
    "price_min",
    "price_max",
    "catatan",
    "created_at",
)


def export_price_reports(
    database_url: str | None = None,
    output_path: str | Path | None = None,
) -> Path:
    target = Path(output_path) if output_path else ROOT_DIR / "data" / "price_reports.csv"
    target.parent.mkdir(parents=True, exist_ok=True)

    engine = create_db_engine(database_url)
    init_db(engine, seed_catalog=False)
    try:
        with Session(engine) as session:
            rows = list_all_price_reports(session)
    finally:
        engine.dispose()

    with target.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for row in rows:
            values = {}
            for key in CSV_FIELDS:
                value = row.get(key, "")
                if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
                    value = "'" + value
                values[key] = value
            writer.writerow(values)

    return target


def main() -> int:
    parser = argparse.ArgumentParser(description="Ekspor tabel price_report ke CSV.")
    parser.add_argument("--db-url", default=None, help="URL database SQLAlchemy (opsional)")
    parser.add_argument("--output", default=None, help="Path file CSV keluaran (bawaan: data/price_reports.csv)")
    args = parser.parse_args()

    out = export_price_reports(database_url=args.db_url, output_path=args.output)
    print(f"Laporan harga diekspor ke: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
