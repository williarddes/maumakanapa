"""Entry point Streamlit untuk aplikasi Mau Makan Apa."""

from __future__ import annotations

from pathlib import Path
import streamlit as st

from core.budget import hitung_total_keranjang
from core.guidance import format_rupiah
from db.engine import create_db_engine, get_session_factory, init_db
from db.repositories import cart_repo, user_repo
from views.akun import render_akun_page, render_auth_gate
from views.components import inject_custom_css, render_footer
from views.jadwal import render_jadwal_page
from views.katalog import render_katalog_page
from views.ringkasan import render_ringkasan_page

LOGO_PATH = Path(__file__).resolve().parent / "assets" / "logo.svg"


@st.cache_resource
def get_db_resources():
    """Inisialisasi SQLAlchemy engine dan session factory (cache per proses Streamlit)."""
    engine = create_db_engine()
    init_db(engine, seed_catalog=True)
    return engine, get_session_factory(engine)


def main() -> None:
    st.set_page_config(
        page_title="Mau Makan Apa",
        page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else None,
        layout="wide",
    )
    if LOGO_PATH.exists():
        st.logo(str(LOGO_PATH))

    inject_custom_css()
    _, session_factory = get_db_resources()

    user = None
    uid = st.session_state.get("user_id")
    if uid is not None:
        with session_factory() as session:
            user = user_repo.get_user_by_id(session, int(uid))
        if user is None:
            st.session_state.pop("user_id", None)

    if user is None:
        render_auth_gate(session_factory)
        render_footer()
        return

    with st.sidebar:
        st.markdown(f"### Halo, {user['display_name']}")
        st.caption(f"Budget harian: **{format_rupiah(user['daily_budget'])}**")
        with session_factory() as session:
            cart_entries = cart_repo.get_cart_entries(session, user["id"])
        spent, _, qty = hitung_total_keranjang(cart_entries)
        st.caption(f"Keranjang: **{qty} item** ({format_rupiah(spent)})")
        st.divider()

        halaman = st.radio(
            "Navigasi",
            options=["Jadwal Mingguan", "Katalog & Pengacak", "Ringkasan Biaya", "Akun"],
            index=0,
        )
        st.divider()
        if st.button("Keluar", use_container_width=True):
            st.session_state.pop("user_id", None)
            st.toast("Anda telah keluar dari akun")
            st.rerun()

    if halaman == "Jadwal Mingguan":
        render_jadwal_page(session_factory, user)
    elif halaman == "Katalog & Pengacak":
        render_katalog_page(session_factory, user)
    elif halaman == "Ringkasan Biaya":
        render_ringkasan_page(session_factory, user)
    else:
        render_akun_page(session_factory, user)

    render_footer()


if __name__ == "__main__":
    main()
