"""Repositori SQLAlchemy untuk keranjang, favorit, tautan pesan, dan laporan harga per user_id."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from urllib.parse import quote_plus

from collections import Counter

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from core.hours import jakarta_now
from core.models import CartEntry, MenuItem
from core.validation import validasi_biaya, validasi_catatan
from db.models import Area, CartItem, CatalogMenuItem, CheckoutLog, PriceReport, User, Vendor, WishlistItem
from db.repositories.catalog_repo import _row_to_menu_item


def _lock_user(session: Session, user_id: int) -> None:
    """Serialkan perubahan satu akun agar jumlah/batas laporan tidak lolos bersamaan."""
    result = session.execute(update(User).where(User.id == user_id).values(daily_budget=User.daily_budget))
    if result.rowcount != 1:
        raise ValueError("Akun tidak ditemukan")


def _require_active_menu(session: Session, menu_item_id: int) -> CatalogMenuItem:
    if isinstance(menu_item_id, bool) or not isinstance(menu_item_id, int) or menu_item_id <= 0:
        raise ValueError("ID menu tidak valid")
    menu = session.get(CatalogMenuItem, menu_item_id)
    if menu is None or not menu.is_active:
        raise ValueError("Menu tidak ditemukan atau sudah tidak aktif")
    return menu


def get_cart_entries(session: Session, user_id: int) -> list[CartEntry]:
    rows = session.execute(
        select(CartItem.qty, CatalogMenuItem, Vendor, Area)
        .join(CatalogMenuItem, CatalogMenuItem.id == CartItem.menu_item_id)
        .join(Vendor, Vendor.id == CatalogMenuItem.vendor_id)
        .join(Area, Area.id == Vendor.area_id)
        .where(CartItem.user_id == user_id, CatalogMenuItem.is_active == 1)
        .order_by(CartItem.added_at.desc(), CartItem.id.desc())
    ).all()
    return [CartEntry(menu=_row_to_menu_item(m, v, a), qty=qty) for qty, m, v, a in rows]


def add_or_increment_cart(session: Session, user_id: int, menu_item_id: int, qty: int = 1, *, commit: bool = True) -> int:
    if isinstance(qty, bool) or not isinstance(qty, int) or not (1 <= qty <= 20):
        raise ValueError("Jumlah item harus antara 1 sampai 20")
    _lock_user(session, user_id)
    _require_active_menu(session, menu_item_id)
    existing = session.execute(
        select(CartItem).where(
            CartItem.user_id == user_id,
            CartItem.menu_item_id == menu_item_id,
        )
    ).scalar_one_or_none()
    if existing is not None:
        existing.qty = min(20, existing.qty + qty)
        new_qty = existing.qty
    else:
        new_qty = qty
        session.add(CartItem(user_id=user_id, menu_item_id=menu_item_id, qty=new_qty))
    session.flush()
    if commit:
        session.commit()
    return new_qty


def add_cart_items(session: Session, user_id: int, menu_ids: list[int], *, budget: int) -> None:
    """Tambahkan satu usulan sekaligus, atau batalkan seluruhnya jika tidak valid."""
    validasi_biaya(budget)
    if not menu_ids or len(menu_ids) > 3:
        raise ValueError("Usulan harus berisi 1 sampai 3 menu")
    with session.begin_nested():
        _lock_user(session, user_id)
        additions = Counter(menu_ids)
        menus = {mid: _require_active_menu(session, mid) for mid in additions}
        entries = get_cart_entries(session, user_id)
        qty_now = {entry.menu.id: entry.qty for entry in entries}
        if any(qty_now.get(mid, 0) + qty > 20 for mid, qty in additions.items()):
            raise ValueError("Usulan melebihi batas 20 porsi per menu")
        total = sum(entry.line_total for entry in entries)
        total += sum(menus[mid].price_max * qty for mid, qty in additions.items())
        if total > budget:
            raise ValueError("Sisa budget berubah. Acak ulang menu sebelum memasukkannya ke keranjang.")
        for mid, qty in additions.items():
            add_or_increment_cart(session, user_id, mid, qty, commit=False)
    session.commit()


def set_cart_qty(session: Session, user_id: int, menu_item_id: int, qty: int) -> bool:
    if isinstance(qty, bool) or not isinstance(qty, int) or not (1 <= qty <= 20):
        raise ValueError("Jumlah item harus antara 1 sampai 20")
    _lock_user(session, user_id)
    _require_active_menu(session, menu_item_id)
    existing = session.execute(
        select(CartItem).where(
            CartItem.user_id == user_id,
            CartItem.menu_item_id == menu_item_id,
        )
    ).scalar_one_or_none()
    if existing is None:
        return False
    existing.qty = qty
    session.commit()
    return True


def remove_cart_item(session: Session, user_id: int, menu_item_id: int) -> bool:
    res = session.execute(
        delete(CartItem).where(
            CartItem.user_id == user_id,
            CartItem.menu_item_id == menu_item_id,
        )
    )
    session.commit()
    return (res.rowcount or 0) > 0


def clear_cart(session: Session, user_id: int) -> None:
    session.execute(delete(CartItem).where(CartItem.user_id == user_id))
    session.commit()


def get_wishlist_items(session: Session, user_id: int) -> list[MenuItem]:
    rows = session.execute(
        select(CatalogMenuItem, Vendor, Area)
        .join(Vendor, Vendor.id == CatalogMenuItem.vendor_id)
        .join(Area, Area.id == Vendor.area_id)
        .join(WishlistItem, WishlistItem.menu_item_id == CatalogMenuItem.id)
        .where(WishlistItem.user_id == user_id, CatalogMenuItem.is_active == 1)
        .order_by(WishlistItem.created_at.desc())
    ).all()
    return [_row_to_menu_item(m, v, a) for m, v, a in rows]


def get_wishlist_ids(session: Session, user_id: int) -> set[int]:
    ids = session.execute(
        select(WishlistItem.menu_item_id).where(WishlistItem.user_id == user_id)
    ).scalars().all()
    return set(ids)


def add_wishlist(session: Session, user_id: int, menu_item_id: int) -> None:
    _lock_user(session, user_id)
    _require_active_menu(session, menu_item_id)
    exists = session.execute(
        select(WishlistItem).where(
            WishlistItem.user_id == user_id,
            WishlistItem.menu_item_id == menu_item_id,
        )
    ).scalar_one_or_none()
    if exists is None:
        session.add(WishlistItem(user_id=user_id, menu_item_id=menu_item_id))
    session.commit()


def remove_wishlist(session: Session, user_id: int, menu_item_id: int) -> None:
    session.execute(
        delete(WishlistItem).where(
            WishlistItem.user_id == user_id,
            WishlistItem.menu_item_id == menu_item_id,
        )
    )
    session.commit()


def get_checkout_links_for_cart(session: Session, user_id: int) -> list[dict]:
    rows = session.execute(
        select(Vendor.id, Vendor.name, Area.name.label("area_name"))
        .distinct()
        .join(CatalogMenuItem, CatalogMenuItem.vendor_id == Vendor.id)
        .join(CartItem, CartItem.menu_item_id == CatalogMenuItem.id)
        .join(Area, Area.id == Vendor.area_id)
        .where(CartItem.user_id == user_id, CatalogMenuItem.is_active == 1)
        .order_by(Vendor.name.asc())
    ).all()
    links = []
    for r in rows:
        query = quote_plus(f"{r.name} {r.area_name} Depok")
        links.append(
            {
                "vendor_id": r.id,
                "vendor_name": r.name,
                "area_name": r.area_name,
                "gofood_url": f"https://gofood.co.id/search?q={query}",
                "grabfood_url": f"https://food.grab.com/id/id/restaurants?search={query}",
            }
        )
    return links


def record_checkout_click(session: Session, user_id: int, vendor_id: int, platform: str) -> None:
    if platform not in ("gofood", "grabfood"):
        raise ValueError("Platform checkout harus gofood atau grabfood")
    if isinstance(vendor_id, bool) or not isinstance(vendor_id, int) or session.get(Vendor, vendor_id) is None:
        raise ValueError("Warung tidak ditemukan")
    session.add(CheckoutLog(user_id=user_id, vendor_id=vendor_id, platform=platform))
    session.commit()


def list_checkout_logs(session: Session, user_id: int) -> list[dict]:
    rows = session.execute(
        select(
            CheckoutLog.id,
            CheckoutLog.platform,
            CheckoutLog.clicked_at,
            Vendor.id.label("vendor_id"),
            Vendor.name.label("vendor_name"),
            Area.name.label("area_name"),
        )
        .join(Vendor, Vendor.id == CheckoutLog.vendor_id)
        .join(Area, Area.id == Vendor.area_id)
        .where(CheckoutLog.user_id == user_id)
        .order_by(CheckoutLog.id.desc())
        .limit(20)
    ).all()
    return [
        {
            "id": r.id,
            "platform": r.platform,
            "clicked_at": r.clicked_at.strftime("%Y-%m-%d %H:%M") if r.clicked_at else "",
            "vendor_id": r.vendor_id,
            "vendor_name": r.vendor_name,
            "area_name": r.area_name,
        }
        for r in rows
    ]


def count_today_price_reports_wib(session: Session, user_id: int) -> int:
    """Hitung jumlah laporan harga user pada hari ini menurut tanggal WIB (Asia/Jakarta)."""
    _, wib_today = jakarta_now()
    wib_tz = timezone(timedelta(hours=7))
    start_utc = datetime(wib_today.year, wib_today.month, wib_today.day, tzinfo=wib_tz).astimezone(timezone.utc).replace(tzinfo=None)
    end_utc = start_utc + timedelta(days=1)
    cnt = session.execute(
        select(func.count(PriceReport.id)).where(
            PriceReport.user_id == user_id,
            PriceReport.created_at >= start_utc,
            PriceReport.created_at < end_utc,
        )
    ).scalar()
    return int(cnt or 0)


def create_price_report(session: Session, user_id: int, menu_item_id: int, catatan: str) -> dict:
    clean_note = validasi_catatan(catatan)
    if not clean_note:
        raise ValueError("Catatan perubahan harga wajib diisi")
    _lock_user(session, user_id)
    _require_active_menu(session, menu_item_id)
    if count_today_price_reports_wib(session, user_id) >= 10:
        raise ValueError("Batas laporan harga harian (10 laporan) sudah tercapai")

    report = PriceReport(user_id=user_id, menu_item_id=menu_item_id, catatan=clean_note)
    session.add(report)
    session.commit()
    session.refresh(report)
    return {
        "id": report.id,
        "menu_item_id": report.menu_item_id,
        "catatan": report.catatan,
    }


def list_all_price_reports(session: Session) -> list[dict]:
    rows = session.execute(
        select(
            PriceReport.id,
            PriceReport.user_id,
            PriceReport.menu_item_id,
            CatalogMenuItem.name.label("menu_name"),
            Vendor.name.label("vendor_name"),
            Area.name.label("area_name"),
            CatalogMenuItem.price_min,
            CatalogMenuItem.price_max,
            PriceReport.catatan,
            PriceReport.created_at,
        )
        .join(CatalogMenuItem, CatalogMenuItem.id == PriceReport.menu_item_id)
        .join(Vendor, Vendor.id == CatalogMenuItem.vendor_id)
        .join(Area, Area.id == Vendor.area_id)
        .order_by(PriceReport.id.asc())
    ).all()
    return [
        {
            "id": r.id,
            "user_id": r.user_id,
            "menu_item_id": r.menu_item_id,
            "menu_name": r.menu_name,
            "vendor_name": r.vendor_name,
            "area_name": r.area_name,
            "price_min": r.price_min,
            "price_max": r.price_max,
            "catatan": r.catatan,
            "created_at": r.created_at.isoformat() if r.created_at else "",
        }
        for r in rows
    ]
