"""Skrip CLI untuk membersihkan visitor anonim lama yang tidak memiliki data tersimpan."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from repo.cart_repo import cleanup_stale_visitors
from repo.db import open_connection
from scripts.init_db import resolve_db_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Hapus visitor anonim lama tanpa aktivitas.")
    parser.add_argument("--days", type=int, default=30, help="Umur minimum dalam hari (bawaan: 30)")
    args = parser.parse_args()

    db_path = resolve_db_path()
    conn = open_connection(db_path)
    try:
        removed = cleanup_stale_visitors(conn, older_than_days=max(1, args.days))
        print(f"Visitor lama yang dihapus: {removed}")
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
