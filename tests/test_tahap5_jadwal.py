"""Pengujian Tahap 5: status harian, panduan pola makan, respons /api/plan, dan HTML beranda."""

from core.guidance import buat_panduan
from core.hours import MEAL_WINDOWS
from core.models import MenuItem
from repo.plan_repo import serialize_weekly_plan


def _menu(item_id: int, price: int, kcal: int | None, waktu: str = "siang") -> MenuItem:
    return MenuItem(
        id=item_id,
        vendor_id=1,
        name=f"Menu {item_id}",
        jenis="nasi",
        price_min=price,
        price_max=price,
        kcal=kcal,
        is_vegetarian=False,
        is_spicy=False,
        meal_sarapan=(waktu == "sarapan"),
        meal_siang=(waktu == "siang"),
        meal_malam=(waktu == "malam"),
        photo=None,
        price_updated_at="2026-12-06",
    )


def test_status_per_hari_serialize_weekly_plan():
    plan_map = {
        0: {"siang": _menu(1, 32500, 500, "siang")},  # 65% dari 50.000 -> aman
        1: {"siang": _menu(2, 40000, 500, "siang")},  # 80% dari 50.000 -> hati-hati
        2: {"siang": _menu(3, 55000, 500, "siang")},  # 110% dari 50.000 -> over
        # hari 3..6 kosong -> status None
    }
    days = serialize_weekly_plan(plan_map, daily_budget=50000)

    assert days[0]["percent"] == 65
    assert days[0]["status"] == "aman"

    assert days[1]["percent"] == 80
    assert days[1]["status"] == "hati-hati"

    assert days[2]["percent"] == 110
    assert days[2]["status"] == "over"

    for empty_idx in range(3, 7):
        assert days[empty_idx]["status"] is None
        assert days[empty_idx]["percent"] is None


def test_guidance_klaim_benar_klaim_netral_dan_tanpa_kkal():
    # 1. Tanpa data kkal sama sekali -> []
    no_kcal_days = [
        {
            "day_of_week": 0,
            "slots": {
                "sarapan": {"kcal": None, "price_max": 10000},
                "siang": {"kcal": None, "price_max": 15000},
                "malam": None,
            },
        }
    ]
    assert buat_panduan(no_kcal_days) == []

    # 2. Semua klaim terpenuhi
    ideal_days = [
        {
            "day_of_week": 0,
            "slots": {
                "sarapan": {"kcal": 350, "price_max": 12000},
                "siang": {"kcal": 650, "price_max": 18000},
                "malam": {"kcal": 280, "price_max": 10000},
            },
        },
        {
            "day_of_week": 1,
            "slots": {
                "sarapan": {"kcal": 380, "price_max": 13000},
                "siang": {"kcal": 700, "price_max": 20000},
                "malam": {"kcal": 310, "price_max": 14000},
            },
        },
    ]
    panduan_ideal = buat_panduan(ideal_days)
    assert [p["kunci"] for p in panduan_ideal] == ["sarapan", "siang", "malam"]
    assert panduan_ideal[0]["judul"] == "Sarapan sebelum jam 09.00"
    assert "Sarapan sengaja dipilih ringan (350 sampai 380 kkal)" in panduan_ideal[0]["isi"]
    assert panduan_ideal[1]["judul"] == "Makan siang jadi porsi terbesar"
    assert "650 sampai 700 kkal" in panduan_ideal[1]["isi"]
    assert panduan_ideal[2]["judul"] == "Makan malam paling ringan"
    assert "280 sampai 310 kkal dan Rp10.000 sampai Rp14.000" in panduan_ideal[2]["isi"]

    # 3. Klaim netral ketika kondisi tidak terpenuhi
    neutral_days = [
        {
            "day_of_week": 0,
            "slots": {
                "sarapan": {"kcal": 600, "price_max": 15000},
                "siang": {"kcal": 450, "price_max": 16000},
                "malam": {"kcal": 700, "price_max": 20000},
            },
        }
    ]
    panduan_netral = buat_panduan(neutral_days)
    assert panduan_netral[0]["isi"] == "Sarapan minggu ini 600 sampai 600 kkal. Usahakan makan sebelum jam 09.00."
    assert panduan_netral[1]["judul"] == "Makan siang jangan dilewatkan"
    assert panduan_netral[1]["isi"] == "Rata-rata makan siang minggu ini 450 kkal."
    assert panduan_netral[2]["judul"] == "Atur makan malam"
    assert "Makan malam minggu ini 700 sampai 700 kkal" in panduan_netral[2]["isi"]


