"""Repositori SQLite untuk pengunjung anonim, keranjang, wishlist, budget, dan log checkout."""

from __future__ import annotations

import sqlite3
from urllib.parse import quote_plus

from core.models import CartEntry, MenuItem
from repo.menu_repo import BASE_MENU_SELECT, _row_to_menu_item


def ensure_visitor(conn: sqlite3.Connection, visitor_id: str) -> dict:
    """Pastikan baris visitor ada dan perbarui last_seen_at."""
    row = conn.execute("SELECT * FROM visitor WHERE id = ?", (visitor_id,)).fetchone()
    if row is None:
        conn.execute(
            "INSERT INTO visitor (id, daily_budget, target_kcal) VALUES (?, 50000, 2000)",
            (visitor_id,),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM visitor WHERE id = ?", (visitor_id,)).fetchone()
    else:
        conn.execute(
            "UPDATE visitor SET last_seen_at = datetime('now') WHERE id = ?",
            (visitor_id,),
        )
        conn.commit()
    return dict(row)


def update_visitor_budget(
    conn: sqlite3.Connection,
    visitor_id: str,
    *,
    daily_budget: int | None = None,
    target_kcal: int | None = None,
) -> dict:
    if daily_budget is not None:
        conn.execute(
            "UPDATE visitor SET daily_budget = ?, last_seen_at = datetime('now') WHERE id = ?",
            (daily_budget, visitor_id),
        )
    if target_kcal is not None:
        conn.execute(
            "UPDATE visitor SET target_kcal = ?, last_seen_at = datetime('now') WHERE id = ?",
            (target_kcal, visitor_id),
        )
    conn.commit()
    row = conn.execute("SELECT * FROM visitor WHERE id = ?", (visitor_id,)).fetchone()
    return dict(row)


def get_cart_entries(conn: sqlite3.Connection, visitor_id: str) -> list[CartEntry]:
    rows = conn.execute(
        f"""
        SELECT c.qty,
               m.id, m.vendor_id, m.name, m.jenis, m.price_min, m.price_max, m.kcal,
               m.is_vegetarian, m.is_spicy, m.meal_sarapan, m.meal_siang, m.meal_malam,
               m.photo, m.price_updated_at,
               v.name AS vendor_name, v.vendor_type,
               a.slug AS area_slug, a.name AS area_name, a.segment
        FROM cart_item c
        JOIN menu_item m ON m.id = c.menu_item_id
        JOIN vendor v ON v.id = m.vendor_id
        JOIN area a ON a.id = v.area_id
        WHERE c.visitor_id = ? AND m.is_active = 1
        ORDER BY c.added_at DESC, c.id DESC
        """,
        (visitor_id,),
    ).fetchall()
    return [CartEntry(menu=_row_to_menu_item(r), qty=r["qty"]) for r in rows]


def add_or_increment_cart(
    conn: sqlite3.Connection, visitor_id: str, menu_item_id: int, qty: int
) -> int:
    existing = conn.execute(
        "SELECT qty FROM cart_item WHERE visitor_id = ? AND menu_item_id = ?",
        (visitor_id, menu_item_id),
    ).fetchone()
    if existing:
        new_qty = min(20, existing["qty"] + qty)
        conn.execute(
            "UPDATE cart_item SET qty = ?, added_at = datetime('now') WHERE visitor_id = ? AND menu_item_id = ?",
            (new_qty, visitor_id, menu_item_id),
        )
    else:
        new_qty = qty
        conn.execute(
            "INSERT INTO cart_item (visitor_id, menu_item_id, qty) VALUES (?, ?, ?)",
            (visitor_id, menu_item_id, new_qty),
        )
    conn.commit()
    return new_qty


def set_cart_qty(
    conn: sqlite3.Connection, visitor_id: str, menu_item_id: int, qty: int
) -> bool:
    cur = conn.execute(
        "UPDATE cart_item SET qty = ? WHERE visitor_id = ? AND menu_item_id = ?",
        (qty, visitor_id, menu_item_id),
    )
    conn.commit()
    return cur.rowcount > 0


def remove_cart_item(
    conn: sqlite3.Connection, visitor_id: str, menu_item_id: int
) -> bool:
    cur = conn.execute(
        "DELETE FROM cart_item WHERE visitor_id = ? AND menu_item_id = ?",
        (visitor_id, menu_item_id),
    )
    conn.commit()
    return cur.rowcount > 0


def clear_cart(conn: sqlite3.Connection, visitor_id: str) -> None:
    conn.execute("DELETE FROM cart_item WHERE visitor_id = ?", (visitor_id,))
    conn.commit()


def get_wishlist_items(conn: sqlite3.Connection, visitor_id: str) -> list[MenuItem]:
    rows = conn.execute(
        f"""
        {BASE_MENU_SELECT}
        JOIN wishlist w ON w.menu_item_id = m.id
        WHERE w.visitor_id = ? AND m.is_active = 1
        ORDER BY w.created_at DESC
        """,
        (visitor_id,),
    ).fetchall()
    return [_row_to_menu_item(r) for r in rows]


def get_wishlist_ids(conn: sqlite3.Connection, visitor_id: str) -> set[int]:
    rows = conn.execute(
        "SELECT menu_item_id FROM wishlist WHERE visitor_id = ?",
        (visitor_id,),
    ).fetchall()
    return {r["menu_item_id"] for r in rows}


def add_wishlist(conn: sqlite3.Connection, visitor_id: str, menu_item_id: int) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO wishlist (visitor_id, menu_item_id) VALUES (?, ?)",
        (visitor_id, menu_item_id),
    )
    conn.commit()


