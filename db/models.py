"""Model ORM SQLAlchemy untuk autentikasi user, jadwal multi-minggu, dan katalog menu."""

from __future__ import annotations

from datetime import date, datetime, time, timezone

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    """Base deklaratif SQLAlchemy."""


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(30), nullable=False)
    username_lower: Mapped[str] = mapped_column(String(30), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    failed_login_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    login_locked_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    display_name: Mapped[str] = mapped_column(String(50), nullable=False)
    weekly_budget: Mapped[int | None] = mapped_column(Integer, nullable=True)
    daily_budget: Mapped[int] = mapped_column(Integer, nullable=False, default=50000)
    target_kcal: Mapped[int] = mapped_column(Integer, nullable=False, default=2000)
    avatar_bytes: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_utc_now)

    meal_plans: Mapped[list["MealPlan"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )


class MealPlan(Base):
    __tablename__ = "meal_plans"
    __table_args__ = (
        UniqueConstraint("user_id", "week_start", name="uq_meal_plans_user_week"),
        Index("idx_meal_plans_user_week", "user_id", "week_start"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    week_start: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_utc_now)

    user: Mapped["User"] = relationship(back_populates="meal_plans")
    slots: Mapped[list["MealSlot"]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
    )


class MealSlot(Base):
    __tablename__ = "meal_slots"
    __table_args__ = (
        UniqueConstraint("plan_id", "day_index", "slot_type", name="uq_meal_slots_plan_day_slot"),
        Index("idx_meal_slots_plan_day", "plan_id", "day_index"),
        CheckConstraint("day_index BETWEEN 0 AND 6", name="ck_meal_slots_day_index"),
        CheckConstraint("slot_type IN ('sarapan', 'siang', 'malam')", name="ck_meal_slots_slot_type"),
        CheckConstraint("est_cost >= 0", name="ck_meal_slots_est_cost"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plan_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("meal_plans.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    day_index: Mapped[int] = mapped_column(Integer, nullable=False)
    slot_type: Mapped[str] = mapped_column(String(16), nullable=False)
    meal_time: Mapped[time] = mapped_column(Time, nullable=False)
    menu_item_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("menu_item.id", ondelete="SET NULL"),
        nullable=True,
    )
    menu_name: Mapped[str] = mapped_column(String(60), nullable=False)
    est_cost: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    kcal: Mapped[int | None] = mapped_column(Integer, nullable=True)
    note: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_utc_now, onupdate=_utc_now)

    plan: Mapped["MealPlan"] = relationship(back_populates="slots")


class Area(Base):
    __tablename__ = "area"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    segment: Mapped[str] = mapped_column(String(20), nullable=False)
    note: Mapped[str] = mapped_column(String(255), nullable=False, default="")


class Vendor(Base):
    __tablename__ = "vendor"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    area_id: Mapped[int] = mapped_column(Integer, ForeignKey("area.id", ondelete="RESTRICT"), nullable=False)
    vendor_type: Mapped[str] = mapped_column(String(30), nullable=False)
    location_note: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    open_time: Mapped[str | None] = mapped_column(String(10), nullable=True)
    close_time: Mapped[str | None] = mapped_column(String(10), nullable=True)


class CatalogMenuItem(Base):
    __tablename__ = "menu_item"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vendor_id: Mapped[int] = mapped_column(Integer, ForeignKey("vendor.id", ondelete="RESTRICT"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    jenis: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    price_min: Mapped[int] = mapped_column(Integer, nullable=False)
    price_max: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    kcal: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_vegetarian: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_spicy: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    meal_sarapan: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    meal_siang: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    meal_malam: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    photo: Mapped[str | None] = mapped_column(String(255), nullable=True)
    price_updated_at: Mapped[str] = mapped_column(String(10), nullable=False)
    is_active: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class CartItem(Base):
    __tablename__ = "cart_item"
    __table_args__ = (
        UniqueConstraint("user_id", "menu_item_id", name="uq_cart_user_menu"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    menu_item_id: Mapped[int] = mapped_column(Integer, ForeignKey("menu_item.id", ondelete="RESTRICT"), nullable=False)
    qty: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    added_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_utc_now)


class WishlistItem(Base):
    __tablename__ = "wishlist"

    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    menu_item_id: Mapped[int] = mapped_column(Integer, ForeignKey("menu_item.id", ondelete="RESTRICT"), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_utc_now)


class CheckoutLog(Base):
    __tablename__ = "checkout_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    vendor_id: Mapped[int] = mapped_column(Integer, ForeignKey("vendor.id", ondelete="RESTRICT"), nullable=False)
    platform: Mapped[str] = mapped_column(String(20), nullable=False)
    clicked_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_utc_now)


class PriceReport(Base):
    __tablename__ = "price_report"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    menu_item_id: Mapped[int] = mapped_column(Integer, ForeignKey("menu_item.id", ondelete="RESTRICT"), nullable=False)
    catatan: Mapped[str] = mapped_column(String(300), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_utc_now)
