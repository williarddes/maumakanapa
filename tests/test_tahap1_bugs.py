"""Pengujian regresi untuk seluruh perbaikan bug Tahap 1."""

from pathlib import Path
import pytest

from app import create_app
from core.budget import status_budget
from repo.cart_repo import cleanup_stale_visitors, ensure_visitor
from scripts.init_db import init_database


def test_bug1_unicode_digit_ditolak_400_bukan_500(client):
    assert client.get("/api/menu/²").status_code == 400
    assert client.get("/api/vendors/²").status_code == 400
    assert client.patch("/api/cart/²", json={"qty": 1}).status_code == 400
    assert client.delete("/api/cart/²").status_code == 400
    assert client.put("/api/plan/²/siang", json={"menu_item_id": 1}).status_code == 400
    assert client.delete("/api/plan/²/siang").status_code == 400


def test_bug2_daily_budget_batas_maksimum_10_juta(client):
    res_over = client.put("/api/budget", json={"daily_budget": 10_000_001})
    assert res_over.status_code == 400
    assert res_over.get_json()["error"]["code"] == "VALIDATION_ERROR"

    res_huge = client.put("/api/budget", json={"daily_budget": 10**30})
    assert res_huge.status_code == 400

    res_ok = client.put("/api/budget", json={"daily_budget": 10_000_000})
    assert res_ok.status_code == 200


def test_bug3_overwrite_string_ditolak_400(client):
    res = client.post("/api/plan/generate", json={"overwrite": "false"})
    assert res.status_code == 400
    assert res.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_bug4_plan_generate_tanpa_kandidat_kembalikan_alasan_khusus(client):
    client.put("/api/plan/0/siang", json={"menu_item_id": 1})
    res = client.post(
        "/api/plan/generate",
        json={"overwrite": False, "filters": {"area": "vokasi", "vegetarian": True}},
    )
    assert res.status_code == 200
    body = res.get_json()
    assert body["data"] is None
    assert body["reason"] == "TIDAK_ADA_KANDIDAT"
    # Jadwal manual yang sudah ada tidak berubah
    assert client.get("/api/plan").get_json()["data"][0]["slots"]["siang"]["id"] == 1


def test_bug5_status_budget_tidak_bulatkan_sebelum_cek_80_persen():
    # 39.800 / 50.000 = 79,6% (round -> 80), harus tetap 'aman'
    res = status_budget(50000, 39800)
    assert res["percent"] == 80
    assert res["status"] == "aman"

    res_tepat = status_budget(50000, 40000)
    assert res_tepat["status"] == "hati-hati"


def test_bug6_static_dan_health_tidak_buat_visitor_baru_dan_cleanup(app, client):
    from repo.db import open_connection

    conn = open_connection(app.config["DATABASE_PATH"])
    before = conn.execute("SELECT COUNT(*) FROM visitor").fetchone()[0]

    assert client.get("/health").status_code == 200
    assert client.get("/static/css/tokens.css").status_code == 200
    after = conn.execute("SELECT COUNT(*) FROM visitor").fetchone()[0]
    assert after == before

    # Uji skrip pembersihan visitor lama
    ensure_visitor(conn, "stale-orphan")
    ensure_visitor(conn, "stale-with-cart")
    conn.execute("INSERT INTO cart_item (visitor_id, menu_item_id, qty) VALUES ('stale-with-cart', 1, 1)")
    conn.execute("UPDATE visitor SET last_seen_at = datetime('now', '-45 days') WHERE id IN ('stale-orphan', 'stale-with-cart')")
    conn.commit()

    removed = cleanup_stale_visitors(conn, older_than_days=30)
    assert removed == 1
    assert conn.execute("SELECT 1 FROM visitor WHERE id = 'stale-orphan'").fetchone() is None
    assert conn.execute("SELECT 1 FROM visitor WHERE id = 'stale-with-cart'").fetchone() is not None
    conn.close()


def test_bug8_secret_key_wajib_di_luar_debug_dan_cookie_secure(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "prod.db"
    init_database(db_file)
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("FLASK_DEBUG", raising=False)
    monkeypatch.setenv("DATABASE_PATH", str(db_file))

    with pytest.raises(RuntimeError):
        create_app()

    monkeypatch.setenv("SECRET_KEY", "prod-secret-kuat")
    prod_app = create_app()
    assert prod_app.config["SESSION_COOKIE_SECURE"] is True
