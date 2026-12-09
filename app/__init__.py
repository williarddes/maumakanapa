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

FOOTER_TEAM = (
    {
        "nama": "Williard Desnine",
        "peran": "Ketua · Front end, logika, pengujian, dan pengembangan web",
    },
    {
        "nama": "Nichlous Osler",
        "peran": "Back end dan perbaikan bug",
    },
    {
        "nama": "Razan Adli Amirta",
        "peran": "Menambah fitur, back end, dan database",
    },
)


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )

    is_testing = bool(test_config and test_config.get("TESTING"))
    is_debug = bool(
        os.environ.get("FLASK_DEBUG", "").lower() in ("1", "true")
        or (test_config and test_config.get("DEBUG"))
    )

    env_secret = os.environ.get("SECRET_KEY")
    explicit_secret = test_config.get("SECRET_KEY") if test_config else None
    secret_key = explicit_secret or env_secret
    if not secret_key:
        if is_testing or is_debug:
            secret_key = "dev-local-secret-change-in-prod"
        else:
            raise RuntimeError(
                "SECRET_KEY wajib disetel di environment variable di luar mode debug/test"
            )

    db_path = resolve_db_path()

    env_secure = os.environ.get("SESSION_COOKIE_SECURE")
    if env_secure is not None and env_secure.strip() != "":
        cookie_secure = env_secure.strip().lower() not in ("0", "false", "no")
    else:
        cookie_secure = not is_testing and not is_debug

    app.config.from_mapping(
        SECRET_KEY=secret_key,
        DATABASE_PATH=str(db_path),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=cookie_secure,
        JSON_SORT_KEYS=False,
    )

    if test_config:
        app.config.update(test_config)

    # Pastikan SQLite sudah terinisialisasi (termasuk pada test client atau fresh clone)
    configured_db = Path(app.config["DATABASE_PATH"])
    if str(configured_db) != ":memory:":
        if not configured_db.exists():
            init_database(configured_db)
        else:
            from repo.db import open_connection
            from scripts.init_db import SCHEMA_PATH

            conn = open_connection(configured_db)
            try:
                conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
                conn.commit()
            finally:
                conn.close()

    app.teardown_appcontext(close_db)
    app.before_request(load_anonymous_visitor)

    app.register_blueprint(pages_bp)
    app.register_blueprint(api_bp)
    register_error_handlers(app)

    @app.context_processor
    def inject_footer_team() -> dict:
        return {"footer_team": FOOTER_TEAM}

    return app
