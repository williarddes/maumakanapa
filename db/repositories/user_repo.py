"""Repositori autentikasi dan preferensi pengguna."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import case, delete, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from core.validation import (
    proses_foto_profil,
    validasi_biaya,
    validasi_display_name,
    validasi_username,
)
from db.models import CartItem, CheckoutLog, MealPlan, PriceReport, User, WishlistItem
from db.security import hash_password, verify_password

_UNSET = object()
MAX_LOGIN_ATTEMPTS = 5
LOGIN_LOCK_MINUTES = 15
_DUMMY_HASH = hash_password("akun-tidak-ditemukan")


def _user_to_dict(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "display_name": user.display_name,
        "weekly_budget": user.weekly_budget,
        "daily_budget": user.daily_budget,
        "target_kcal": user.target_kcal,
        "avatar_bytes": user.avatar_bytes,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


def register_user(
    session: Session,
    *,
    username: str,
    password: str,
    display_name: str | None = None,
    weekly_budget: int | None = None,
    daily_budget: int = 50000,
    target_kcal: int = 2000,
) -> dict:
    """Daftarkan akun baru dengan username unik (case-insensitive) dan password ter-hash."""
    clean_username = validasi_username(username)
    clean_display = validasi_display_name(display_name if display_name is not None else clean_username)
    clean_daily = validasi_biaya(daily_budget)
    clean_weekly = validasi_biaya(weekly_budget) if weekly_budget is not None else None
    if isinstance(target_kcal, bool) or not isinstance(target_kcal, int) or not (500 <= target_kcal <= 6000):
        raise ValueError("Target kalori harian harus antara 500 sampai 6000 kkal")

    lowered = clean_username.lower()
    existing = session.execute(select(User).where(User.username_lower == lowered)).scalar_one_or_none()
    if existing is not None:
        raise ValueError("Username sudah dipakai, silakan pilih username lain")

    pw_hash = hash_password(password)
    user = User(
        username=clean_username,
        username_lower=lowered,
        password_hash=pw_hash,
        display_name=clean_display,
        weekly_budget=clean_weekly,
        daily_budget=clean_daily,
        target_kcal=target_kcal,
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise ValueError("Username sudah dipakai, silakan pilih username lain") from exc
    session.refresh(user)
    return _user_to_dict(user)


def authenticate_user(session: Session, *, username: str, password: str) -> dict | None:
    """Verifikasi username (case-insensitive) dan password; kembalikan data user atau None."""
    if not isinstance(username, str) or not isinstance(password, str):
        return None
    try:
        lowered = validasi_username(username).lower()
    except ValueError:
        return None
    user = session.execute(select(User).where(User.username_lower == lowered)).scalar_one_or_none()
    if user is None:
        verify_password(password, _DUMMY_HASH)
        return None
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if user.login_locked_until is not None and user.login_locked_until > now:
        return None
    unlocked = or_(User.login_locked_until.is_(None), User.login_locked_until <= now)
    if not verify_password(password, user.password_hash):
        attempts = case(
            (User.login_locked_until.is_not(None), 1),
            else_=User.failed_login_attempts + 1,
        )
        session.execute(
            update(User).where(User.id == user.id, unlocked).values(
                failed_login_attempts=attempts,
                login_locked_until=case(
                    (attempts >= MAX_LOGIN_ATTEMPTS, now + timedelta(minutes=LOGIN_LOCK_MINUTES)),
                    else_=None,
                ),
            )
        )
        session.commit()
        return None
    values = {"failed_login_attempts": 0, "login_locked_until": None}
    if len(user.password_hash.split("$")) == 3:
        values["password_hash"] = hash_password(password)
    result = session.execute(update(User).where(User.id == user.id, unlocked).values(**values))
    session.commit()
    if result.rowcount != 1:
        return None
    session.refresh(user)
    return _user_to_dict(user)


def get_user_by_id(session: Session, user_id: int) -> dict | None:
    """Ambil profil user berdasarkan ID (tanpa password_hash)."""
    user = session.get(User, user_id)
    return _user_to_dict(user) if user is not None else None


def update_user_preferences(
    session: Session,
    user_id: int,
    *,
    display_name: str | None = None,
    weekly_budget: int | None | object = _UNSET,
    daily_budget: int | None = None,
    target_kcal: int | None = None,
) -> dict:
    """Perbarui nama tampilan, budget mingguan/harian, dan target kalori user."""
    user = session.get(User, user_id)
    if user is None:
        raise ValueError("Pengguna tidak ditemukan")

    if display_name is not None:
        user.display_name = validasi_display_name(display_name)
    if weekly_budget is not _UNSET:
        user.weekly_budget = validasi_biaya(weekly_budget) if weekly_budget is not None else None
    if daily_budget is not None:
        user.daily_budget = validasi_biaya(daily_budget)
    if target_kcal is not None:
        if isinstance(target_kcal, bool) or not isinstance(target_kcal, int) or not (500 <= target_kcal <= 6000):
            raise ValueError("Target kalori harian harus antara 500 sampai 6000 kkal")
        user.target_kcal = target_kcal

    session.commit()
    session.refresh(user)
    return _user_to_dict(user)


def reset_user_data(session: Session, user_id: int) -> dict:
    """Hapus seluruh jadwal, keranjang, favorit, log, dan laporan milik user ini."""
    user = session.get(User, user_id)
    if user is None:
        raise ValueError("Pengguna tidak ditemukan")

    session.execute(delete(MealPlan).where(MealPlan.user_id == user_id))
    session.execute(delete(CartItem).where(CartItem.user_id == user_id))
    session.execute(delete(WishlistItem).where(WishlistItem.user_id == user_id))
    session.execute(delete(CheckoutLog).where(CheckoutLog.user_id == user_id))
    session.execute(delete(PriceReport).where(PriceReport.user_id == user_id))

    user.daily_budget = 50000
    user.weekly_budget = None
    user.target_kcal = 2000
    user.avatar_bytes = None
    session.commit()
    session.refresh(user)
    return _user_to_dict(user)


def update_user_avatar(
    session: Session,
    user_id: int,
    avatar_bytes: bytes | None,
) -> dict:
    """Simpan atau hapus foto profil user (per user_id) setelah validasi dan resize."""
    user = session.get(User, user_id)
    if user is None:
        raise ValueError("Pengguna tidak ditemukan")

    if avatar_bytes is None:
        user.avatar_bytes = None
    else:
        user.avatar_bytes = proses_foto_profil(avatar_bytes)

    session.commit()
    session.refresh(user)
    return _user_to_dict(user)
