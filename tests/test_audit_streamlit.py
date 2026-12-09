"""Regresi alur akun dan pengacak dari antarmuka Streamlit."""

from datetime import date
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import app as streamlit_app
from db.repositories import cart_repo, plan_repo, user_repo
from views.jadwal import _run_auto_generate
from views.session import IDLE_TIMEOUT, SESSION_TIMEOUT, require_user_session

ROOT = Path(__file__).resolve().parents[1]
PASSWORD = "sandi-audit-2026"


@pytest.fixture()
def setup_app(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'ui.db').as_posix()}")
    streamlit_app.get_db_resources.clear()
    _, factory = streamlit_app.get_db_resources()
    with factory() as session:
        one = user_repo.register_user(session, username="audit_satu", password=PASSWORD)
        two = user_repo.register_user(session, username="audit_dua", password=PASSWORD)
    yield factory, one, two
    streamlit_app.get_db_resources.clear()


def _login(username="audit_satu", at=None):
    at = at or AppTest.from_file(str(ROOT / "app.py"), default_timeout=20).run()
    at.text_input[0].set_value(username)
    at.text_input[1].set_value(PASSWORD)
    next(b for b in at.button if b.label == "Masuk").click().run()
    assert not at.exception
    assert not at.error
    return at


def test_logout_membersihkan_data_akun_dan_widget(setup_app):
    at = _login()
    next(b for b in at.sidebar.button if b.label == "Katalog & Pengacak").click().run()
    next(b for b in at.button if b.label == "Acak Aja!").click().run()
    assert at.session_state["rand_picked"]
    at.session_state["draft_privat"] = "Data akun pertama"
    next(b for b in at.sidebar.button if b.label == "Keluar").click().run()
    assert "rand_picked" not in at.session_state
    assert "draft_privat" not in at.session_state
    assert at.text_input[1].value == ""
    _login("audit_dua", at)
    assert "draft_privat" not in at.session_state
    assert "rand_picked" not in at.session_state
    assert "audit_dua" in "\n".join(m.value for m in at.sidebar.markdown)


@pytest.mark.parametrize("field", ["auth_last_activity", "auth_started_at"])
def test_sesi_kedaluwarsa_kembali_ke_login(setup_app, field):
    at = _login()
    timeout = IDLE_TIMEOUT if field == "auth_last_activity" else SESSION_TIMEOUT
    at.session_state[field] -= timeout + 1
    at.session_state["draft_privat"] = "rahasia"
    at.run()
    assert not at.exception
    assert "user_id" not in at.session_state
    assert "draft_privat" not in at.session_state
    assert any(tab.label == "Masuk" for tab in at.tabs)


@pytest.mark.parametrize("uid,expired", [(2, False), (1, True)])
def test_dialog_tidak_bisa_memakai_sesi_akun_lain_atau_kedaluwarsa(monkeypatch, uid, expired):
    now = 900.0  # Runner CI bisa baru menyala, bukan selalu memiliki uptime panjang.
    last = now - IDLE_TIMEOUT - 1 if expired else now
    state = {"user_id": uid, "auth_started_at": now, "auth_last_activity": last, "draft": "privat"}
    monkeypatch.setattr("views.session.monotonic", lambda: now)
    monkeypatch.setattr("views.session.st.session_state", state)

    def rerun():
        raise RuntimeError("kembali ke login")

    monkeypatch.setattr("views.session.st.rerun", rerun)
    with pytest.raises(RuntimeError, match="kembali ke login"):
        require_user_session(1)
    assert state == {}


def test_pengaturan_budget_harian_maksimum_tidak_error(setup_app):
    factory, one, _ = setup_app
    with factory() as session:
        user_repo.update_user_preferences(session, one["id"], daily_budget=10_000_000)
    at = _login()
    next(b for b in at.sidebar.button if b.label == "Akun").click().run()
    assert not at.exception
    assert not at.error
    next(b for b in at.button if b.label == "Simpan Preferensi").click().run()
    assert not at.exception
    assert not at.error


def test_pengacak_mengurangi_kalori_keranjang_dan_membuang_hasil_usang(setup_app):
    factory, one, _ = setup_app
    with factory() as session:
        user_repo.update_user_preferences(session, one["id"], target_kcal=500)
        cart_repo.add_or_increment_cart(session, one["id"], 8)  # 90 kkal
    at = _login()
    next(b for b in at.sidebar.button if b.label == "Katalog & Pengacak").click().run()
    next(r for r in at.radio if r.label == "Mode pengacak").set_value("kenyang").run()
    next(m for m in at.multiselect if m.label == "Waktu makan yang dipilih").set_value(["siang"]).run()
    next(b for b in at.button if b.label == "Acak Aja!").click().run()
    assert not at.exception
    picked = at.session_state["rand_picked"]
    assert picked and sum(m.kcal for m in picked.values()) + 90 <= 500
    next(s for s in at.selectbox if s.label == "Jenis makanan").set_value("nasi").run()
    assert "rand_picked" not in at.session_state
    next(b for b in at.button if b.label == "Acak Aja!").click().run()
    assert at.session_state["rand_picked"]
    with factory() as session:
        user_repo.update_user_preferences(session, one["id"], daily_budget=0)
    at.run()
    assert "rand_picked" not in at.session_state


def test_generator_mempertahankan_biaya_menu_kustom(setup_app, monkeypatch):
    factory, one, _ = setup_app
    monkeypatch.setattr("views.jadwal.st.toast", lambda *args, **kwargs: None)
    week = date(2026, 12, 7)
    with factory() as session:
        one = user_repo.update_user_preferences(session, one["id"], daily_budget=40000)
        plan_repo.upsert_meal_slot(session, one["id"], week, 0, "sarapan", meal_time="07:00", menu_name="Menu Kustom", est_cost=39000)
    _run_auto_generate(factory, one, week, overwrite=False)
    with factory() as session:
        day = plan_repo.get_weekly_plan_data(session, one["id"], week, daily_budget=40000)[0]
        assert day["slots"]["sarapan"]["name"] == "Menu Kustom"
        assert day["total_price_max"] == 39000
        assert day["slots"]["siang"] is None
        assert day["slots"]["malam"] is None
