"""Algoritma pengacak menu sesuai sisa budget dan mode paling mengenyangkan (DP)."""

from __future__ import annotations

import random
from typing import Mapping, Sequence

from core.models import MenuItem


def hitung_kombinasi_termurah(kandidat: Mapping[str, Sequence[MenuItem]]) -> int | None:
    """Hitung jumlah price_max termurah untuk tiap waktu makan, atau None bila ada slot kosong."""
    if not kandidat or any(not items for items in kandidat.values()):
        return None
    return sum(min(item.price_max for item in items) for items in kandidat.values())


def acak_menu(
    kandidat: Mapping[str, Sequence[MenuItem]],
    sisa_budget: int,
    rng=random,
) -> dict[str, MenuItem] | None:
    """Pilih satu menu per waktu makan secara acak dengan total <= sisa_budget.

    Memangkas kandidat sebelum memilih agar selalu tersedia kombinasi yang valid
    bila jumlah harga termurah tidak melebihi sisa_budget.
    """
    if not kandidat or any(not items for items in kandidat.values()):
        return None
    if sisa_budget < 0:
        return None

    termurah = {w: min(item.price_max for item in items) for w, items in kandidat.items()}
    if sum(termurah.values()) > sisa_budget:
        return None

    hasil: dict[str, MenuItem] = {}
    sisa = sisa_budget
    belum = list(kandidat)
    rng.shuffle(belum)

    while belum:
        waktu = belum.pop()
        batas = sisa - sum(termurah[x] for x in belum)
        pilihan = [item for item in kandidat[waktu] if item.price_max <= batas]
        terpilih = rng.choice(pilihan)
        hasil[waktu] = terpilih
        sisa -= terpilih.price_max

    return hasil


def kombinasi_kenyang(
    kandidat: Mapping[str, Sequence[MenuItem]],
    sisa_budget: int,
    target_kkal: int,
    unit: int = 500,
) -> dict[str, MenuItem] | None:
    """Pilih satu menu per waktu makan dengan total kcal maksimal <= target_kkal dan <= sisa_budget.

    Dynamic programming berkelompok menyimpan biaya asli termurah untuk tiap total
    kalori. Parameter unit dipertahankan agar pemanggil lama tetap kompatibel.
    Menu dengan kcal=None tidak diikutsertakan dalam mode ini.
    """
    if not kandidat or sisa_budget < 0 or target_kkal < 0 or unit <= 0:
        return None
    if any(not items for items in kandidat.values()):
        return None

    dp: dict[int, tuple[int, dict[str, MenuItem]]] = {0: (0, {})}

    for waktu, items in kandidat.items():
        baru: dict[int, tuple[int, dict[str, MenuItem]]] = {}
        for kkal, (real_cost, pilihan) in dp.items():
            for item in items:
                if item.kcal is None:
                    continue
                k = kkal + item.kcal
                next_real_cost = real_cost + item.price_max
                if next_real_cost <= sisa_budget and k <= target_kkal:
                    existing = baru.get(k)
                    if existing is None or next_real_cost < existing[0]:
                        baru[k] = (next_real_cost, {**pilihan, waktu: item})
        dp = baru
        if not dp:
            return None

    _, hasil = dp[max(dp)]
    if sum(item.price_max for item in hasil.values()) > sisa_budget:
        return None
    return hasil
