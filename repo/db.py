"""Pembantu koneksi SQLite dan escaping query LIKE."""

from __future__ import annotations

import sqlite3
from pathlib import Path


def open_connection(db_path: str | Path) -> sqlite3.Connection:
    """Buka koneksi SQLite dengan Row factory dan foreign_keys aktif."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def escape_like(keyword: str) -> str:
    """Escape karakter khusus LIKE (backslash, %, _) sebelum dipakai di SQL."""
    return (
        keyword.replace("\\", "\\\\")
        .replace("%", "\\%")
        .replace("_", "\\_")
    )
