"""Repositori jadwal makan mingguan (multi-minggu per user_id dan week_start)."""

from __future__ import annotations

from datetime import date, time
import json

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from core.budget import status_budget
from core.hours import MEAL_TIME_DEFAULTS, validasi_jam_slot, validasi_urutan_jam_makan
from core.models import DayPlanResult
from core.schedule_dates import DAY_NAMES_ID, rentang_minggu
from core.validation import validasi_biaya, validasi_catatan, validasi_nama_menu
from db.models import Area, CatalogMenuItem, MealPlan, MealSlot, Vendor

MEAL_SLOTS = ("sarapan", "siang", "malam")


def _validate_week_day_slot(week_start: date, day_index: int, slot_type: str) -> None:
    rentang_minggu(week_start)
    if isinstance(day_index, bool) or not isinstance(day_index, int) or not (0 <= day_index <= 6):
        raise ValueError("day_index harus antara 0 (Senin) sampai 6 (Minggu)")
    if slot_type not in MEAL_SLOTS:
        raise ValueError("slot_type harus sarapan, siang, atau malam")


def get_or_create_plan(session: Session, user_id: int, week_start: date) -> MealPlan:
    """Ambil atau buat record MealPlan untuk (user_id, week_start Senin)."""
    rentang_minggu(week_start)
    plan = session.execute(
        select(MealPlan).where(
            MealPlan.user_id == user_id,
            MealPlan.week_start == week_start,
        )
    ).scalar_one_or_none()
    if plan is None:
        plan = MealPlan(user_id=user_id, week_start=week_start)
        session.add(plan)
        session.flush()
    return plan


def list_user_weeks(session: Session, user_id: int) -> list[date]:
    """Kembalikan daftar tanggal Senin yang memiliki jadwal milik user_id."""
    rows = session.execute(
        select(MealPlan.week_start)
        .where(MealPlan.user_id == user_id)
        .order_by(MealPlan.week_start.asc())
    ).scalars().all()
    return list(rows)


def _load_plan_slots(session: Session, user_id: int, week_start: date) -> tuple[MealPlan | None, dict[int, dict[str, MealSlot]]]:
    plan = session.execute(
        select(MealPlan).where(
            MealPlan.user_id == user_id,
            MealPlan.week_start == week_start,
        )
    ).scalar_one_or_none()
    if plan is None:
        return None, {}

    rows = session.execute(
        select(MealSlot)
        .where(MealSlot.plan_id == plan.id)
        .order_by(MealSlot.day_index.asc())
    ).scalars().all()
    by_day: dict[int, dict[str, MealSlot]] = {}
    for row in rows:
        by_day.setdefault(row.day_index, {})[row.slot_type] = row
    return plan, by_day


def _load_catalog_meta(session: Session, menu_ids: set[int]) -> dict[int, dict]:
    if not menu_ids:
        return {}
    rows = session.execute(
        select(
            CatalogMenuItem.id,
            Vendor.name.label("vendor_name"),
            Area.name.label("area_name"),
        )
        .join(Vendor, Vendor.id == CatalogMenuItem.vendor_id)
        .join(Area, Area.id == Vendor.area_id)
        .where(CatalogMenuItem.id.in_(menu_ids))
    ).all()
    return {
        r.id: {"vendor": {"name": r.vendor_name}, "area": {"name": r.area_name}}
        for r in rows
    }


