"""Pengujian unit modul core/hours.py, core/budget.py, dan core/guidance.py."""

from __future__ import annotations

from datetime import date
from io import BytesIO
from PIL import Image
import pytest

from core.budget import ringkasan_mingguan
from core.guidance import buat_panduan, format_rupiah
from core.hours import calc_price_age_days, format_price_age_label, is_vendor_open
from core.validation import MAX_AVATAR_BYTES, proses_foto_profil


def test_is_vendor_open_regular_dan_lewat_tengah_malam():
    assert is_vendor_open("08:00", "21:00", "12:30") is True
    assert is_vendor_open("08:00", "21:00", "22:00") is False
    assert is_vendor_open("18:00", "02:00", "23:30") is True
    assert is_vendor_open("18:00", "02:00", "01:00") is True
    assert is_vendor_open("18:00", "02:00", "12:00") is False
    assert is_vendor_open(None, "21:00", "12:00") is False


def test_usia_cek_harga_dan_label():
    today = date(2026, 12, 9)
    assert calc_price_age_days("2026-12-09", today=today) == 0
    assert calc_price_age_days("2026-12-06", today=today) == 3
    assert calc_price_age_days("2026-12-12", today=today) == 0
    assert calc_price_age_days("tidak-valid", today=today) is None

    assert format_price_age_label(0) == "Harga dicek hari ini"
    assert format_price_age_label(3) == "Harga dicek 3 hari lalu"
    assert format_price_age_label(None) == "Tanggal cek harga belum dicatat"


def test_ringkasan_mingguan_dan_format_rupiah():
    assert format_rupiah(15000) == "Rp15.000"
    assert format_rupiah(-5000) == "-Rp5.000"

    aman = ringkasan_mingguan(total_mingguan=200_000, daily_budget=50_000)
    assert aman["weekly_budget"] == 350_000
    assert aman["status"] == "aman"

    hati_hati = ringkasan_mingguan(total_mingguan=280_000, daily_budget=50_000)
    assert hati_hati["status"] == "hati-hati"

    over = ringkasan_mingguan(total_mingguan=400_000, daily_budget=50_000)
    assert over["status"] == "over"


def test_buat_panduan_klaim_benar_netral_dan_tanpa_kcal():
    assert buat_panduan([{"day_index": 0, "slots": {"sarapan": {"kcal": None, "price_max": 10000}}}]) == []

    days_ringan = [
        {
            "day_index": 0,
            "slots": {
                "sarapan": {"kcal": 320, "price_max": 10000},
                "siang": {"kcal": 680, "price_max": 18000},
                "malam": {"kcal": 290, "price_max": 12000},
            },
        }
    ]
    panduan = buat_panduan(days_ringan)
    assert [p["kunci"] for p in panduan] == ["sarapan", "siang", "malam"]
    assert panduan[0]["judul"] == "Sarapan sebelum jam 09.00"
    assert "320 sampai 320 kkal" in panduan[0]["isi"]
    assert panduan[1]["judul"] == "Makan siang jadi porsi terbesar"
    assert panduan[2]["judul"] == "Makan malam paling ringan"
    assert "Rp12.000" in panduan[2]["isi"]

    days_berat_sarapan = [
        {
            "day_index": 0,
            "slots": {
                "sarapan": {"kcal": 700, "price_max": 15000},
                "siang": {"kcal": 500, "price_max": 16000},
                "malam": {"kcal": 600, "price_max": 17000},
            },
        }
    ]
    panduan_netral = buat_panduan(days_berat_sarapan)
    assert panduan_netral[0]["judul"] == "Sarapan sebelum jam 09.00"
    assert "Usahakan makan sebelum jam 09.00." in panduan_netral[0]["isi"]
    assert panduan_netral[1]["judul"] == "Makan siang jangan dilewatkan"
    assert panduan_netral[2]["judul"] == "Atur makan malam"


def test_proses_foto_profil_crop_resize_dan_tolak_invalid():
    buf = BytesIO()
    Image.new("RGB", (400, 200), color=(250, 204, 21)).save(buf, format="JPEG")
    processed = proses_foto_profil(buf.getvalue())

    with Image.open(BytesIO(processed)) as out_img:
        assert out_img.format == "PNG"
        assert out_img.size == (256, 256)

    with pytest.raises(ValueError, match="2 MB"):
        proses_foto_profil(b"x" * (MAX_AVATAR_BYTES + 1))

    with pytest.raises(ValueError, match="gambar"):
        proses_foto_profil(b"bukan file gambar sama sekali")