def remove_wishlist(conn: sqlite3.Connection, visitor_id: str, menu_item_id: int) -> None:
    conn.execute(
        "DELETE FROM wishlist WHERE visitor_id = ? AND menu_item_id = ?",
        (visitor_id, menu_item_id),
    )
    conn.commit()


def get_checkout_links_for_cart(conn: sqlite3.Connection, visitor_id: str) -> list[dict]:
    rows = conn.execute(
        """
        SELECT DISTINCT v.id AS vendor_id, v.name AS vendor_name, a.name AS area_name
        FROM cart_item c
        JOIN menu_item m ON m.id = c.menu_item_id
        JOIN vendor v ON v.id = m.vendor_id
        JOIN area a ON a.id = v.area_id
        WHERE c.visitor_id = ? AND m.is_active = 1
        ORDER BY v.name ASC
        """,
        (visitor_id,),
    ).fetchall()
    links = []
    for r in rows:
        query = quote_plus(f"{r['vendor_name']} {r['area_name']} Depok")
        links.append(
            {
                "vendor_id": r["vendor_id"],
                "vendor_name": r["vendor_name"],
                "area_name": r["area_name"],
                "gofood_url": f"https://gofood.co.id/search?q={query}",
                "grabfood_url": f"https://food.grab.com/id/id/restaurants?search={query}",
            }
        )
    return links


def record_checkout_click(
    conn: sqlite3.Connection, visitor_id: str, vendor_id: int, platform: str
) -> None:
    conn.execute(
        "INSERT INTO checkout_log (visitor_id, vendor_id, platform) VALUES (?, ?, ?)",
        (visitor_id, vendor_id, platform),
    )
    conn.commit()


def list_checkout_logs(conn: sqlite3.Connection, visitor_id: str) -> list[dict]:
    rows = conn.execute(
        """
        SELECT l.id, l.platform, l.clicked_at, v.id AS vendor_id, v.name AS vendor_name, a.name AS area_name
        FROM checkout_log l
        JOIN vendor v ON v.id = l.vendor_id
        JOIN area a ON a.id = v.area_id
        WHERE l.visitor_id = ?
        ORDER BY l.id DESC
        LIMIT 20
        """,
        (visitor_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def reset_visitor_data(conn: sqlite3.Connection, visitor_id: str) -> dict:
    conn.execute("DELETE FROM cart_item WHERE visitor_id = ?", (visitor_id,))
    conn.execute("DELETE FROM wishlist WHERE visitor_id = ?", (visitor_id,))
    conn.execute("DELETE FROM meal_plan WHERE visitor_id = ?", (visitor_id,))
    conn.execute("DELETE FROM checkout_log WHERE visitor_id = ?", (visitor_id,))
    conn.execute("DELETE FROM price_report WHERE visitor_id = ?", (visitor_id,))
    conn.execute(
        "UPDATE visitor SET daily_budget = 50000, target_kcal = 2000, last_seen_at = datetime('now') WHERE id = ?",
        (visitor_id,),
    )
    conn.commit()
    return dict(conn.execute("SELECT * FROM visitor WHERE id = ?", (visitor_id,)).fetchone())


def count_today_price_reports(conn: sqlite3.Connection, visitor_id: str) -> int:
    row = conn.execute(
        """
        SELECT COUNT(*) FROM price_report
        WHERE visitor_id = ? AND date(datetime(created_at, '+7 hours')) = date(datetime('now', '+7 hours'))
        """,
        (visitor_id,),
    ).fetchone()
    return int(row[0]) if row else 0


def list_all_price_reports(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        """
        SELECT r.id, r.visitor_id, r.menu_item_id, m.name AS menu_name,
               v.name AS vendor_name, a.name AS area_name,
               m.price_min, m.price_max, r.catatan, r.created_at
        FROM price_report r
        JOIN menu_item m ON m.id = r.menu_item_id
        JOIN vendor v ON v.id = m.vendor_id
        JOIN area a ON a.id = v.area_id
        ORDER BY r.id ASC
        """
    ).fetchall()
    return [dict(r) for r in rows]


def create_price_report(
    conn: sqlite3.Connection,
    visitor_id: str,
    menu_item_id: int,
    catatan: str,
) -> dict:
    cur = conn.execute(
        "INSERT INTO price_report (visitor_id, menu_item_id, catatan) VALUES (?, ?, ?)",
        (visitor_id, menu_item_id, catatan),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM price_report WHERE id = ?", (cur.lastrowid,)).fetchone()
    return dict(row)


def cleanup_stale_visitors(conn: sqlite3.Connection, *, older_than_days: int = 30) -> int:
    """Hapus visitor anonim lama tanpa aktivitas keranjang, favorit, jadwal, laporan, atau log."""
    cur = conn.execute(
        """
        DELETE FROM visitor
        WHERE last_seen_at < datetime('now', ?)
          AND NOT EXISTS (SELECT 1 FROM cart_item c WHERE c.visitor_id = visitor.id)
          AND NOT EXISTS (SELECT 1 FROM wishlist w WHERE w.visitor_id = visitor.id)
          AND NOT EXISTS (SELECT 1 FROM meal_plan p WHERE p.visitor_id = visitor.id)
          AND NOT EXISTS (SELECT 1 FROM checkout_log l WHERE l.visitor_id = visitor.id)
          AND NOT EXISTS (SELECT 1 FROM price_report r WHERE r.visitor_id = visitor.id)
        """,
        (f"-{int(older_than_days)} days",),
    )
    conn.commit()
    return cur.rowcount
