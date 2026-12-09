"""Pengujian Tahap 2: SQLAlchemy DB, hash password, multi-minggu, validasi server, dan isolasi user."""

from datetime import date, time
from io import BytesIO
from pathlib import Path
import json
from PIL import Image
import pytest
from sqlalchemy import select

from db.engine import create_db_engine, get_session_factory, init_db
from db.models import User
from db.repositories import cart_repo, catalog_repo, plan_repo, user_repo
from db.security import hash_password, verify_password


@pytest.fixture()
def db_session_factory(tmp_path: Path):
    db_file = tmp_path / "test_st.db"
    engine = create_db_engine(f"sqlite:///{db_file.as_posix()}")
    init_db(engine, seed_catalog=True)
    factory = get_session_factory(engine)
    yield factory, db_file
    engine.dispose()


def test_password_hash_scrypt_dan_keunikan_username_case_insensitive(db_session_factory):
    factory, _ = db_session_factory
    raw_pw = "sandiAman123"
    hashed = hash_password(raw_pw)
    assert raw_pw not in hashed
    assert hashed.startswith("scrypt$")
    assert verify_password(raw_pw, hashed) is True
    assert verify_password("salah1234", hashed) is False

    with factory() as session:
        u1 = user_repo.register_user(session, username="Williard", password=raw_pw, display_name="Williard D")
        assert u1["username"] == "Williard"
        assert "password_hash" not in u1

        # Case-insensitive duplicate ditolak
        with pytest.raises(ValueError, match="dipakai"):
            user_repo.register_user(session, username="williard", password=raw_pw)

        # Password < 8 karakter ditolak
        with pytest.raises(ValueError, match="minimal 8"):
            user_repo.register_user(session, username="razan_ui", password="123")

        # Pastikan kolom di DB bukan plaintext
        db_user = session.execute(select(User).where(User.id == u1["id"])).scalar_one()
        assert db_user.password_hash != raw_pw

        # Autentikasi sukses & gagal
        assert user_repo.authenticate_user(session, username="WILLIARD", password=raw_pw)["id"] == u1["id"]
        assert user_repo.authenticate_user(session, username="williard", password="passwordsalah") is None


def test_isolasi_antar_user_dan_bertahan_setelah_restart(db_session_factory):
    factory, db_file = db_session_factory
    w_ini = date(2026, 12, 7)

    with factory() as session:
        u1 = user_repo.register_user(session, username="user_satu", password="password123")
        u2 = user_repo.register_user(session, username="user_dua", password="password456")

        plan_repo.upsert_meal_slot(
            session, u1["id"], w_ini, 0, "siang",
            meal_time=time(12, 30), menu_name="Nasi Ayam Geprek", est_cost=18000, kcal=450,
        )
        cart_repo.add_or_increment_cart(session, u1["id"], 1, 2)
        cart_repo.add_wishlist(session, u1["id"], 1)

        # User 2 tidak melihat jadwal, keranjang, atau favorit user 1
        days_u2 = plan_repo.get_weekly_plan_data(session, u2["id"], w_ini, daily_budget=u2["daily_budget"])
        assert all(d["slots"]["siang"] is None for d in days_u2)
        assert cart_repo.get_cart_entries(session, u2["id"]) == []
        assert cart_repo.get_wishlist_ids(session, u2["id"]) == set()

    # Simulasi restart aplikasi dengan engine baru ke file DB yang sama
    engine2 = create_db_engine(f"sqlite:///{db_file.as_posix()}")
    init_db(engine2, seed_catalog=True)
    factory2 = get_session_factory(engine2)
    try:
        with factory2() as session2:
            auth = user_repo.authenticate_user(session2, username="user_satu", password="password123")
            assert auth is not None
            days_u1 = plan_repo.get_weekly_plan_data(session2, auth["id"], w_ini, daily_budget=auth["daily_budget"])
            assert days_u1[0]["slots"]["siang"]["name"] == "Nasi Ayam Geprek"
            assert days_u1[0]["slots"]["siang"]["est_cost"] == 18000
            assert len(cart_repo.get_cart_entries(session2, auth["id"])) == 1
    finally:
        engine2.dispose()