def test_api_plan_sertakan_summary_guidance_dan_meal_windows(client):
    expected_windows = {k: list(v) for k, v in MEAL_WINDOWS.items()}

    res_get = client.get("/api/plan")
    assert res_get.status_code == 200
    body_get = res_get.get_json()
    assert body_get["guidance"] == []
    assert body_get["meal_windows"] == expected_windows
    assert "summary" in body_get

    res_gen = client.post("/api/plan/generate", json={"overwrite": True})
    assert res_gen.status_code == 200
    body_gen = res_gen.get_json()
    assert "summary" in body_gen
    assert body_gen["meal_windows"] == expected_windows
    assert isinstance(body_gen["guidance"], list)
    assert len(body_gen["guidance"]) >= 1

    res_put = client.put("/api/plan/0/siang", json={"menu_item_id": 1})
    assert res_put.status_code == 200
    body_put = res_put.get_json()
    assert "summary" in body_put
    assert "guidance" in body_put
    assert body_put["meal_windows"] == expected_windows

    res_del = client.delete("/api/plan/0/siang")
    assert res_del.status_code == 200
    body_del = res_del.get_json()
    assert "summary" in body_del
    assert "guidance" in body_del
    assert body_del["meal_windows"] == expected_windows


def test_html_beranda_memuat_elemen_utama_dan_id_lama(client):
    res = client.get("/")
    assert res.status_code == 200
    html = res.get_data(as_text=True)

    for marker in (
        'id="scheduleBoard"',
        'id="todayCard"',
        'id="guidanceCard"',
        'id="summaryCard"',
        'id="searchInput"',
        'id="randomizeBtn"',
        'id="budgetForm"',
        'id="cartList"',
    ):
        assert marker in html

    assert 'id="plannerDetails"' not in html


def test_tahap6_cookie_secure_env_override_rate_limit_dan_export_csv(tmp_path, monkeypatch, client, app):
    import csv
    from pathlib import Path
    from app import create_app
    from scripts.export_price_reports import export_price_reports
    from scripts.init_db import init_database

    # 1. SESSION_COOKIE_SECURE=0 override di luar debug/test
    db_file = tmp_path / "http_demo.db"
    init_database(db_file)
    monkeypatch.setenv("SECRET_KEY", "demo-secret")
    monkeypatch.setenv("DATABASE_PATH", str(db_file))
    monkeypatch.delenv("FLASK_DEBUG", raising=False)
    monkeypatch.setenv("SESSION_COOKIE_SECURE", "0")
    demo_app = create_app()
    assert demo_app.config["SESSION_COOKIE_SECURE"] is False

    # 2. Rate limit 10 laporan per hari -> ke-11 dibalas 429
    for idx in range(10):
        res = client.post("/api/price-reports", json={"menu_item_id": 1, "catatan": f"Laporan {idx + 1}"})
        assert res.status_code == 201
    res_limit = client.post("/api/price-reports", json={"menu_item_id": 1, "catatan": "Laporan ke-11"})
    assert res_limit.status_code == 429
    assert res_limit.get_json()["error"]["code"] == "RATE_LIMITED"

    # 3. Ekspor CSV
    csv_out = tmp_path / "reports.csv"
    exported = export_price_reports(db_path=app.config["DATABASE_PATH"], output_path=csv_out)
    assert exported == csv_out
    with csv_out.open("r", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 10
    assert rows[0]["catatan"] == "Laporan 1"

    # 4. Label dialog detail menu
    dialog_js = (
        Path(__file__).resolve().parent.parent
        / "app"
        / "static"
        / "js"
        / "components"
        / "dialog.js"
    ).read_text(encoding="utf-8")
    assert "(wajib diisi, maks 300 karakter)" in dialog_js
    assert "Tanggal cek harga" not in dialog_js
    assert "Dicek pada" not in dialog_js
