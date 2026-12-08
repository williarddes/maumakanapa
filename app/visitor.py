"""Manajemen pengunjung anonim berbasis cookie sesi bertanda tangan."""

from __future__ import annotations

import uuid
from flask import g, request, session

from repo.cart_repo import ensure_visitor
from repo.db import open_connection

SKIP_VISITOR_PATHS = {"/health", "/favicon.ico", "/manifest.json"}


def get_db():
    """Ambil koneksi SQLite untuk request aktif."""
    if "db" not in g:
        from flask import current_app

        g.db = open_connection(current_app.config["DATABASE_PATH"])
    return g.db


def close_db(_exc=None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def load_anonymous_visitor() -> None:
    """Buat atau baca visitor_id anonim dari sesi bertanda tangan sebelum request."""
    if request.endpoint == "static" or request.path.startswith("/static/") or request.path in SKIP_VISITOR_PATHS:
        return

    visitor_id = session.get("visitor_id")
    if not visitor_id or not isinstance(visitor_id, str):
        visitor_id = str(uuid.uuid4())
        session["visitor_id"] = visitor_id
        session.permanent = True

    conn = get_db()
    g.visitor_id = visitor_id
    g.visitor = ensure_visitor(conn, visitor_id)
