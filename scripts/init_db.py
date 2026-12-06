"""Inisialisasi database SQLite dari data/schema.sql dan data/seed.sql."""

from __future__ import annotations

import os
import re
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "data" / "makanapa.db"
SCHEMA_PATH = BASE_DIR / "data" / "schema.sql"
SEED_PATH = BASE_DIR / "data" / "seed.sql"

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def resolve_db_path(db_path: str | Path | None = None) -> Path:
    if db_path is not None:
        return Path(db_path)
    env_path = os.environ.get("DATABASE_PATH")
    if env_path:
        p = Path(env_path)
        return p if p.is_absolute() else BASE_DIR / p
    return DEFAULT_DB_PATH


def init_database(db_path: str | Path | None = None, *, reset: bool = False) -> Path:
    target = resolve_db_path(db_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    if reset and target.exists():
        target.unlink()

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    seed_sql = SEED_PATH.read_text(encoding="utf-8")

    conn = sqlite3.connect(target)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(schema_sql)
        conn.executescript(seed_sql)

        invalid_dates = conn.execute(
            "SELECT id, name, price_updated_at FROM menu_item"
        ).fetchall()
        for row_id, name, updated in invalid_dates:
            if not updated or not DATE_RE.match(updated):
                raise ValueError(
                    f"Menu #{row_id} ({name}) wajib memiliki price_updated_at YYYY-MM-DD"
                )
        conn.commit()
    finally:
        conn.close()
    return target


if __name__ == "__main__":
    path = init_database()
    print(f"Database siap di: {path}")