def test_jadwal_multi_minggu_tidak_saling_timpa_dan_validasi_server(db_session_factory):
    factory, _ = db_session_factory
    w1 = date(2026, 12, 7)
    w2 = date(2026, 12, 14)

    with factory() as session:
        u = user_repo.register_user(session, username="mhs_fasilkom", password="password123")

        # Isi minggu 1 dan minggu 2 secara terpisah
        plan_repo.upsert_meal_slot(
            session, u["id"], w1, 0, "sarapan",
            meal_time=time(7, 0), menu_name="Nasi Uduk", est_cost=12000, kcal=400,
        )
        plan_repo.upsert_meal_slot(
            session, u["id"], w2, 0, "sarapan",
            meal_time=time(7, 30), menu_name="Bubur Ayam", est_cost=10000, kcal=320,
        )

        # Reset minggu 1 tidak boleh menghapus minggu 2
        plan_repo.clear_week_plan(session, u["id"], w1)
        d1 = plan_repo.get_weekly_plan_data(session, u["id"], w1, daily_budget=50000)
        d2 = plan_repo.get_weekly_plan_data(session, u["id"], w2, daily_budget=50000)
        assert d1[0]["slots"]["sarapan"] is None
        assert d2[0]["slots"]["sarapan"]["name"] == "Bubur Ayam"

        # Salin ke hari lain (Selasa=1, Rabu=2)
        copied = plan_repo.copy_day_slots(session, u["id"], w2, 0, [1, 2], overwrite=False)
        assert copied == 1 * 2
        d2_after = plan_repo.get_weekly_plan_data(session, u["id"], w2, daily_budget=50000)
        assert d2_after[1]["slots"]["sarapan"]["name"] == "Bubur Ayam"
        assert d2_after[2]["slots"]["sarapan"]["name"] == "Bubur Ayam"

        # Validasi server menolak di luar rentang, jarak < 3 jam, dan biaya negatif
        with pytest.raises(ValueError, match="11.00-15.00"):
            plan_repo.upsert_meal_slot(
                session, u["id"], w2, 0, "siang",
                meal_time=time(10, 0), menu_name="Soto Ayam", est_cost=15000,
            )
        plan_repo.upsert_meal_slot(
            session, u["id"], w2, 3, "sarapan",
            meal_time=time(9, 0), menu_name="Roti Bakar", est_cost=10000,
        )
        with pytest.raises(ValueError, match="3 jam"):
            plan_repo.upsert_meal_slot(
                session, u["id"], w2, 3, "siang",
                meal_time=time(11, 0), menu_name="Soto Ayam", est_cost=15000,
            )
        with pytest.raises(ValueError, match="negatif"):
            plan_repo.upsert_meal_slot(
                session, u["id"], w2, 0, "siang",
                meal_time=time(12, 30), menu_name="Soto Ayam", est_cost=-500,
            )


def test_katalog_seed_dan_impor_json_lama(db_session_factory):
    factory, _ = db_session_factory
    w = date(2026, 12, 7)
    with factory() as session:
        assert len(catalog_repo.list_areas(session)) == 11
        items, total = catalog_repo.query_menus(session, limit=50)
        assert total == 44
        assert len(items) == 44

        u = user_repo.register_user(session, username="migrasi_user", password="password123")
        legacy = json.dumps({
            "Sarapan": {"nama": "Nasi Uduk Lama", "harga": 9000},
            "Makan Siang": {"nama": "Mie Ayam Lama", "harga": 13000},
        })
        count = plan_repo.import_legacy_schedule_json(session, u["id"], w, legacy)
        assert count == 2
        days = plan_repo.get_weekly_plan_data(session, u["id"], w, daily_budget=50000)
        assert days[0]["slots"]["sarapan"]["name"] == "Nasi Uduk Lama"
        assert days[0]["slots"]["siang"]["name"] == "Mie Ayam Lama"


def test_foto_profil_tersimpan_permanen_dan_terisolasi_per_user(db_session_factory):
    factory, db_file = db_session_factory
    buf = BytesIO()
    Image.new("RGB", (300, 180), color=(194, 65, 12)).save(buf, format="PNG")
    raw_png = buf.getvalue()

    with factory() as session:
        u1 = user_repo.register_user(session, username="rajan_avatar", password="password123")
        u2 = user_repo.register_user(session, username="teman_lain", password="password123")
        assert u1["avatar_bytes"] is None

        updated = user_repo.update_user_avatar(session, u1["id"], raw_png)
        assert updated["avatar_bytes"] is not None
        assert user_repo.get_user_by_id(session, u2["id"])["avatar_bytes"] is None

    engine2 = create_db_engine(f"sqlite:///{db_file.as_posix()}")
    init_db(engine2, seed_catalog=False)
    factory2 = get_session_factory(engine2)
    try:
        with factory2() as session2:
            persisted = user_repo.get_user_by_id(session2, u1["id"])
            assert persisted["avatar_bytes"] is not None
            cleared = user_repo.update_user_avatar(session2, u1["id"], None)
            assert cleared["avatar_bytes"] is None
    finally:
        engine2.dispose()
