"""T2-T5: Pengujian pengacak menu dan mode paling mengenyangkan (core.randomizer)."""

import itertools
import random

from core.models import MenuItem
from core.randomizer import acak_menu, kombinasi_kenyang


def make_item(
    price_max: int,
    *,
    item_id: int = 1,
    kcal: int | None = 400,
    name: str = "Menu",
) -> MenuItem:
    return MenuItem(
        id=item_id,
        vendor_id=1,
        name=name,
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


def test_t2_acak_menu_1000_seed_tidak_pernah_melebihi_budget():
    menu = {
        "sarapan": [make_item(8000, item_id=1), make_item(14000, item_id=2)],
        "siang": [make_item(15000, item_id=3), make_item(22000, item_id=4)],
        "malam": [make_item(10000, item_id=5), make_item(18000, item_id=6)],
    }
    for seed in range(1000):
        hasil = acak_menu(menu, 40000, rng=random.Random(seed))
        assert hasil is not None
        assert sum(i.price_max for i in hasil.values()) <= 40000


def test_t3_acak_menu_kandidat_kosong_dan_batas_tepat():
    assert acak_menu({}, 50000) is None
    assert acak_menu({"sarapan": [], "siang": [make_item(10000)]}, 50000) is None

    kandidat = {
        "sarapan": [make_item(10000, item_id=1), make_item(15000, item_id=2)],
        "siang": [make_item(15000, item_id=3), make_item(25000, item_id=4)],
    }
    assert acak_menu(kandidat, 24999, rng=random.Random(42)) is None

    hasil_tepat = acak_menu(kandidat, 25000, rng=random.Random(42))
    assert hasil_tepat is not None
    assert sum(i.price_max for i in hasil_tepat.values()) == 25000


def test_t4_acak_menu_sesuai_kandidat_masing_masing_waktu():
    s1 = make_item(10000, item_id=101, name="Bubur")
    s2 = make_item(12000, item_id=102, name="Roti")
    l1 = make_item(16000, item_id=201, name="Geprek")
    m1 = make_item(14000, item_id=301, name="Soto")
    kandidat = {"sarapan": [s1, s2], "siang": [l1], "malam": [m1]}

    for seed in range(50):
        hasil = acak_menu(kandidat, 50000, rng=random.Random(seed))
        assert hasil is not None
        assert hasil["sarapan"] in kandidat["sarapan"]
        assert hasil["siang"] in kandidat["siang"]
        assert hasil["malam"] in kandidat["malam"]


def test_t5_kombinasi_kenyang_cocok_dengan_brute_force():
    kandidat = {
        "sarapan": [
            make_item(8000, item_id=1, kcal=250),
            make_item(12000, item_id=2, kcal=420),
            make_item(7000, item_id=3, kcal=None),  # harus diabaikan
        ],
        "siang": [
            make_item(15000, item_id=4, kcal=520),
            make_item(21000, item_id=5, kcal=700),
        ],
        "malam": [
            make_item(10000, item_id=6, kcal=350),
            make_item(16000, item_id=7, kcal=550),
        ],
    }

    for sisa_budget in (33000, 40000, 48000):
        target_kkal = 1500
        dp_hasil = kombinasi_kenyang(kandidat, sisa_budget, target_kkal, unit=500)

        # Brute force di skala 500 rupiah agar sebanding dengan pembulatan unit
        valid_combos = []
        for s_item, l_item, m_item in itertools.product(
            [i for i in kandidat["sarapan"] if i.kcal is not None],
            [i for i in kandidat["siang"] if i.kcal is not None],
            [i for i in kandidat["malam"] if i.kcal is not None],
        ):
            total_unit = (
                ((s_item.price_max + 499) // 500)
                + ((l_item.price_max + 499) // 500)
                + ((m_item.price_max + 499) // 500)
            )
            total_kcal = s_item.kcal + l_item.kcal + m_item.kcal
            if total_unit <= sisa_budget // 500 and total_kcal <= target_kkal:
                valid_combos.append((total_kcal, -total_unit, (s_item, l_item, m_item)))

        best_bf = max(valid_combos, key=lambda x: (x[0], x[1]))
        assert dp_hasil is not None
        dp_kcal = sum(i.kcal for i in dp_hasil.values())
        assert dp_kcal == best_bf[0]
        assert sum(i.price_max for i in dp_hasil.values()) <= sisa_budget
        assert dp_kcal <= target_kkal


def test_t5_kombinasi_kenyang_pilih_biaya_asli_termurah_dalam_bucket():
    kandidat = {
        "sarapan": [
            make_item(12400, item_id=1, kcal=400),
            make_item(12100, item_id=2, kcal=400),
        ],
        "siang": [
            make_item(12500, item_id=3, kcal=500),
        ],
    }
    hasil = kombinasi_kenyang(kandidat, 25000, 1000, unit=500)
    assert hasil is not None
    assert hasil["sarapan"].id == 2
    assert sum(i.price_max for i in hasil.values()) == 24600

    # Dengan unit=100 (yang dipakai API), harga non-kelipatan 500 seperti 12200 + 12700 tetap ditemukan
    kandidat_presisi = {
        "sarapan": [make_item(12200, item_id=10, kcal=400)],
        "siang": [make_item(12700, item_id=11, kcal=500)],
    }
    hasil_presisi = kombinasi_kenyang(kandidat_presisi, 25000, 1000, unit=100)
    assert hasil_presisi is not None
    assert sum(i.price_max for i in hasil_presisi.values()) == 24900
