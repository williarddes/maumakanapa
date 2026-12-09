"""Repositori SQLAlchemy untuk katalog area, warung, dan 44 menu UI/Depok."""

from __future__ import annotations

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session

from core.models import AreaInfo, MenuItem, VendorInfo
from db.models import Area, CatalogMenuItem, Vendor, WishlistItem


def _row_to_menu_item(menu: CatalogMenuItem, vendor: Vendor, area: Area) -> MenuItem:
    return MenuItem(
        id=menu.id,
        vendor_id=menu.vendor_id,
        name=menu.name,
        jenis=menu.jenis,
        price_min=menu.price_min,
        price_max=menu.price_max,
        kcal=menu.kcal,
        is_vegetarian=bool(menu.is_vegetarian),
        is_spicy=bool(menu.is_spicy),
        meal_sarapan=bool(menu.meal_sarapan),
        meal_siang=bool(menu.meal_siang),
        meal_malam=bool(menu.meal_malam),
        photo=menu.photo,
        price_updated_at=menu.price_updated_at,
        vendor_name=vendor.name,
        vendor_type=vendor.vendor_type,
        area_slug=area.slug,
        area_name=area.name,
        segment=area.segment,
    )


def list_areas(session: Session) -> list[AreaInfo]:
    stmt = (
        select(
            Area.slug,
            Area.name,
            Area.segment,
            Area.note,
            func.count(CatalogMenuItem.id).label("menu_count"),
        )
        .outerjoin(Vendor, Vendor.area_id == Area.id)
        .outerjoin(
            CatalogMenuItem,
            and_(CatalogMenuItem.vendor_id == Vendor.id, CatalogMenuItem.is_active == 1),
        )
        .group_by(Area.id)
        .order_by(case((Area.segment == "kampus_ui", 0), else_=1), Area.id.asc())
    )
    rows = session.execute(stmt).all()
    return [
        AreaInfo(
            slug=r.slug,
            name=r.name,
            segment=r.segment,
            note=r.note,
            menu_count=r.menu_count,
        )
        for r in rows
    ]


def query_menus(
    session: Session,
    filters: dict | None = None,
    *,
    urut: str = "nama",
    page: int = 1,
    limit: int = 50,
) -> tuple[list[MenuItem], int]:
    f = filters or {}
    conditions = [CatalogMenuItem.is_active == 1]

    if f.get("q"):
        pattern = f"%{f['q'].strip().lower()}%"
        conditions.append(
            or_(
                func.lower(CatalogMenuItem.name).like(pattern),
                func.lower(Vendor.name).like(pattern),
            )
        )
    if f.get("area"):
        conditions.append(Area.slug == f["area"])
    if f.get("segment"):
        conditions.append(Area.segment == f["segment"])
    if f.get("jenis"):
        conditions.append(CatalogMenuItem.jenis == f["jenis"])
    if f.get("vegetarian") is True:
        conditions.append(CatalogMenuItem.is_vegetarian == 1)
    if f.get("pedas") is True:
        conditions.append(CatalogMenuItem.is_spicy == 1)
    if f.get("wishlist_user_id") is not None:
        wish_sub = select(WishlistItem.menu_item_id).where(
            WishlistItem.user_id == f["wishlist_user_id"]
        )
        conditions.append(CatalogMenuItem.id.in_(wish_sub))
    if f.get("harga_maks") is not None:
        conditions.append(CatalogMenuItem.price_max <= int(f["harga_maks"]))
    if f.get("kkal_maks") is not None:
        conditions.append(
            and_(
                CatalogMenuItem.kcal.is_not(None),
                CatalogMenuItem.kcal <= int(f["kkal_maks"]),
            )
        )

    waktu = f.get("waktu")
    if waktu == "sarapan":
        conditions.append(CatalogMenuItem.meal_sarapan == 1)
    elif waktu == "siang":
        conditions.append(CatalogMenuItem.meal_siang == 1)
    elif waktu == "malam":
        conditions.append(CatalogMenuItem.meal_malam == 1)

    open_hhmm = f.get("open_now_hhmm")
    if open_hhmm:
        conditions.append(
            and_(
                Vendor.open_time.is_not(None),
                Vendor.close_time.is_not(None),
                or_(
                    and_(
                        Vendor.open_time <= Vendor.close_time,
                        Vendor.open_time <= open_hhmm,
                        Vendor.close_time >= open_hhmm,
                    ),
                    and_(
                        Vendor.open_time > Vendor.close_time,
                        or_(Vendor.open_time <= open_hhmm, Vendor.close_time >= open_hhmm),
                    ),
                ),
            )
        )

    base_join = (
        select(CatalogMenuItem, Vendor, Area)
        .join(Vendor, Vendor.id == CatalogMenuItem.vendor_id)
        .join(Area, Area.id == Vendor.area_id)
        .where(*conditions)
    )

    count_stmt = (
        select(func.count(CatalogMenuItem.id))
        .select_from(CatalogMenuItem)
        .join(Vendor, Vendor.id == CatalogMenuItem.vendor_id)
        .join(Area, Area.id == Vendor.area_id)
        .where(*conditions)
    )
    total = int(session.execute(count_stmt).scalar() or 0)

    if urut == "harga":
        order_cols = (
            CatalogMenuItem.price_max.asc(),
            CatalogMenuItem.price_min.asc(),
            CatalogMenuItem.name.asc(),
        )
    elif urut == "kkal":
        order_cols = (
            case((CatalogMenuItem.kcal.is_(None), 1), else_=0),
            CatalogMenuItem.kcal.asc(),
            CatalogMenuItem.name.asc(),
        )
    else:
        order_cols = (CatalogMenuItem.name.asc(), CatalogMenuItem.id.asc())

    offset = (max(1, page) - 1) * limit
    rows = session.execute(base_join.order_by(*order_cols).limit(limit).offset(offset)).all()
    return [_row_to_menu_item(m, v, a) for m, v, a in rows], total


