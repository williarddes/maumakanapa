"""Model data domain untuk aplikasi Mau Makan Apa?."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class AreaInfo:
    """Representasi area kantin kampus UI atau kawasan kos Depok."""

    slug: str
    name: str
    segment: str
    note: str = ""
    menu_count: int = 0


@dataclass(frozen=True)
class VendorInfo:
    """Representasi kantin, warung, cafe, atau kedai minuman."""

    id: int
    name: str
    vendor_type: str
    area_slug: str = ""
    area_name: str = ""
    segment: str = ""
    location_note: str = ""
    open_time: str | None = None
    close_time: str | None = None

    def to_summary_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "vendor_type": self.vendor_type,
        }


@dataclass(frozen=True)
class MenuItem:
    """Representasi satu menu makanan atau minuman."""

    id: int
    vendor_id: int
    name: str
    jenis: str
    price_min: int
    price_max: int
    kcal: int | None
    is_vegetarian: bool
    is_spicy: bool
    meal_sarapan: bool
    meal_siang: bool
    meal_malam: bool
    photo: str | None
    price_updated_at: str
    vendor_name: str = ""
    vendor_type: str = ""
    area_slug: str = ""
    area_name: str = ""
    segment: str = ""

    @property
    def meal_times(self) -> list[str]:
        slots: list[str] = []
        if self.meal_sarapan:
            slots.append("sarapan")
        if self.meal_siang:
            slots.append("siang")
        if self.meal_malam:
            slots.append("malam")
        return slots

    def to_dict(
        self,
        *,
        in_wishlist: bool = False,
        price_age_days: int | None = None,
        price_age_label: str | None = None,
    ) -> dict:
        data = {
            "id": self.id,
            "name": self.name,
            "vendor": {
                "id": self.vendor_id,
                "name": self.vendor_name,
                "vendor_type": self.vendor_type,
            },
            "area": {
                "slug": self.area_slug,
                "name": self.area_name,
                "segment": self.segment,
            },
            "jenis": self.jenis,
            "price_min": self.price_min,
            "price_max": self.price_max,
            "kcal": self.kcal,
            "is_vegetarian": self.is_vegetarian,
            "is_spicy": self.is_spicy,
            "meal_times": self.meal_times,
            "price_updated_at": self.price_updated_at,
            "photo": self.photo,
            "in_wishlist": in_wishlist,
        }
        if price_age_days is not None or price_age_label is not None:
            data["price_age_days"] = price_age_days
            data["price_age_label"] = price_age_label
        return data


@dataclass(frozen=True)
class BudgetStatus:
    """Ringkasan status budget harian pengguna."""

    daily_budget: int
    spent: int
    remaining: int
    percent: int
    status: str

    def to_dict(self) -> dict:
        return {
            "daily_budget": self.daily_budget,
            "spent": self.spent,
            "remaining": self.remaining,
            "percent": self.percent,
            "status": self.status,
        }


@dataclass(frozen=True)
class CartEntry:
    """Satu baris item di keranjang pengunjung."""

    menu: MenuItem
    qty: int

    @property
    def line_total(self) -> int:
        return self.menu.price_max * self.qty

    @property
    def line_kcal(self) -> int:
        return (self.menu.kcal or 0) * self.qty


@dataclass
class DayPlanResult:
    """Hasil penyusunan jadwal makan untuk satu hari."""

    day_of_week: int
    slots: dict[str, MenuItem] = field(default_factory=dict)
    budget_kurang: bool = False
    cheapest_total: int | None = None
