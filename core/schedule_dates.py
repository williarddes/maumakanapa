"""Perhitungan tanggal jadwal mingguan zona Asia/Jakarta dengan nama hari/bulan Indonesia."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from core.hours import jakarta_now

DAY_NAMES_ID: tuple[str, ...] = (
    "Senin",
    "Selasa",
    "Rabu",
    "Kamis",
    "Jumat",
    "Sabtu",
    "Minggu",
)

DAY_SHORTS_ID: tuple[str, ...] = ("Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min")

MONTH_NAMES_ID: tuple[str, ...] = (
    "Januari",
    "Februari",
    "Maret",
    "April",
    "Mei",
    "Juni",
    "Juli",
    "Agustus",
    "September",
    "Oktober",
    "November",
    "Desember",
)

MONTH_SHORTS_ID: tuple[str, ...] = (
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "Mei",
    "Jun",
    "Jul",
    "Agu",
    "Sep",
    "Okt",
    "Nov",
    "Des",
)


def hari_ini_jakarta(now: datetime | None = None) -> date:
    """Kembalikan tanggal hari ini menurut zona waktu Asia/Jakarta."""
    _, today = jakarta_now(now)
    return today


def senin_minggu_ini(hari_ini: date | None = None) -> date:
    """Hitung tanggal hari Senin pada minggu berjalan."""
    ref = hari_ini if hari_ini is not None else hari_ini_jakarta()
    return ref - timedelta(days=ref.weekday())


def senin_minggu_depan(hari_ini: date | None = None) -> date:
    """Hitung tanggal Senin minggu depan: hari_ini + (7 - hari_ini.weekday())."""
    ref = hari_ini if hari_ini is not None else hari_ini_jakarta()
    return ref + timedelta(days=(7 - ref.weekday()))


def rentang_minggu(week_start: date) -> tuple[date, date]:
    """Kembalikan rentang (Senin, Minggu) untuk `week_start` yang wajib hari Senin."""
    if not isinstance(week_start, date) or isinstance(week_start, datetime) or week_start.weekday() != 0:
        raise ValueError("Tanggal awal minggu (week_start) harus jatuh pada hari Senin")
    return week_start, week_start + timedelta(days=6)


def tanggal_hari_dalam_minggu(week_start: date, day_index: int) -> date:
    """Kembalikan tanggal pada indeks hari 0 (Senin) sampai 6 (Minggu)."""
    if isinstance(day_index, bool) or not isinstance(day_index, int) or not (0 <= day_index <= 6):
        raise ValueError("day_index harus di antara 0 (Senin) sampai 6 (Minggu)")
    senin, _ = rentang_minggu(week_start)
    return senin + timedelta(days=day_index)


def format_tanggal_id(d: date, *, singkat: bool = False) -> str:
    """Format tanggal dalam Bahasa Indonesia tanpa bergantung locale OS."""
    months = MONTH_SHORTS_ID if singkat else MONTH_NAMES_ID
    return f"{d.day} {months[d.month - 1]}"


def format_rentang_minggu_id(week_start: date) -> str:
    """Format teks rentang Senin-Minggu dalam Bahasa Indonesia."""
    senin, minggu = rentang_minggu(week_start)
    if senin.month == minggu.month and senin.year == minggu.year:
        return f"{senin.day} sampai {minggu.day} {MONTH_NAMES_ID[minggu.month - 1]} {minggu.year}"
    if senin.year == minggu.year:
        return (
            f"{senin.day} {MONTH_NAMES_ID[senin.month - 1]} sampai "
            f"{minggu.day} {MONTH_NAMES_ID[minggu.month - 1]} {minggu.year}"
        )
    return (
        f"{senin.day} {MONTH_NAMES_ID[senin.month - 1]} {senin.year} sampai "
        f"{minggu.day} {MONTH_NAMES_ID[minggu.month - 1]} {minggu.year}"
    )
