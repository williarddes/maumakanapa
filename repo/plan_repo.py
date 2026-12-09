"""Repositori SQLite untuk jadwal makan mingguan (Senin-Minggu)."""

from __future__ import annotations

import sqlite3

from core.budget import status_budget
from core.models import DayPlanResult, MenuItem
from repo.menu_repo import BASE_MENU_SELECT, _row_to_menu_item

DAY_NAMES = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")


def get_weekly_plan_map(
    conn: sqlite3.Connection, visitor_id: str
) -> dict[int, dict[str, MenuItem]]:
    rows = conn.execute(
        f"""
        SELECT p.day_of_week, p.meal_time,
               m.id, m.vendor_id, m.name, m.jenis, m.price_min, m.price_max, m.kcal,
               m.is_vegetarian, m.is_spicy, m.meal_sarapan, m.meal_siang, m.meal_malam,
               m.photo, m.price_updated_at,
               v.name AS vendor_name, v.vendor_type,
               a.slug AS area_slug, a.name AS area_name, a.segment
        FROM meal_plan p
        JOIN menu_item m ON m.id = p.menu_item_id
        JOIN vendor v ON v.id = m.vendor_id
        JOIN area a ON a.id = v.area_id
        WHERE p.visitor_id = ? AND m.is_active = 1
        ORDER BY p.day_of_week ASC
        """,
        (visitor_id,),
    ).fetchall()

    plan: dict[int, dict[str, MenuItem]] = {}
    for r in rows:
        day = r["day_of_week"]
        plan.setdefault(day, {})[r["meal_time"]] = _row_to_menu_item(r)
    return plan


def serialize_weekly_plan(
    plan_map: dict[int, dict[str, MenuItem]],
    *,
    budget_kurang_days: dict[int, int | None] | None = None,
    daily_budget: int | None = None,
) -> list[dict]:
    kurang = budget_kurang_days or {}
    days: list[dict] = []
    for day_idx, day_name in enumerate(DAY_NAMES):
        slots = plan_map.get(day_idx, {})
        serialized_slots = {}
        total_price_max = 0
        total_kcal = 0
        for waktu in ("sarapan", "siang", "malam"):
            item = slots.get(waktu)
            if item is not None:
                serialized_slots[waktu] = item.to_dict()
                total_price_max += item.price_max
                total_kcal += item.kcal or 0
            else:
                serialized_slots[waktu] = None

        over_daily = (
            daily_budget is not None
            and bool(slots)
            and total_price_max > daily_budget
        )
        is_kurang = (day_idx in kurang) or over_daily
        cheapest_total = (
            kurang.get(day_idx)
            if day_idx in kurang
            else (total_price_max if over_daily else None)
        )

        if daily_budget is not None and bool(slots):
            day_stat = status_budget(daily_budget, total_price_max)
            day_percent: int | None = day_stat["percent"]
            day_status: str | None = day_stat["status"]
        else:
            day_percent = None
            day_status = None

        entry = {
            "day_of_week": day_idx,
            "day_name": day_name,
            "slots": serialized_slots,
            "total_price_max": total_price_max,
            "total_kcal": total_kcal,
            "budget_kurang": is_kurang,
            "cheapest_total": cheapest_total,
            "percent": day_percent,
            "status": day_status,
        }
        days.append(entry)
    return days


def upsert_plan_slot(
    conn: sqlite3.Connection,
    visitor_id: str,
    day_of_week: int,
    meal_time: str,
    menu_item_id: int,
) -> None:
    conn.execute(
        """
        INSERT INTO meal_plan (visitor_id, day_of_week, meal_time, menu_item_id)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(visitor_id, day_of_week, meal_time) DO UPDATE SET
            menu_item_id = excluded.menu_item_id
        """,
        (visitor_id, day_of_week, meal_time, menu_item_id),
    )
    conn.commit()


def delete_plan_slot(
    conn: sqlite3.Connection,
    visitor_id: str,
    day_of_week: int,
    meal_time: str,
) -> None:
    conn.execute(
        "DELETE FROM meal_plan WHERE visitor_id = ? AND day_of_week = ? AND meal_time = ?",
        (visitor_id, day_of_week, meal_time),
    )
    conn.commit()


def apply_generated_plan(
    conn: sqlite3.Connection,
    visitor_id: str,
    results: list[DayPlanResult],
    *,
    overwrite: bool = False,
) -> dict[int, int | None]:
    if overwrite:
        conn.execute("DELETE FROM meal_plan WHERE visitor_id = ?", (visitor_id,))
    kurang_map: dict[int, int | None] = {}
    for day_res in results:
        if day_res.budget_kurang:
            kurang_map[day_res.day_of_week] = day_res.cheapest_total
        for waktu, item in day_res.slots.items():
            conn.execute(
                """
                INSERT INTO meal_plan (visitor_id, day_of_week, meal_time, menu_item_id)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(visitor_id, day_of_week, meal_time) DO UPDATE SET
                    menu_item_id = excluded.menu_item_id
                """,
                (visitor_id, day_res.day_of_week, waktu, item.id),
            )
    conn.commit()
    return kurang_map
