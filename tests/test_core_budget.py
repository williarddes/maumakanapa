"""T1: Pengujian logika perhitungan status budget (core.budget)."""

from core.budget import hitung_total_keranjang, status_budget
from core.models import CartEntry, MenuItem


def _item(price_max: int, kcal: int | None = 400) -> MenuItem:
    return MenuItem(
        id=1,
        vendor_id=1,
        name="Menu Uji",
        jenis="nasi",
        price_min=price_max,
        price_max=price_max,
        kcal=kcal,
        is_vegetarian=False,
        is_spicy=False,
        meal_sarapan=True,
        meal_siang=True,
        meal_malam=True,
        photo=None,
        price_updated_at="2026-12-06",
    )


def test_t1_status_budget_batas_80_persen_dan_tepat_dan_over():
    res_aman = status_budget(50000, 39500)
    assert res_aman["status"] == "aman"
    assert res_aman["remaining"] == 10500

    res_80 = status_budget(50000, 40000)
    assert res_80["percent"] == 80
    assert res_80["status"] == "hati-hati"

    res_tepat = status_budget(50000, 50000)
    assert res_tepat["remaining"] == 0
    assert res_tepat["percent"] == 100
    assert res_tepat["status"] == "hati-hati"

    res_over = status_budget(50000, 51000)
    assert res_over["remaining"] == -1000
    assert res_over["status"] == "over"


def test_t1_status_budget_nol():
    res_nol_kosong = status_budget(0, 0)
    assert res_nol_kosong["percent"] == 0
    assert res_nol_kosong["status"] == "aman"

    res_nol_terisi = status_budget(0, 10000)
    assert res_nol_terisi["percent"] == 100
    assert res_nol_terisi["status"] == "over"


def test_hitung_total_keranjang_pakai_price_max():
    entries = [
        CartEntry(menu=_item(15000, 300), qty=2),
        CartEntry(menu=_item(12000, None), qty=1),
    ]
    total, kcal, qty = hitung_total_keranjang(entries)
    assert total == 42000
    assert kcal == 600
    assert qty == 3
