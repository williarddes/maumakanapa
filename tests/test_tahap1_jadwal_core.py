"""Pengujian Tahap 1: tanggal minggu depan, zona waktu WIB, validasi jam, batas input, dan planner."""

from datetime import date, datetime, time, timezone
import random
import pytest

from core.hours import (
    MEAL_TIME_DEFAULTS,
    jakarta_now,
    validasi_jam_slot,
    validasi_urutan_jam_makan,
)
from core.models import MenuItem
from core.planner import buat_jadwal_mingguan
from core.schedule_dates import (
    DAY_NAMES_ID,
    MONTH_NAMES_ID,
    format_rentang_minggu_id,
    senin_minggu_depan,
    senin_minggu_ini,
)
from core.validation import (
    validasi_biaya,
    validasi_nama_menu,
    validasi_password,
    validasi_username,
)


def test_minggu_depan_untuk_senin_rabu_dan_minggu():
    # Senin 7 Des 2026 -> Senin depan 14 Des 2026
    assert senin_minggu_depan(date(2026, 12, 7)) == date(2026, 12, 14)
    # Rabu 9 Des 2026 -> Senin depan 14 Des 2026
    assert senin_minggu_depan(date(2026, 12, 9)) == date(2026, 12, 14)
    # Minggu 13 Des 2026 -> Senin depan 14 Des 2026
    assert senin_minggu_depan(date(2026, 12, 13)) == date(2026, 12, 14)

    assert senin_minggu_ini(date(2026, 12, 13)) == date(2026, 12, 7)
    assert DAY_NAMES_ID[0] == "Senin" and DAY_NAMES_ID[6] == "Minggu"
    assert MONTH_NAMES_ID[11] == "Desember"
    assert "7 sampai 13 Desember 2026" in format_rentang_minggu_id(date(2026, 12, 7))


def test_zona_waktu_asia_jakarta_tidak_meleset_saat_utc_beda_hari():
    # 2026-12-09 18:30 UTC == 2026-12-10 01:30 WIB
    hhmm, wib_date = jakarta_now(datetime(2026, 12, 9, 18, 30, tzinfo=timezone.utc))
    assert hhmm == "01:30"
    assert wib_date == date(2026, 12, 10)


def test_validasi_jam_makan_dan_jarak_3_jam():
    assert MEAL_TIME_DEFAULTS["sarapan"] == time(7, 0)
    assert MEAL_TIME_DEFAULTS["siang"] == time(12, 30)
    assert MEAL_TIME_DEFAULTS["malam"] == time(19, 0)

    # Di luar jendela waktu ditolak dengan pesan spesifik
    with pytest.raises(ValueError, match="05.00-10.00"):
        validasi_jam_slot("sarapan", time(4, 30))
    with pytest.raises(ValueError, match="11.00-15.00"):
        validasi_jam_slot("siang", time(15, 30))
    with pytest.raises(ValueError, match="17.30-21.30"):
        validasi_jam_slot("malam", time(22, 0))

    # Jarak < 3 jam ditolak
    with pytest.raises(ValueError, match="3 jam"):
        validasi_urutan_jam_makan({
            "sarapan": time(9, 30),
            "siang": time(12, 0),
            "malam": time(19, 0),
        })
    with pytest.raises(ValueError, match="3 jam"):
        validasi_urutan_jam_makan({
            "sarapan": time(7, 0),
            "siang": time(15, 0),
            "malam": time(17, 30),
        })

    # Urutan & jarak >= 3 jam diterima
    hasil = validasi_urutan_jam_makan({
        "sarapan": time(7, 0),
        "siang": time(12, 30),
        "malam": time(19, 0),
    })
    assert hasil["siang"] == time(12, 30)


def test_validasi_batas_nilai_menu_biaya_username_password():
    assert validasi_nama_menu("  Nasi Ayam Geprek (Pedas)  ") == "Nasi Ayam Geprek (Pedas)"

    for bad_name in ("", "   ", "A" * 61, "Nasi Goreng 🍛", "Menu <script>"):
        with pytest.raises(ValueError):
            validasi_nama_menu(bad_name)

    assert validasi_biaya(0) == 0
    assert validasi_biaya(15000) == 15000
    for bad_cost in (-1, -5000, True, "15000", 10_000_001):
        with pytest.raises(ValueError):
            validasi_biaya(bad_cost)

    assert validasi_username("williard_ui") == "williard_ui"
    with pytest.raises(ValueError):
        validasi_username("a")
    with pytest.raises(ValueError):
        validasi_password("1234567")
    assert validasi_password("rahasia123") == "rahasia123"


def _menu_item(item_id: int, price: int) -> MenuItem:
    return MenuItem(
        id=item_id,
        vendor_id=1,
        name=f"Menu {item_id}",
        jenis="nasi",
        price_min=price,
        price_max=price,
        kcal=450,
        is_vegetarian=False,
        is_spicy=False,
        meal_sarapan=False,
        meal_siang=True,
        meal_malam=True,
        photo=None,
        price_updated_at="2026-12-06",
    )


def test_planner_hindari_menu_kembar_siang_dan_malam_di_hari_yang_sama():
    m1 = _menu_item(1, 15000)
    m2 = _menu_item(2, 15000)
    kandidat = {
        "sarapan": [],
        "siang": [m1, m2],
        "malam": [m1, m2],
    }
    # Pakai slot manual sarapan agar sarapan tidak kosong
    s_manual = MenuItem(
        id=99, vendor_id=1, name="Bubur", jenis="sup",
        price_min=10000, price_max=10000, kcal=300,
        is_vegetarian=False, is_spicy=False,
        meal_sarapan=True, meal_siang=False, meal_malam=False,
        photo=None, price_updated_at="2026-12-06",
    )
    existing = {d: {"sarapan": s_manual} for d in range(7)}
    hasil = buat_jadwal_mingguan(kandidat, 50000, existing_plan=existing, rng=random.Random(7))
    for day in hasil:
        assert day.slots["siang"].id != day.slots["malam"].id
