"""Konfigurasi engine SQLAlchemy, inisialisasi skema, dan seed katalog awal."""

from __future__ import annotations

import os
from pathlib import Path
import sqlite3

from sqlalchemy import Engine, create_engine, event, inspect, select, text
from sqlalchemy.orm import Session, sessionmaker

from db.models import Area, Base, CatalogMenuItem, Vendor

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SQLITE_PATH = BASE_DIR / "data" / "maumakanapa.db"
SEED_SQL_PATH = BASE_DIR / "data" / "seed.sql"
SCHEMA_SQL_PATH = BASE_DIR / "data" / "schema.sql"


def resolve_database_url(database_url: str | None = None) -> str:
    """Ambil DATABASE_URL dari argumen, env, st.secrets, atau fallback SQLite lokal."""
    if database_url:
        return database_url
    env_url = os.environ.get("DATABASE_URL")
    if env_url and env_url.strip():
        return env_url.strip()
    try:
        import streamlit as st

        secret_url = st.secrets.get("DATABASE_URL")
        if secret_url and str(secret_url).strip():
            return str(secret_url).strip()
    except Exception:
        pass
    return f"sqlite:///{DEFAULT_SQLITE_PATH.as_posix()}"


def create_db_engine(database_url: str | None = None) -> Engine:
    """Buat SQLAlchemy Engine (mendukung SQLite lokal maupun PostgreSQL lewat DATABASE_URL)."""
    url = resolve_database_url(database_url)
    is_sqlite = url.startswith("sqlite")

    if is_sqlite and ":memory:" not in url:
        file_part = url.replace("sqlite:///", "", 1)
        if file_part:
            Path(file_part).parent.mkdir(parents=True, exist_ok=True)

    connect_args = {"check_same_thread": False} if is_sqlite else {}
    engine = create_engine(url, connect_args=connect_args, future=True, hide_parameters=True)

    if is_sqlite:
        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


def seed_catalog_if_empty(session: Session) -> None:
    """Isi katalog awal (11 area, 15 warung, 44 menu) dari data/seed.sql jika tabel area kosong."""
    has_area = session.execute(select(Area.id).limit(1)).first()
    if has_area is not None:
        return
    if not SCHEMA_SQL_PATH.exists() or not SEED_SQL_PATH.exists():
        return

    mem = sqlite3.connect(":memory:")
    mem.row_factory = sqlite3.Row
    try:
        mem.executescript(SCHEMA_SQL_PATH.read_text(encoding="utf-8"))
        mem.executescript(SEED_SQL_PATH.read_text(encoding="utf-8"))

        for r in mem.execute("SELECT id, slug, name, segment, note FROM area ORDER BY id").fetchall():
            session.add(Area(id=r["id"], slug=r["slug"], name=r["name"], segment=r["segment"], note=r["note"]))
        session.flush()

        for r in mem.execute(
            "SELECT id, name, area_id, vendor_type, location_note, open_time, close_time FROM vendor ORDER BY id"
        ).fetchall():
            session.add(
                Vendor(
                    id=r["id"],
                    name=r["name"],
                    area_id=r["area_id"],
                    vendor_type=r["vendor_type"],
                    location_note=r["location_note"],
                    open_time=r["open_time"],
                    close_time=r["close_time"],
                )
            )
        session.flush()

        for r in mem.execute(
            """
            SELECT id, vendor_id, name, jenis, price_min, price_max, kcal,
                   is_vegetarian, is_spicy, meal_sarapan, meal_siang, meal_malam,
                   photo, price_updated_at, is_active
            FROM menu_item ORDER BY id
            """
        ).fetchall():
            session.add(
                CatalogMenuItem(
                    id=r["id"],
                    vendor_id=r["vendor_id"],
                    name=r["name"],
                    jenis=r["jenis"],
                    price_min=r["price_min"],
                    price_max=r["price_max"],
                    kcal=r["kcal"],
                    is_vegetarian=r["is_vegetarian"],
                    is_spicy=r["is_spicy"],
                    meal_sarapan=r["meal_sarapan"],
                    meal_siang=r["meal_siang"],
                    meal_malam=r["meal_malam"],
                    photo=r["photo"],
                    price_updated_at=r["price_updated_at"],
                    is_active=r["is_active"],
                )
            )
        session.commit()
    finally:
        mem.close()


def init_db(engine: Engine, *, seed_catalog: bool = True) -> None:
    """Buat seluruh tabel jika belum ada, pastikan kolom migrasi ringan ada, lalu isi seed awal."""
    Base.metadata.create_all(engine)
    cols = {col["name"] for col in inspect(engine).get_columns("users")}
    if "avatar_bytes" not in cols:
        col_type = "BLOB" if engine.dialect.name == "sqlite" else "BYTEA"
        with engine.begin() as conn:
            conn.execute(text(f"ALTER TABLE users ADD COLUMN avatar_bytes {col_type}"))
    with engine.begin() as conn:
        if "failed_login_attempts" not in cols:
            conn.execute(text("ALTER TABLE users ADD COLUMN failed_login_attempts INTEGER NOT NULL DEFAULT 0"))
        if "login_locked_until" not in cols:
            time_type = "TIMESTAMP" if engine.dialect.name == "postgresql" else "DATETIME"
            conn.execute(text(f"ALTER TABLE users ADD COLUMN login_locked_until {time_type}"))
    if seed_catalog:
        with Session(engine) as session:
            seed_catalog_if_empty(session)


def get_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Kembalikan pembuat Session SQLAlchemy."""
    return sessionmaker(bind=engine, expire_on_commit=False)
