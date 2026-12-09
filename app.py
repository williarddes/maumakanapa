"""Entry point Streamlit untuk aplikasi Mau Makan Apa."""

from __future__ import annotations

from pathlib import Path
import logging
import streamlit as st
from sqlalchemy.exc import SQLAlchemyError

from core.budget import hitung_total_keranjang
from db.engine import create_db_engine, get_session_factory, init_db, resolve_database_url
from db.repositories import cart_repo, user_repo
from views.akun import render_akun_page, render_auth_gate
from views.components import inject_custom_css, render_footer, render_sidebar
from views.jadwal import render_jadwal_page
from views.katalog import render_katalog_page
from views.ringkasan import render_ringkasan_page
from views.session import clear_user_session, session_expired

LOGO_PATH = Path(__file__).resolve().parent / "assets" / "logo-burung-hantu.png"


@st.cache_resource
def get_db_resources(database_url: str | None = None):
    """Inisialisasi SQLAlchemy engine dan session factory (cache per proses Streamlit)."""
    engine = create_db_engine(database_url)
    init_db(engine, seed_catalog=True)
    return engine, get_session_factory(engine)


def main() -> None:
    st.set_page_config(
        page_title="Mau Makan Apa",
        page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else None,
        layout="wide",
    )
    if LOGO_PATH.exists():
        st.logo(str(LOGO_PATH), size="large")

    with st.container(key="theme_controls"):
        st.toggle("Mode gelap", value=False, key="dark_mode")

    inject_custom_css()
    _, session_factory = get_db_resources(resolve_database_url())

    user = None
    uid = st.session_state.get("user_id")
    if uid is not None:
        if isinstance(uid, int) and not isinstance(uid, bool) and not session_expired():
            with session_factory() as session:
                user = user_repo.get_user_by_id(session, uid)
        if user is None:
            clear_user_session()
            st.toast("Sesi berakhir. Silakan masuk kembali.")

    if user is None:
        render_auth_gate(session_factory)
        render_footer()
        return

    with session_factory() as session:
        cart_entries = cart_repo.get_cart_entries(session, user["id"])
    spent, _, qty = hitung_total_keranjang(cart_entries)

    halaman = render_sidebar(
        user,
        cart_qty=qty,
        cart_spent=spent,
        avatar_bytes=user.get("avatar_bytes"),
    )

    try:
        if halaman == "Jadwal Mingguan":
            render_jadwal_page(session_factory, user)
        elif halaman == "Katalog & Pengacak":
            render_katalog_page(session_factory, user)
        elif halaman == "Ringkasan Biaya":
            render_ringkasan_page(session_factory, user)
        else:
            render_akun_page(session_factory, user)
    except ValueError as exc:
        st.error(str(exc))
    except SQLAlchemyError:
        logging.getLogger(__name__).exception("Operasi database gagal")
        st.error("Data belum berhasil disimpan. Silakan coba lagi.")

    render_footer()


if __name__ == "__main__":
    main()
