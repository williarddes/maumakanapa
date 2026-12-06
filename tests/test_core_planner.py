"""T6: Pengujian pembuat jadwal mingguan otomatis (core.planner)."""

import random

from core.models import MenuItem
from core.planner import buat_jadwal_mingguan


def _item(item_id: int, price: int, waktu: str) -> MenuItem:
    return MenuItem(
        id=item_id,
        vendor_id=1,
        name=f"Menu {item_id}",
        jenis="nasi",
        price_min=price,
        price_max=price,
        kcal=400,
        is_vegetarian=False,
        is_spicy=False,
        meal_sarapan=(waktu == "sarapan"),
        meal_siang=(waktu == "siang"),
        meal_malam=(waktu == "malam"),
        photo=None,
        price_updated_at="2026-12-06",
    )


def test_t6_jadwal_mingguan_tidak_mengulang_menu_kemarin_dan_hormati_manual():
    kandidat = {
        "sarapan": [_item(1, 10000, "sarapan"), _item(2, 11000, "sarapan")],
        "siang": [_item(3, 15000, "siang"), _item(4, 16000, "siang")],
        "malam": [_item(5, 13000, "malam"), _item(6, 14000, "malam")],
    }
    manual_siang = _item(99, 15000, "siang")
    existing = {0: {"siang": manual_siang}}

    hasil = buat_jadwal_mingguan(
        kandidat,
        50000,
        existing_plan=existing,
        overwrite=False,
        rng=random.Random(12),
    )

    assert len(hasil) == 7
    assert hasil[0].slots["siang"].id == 99

    for day in range(1, 7):
        assert not hasil[day].budget_kurang
        for waktu in ("sarapan", "siang", "malam"):
            assert hasil[day].slots[waktu].id != hasil[day - 1].slots[waktu].id
        assert sum(i.price_max for i in hasil[day].slots.values()) <= 50000


def test_t6_jadwal_mingguan_tandai_hari_budget_kurang():
    kandidat = {
        "sarapan": [_item(1, 12000, "sarapan")],
        "siang": [_item(2, 15000, "siang")],
        "malam": [_item(3, 15000, "malam")],
    }
    hasil = buat_jadwal_mingguan(kandidat, 30000, rng=random.Random(1))
    assert all(d.budget_kurang for d in hasil)
    assert all(d.cheapest_total == 42000 for d in hasil)


def test_t6_cheapest_total_pakai_kandidat_penuh_saat_fallback():
    kandidat = {
        "sarapan": [_item(1, 10000, "sarapan"), _item(2, 15000, "sarapan")],
        "siang": [_item(3, 15000, "siang")],
        "malam": [_item(4, 10000, "malam")],
    }
    # Hari 0 memaksa sarapan id=1 (10.000), hari 1 punya budget 30.000 (tidak cukup)
    existing = {0: {"sarapan": _item(1, 10000, "sarapan")}}
    hasil = buat_jadwal_mingguan(
        kandidat,
        30000,
        existing_plan=existing,
        overwrite=False,
        rng=random.Random(1),
    )
    assert hasil[1].budget_kurang is True
    # Termurah sebenarnya adalah 10.000 + 15.000 + 10.000 = 35.000 (bukan 40.000)
    assert hasil[1].cheapest_total == 35000


def test_t6_semua_slot_manual_over_budget_tetap_ditandai():
    kandidat = {
        "sarapan": [_item(1, 10000, "sarapan")],
        "siang": [_item(2, 15000, "siang")],
        "malam": [_item(3, 15000, "malam")],
    }
    existing = {
        0: {
            "sarapan": _item(10, 15000, "sarapan"),
            "siang": _item(11, 20000, "siang"),
            "malam": _item(12, 15000, "malam"),
        }
    }
    hasil = buat_jadwal_mingguan(
        kandidat,
        40000,
        existing_plan=existing,
        overwrite=False,
        rng=random.Random(1),
    )
    assert hasil[0].budget_kurang is True
    assert hasil[0].cheapest_total == 50000


def test_t6_kandidat_kosong_cheapest_total_none():
    kandidat = {
        "sarapan": [],
        "siang": [_item(2, 15000, "siang")],
        "malam": [_item(3, 15000, "malam")],
    }
    hasil = buat_jadwal_mingguan(kandidat, 50000, rng=random.Random(1))
    assert all(d.budget_kurang is True for d in hasil)
    assert all(d.cheapest_total is None for d in hasil)
