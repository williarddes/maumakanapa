"""Logika jam buka warung (Asia/Jakarta), jam makan, dan usia pengecekan harga."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from typing import Mapping
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    JAKARTA_TZ = ZoneInfo("Asia/Jakarta")
except ZoneInfoNotFoundError:
    JAKARTA_TZ = timezone(timedelta(hours=7), name="Asia/Jakarta")

MEAL_WINDOWS: dict[str, tuple[str, str]] = {
    "sarapan": ("05:00", "10:00"),
    "siang": ("11:00", "15:00"),
    "malam": ("17:30", "21:30"),
}

MEAL_TIME_DEFAULTS: dict[str, time] = {
    "sarapan": time(7, 0),
    "siang": time(12, 30),
    "malam": time(19, 0),
}

MEAL_TIME_BOUNDS: dict[str, tuple[time, time]] = {
    "sarapan": (time(5, 0), time(10, 0)),
    "siang": (time(11, 0), time(15, 0)),
    "malam": (time(17, 30), time(21, 30)),
}

MEAL_LABELS_ID: dict[str, str] = {
    "sarapan": "Sarapan",
    "siang": "Makan Siang",
    "malam": "Makan Malam",
}

MIN_MEAL_GAP_MINUTES = 180


def _to_time(val: time | str) -> time:
    if isinstance(val, time):
        return time(val.hour, val.minute)
    if isinstance(val, str):
        parts = val.strip().replace(".", ":").split(":")
        if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
            h, m = int(parts[0]), int(parts[1])
            if 0 <= h <= 23 and 0 <= m <= 59:
                return time(h, m)
    raise ValueError("Format jam makan tidak valid (gunakan HH:MM)")


def _to_minutes(t: time) -> int:
    return t.hour * 60 + t.minute


def _fmt_dot(t: time) -> str:
    return f"{t.hour:02d}.{t.minute:02d}"


def validasi_jam_slot(slot_type: str, jam: time | str) -> time:
    """Validasi jam makan untuk satu slot waktu terhadap batas yang diizinkan."""
    if slot_type not in MEAL_TIME_BOUNDS:
        raise ValueError(f"Jenis waktu makan tidak dikenal: {slot_type}")
    parsed = _to_time(jam)
    low, high = MEAL_TIME_BOUNDS[slot_type]
    if not (low <= parsed <= high):
        raise ValueError(
            f"Jam {MEAL_LABELS_ID[slot_type]} harus antara {_fmt_dot(low)}-{_fmt_dot(high)}"
        )
    return parsed


def validasi_urutan_jam_makan(jam_per_slot: Mapping[str, time | str]) -> dict[str, time]:
    """Validasi tiap slot jam makan beserta urutan sarapan < siang < malam dan jarak min. 3 jam."""
    parsed: dict[str, time] = {}
    for slot_type in ("sarapan", "siang", "malam"):
        if slot_type in jam_per_slot and jam_per_slot[slot_type] is not None:
            parsed[slot_type] = validasi_jam_slot(slot_type, jam_per_slot[slot_type])

    if "sarapan" in parsed and "siang" in parsed:
        diff = _to_minutes(parsed["siang"]) - _to_minutes(parsed["sarapan"])
        if diff <= 0:
            raise ValueError("Jam Makan Siang harus lebih siang daripada Sarapan")
        if diff < MIN_MEAL_GAP_MINUTES:
            raise ValueError("Jarak antara Sarapan dan Makan Siang minimal 3 jam")

    if "siang" in parsed and "malam" in parsed:
        diff = _to_minutes(parsed["malam"]) - _to_minutes(parsed["siang"])
        if diff <= 0:
            raise ValueError("Jam Makan Malam harus lebih malam daripada Makan Siang")
        if diff < MIN_MEAL_GAP_MINUTES:
            raise ValueError("Jarak antara Makan Siang dan Makan Malam minimal 3 jam")

    if "sarapan" in parsed and "malam" in parsed:
        diff = _to_minutes(parsed["malam"]) - _to_minutes(parsed["sarapan"])
        if diff <= 0:
            raise ValueError("Jam Makan Malam harus lebih malam daripada Sarapan")

    return parsed


def jakarta_now(now: datetime | None = None) -> tuple[str, date]:
    """Kembalikan (HH:MM, date) saat ini untuk zona waktu Asia/Jakarta."""
    current = now.astimezone(JAKARTA_TZ) if now is not None else datetime.now(JAKARTA_TZ)
    return current.strftime("%H:%M"), current.date()


def is_vendor_open(
    open_time: str | None,
    close_time: str | None,
    current_hhmm: str,
) -> bool:
    """Cek apakah warung buka pada jam `current_hhmm` (mendukung jam lewat tengah malam)."""
    if not open_time or not close_time:
        return False
    if open_time <= close_time:
        return open_time <= current_hhmm <= close_time
    return current_hhmm >= open_time or current_hhmm <= close_time


def calc_price_age_days(
    price_updated_at: str,
    today: date | None = None,
) -> int | None:
    """Hitung selisih hari sejak `price_updated_at` hingga `today` (minimal 0)."""
    try:
        checked_date = date.fromisoformat(price_updated_at)
    except ValueError:
        return None
    ref_today = today if today is not None else jakarta_now()[1]
    return max(0, (ref_today - checked_date).days)


def format_price_age_label(days: int | None) -> str:
    """Bentuk label usia pengecekan harga untuk ditampilkan ke pengguna."""
    if days is None:
        return "Tanggal cek harga belum dicatat"
    if days == 0:
        return "Harga dicek hari ini"
    return f"Harga dicek {days} hari lalu"
