"""Regresi keamanan akun, validasi input, isolasi data, dan transaksi jadwal."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import date, datetime, time, timedelta, timezone
from io import BytesIO
import csv
import hashlib
import itertools
import json
import random
import struct
import zlib

from PIL import Image
import pytest
from sqlalchemy import func, select, text

from core.hours import validasi_jam_slot
from core.models import DayPlanResult, MenuItem
from core.randomizer import kombinasi_kenyang
from core.validation import MAX_IMPORT_BYTES, proses_foto_profil, validasi_password
from db.engine import create_db_engine, get_session_factory, init_db
from db.models import User
from db.repositories import cart_repo, catalog_repo, plan_repo, user_repo
from db.security import hash_password, verify_password
from scripts.export_price_reports import export_price_reports

WEEK = date(2026, 12, 7)
PASSWORD = "uji-keamanan-2026"


@pytest.fixture()
def database(tmp_path):
    url = f"sqlite:///{(tmp_path / 'audit.db').as_posix()}"
    engine = create_db_engine(url)
    init_db(engine)
    factory = get_session_factory(engine)
    with factory() as session:
        one = user_repo.register_user(session, username="akun_satu", password=PASSWORD)
        two = user_repo.register_user(session, username="akun_dua", password=PASSWORD)
    yield factory, one, two, url
    engine.dispose()


def test_hash_baru_salt_unik_dan_upgrade_hash_lama(database):
    factory, one, _, _ = database
    first = hash_password(PASSWORD)
    assert first != hash_password(PASSWORD)
    assert first.startswith("scrypt$16384$8$5$")
    assert verify_password(PASSWORD, first)
    salt = b"a" * 16
    digest = hashlib.scrypt(PASSWORD.encode(), salt=salt, n=16384, r=8, p=1)
    legacy = f"scrypt${salt.hex()}${digest.hex()}"
    with factory() as session:
        session.get(User, one["id"]).password_hash = legacy
        session.commit()
        assert user_repo.authenticate_user(session, username="AKUN_SATU", password=PASSWORD)["id"] == one["id"]
        assert session.get(User, one["id"]).password_hash.startswith("scrypt$16384$8$5$")


@pytest.mark.parametrize("bad", ["x" * 129, " " * 20, "\ud800" * 8])
def test_password_ekstrem_ditolak(bad):
    with pytest.raises(ValueError):
        validasi_password(bad)
    assert not verify_password(bad, "scrypt$invalid$invalid")


@pytest.mark.parametrize("bad_hash", ["", "scrypt$ff$ff", "scrypt$999999999$8$5$aa$bb", "scrypt$bad$8$5$aa$bb"])
def test_hash_rusak_tidak_membuat_login_error(bad_hash):
    assert not verify_password(PASSWORD, bad_hash)


def test_kunci_login_bertahan_antar_sesi_dan_kedaluwarsa(database):
    factory, one, two, _ = database
    for _ in range(user_repo.MAX_LOGIN_ATTEMPTS):
        with factory() as session:
            assert user_repo.authenticate_user(session, username="akun_satu", password="salah1234") is None
    with factory() as session:
        assert user_repo.authenticate_user(session, username="akun_satu", password=PASSWORD) is None
        assert user_repo.authenticate_user(session, username="akun_dua", password=PASSWORD)["id"] == two["id"]
        user = session.get(User, one["id"])
        assert user.failed_login_attempts == 5
        user.login_locked_until = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(seconds=1)
        session.commit()
        assert user_repo.authenticate_user(session, username="akun_satu", password="salah1234") is None
        assert session.get(User, one["id"]).failed_login_attempts == 1
        assert user_repo.authenticate_user(session, username="akun_satu", password=PASSWORD)["id"] == one["id"]
        assert session.get(User, one["id"]).failed_login_attempts == 0


def test_percobaan_login_bersamaan_tidak_hilang(database):
    factory, one, _, _ = database

    def fail_login(_):
        with factory() as session:
            return user_repo.authenticate_user(session, username="akun_satu", password="salah1234")

    with ThreadPoolExecutor(max_workers=5) as pool:
        assert list(pool.map(fail_login, range(5))) == [None] * 5
    with factory() as session:
        assert session.get(User, one["id"]).failed_login_attempts == 5
        assert user_repo.authenticate_user(session, username="akun_satu", password=PASSWORD) is None


def test_username_tidak_ada_tetap_memverifikasi_hash_dummy(database, monkeypatch):
    factory, _, _, _ = database
    calls = []
    monkeypatch.setattr(user_repo, "verify_password", lambda password, stored: calls.append(stored) or False)
    with factory() as session:
        assert user_repo.authenticate_user(session, username="tidak_ada", password=PASSWORD) is None
        assert len(calls) == 1
        assert user_repo.authenticate_user(session, username="' OR 1=1 --", password=PASSWORD) is None
        assert session.scalar(select(func.count(User.id))) == 2


def test_migrasi_keamanan_tidak_menghapus_akun_lama(database):
    factory, one, _, _ = database
    with factory() as session:
        engine = session.get_bind()
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE users DROP COLUMN failed_login_attempts"))
        conn.execute(text("ALTER TABLE users DROP COLUMN login_locked_until"))
    init_db(engine)
    init_db(engine)
    with factory() as session:
        assert user_repo.authenticate_user(session, username="akun_satu", password=PASSWORD)["id"] == one["id"]


def test_foto_besar_ditolak_sebelum_decode(monkeypatch):
    buffer = BytesIO()
    Image.new("RGB", (1, 1)).save(buffer, "PNG")
    data = bytearray(buffer.getvalue())
    data[16:24] = struct.pack(">II", 5000, 4000)
    data[29:33] = struct.pack(">I", zlib.crc32(data[12:29]))
    with pytest.raises(ValueError, match="Dimensi"):
        proses_foto_profil(bytes(data))


def test_avatar_membuang_metadata_dan_menolak_format_lain():
    buffer = BytesIO()
    exif = Image.Exif()
    exif[315] = "informasi-pribadi"
    Image.new("RGB", (40, 40)).save(buffer, "JPEG", exif=exif)
    with Image.open(BytesIO(proses_foto_profil(buffer.getvalue()))) as result:
        assert not result.getexif()
        assert result.size == (256, 256)
    buffer = BytesIO()
    Image.new("RGB", (2, 2)).save(buffer, "BMP")
    with pytest.raises(ValueError, match="gambar"):
        proses_foto_profil(buffer.getvalue())


def test_impor_gagal_tidak_menyimpan_sebagian(database):
    factory, one, _, _ = database
    with factory() as session:
        plan_repo.upsert_meal_slot(session, one["id"], WEEK, 0, "sarapan", meal_time="07:00", menu_name="Menu Lama", est_cost=9000)
        payload = [{"slots": {
            "sarapan": {"name": "Menu Baru", "price_max": 10000},
            "siang": {"name": "Menu Salah", "price_max": -1},
        }}]
        with pytest.raises(ValueError):
            plan_repo.import_legacy_schedule_json(session, one["id"], WEEK, json.dumps(payload))
        session.commit()  # Bahkan jika pemanggil melanjutkan transaksi, tidak ada hasil setengah jadi.
        days = plan_repo.get_weekly_plan_data(session, one["id"], WEEK)
        assert days[0]["slots"]["sarapan"]["name"] == "Menu Lama"
        assert days[0]["slots"]["siang"] is None


@pytest.mark.parametrize("payload", [
    [{"day_of_week": True, "slots": {}}],
    [{"slots": {"sarapan": {"name": "Nasi", "price_max": True}}}],
    [{"slots": {"sarapan": {"name": "Nasi", "price_max": 1.5}}}],
    [{"slots": {"sarapan": {"name": "Nasi", "price_max": 10, "kcal": 5001}}}],
    [{"slots": {"sarapan": {"name": "Nasi", "price_max": 10, "menu_item_id": 9999}}}],
    [{"slots": {"sarapan": {"name": "Nasi", "price_max": 10, "meal_time": "07:00:evil"}}}],
    [{"slots": {"waktu_asing": {}}}],
    {},
])
def test_impor_input_salah_ditolak_tanpa_perubahan(database, payload):
    factory, one, _, _ = database
    with factory() as session:
        with pytest.raises(ValueError):
            plan_repo.import_legacy_schedule_json(session, one["id"], WEEK, json.dumps(payload))
        session.commit()
        assert all(not any(d["slots"].values()) for d in plan_repo.get_weekly_plan_data(session, one["id"], WEEK))


def test_impor_batas_ukuran_dan_id_slot_lama(database):
    factory, one, _, _ = database
    with factory() as session:
        with pytest.raises(ValueError, match="64 KB"):
            plan_repo.import_legacy_schedule_json(session, one["id"], WEEK, " " * (MAX_IMPORT_BYTES + 1))
        payload = [{"slots": {"sarapan": {"id": 99999, "name": "Roti Lama", "price_max": 10000}}}]
        assert plan_repo.import_legacy_schedule_json(session, one["id"], WEEK, json.dumps(payload)) == 1
        assert plan_repo.get_weekly_plan_data(session, one["id"], WEEK)[0]["slots"]["sarapan"]["menu_item_id"] is None


def test_copy_hari_duplikat_dan_validasi_semua_tujuan(database):
    factory, one, _, _ = database
    with factory() as session:
        plan_repo.upsert_meal_slot(session, one["id"], WEEK, 0, "sarapan", meal_time="09:30", menu_name="Roti", est_cost=10000)
        assert plan_repo.copy_day_slots(session, one["id"], WEEK, 0, [1, 1]) == 1
        plan_repo.upsert_meal_slot(session, one["id"], WEEK, 3, "siang", meal_time="12:00", menu_name="Nasi", est_cost=15000)
        with pytest.raises(ValueError, match="3 jam"):
            plan_repo.copy_day_slots(session, one["id"], WEEK, 0, [2, 3])
        session.commit()
        days = plan_repo.get_weekly_plan_data(session, one["id"], WEEK)
        assert days[2]["slots"]["sarapan"] is None
        assert days[3]["slots"]["sarapan"] is None


def test_jadwal_menolak_menu_salah_waktu_dan_generator_atomik(database):
    factory, one, _, _ = database
    with factory() as session:
        with pytest.raises(ValueError, match="waktu makan"):
            plan_repo.upsert_meal_slot(session, one["id"], WEEK, 0, "malam", meal_time="19:00", menu_name="Nasi Uduk", est_cost=10000, menu_item_id=15)
        plan_repo.upsert_meal_slot(session, one["id"], WEEK, 0, "sarapan", meal_time="07:00", menu_name="Menu Lama", est_cost=9000)
        good = catalog_repo.get_menu_by_id(session, 1)
        bad = replace(good, id=9999)
        with pytest.raises(ValueError):
            plan_repo.apply_generated_week(session, one["id"], WEEK, [DayPlanResult(0, {"siang": good}), DayPlanResult(1, {"siang": bad})], overwrite=True)
        session.commit()
        days = plan_repo.get_weekly_plan_data(session, one["id"], WEEK)
        assert days[0]["slots"]["sarapan"]["name"] == "Menu Lama"
        assert days[0]["slots"]["siang"] is None


def test_penggantian_beberapa_slot_memakai_jam_baru_bukan_jam_lama(database):
    factory, one, _, _ = database
    with factory() as session:
        plan_repo.upsert_meal_slot(session, one["id"], WEEK, 0, "siang", meal_time="11:00", menu_name="Nasi Lama", est_cost=10000)
        payload = [{"slots": {
            "sarapan": {"name": "Sarapan Baru", "price_max": 10000, "meal_time": "09:00"},
            "siang": {"name": "Siang Baru", "price_max": 15000, "meal_time": "12:00"},
        }}]
        assert plan_repo.import_legacy_schedule_json(session, one["id"], WEEK, json.dumps(payload)) == 2
        # Urutan dict sengaja siang dahulu: sarapan lama jam 09.00 tidak boleh menolak penggantian.
        picked = {"siang": catalog_repo.get_menu_by_id(session, 1), "sarapan": catalog_repo.get_menu_by_id(session, 15)}
        plan_repo.save_day_suggestions(session, one["id"], WEEK, 0, picked)
        day = plan_repo.get_weekly_plan_data(session, one["id"], WEEK)[0]
        assert day["slots"]["sarapan"]["meal_time"] == "07:00"
        assert day["slots"]["siang"]["meal_time"] == "12:30"
        before = day["slots"]
        picked["siang"] = replace(picked["siang"], id=9999)
        with pytest.raises(ValueError):
            plan_repo.save_day_suggestions(session, one["id"], WEEK, 0, picked)
        session.commit()
        assert plan_repo.get_weekly_plan_data(session, one["id"], WEEK)[0]["slots"] == before


def test_isolasi_pengubahan_data_antar_akun(database):
    factory, one, two, _ = database
    with factory() as session:
        cart_repo.add_or_increment_cart(session, one["id"], 1, 2)
        cart_repo.add_wishlist(session, one["id"], 1)
        plan_repo.upsert_meal_slot(session, one["id"], WEEK, 0, "siang", meal_time="12:30", menu_name="Menu Privat", est_cost=15000)
        assert not cart_repo.set_cart_qty(session, two["id"], 1, 5)
        assert not cart_repo.remove_cart_item(session, two["id"], 1)
        cart_repo.remove_wishlist(session, two["id"], 1)
        assert not plan_repo.delete_meal_slot(session, two["id"], WEEK, 0, "siang")
        user_repo.reset_user_data(session, two["id"])
        assert cart_repo.get_cart_entries(session, one["id"])[0].qty == 2
        assert cart_repo.get_wishlist_ids(session, one["id"]) == {1}
        assert plan_repo.get_weekly_plan_data(session, one["id"], WEEK)[0]["slots"]["siang"]["name"] == "Menu Privat"


@pytest.mark.parametrize("operation", [cart_repo.add_or_increment_cart, cart_repo.add_wishlist, lambda s, uid, mid: cart_repo.create_price_report(s, uid, mid, "Harga baru")])
def test_menu_tidak_aktif_atau_hilang_ditolak(database, operation):
    factory, one, _, _ = database
    with factory() as session:
        with pytest.raises(ValueError, match="Menu"):
            operation(session, one["id"], 9999)


def test_batch_keranjang_batal_jika_budget_berubah_atau_porsi_penuh(database):
    factory, one, _, _ = database
    with factory() as session:
        with pytest.raises(ValueError, match="budget"):
            cart_repo.add_cart_items(session, one["id"], [1, 8], budget=18000)
        session.commit()
        assert cart_repo.get_cart_entries(session, one["id"]) == []
        cart_repo.add_cart_items(session, one["id"], [8, 8], budget=10000)
        assert cart_repo.get_cart_entries(session, one["id"])[0].qty == 2
        cart_repo.set_cart_qty(session, one["id"], 8, 20)
        with pytest.raises(ValueError, match="20 porsi"):
            cart_repo.add_cart_items(session, one["id"], [1, 8], budget=500000)
        session.commit()
        assert len(cart_repo.get_cart_entries(session, one["id"])) == 1


def test_keranjang_dan_batas_laporan_bersamaan(database):
    factory, one, _, _ = database

    def add(_):
        with factory() as session:
            return cart_repo.add_or_increment_cart(session, one["id"], 8)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(add, range(8)))
    with factory() as session:
        assert cart_repo.get_cart_entries(session, one["id"])[0].qty == 8
        for _ in range(8):
            cart_repo.create_price_report(session, one["id"], 8, "Harga baru")

    def report(_):
        with factory() as session:
            try:
                cart_repo.create_price_report(session, one["id"], 8, "Harga baru")
                return True
            except ValueError:
                return False

    with ThreadPoolExecutor(max_workers=4) as pool:
        assert sum(pool.map(report, range(4))) == 2
    with factory() as session:
        assert cart_repo.count_today_price_reports_wib(session, one["id"]) == 10


def test_csv_tidak_menjalankan_formula_dari_catatan(database, tmp_path):
    factory, one, _, url = database
    with factory() as session:
        cart_repo.create_price_report(session, one["id"], 1, "+SUM(1,2)")
    target = export_price_reports(url, tmp_path / "reports.csv")
    with target.open() as file:
        assert next(csv.DictReader(file))["catatan"] == "'+SUM(1,2)"


def _menu(mid, price, kcal):
    return MenuItem(mid, 1, f"Menu {mid}", "nasi", price, price, kcal, False, False, True, True, True, None, "2026-12-09")


def test_dp_memakai_harga_asli_dan_cocok_dengan_bruteforce():
    candidates = {"sarapan": [_menu(1, 6001, 300)], "siang": [_menu(2, 6001, 400)]}
    assert kombinasi_kenyang(candidates, 12002, 700) is not None
    rng = random.Random(42)
    for _ in range(30):
        pools = {w: [_menu(i, rng.randrange(5000, 14000), rng.randrange(100, 700)) for i in range(3)] for w in ("sarapan", "siang", "malam")}
        budget, target = 30000, 1500
        valid = [(sum(m.kcal for m in combo), -sum(m.price_max for m in combo)) for combo in itertools.product(*pools.values()) if sum(m.kcal for m in combo) <= target and sum(m.price_max for m in combo) <= budget]
        result = kombinasi_kenyang(pools, budget, target)
        if not valid:
            assert result is None
        else:
            assert (sum(m.kcal for m in result.values()), -sum(m.price_max for m in result.values())) == max(valid)