def get_menu_by_id(session: Session, menu_id: int) -> MenuItem | None:
    row = session.execute(
        select(CatalogMenuItem, Vendor, Area)
        .join(Vendor, Vendor.id == CatalogMenuItem.vendor_id)
        .join(Area, Area.id == Vendor.area_id)
        .where(CatalogMenuItem.id == menu_id, CatalogMenuItem.is_active == 1)
    ).first()
    if row is None:
        return None
    return _row_to_menu_item(row[0], row[1], row[2])


def get_vendor_with_menus(session: Session, vendor_id: int) -> tuple[VendorInfo, list[MenuItem]] | None:
    vrow = session.execute(
        select(Vendor, Area)
        .join(Area, Area.id == Vendor.area_id)
        .where(Vendor.id == vendor_id)
    ).first()
    if vrow is None:
        return None
    vendor, area = vrow
    v_info = VendorInfo(
        id=vendor.id,
        name=vendor.name,
        vendor_type=vendor.vendor_type,
        area_slug=area.slug,
        area_name=area.name,
        segment=area.segment,
        location_note=vendor.location_note,
        open_time=vendor.open_time,
        close_time=vendor.close_time,
    )
    mrows = session.execute(
        select(CatalogMenuItem, Vendor, Area)
        .join(Vendor, Vendor.id == CatalogMenuItem.vendor_id)
        .join(Area, Area.id == Vendor.area_id)
        .where(CatalogMenuItem.vendor_id == vendor_id, CatalogMenuItem.is_active == 1)
        .order_by(CatalogMenuItem.name.asc())
    ).all()
    return v_info, [_row_to_menu_item(m, v, a) for m, v, a in mrows]


def list_candidates_by_meal_times(
    session: Session,
    meals: list[str],
    filters: dict | None = None,
) -> dict[str, list[MenuItem]]:
    base_filters = dict(filters or {})
    result: dict[str, list[MenuItem]] = {}
    for meal in meals:
        items, _ = query_menus(session, {**base_filters, "waktu": meal}, urut="harga", page=1, limit=500)
        result[meal] = items
    return result
