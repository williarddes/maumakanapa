"""Repositori SQLite untuk area, warung, dan menu makanan."""

from __future__ import annotations

import sqlite3

from core.models import AreaInfo, MenuItem, VendorInfo
from repo.db import escape_like

SORT_WHITELIST = {
    "nama": "m.name ASC, m.id ASC",
    "harga": "m.price_max ASC, m.price_min ASC, m.name ASC",
    "kkal": "CASE WHEN m.kcal IS NULL THEN 1 ELSE 0 END, m.kcal ASC, m.name ASC",
}

MEAL_COLUMN_WHITELIST = {
    "sarapan": "m.meal_sarapan = 1",
    "siang": "m.meal_siang = 1",
    "malam": "m.meal_malam = 1",
}

BASE_MENU_SELECT = """
    SELECT
        m.id, m.vendor_id, m.name, m.jenis, m.price_min, m.price_max, m.kcal,
        m.is_vegetarian, m.is_spicy, m.meal_sarapan, m.meal_siang, m.meal_malam,
        m.photo, m.price_updated_at,
        v.name AS vendor_name, v.vendor_type,
        a.slug AS area_slug, a.name AS area_name, a.segment
    FROM menu_item m
    JOIN vendor v ON v.id = m.vendor_id
    JOIN area a ON a.id = v.area_id
"""


def _row_to_menu_item(row: sqlite3.Row) -> MenuItem:
    return MenuItem(
        id=row["id"],
        vendor_id=row["vendor_id"],
        name=row["name"],
        jenis=row["jenis"],
        price_min=row["price_min"],
        price_max=row["price_max"],
        kcal=row["kcal"],
        is_vegetarian=bool(row["is_vegetarian"]),
        is_spicy=bool(row["is_spicy"]),
        meal_sarapan=bool(row["meal_sarapan"]),
        meal_siang=bool(row["meal_siang"]),
        meal_malam=bool(row["meal_malam"]),
        photo=row["photo"],
        price_updated_at=row["price_updated_at"],
        vendor_name=row["vendor_name"],
        vendor_type=row["vendor_type"],
        area_slug=row["area_slug"],
        area_name=row["area_name"],
        segment=row["segment"],
    )


def list_areas(conn: sqlite3.Connection) -> list[AreaInfo]:
    rows = conn.execute(
        """
        SELECT a.slug, a.name, a.segment, a.note, COUNT(m.id) AS menu_count
        FROM area a
        LEFT JOIN vendor v ON v.area_id = a.id
        LEFT JOIN menu_item m ON m.vendor_id = v.id AND m.is_active = 1
        GROUP BY a.id
        ORDER BY CASE WHEN a.segment = 'kampus_ui' THEN 0 ELSE 1 END, a.id ASC
        """
    ).fetchall()
    return [
        AreaInfo(
            slug=r["slug"],
            name=r["name"],
            segment=r["segment"],
            note=r["note"],
            menu_count=r["menu_count"],
        )
        for r in rows
    ]


def area_slug_exists(conn: sqlite3.Connection, slug: str) -> bool:
    row = conn.execute("SELECT 1 FROM area WHERE slug = ?", (slug,)).fetchone()
    return row is not None


