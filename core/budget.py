"""Logika perhitungan total keranjang dan status budget harian."""

from __future__ import annotations

from typing import Iterable

from core.models import CartEntry


def status_budget(budget: int, total: int) -> dict:
    """Hitung sisa, persentase terpakai, dan status budget ('aman', 'hati-hati', 'over')."""
    sisa = budget - total
    if budget > 0:
        persen = round(total / budget * 100)
    else:
        persen = 0 if total == 0 else 100

    if total > budget:
        status = "over"
    elif budget > 0 and total * 100 >= budget * 80:
        status = "hati-hati"
    else:
        status = "aman"

    return {
        "daily_budget": budget,
        "spent": total,
        "remaining": sisa,
        "percent": persen,
        "status": status,
    }


def hitung_total_keranjang(entries: Iterable[CartEntry]) -> tuple[int, int, int]:
    """Kembalikan (total_harga_price_max, total_kcal, total_qty)."""
    total_harga = 0
    total_kcal = 0
    total_qty = 0
    for entry in entries:
        total_harga += entry.menu.price_max * entry.qty
        total_kcal += (entry.menu.kcal or 0) * entry.qty
        total_qty += entry.qty
    return total_harga, total_kcal, total_qty


def ringkasan_mingguan(total_mingguan: int, daily_budget: int) -> dict:
    """Hitung perbandingan total harga 7 hari dengan budget_harian * 7."""
    weekly_budget = daily_budget * 7
    stat = status_budget(weekly_budget, total_mingguan)
    return {
        "weekly_total": total_mingguan,
        "weekly_budget": weekly_budget,
        "remaining": stat["remaining"],
        "percent": stat["percent"],
        "status": stat["status"],
    }
