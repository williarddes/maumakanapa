"""Logika penyusunan jadwal makan mingguan otomatis tanpa mengulang menu kemarin."""

from __future__ import annotations

import random
from typing import Mapping, Sequence

from core.models import DayPlanResult, MenuItem
from core.randomizer import acak_menu, hitung_kombinasi_termurah

MEAL_SLOTS = ("sarapan", "siang", "malam")


def buat_jadwal_mingguan(
    kandidat_per_waktu: Mapping[str, Sequence[MenuItem]],
    budget_harian: int,
    existing_plan: Mapping[int, Mapping[str, MenuItem]] | None = None,
    *,
    overwrite: bool = False,
    rng=random,
) -> list[DayPlanResult]:
    """Susun jadwal makan untuk 7 hari (0=Senin..6=Minggu).

    - Menghindari pengulangan menu yang dipakai di hari sebelumnya pada waktu yang sama
      bila masih tersedia alternatif lain.
    - Mempertahankan slot yang sudah diisi manual kecuali `overwrite=True`.
    - Menandai hari dengan `budget_kurang=True` dan `cheapest_total` bila budget harian
      tidak mencukupi.
    """
    existing = existing_plan or {}
    hasil_mingguan: list[DayPlanResult] = []
    kemarin: dict[str, int] = {}

    for day in range(7):
        slot_manual = {} if overwrite else dict(existing.get(day, {}))
        slot_kosong = [w for w in MEAL_SLOTS if w not in slot_manual]
        manual_total = sum(item.price_max for item in slot_manual.values())

        if not slot_kosong:
            over_budget = manual_total > budget_harian
            hasil_mingguan.append(
                DayPlanResult(
                    day_of_week=day,
                    slots=slot_manual,
                    budget_kurang=over_budget,
                    cheapest_total=manual_total if over_budget else None,
                )
            )
            kemarin = {w: item.id for w, item in slot_manual.items()}
            continue

        sisa_budget = budget_harian - manual_total
        kandidat_hari: dict[str, list[MenuItem]] = {}
        for w in slot_kosong:
            pool = list(kandidat_per_waktu.get(w, []))
            prev_id = kemarin.get(w)
            alternatif = [item for item in pool if item.id != prev_id]
            kandidat_hari[w] = alternatif if alternatif else pool

        picked = acak_menu(kandidat_hari, sisa_budget, rng=rng)
        if picked is not None and "siang" in picked and "malam" in picked and picked["siang"].id == picked["malam"].id:
            alt_malam = [item for item in kandidat_hari.get("malam", []) if item.id != picked["siang"].id]
            if alt_malam:
                kandidat_alt = {
                    **{w: [picked[w]] for w in slot_kosong if w != "malam"},
                    "malam": alt_malam,
                }
                alt_picked = acak_menu(kandidat_alt, sisa_budget, rng=rng)
                if alt_picked is not None:
                    picked = alt_picked

        kandidat_penuh = {w: list(kandidat_per_waktu.get(w, [])) for w in slot_kosong}
        if picked is None:
            # Coba ulang tanpa filter anti-pengulangan bila alternatif kemarin melebihi budget
            picked = acak_menu(kandidat_penuh, sisa_budget, rng=rng)

        if picked is None:
            termurah_kosong = hitung_kombinasi_termurah(kandidat_penuh)
            total_termurah = (
                termurah_kosong + manual_total if termurah_kosong is not None else None
            )
            hasil_mingguan.append(
                DayPlanResult(
                    day_of_week=day,
                    slots=slot_manual,
                    budget_kurang=True,
                    cheapest_total=total_termurah,
                )
            )
            kemarin = {w: item.id for w, item in slot_manual.items()}
        else:
            gabungan = {**slot_manual, **picked}
            hasil_mingguan.append(DayPlanResult(day_of_week=day, slots=gabungan))
            kemarin = {w: item.id for w, item in gabungan.items()}

    return hasil_mingguan