def _build_menu_where(filters: dict) -> tuple[list[str], list]:
    clauses = ["m.is_active = 1"]
    params: list = []

    q = filters.get("q")
    if q:
        escaped = f"%{escape_like(q)}%"
        clauses.append("(LOWER(m.name) LIKE LOWER(?) ESCAPE '\\' OR LOWER(v.name) LIKE LOWER(?) ESCAPE '\\')")
        params.extend([escaped, escaped])

    if filters.get("area"):
        clauses.append("a.slug = ?")
        params.append(filters["area"])

    if filters.get("segment"):
        clauses.append("a.segment = ?")
        params.append(filters["segment"])

    if filters.get("jenis"):
        clauses.append("m.jenis = ?")
        params.append(filters["jenis"])

    if filters.get("vegetarian") is True:
        clauses.append("m.is_vegetarian = 1")

    if filters.get("pedas") is True:
        clauses.append("m.is_spicy = 1")

    if filters.get("wishlist_visitor_id"):
        clauses.append("EXISTS (SELECT 1 FROM wishlist w WHERE w.menu_item_id = m.id AND w.visitor_id = ?)")
        params.append(filters["wishlist_visitor_id"])

    if filters.get("harga_maks") is not None:
        clauses.append("m.price_max <= ?")
        params.append(filters["harga_maks"])

    if filters.get("kkal_maks") is not None:
        clauses.append("m.kcal IS NOT NULL AND m.kcal <= ?")
        params.append(filters["kkal_maks"])

    waktu = filters.get("waktu")
    if waktu in MEAL_COLUMN_WHITELIST:
        clauses.append(MEAL_COLUMN_WHITELIST[waktu])

    open_now_hhmm = filters.get("open_now_hhmm")
    if open_now_hhmm:
        clauses.append(
            "v.open_time IS NOT NULL AND v.close_time IS NOT NULL AND ("
            "(v.open_time <= v.close_time AND ? >= v.open_time AND ? <= v.close_time) OR "
            "(v.open_time > v.close_time AND (? >= v.open_time OR ? <= v.close_time))"
            ")"
        )
        params.extend([open_now_hhmm, open_now_hhmm, open_now_hhmm, open_now_hhmm])

    return clauses, params


def query_menus(
    conn: sqlite3.Connection,
    filters: dict | None = None,
    *,
    urut: str = "nama",
    page: int = 1,
    limit: int = 12,
) -> tuple[list[MenuItem], int]:
    clauses, params = _build_menu_where(filters or {})
    where_sql = " WHERE " + " AND ".join(clauses)
    order_sql = SORT_WHITELIST.get(urut, SORT_WHITELIST["nama"])

    total = conn.execute(
        f"SELECT COUNT(*) FROM menu_item m JOIN vendor v ON v.id = m.vendor_id JOIN area a ON a.id = v.area_id {where_sql}",
        params,
    ).fetchone()[0]

    offset = (page - 1) * limit
    rows = conn.execute(
        f"{BASE_MENU_SELECT} {where_sql} ORDER BY {order_sql} LIMIT ? OFFSET ?",
        [*params, limit, offset],
    ).fetchall()

    return [_row_to_menu_item(r) for r in rows], total


def get_menu_by_id(conn: sqlite3.Connection, menu_id: int) -> MenuItem | None:
    row = conn.execute(
        f"{BASE_MENU_SELECT} WHERE m.id = ? AND m.is_active = 1",
        (menu_id,),
    ).fetchone()
    return _row_to_menu_item(row) if row else None


def get_vendor_with_menus(
    conn: sqlite3.Connection, vendor_id: int
) -> tuple[VendorInfo, list[MenuItem]] | None:
    vrow = conn.execute(
        """
        SELECT v.id, v.name, v.vendor_type, v.location_note, v.open_time, v.close_time,
               a.slug AS area_slug, a.name AS area_name, a.segment
        FROM vendor v
        JOIN area a ON a.id = v.area_id
        WHERE v.id = ?
        """,
        (vendor_id,),
    ).fetchone()
    if not vrow:
        return None

    vendor = VendorInfo(
        id=vrow["id"],
        name=vrow["name"],
        vendor_type=vrow["vendor_type"],
        area_slug=vrow["area_slug"],
        area_name=vrow["area_name"],
        segment=vrow["segment"],
        location_note=vrow["location_note"],
        open_time=vrow["open_time"],
        close_time=vrow["close_time"],
    )
    mrows = conn.execute(
        f"{BASE_MENU_SELECT} WHERE m.vendor_id = ? AND m.is_active = 1 ORDER BY m.name ASC",
        (vendor_id,),
    ).fetchall()
    return vendor, [_row_to_menu_item(r) for r in mrows]


def list_candidates_by_meal_times(
    conn: sqlite3.Connection,
    meals: list[str],
    filters: dict | None = None,
) -> dict[str, list[MenuItem]]:
    """Ambil daftar kandidat menu untuk setiap waktu makan sesuai filter."""
    base_filters = dict(filters or {})
    result: dict[str, list[MenuItem]] = {}
    for meal in meals:
        meal_filters = {**base_filters, "waktu": meal}
        items, _ = query_menus(conn, meal_filters, urut="harga", page=1, limit=500)
        result[meal] = items
    return result
