"""T7-T8: Pengujian repositori SQLite, filter, escaping LIKE, dan foreign key."""

import sqlite3
import pytest

from repo import cart_repo, menu_repo


def test_t7_filter_gabungan_dan_like_escaping_aman(mem_db):
    items, total = menu_repo.query_menus(
        mem_db,
        {"segment": "kampus_ui", "vegetarian": True, "harga_maks": 15000},
        urut="harga",
    )
    assert total > 0
    assert all(i.segment == "kampus_ui" and i.is_vegetarian and i.price_max <= 15000 for i in items)

    # Kata kunci berbahaya harus di-escape dan tidak melempar SQL error atau membocorkan semua baris
    for payload in ("%", "_", "' OR 1=1 --", "\\"):
        res, cnt = menu_repo.query_menus(mem_db, {"q": payload})
        assert cnt == 0
        assert res == []


def test_t8_foreign_key_menolak_menu_tidak_ada(mem_db):
    cart_repo.ensure_visitor(mem_db, "visitor-test-1")
    with pytest.raises(sqlite3.IntegrityError):
        mem_db.execute(
            "INSERT INTO cart_item (visitor_id, menu_item_id, qty) VALUES (?, ?, ?)",
            ("visitor-test-1", 999999, 1),
        )
