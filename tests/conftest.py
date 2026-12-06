"""Fixture bersama untuk pytest (repo in-memory dan Flask test client)."""

from __future__ import annotations

from pathlib import Path
import sqlite3
import sys

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import create_app
from scripts.init_db import SCHEMA_PATH, SEED_PATH, init_database


@pytest.fixture()
def mem_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    conn.executescript(SEED_PATH.read_text(encoding="utf-8"))
    yield conn
    conn.close()


@pytest.fixture()
def app(tmp_path: Path):
    db_file = tmp_path / "test_makanapa.db"
    init_database(db_file)
    flask_app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret-key",
            "DATABASE_PATH": str(db_file),
        }
    )
    return flask_app


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def client2(app):
    return app.test_client()
