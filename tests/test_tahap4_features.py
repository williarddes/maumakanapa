"""Pengujian fitur Tahap 4: buka sekarang, usia cek harga, laporan harga, salin WA, dan ringkasan mingguan."""

from datetime import date, datetime, timezone

from core.budget import ringkasan_mingguan
from core.hours import calc_price_age_days, format_price_age_label, is_vendor_open, jakarta_now


def test_core_hours_dan_usia_harga():
    # Normal jam buka
    assert is_vendor_open("08:00", "21:00", "08:00") is True
    assert is_vendor_open("08:00", "21:00", "14:30") is True
    assert is_vendor_open("08:00", "21:00", "22:00") is False
    # Lewat tengah malam
    assert is_vendor_open("18:00", "02:00", "23:30") is True
    assert is_vendor_open("18:00", "02:00", "01:00") is True
    assert is_vendor_open("18:00", "02:00", "10:00") is False
    # Jam tidak lengkap
    assert is_vendor_open(None, "21:00", "12:00") is False

    # Jakarta TZ conversion (+7 UTC)
    hhmm, wib_date = jakarta_now(datetime(2026, 5, 10, 18, 0, tzinfo=timezone.utc))
    assert hhmm == "01:00"
    assert wib_date == date(2026, 5, 11)

    # Usia cek harga
    assert calc_price_age_days("2026-05-10", today=date(2026, 5, 10)) == 0
    assert calc_price_age_days("2026-05-01", today=date(2026, 5, 10)) == 9
    assert calc_price_age_days("2026-05-15", today=date(2026, 5, 10)) == 0
    assert calc_price_age_days("bukan-tanggal") is None

    assert format_price_age_label(0) == "Harga dicek hari ini"
    assert format_price_age_label(5) == "Harga dicek 5 hari lalu"
    assert format_price_age_label(None) == "Tanggal cek harga belum dicatat"


def test_api_menu_buka_sekarang_dan_usia_harga(client, monkeypatch):
    monkeypatch.setattr("app.routes_api.jakarta_now", lambda: ("12:00", date(2026, 5, 10)))

    res_all = client.get("/api/menu?buka_sekarang=false&limit=50")
    assert res_all.status_code == 200
    items_all = res_all.get_json()["data"]
    assert len(items_all) > 0
    assert "price_age_days" in items_all[0]
    assert "price_age_label" in items_all[0]
    assert items_all[0]["price_age_label"].startswith("Harga dicek")

    res_open = client.get("/api/menu?buka_sekarang=true&limit=50")
    assert res_open.status_code == 200
    items_open = res_open.get_json()["data"]
    assert len(items_open) > 0
    assert len(items_open) <= len(items_all)

    # Jam 03:30 WIB seharusnya menyaring lebih ketat
    monkeypatch.setattr("app.routes_api.jakarta_now", lambda: ("03:30", date(2026, 5, 10)))
    res_subuh = client.get("/api/menu?buka_sekarang=true&limit=50")
    assert res_subuh.status_code == 200
    assert len(res_subuh.get_json()["data"]) < len(items_all)

    # Parameter tidak valid -> 400 INVALID_QUERY
    res_bad = client.get("/api/menu?buka_sekarang=mungkin")
    assert res_bad.status_code == 400
    assert res_bad.get_json()["error"]["code"] == "INVALID_QUERY"


def test_api_detail_menu_memuat_usia_harga(client):
    res = client.get("/api/menu/1")
    assert res.status_code == 200
    item = res.get_json()["data"]
    assert "price_age_days" in item
    assert "price_age_label" in item


def test_api_price_reports_dan_reset(client, app):
    # Kosong -> 400
    res_empty = client.post("/api/price-reports", json={"menu_item_id": 1, "catatan": "   "})
    assert res_empty.status_code == 400

    # Terlalu panjang (>300) -> 400
    res_long = client.post("/api/price-reports", json={"menu_item_id": 1, "catatan": "x" * 301})
    assert res_long.status_code == 400

    # Menu tidak ada -> 404
    res_missing = client.post("/api/price-reports", json={"menu_item_id": 99999, "catatan": "Naik 2rb"})
    assert res_missing.status_code == 404

    # Sukses -> 201
    res_ok = client.post("/api/price-reports", json={"menu_item_id": 1, "catatan": "Sekarang 18rb"})
    assert res_ok.status_code == 201
    body = res_ok.get_json()["data"]
    assert body["menu_item_id"] == 1
    assert body["catatan"] == "Sekarang 18rb"

    # Non-JSON -> 415
    res_415 = client.post("/api/price-reports", data="plain", content_type="text/plain")
    assert res_415.status_code == 415

    # Reset visitor data ikut menghapus price_report milik visitor
    res_reset = client.post("/api/visitor/reset", json={})
    assert res_reset.status_code == 200

    from repo.db import open_connection
    conn = open_connection(app.config["DATABASE_PATH"])
    try:
        cnt = conn.execute("SELECT COUNT(*) FROM price_report").fetchone()[0]
        assert cnt == 0
    finally:
        conn.close()


def test_ringkasan_mingguan_dan_plan_api_summary(client):
    ring = ringkasan_mingguan(total_mingguan=210_000, daily_budget=50_000)
    assert ring["weekly_budget"] == 350_000
    assert ring["weekly_total"] == 210_000
    assert ring["remaining"] == 140_000
    assert ring["percent"] == 60
    assert ring["status"] == "aman"

    res_put = client.put("/api/plan/0/siang", json={"menu_item_id": 1})
    assert res_put.status_code == 200
    body = res_put.get_json()
    assert "summary" in body
    assert body["summary"]["weekly_budget"] == 350_000
    assert body["summary"]["weekly_total"] > 0

    res_get = client.get("/api/plan")
    assert res_get.status_code == 200
    assert res_get.get_json()["summary"]["weekly_total"] == body["summary"]["weekly_total"]
