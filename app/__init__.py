"""Application factory Flask untuk Mau Makan Apa?."""

from __future__ import annotations

import os
from pathlib import Path

from flask import Flask

from app.errors import register_error_handlers
from app.routes_api import api_bp
from app.routes_pages import pages_bp
from app.visitor import close_db, load_anonymous_visitor
from scripts.init_db import init_database, resolve_db_path


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )

    secret_key = os.environ.get("SECRET_KEY") or "dev-local-secret-change-in-prod"
    db_path = resolve_db_path()

    app.config.from_mapping(
        SECRET_KEY=secret_key,
        DATABASE_PATH=str(db_path),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        JSON_SORT_KEYS=False,
    )

    if test_config:
        app.config.update(test_config)

    # Pastikan SQLite sudah terinisialisasi (termasuk pada test client atau fresh clone)
    configured_db = Path(app.config["DATABASE_PATH"])
    if str(configured_db) != ":memory:" and not configured_db.exists():
        init_database(configured_db)

    app.teardown_appcontext(close_db)
    app.before_request(load_anonymous_visitor)

    app.register_blueprint(pages_bp)
    app.register_blueprint(api_bp)
    register_error_handlers(app)

    return app
