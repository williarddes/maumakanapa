"""Panduan pola makan mahasiswa berbasis jadwal mingguan."""

from __future__ import annotations

from typing import Iterable, Mapping


def format_rupiah(nominal: int) -> str:
    """Format nominal integer ke string Rupiah bertitik ribuan (mis. Rp15.000)."""
    prefix = "-Rp" if nominal < 0 else "Rp"
    return f"{prefix}{abs(int(nominal)):,}".replace(",", ".")


def _ambil_field(slot: object, key: str):
    if isinstance(slot, Mapping):
        return slot.get(key)
    return getattr(slot, key, None)


def buat_panduan(days: Iterable[Mapping]) -> list[dict[str, str]]:
    """Susun paling banyak 3 poin panduan pola makan berdasarkan slot terisi dengan data kkal."""
    kcal_by_meal: dict[str, list[int]] = {"sarapan": [], "siang": [], "malam": []}
    price_by_meal: dict[str, list[int]] = {"sarapan": [], "siang": [], "malam": []}
    full_days: list[tuple[int, int, int]] = []

    for day in days:
        slots = day.get("slots") if isinstance(day, Mapping) else getattr(day, "slots", {})
        if not isinstance(slots, Mapping):
            continue

        day_kcals: dict[str, int] = {}
        for waktu in ("sarapan", "siang", "malam"):
            slot = slots.get(waktu)
            if slot is None:
                continue
            kcal = _ambil_field(slot, "kcal")
            if kcal is None:
                continue
            kcal_int = int(kcal)
            kcal_by_meal[waktu].append(kcal_int)
            day_kcals[waktu] = kcal_int

            price_max = _ambil_field(slot, "price_max")
            if price_max is not None:
                price_by_meal[waktu].append(int(price_max))

        if len(day_kcals) == 3:
            full_days.append((day_kcals["sarapan"], day_kcals["siang"], day_kcals["malam"]))

    if not any(kcal_by_meal.values()):
        return []

    avg_by_meal = {
        w: (sum(vals) / len(vals)) if vals else None
        for w, vals in kcal_by_meal.items()
    }

    panduan: list[dict[str, str]] = []

    if kcal_by_meal["sarapan"]:
        x = min(kcal_by_meal["sarapan"])
        y = max(kcal_by_meal["sarapan"])
        avg_sarapan = avg_by_meal["sarapan"]
        avg_siang = avg_by_meal["siang"]
        if avg_sarapan is not None and avg_siang is not None and avg_sarapan < avg_siang:
            isi = f"Sarapan sengaja dipilih ringan ({x} sampai {y} kkal) supaya perut tidak berat sebelum kelas."
        else:
            isi = f"Sarapan minggu ini {x} sampai {y} kkal. Usahakan makan sebelum jam 09.00."
        panduan.append(
            {
                "kunci": "sarapan",
                "judul": "Sarapan sebelum jam 09.00",
                "isi": isi,
            }
        )

    if kcal_by_meal["siang"]:
        x = min(kcal_by_meal["siang"])
        y = max(kcal_by_meal["siang"])
        siang_terbesar_tiap_hari = bool(full_days) and all(
            k_siang > k_sarapan and k_siang > k_malam
            for k_sarapan, k_siang, k_malam in full_days
        )
        if siang_terbesar_tiap_hari:
            panduan.append(
                {
                    "kunci": "siang",
                    "judul": "Makan siang jadi porsi terbesar",
                    "isi": f"Tiap hari, makan siang paling banyak kalorinya ({x} sampai {y} kkal), jadi tenaga cukup sampai sore.",
                }
            )
        else:
            avg_siang_round = round(avg_by_meal["siang"] or 0)
            panduan.append(
                {
                    "kunci": "siang",
                    "judul": "Makan siang jangan dilewatkan",
                    "isi": f"Rata-rata makan siang minggu ini {avg_siang_round} kkal.",
                }
            )

    if kcal_by_meal["malam"]:
        x = min(kcal_by_meal["malam"])
        y = max(kcal_by_meal["malam"])
        avg_sarapan = avg_by_meal["sarapan"]
        avg_siang = avg_by_meal["siang"]
        avg_malam = avg_by_meal["malam"]
        malam_terkecil = (
            avg_sarapan is not None
            and avg_siang is not None
            and avg_malam is not None
            and avg_malam < avg_sarapan
            and avg_malam < avg_siang
            and bool(price_by_meal["malam"])
        )
        if malam_terkecil:
            a = format_rupiah(min(price_by_meal["malam"]))
            b = format_rupiah(max(price_by_meal["malam"]))
            panduan.append(
                {
                    "kunci": "malam",
                    "judul": "Makan malam paling ringan",
                    "isi": f"Malam hanya {x} sampai {y} kkal dan {a} sampai {b}, nyaman dicerna sebelum tidur dan hemat.",
                }
            )
        else:
            panduan.append(
                {
                    "kunci": "malam",
                    "judul": "Atur makan malam",
                    "isi": f"Makan malam minggu ini {x} sampai {y} kkal. Beri jeda sebelum tidur.",
                }
            )

    return panduan