def get_weekly_plan_data(
    session: Session,
    user_id: int,
    week_start: date,
    *,
    daily_budget: int | None = None,
    budget_kurang_days: dict[int, int | None] | None = None,
) -> list[dict]:
    """Susun struktur 7 hari (Senin..Minggu) milik user untuk week_start tertentu."""
    rentang_minggu(week_start)
    _, by_day = _load_plan_slots(session, user_id, week_start)
    menu_ids = {
        slot.menu_item_id
        for slots in by_day.values()
        for slot in slots.values()
        if slot.menu_item_id is not None
    }
    meta_map = _load_catalog_meta(session, menu_ids)
    kurang = budget_kurang_days or {}

    days: list[dict] = []
    for day_idx, day_name in enumerate(DAY_NAMES_ID):
        day_slots = by_day.get(day_idx, {})
        serialized_slots: dict[str, dict | None] = {}
        total_price_max = 0
        total_kcal = 0

        for waktu in MEAL_SLOTS:
            slot = day_slots.get(waktu)
            if slot is None:
                serialized_slots[waktu] = None
                continue
            extra = meta_map.get(slot.menu_item_id or -1, {"vendor": {"name": "Menu Kustom"}, "area": {"name": "Catatan Pribadi"}})
            serialized_slots[waktu] = {
                "id": slot.menu_item_id or slot.id,
                "slot_id": slot.id,
                "menu_item_id": slot.menu_item_id,
                "name": slot.menu_name,
                "price_max": slot.est_cost,
                "est_cost": slot.est_cost,
                "kcal": slot.kcal,
                "meal_time": slot.meal_time.strftime("%H:%M"),
                "note": slot.note,
                "vendor": extra["vendor"],
                "area": extra["area"],
            }
            total_price_max += slot.est_cost
            total_kcal += slot.kcal or 0

        has_slots = bool(day_slots)
        over_daily = daily_budget is not None and has_slots and total_price_max > daily_budget
        is_kurang = (day_idx in kurang) or over_daily
        cheapest_total = (
            kurang.get(day_idx)
            if day_idx in kurang
            else (total_price_max if over_daily else None)
        )

        if daily_budget is not None and has_slots:
            stat = status_budget(daily_budget, total_price_max)
            day_percent: int | None = stat["percent"]
            day_status: str | None = stat["status"]
        else:
            day_percent = None
            day_status = None

        days.append(
            {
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
        )
    return days


def upsert_meal_slot(
    session: Session,
    user_id: int,
    week_start: date,
    day_index: int,
    slot_type: str,
    *,
    meal_time: time | str,
    menu_name: str,
    est_cost: int,
    kcal: int | None = None,
    note: str = "",
    menu_item_id: int | None = None,
) -> dict:
    """Simpan atau perbarui satu slot makan dengan validasi sisi server penuh."""
    _validate_week_day_slot(week_start, day_index, slot_type)
    clean_time = validasi_jam_slot(slot_type, meal_time)
    clean_name = validasi_nama_menu(menu_name)
    clean_cost = validasi_biaya(est_cost)
    clean_note = validasi_catatan(note)
    if kcal is not None and (isinstance(kcal, bool) or not isinstance(kcal, int) or kcal < 0):
        raise ValueError("Nilai kalori harus bilangan bulat 0 atau lebih")

    plan = get_or_create_plan(session, user_id, week_start)
    existing_day_slots = session.execute(
        select(MealSlot).where(
            MealSlot.plan_id == plan.id,
            MealSlot.day_index == day_index,
        )
    ).scalars().all()

    day_times: dict[str, time] = {s.slot_type: s.meal_time for s in existing_day_slots}
    day_times[slot_type] = clean_time
    validasi_urutan_jam_makan(day_times)

    slot = next((s for s in existing_day_slots if s.slot_type == slot_type), None)
    if slot is None:
        slot = MealSlot(
            plan_id=plan.id,
            day_index=day_index,
            slot_type=slot_type,
            meal_time=clean_time,
            menu_item_id=menu_item_id,
            menu_name=clean_name,
            est_cost=clean_cost,
            kcal=kcal,
            note=clean_note,
        )
        session.add(slot)
    else:
        slot.meal_time = clean_time
        slot.menu_item_id = menu_item_id
        slot.menu_name = clean_name
        slot.est_cost = clean_cost
        slot.kcal = kcal
        slot.note = clean_note

    session.commit()
    session.refresh(slot)
    return {
        "id": slot.id,
        "day_index": slot.day_index,
        "slot_type": slot.slot_type,
        "meal_time": slot.meal_time.strftime("%H:%M"),
        "menu_item_id": slot.menu_item_id,
        "menu_name": slot.menu_name,
        "est_cost": slot.est_cost,
        "kcal": slot.kcal,
        "note": slot.note,
    }


def delete_meal_slot(
    session: Session,
    user_id: int,
    week_start: date,
    day_index: int,
    slot_type: str,
) -> bool:
    """Hapus satu slot milik user_id pada week_start tertentu."""
    _validate_week_day_slot(week_start, day_index, slot_type)
    plan = session.execute(
        select(MealPlan).where(
            MealPlan.user_id == user_id,
            MealPlan.week_start == week_start,
        )
    ).scalar_one_or_none()
    if plan is None:
        return False
    res = session.execute(
        delete(MealSlot).where(
            MealSlot.plan_id == plan.id,
            MealSlot.day_index == day_index,
            MealSlot.slot_type == slot_type,
        )
    )
    session.commit()
    return (res.rowcount or 0) > 0


def copy_day_slots(
    session: Session,
    user_id: int,
    week_start: date,
    source_day_index: int,
    target_day_indices: list[int],
    *,
    overwrite: bool = False,
) -> int:
    """Salin seluruh slot dari satu hari ke hari-hari tujuan pada minggu yang sama."""
    rentang_minggu(week_start)
    if not (0 <= source_day_index <= 6):
        raise ValueError("Hari asal tidak valid")
    targets = [d for d in target_day_indices if isinstance(d, int) and 0 <= d <= 6 and d != source_day_index]
    if not targets:
        return 0

    plan, by_day = _load_plan_slots(session, user_id, week_start)
    source_slots = by_day.get(source_day_index, {})
    if plan is None or not source_slots:
        return 0

    copied = 0
    for target_day in targets:
        target_slots = by_day.get(target_day, {})
        candidate_times = {s_type: s.meal_time for s_type, s in target_slots.items()}
        for s_type, src in source_slots.items():
            if overwrite or s_type not in target_slots:
                candidate_times[s_type] = src.meal_time
        validasi_urutan_jam_makan(candidate_times)

        for s_type, src in source_slots.items():
            existing = target_slots.get(s_type)
            if existing is not None and not overwrite:
                continue
            if existing is None:
                session.add(
                    MealSlot(
                        plan_id=plan.id,
                        day_index=target_day,
                        slot_type=s_type,
                        meal_time=src.meal_time,
                        menu_item_id=src.menu_item_id,
                        menu_name=src.menu_name,
                        est_cost=src.est_cost,
                        kcal=src.kcal,
                        note=src.note,
                    )
                )
            else:
                existing.meal_time = src.meal_time
                existing.menu_item_id = src.menu_item_id
                existing.menu_name = src.menu_name
                existing.est_cost = src.est_cost
                existing.kcal = src.kcal
                existing.note = src.note
            copied += 1

    session.commit()
    return copied


def clear_week_plan(session: Session, user_id: int, week_start: date) -> int:
    """Hapus seluruh slot pada minggu tertentu milik user_id (minggu lain tidak terpengaruh)."""
    rentang_minggu(week_start)
    plan = session.execute(
        select(MealPlan).where(
            MealPlan.user_id == user_id,
            MealPlan.week_start == week_start,
        )
    ).scalar_one_or_none()
    if plan is None:
        return 0
    res = session.execute(delete(MealSlot).where(MealSlot.plan_id == plan.id))
    session.commit()
    return res.rowcount or 0


def apply_generated_week(
    session: Session,
    user_id: int,
    week_start: date,
    results: list[DayPlanResult],
    *,
    overwrite: bool = False,
) -> dict[int, int | None]:
    """Terapkan hasil generator core.planner.buat_jadwal_mingguan ke database."""
    plan = get_or_create_plan(session, user_id, week_start)
    if overwrite:
        session.execute(delete(MealSlot).where(MealSlot.plan_id == plan.id))
        session.flush()

    existing_rows = session.execute(
        select(MealSlot).where(MealSlot.plan_id == plan.id)
    ).scalars().all()
    existing_map = {(r.day_index, r.slot_type): r for r in existing_rows}

    kurang_map: dict[int, int | None] = {}
    for day_res in results:
        if day_res.budget_kurang:
            kurang_map[day_res.day_of_week] = day_res.cheapest_total
        for waktu, item in day_res.slots.items():
            key = (day_res.day_of_week, waktu)
            clean_name = validasi_nama_menu(item.name[:60])
            existing_slot = existing_map.get(key)
            if existing_slot is None:
                session.add(
                    MealSlot(
                        plan_id=plan.id,
                        day_index=day_res.day_of_week,
                        slot_type=waktu,
                        meal_time=MEAL_TIME_DEFAULTS[waktu],
                        menu_item_id=item.id,
                        menu_name=clean_name,
                        est_cost=item.price_max,
                        kcal=item.kcal,
                        note="",
                    )
                )
            elif overwrite:
                existing_slot.meal_time = MEAL_TIME_DEFAULTS[waktu]
                existing_slot.menu_item_id = item.id
                existing_slot.menu_name = clean_name
                existing_slot.est_cost = item.price_max
                existing_slot.kcal = item.kcal
    session.commit()
    return kurang_map


def import_legacy_schedule_json(
    session: Session,
    user_id: int,
    week_start: date,
    raw_json: str,
) -> int:
    """Impor jadwal lama berformat JSON (array hari atau dict waktu -> menu) ke akun baru."""
    data = json.loads(raw_json)
    imported = 0

    if isinstance(data, list):
        for idx, day_obj in enumerate(data[:7]):
            if not isinstance(day_obj, dict):
                continue
            day_idx = int(day_obj.get("day_of_week", idx))
            slots = day_obj.get("slots", {})
            if not isinstance(slots, dict):
                continue
            for slot_type in MEAL_SLOTS:
                item = slots.get(slot_type)
                if not isinstance(item, dict) or not item.get("name"):
                    continue
                upsert_meal_slot(
                    session,
                    user_id,
                    week_start,
                    day_idx,
                    slot_type,
                    meal_time=item.get("meal_time") or MEAL_TIME_DEFAULTS[slot_type],
                    menu_name=str(item["name"])[:60],
                    est_cost=int(item.get("price_max", item.get("est_cost", 0))),
                    kcal=item.get("kcal"),
                    note=str(item.get("note", "")),
                    menu_item_id=item.get("menu_item_id") or item.get("id"),
                )
                imported += 1
    elif isinstance(data, dict):
        for slot_type, key_legacy in (("sarapan", "Sarapan"), ("siang", "Makan Siang"), ("malam", "Makan Malam")):
            item = data.get(slot_type) or data.get(key_legacy)
            if not isinstance(item, dict):
                continue
            name = item.get("nama") or item.get("name")
            if not name:
                continue
            cost = int(item.get("harga", item.get("price_max", 0)))
            upsert_meal_slot(
                session,
                user_id,
                week_start,
                0,
                slot_type,
                meal_time=MEAL_TIME_DEFAULTS[slot_type],
                menu_name=str(name)[:60],
                est_cost=cost,
                kcal=item.get("kcal"),
            )
            imported += 1
    else:
        raise ValueError("Format JSON jadwal tidak dikenali")

    return imported
