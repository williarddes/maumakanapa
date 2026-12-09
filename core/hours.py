"""Logika jam buka warung (Asia/Jakarta) dan usia pengecekan harga."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    JAKARTA_TZ = ZoneInfo("Asia/Jakarta")
except ZoneInfoNotFoundError:
    JAKARTA_TZ = timezone(timedelta(hours=7), name="Asia/Jakarta")

MEAL_WINDOWS: dict[str, tuple[str, str]] = {
    "sarapan": ("06:30", "09:00"),
    "siang": ("11:30", "14:00"),
    "malam": ("17:30", "20:00"),
}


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
