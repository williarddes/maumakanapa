"""Entry point Streamlit untuk aplikasi Mau Makan Apa."""

from __future__ import annotations

import html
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

NAV_ITEMS: tuple[tuple[str, str, str], ...] = (
    ("nav_jadwal", "Jadwal Mingguan", ":material/calendar_month:"),
    ("nav_katalog", "Katalog & Pengacak", ":material/restaurant:"),
    ("nav_ringkasan", "Ringkasan Biaya", ":material/receipt_long:"),
    ("nav_akun", "Akun", ":material/person:"),
)


@st.cache_resource
def get_db_resources():
    """Inisialisasi SQLAlchemy engine dan session factory (cache per proses Streamlit)."""
    engine = create_db_engine()
    init_db(engine, seed_catalog=True)
    return engine, get_session_factory(engine)


def _render_sidebar_navigation(session_factory, user: dict) -> str:
    """Render sidebar modern sesuai profil, ringkasan keranjang, menu pill, dan tombol keluar."""
    if "active_page" not in st.session_state:
        st.session_state["active_page"] = "Jadwal Mingguan"

    with session_factory() as session:
        cart_entries = cart_repo.get_cart_entries(session, user["id"])
    spent, _, qty = hitung_total_keranjang(cart_entries)
    daily_budget = int(user["daily_budget"])
    if daily_budget > 0:
        pct = min(100, round(spent / daily_budget * 100))
    else:
        pct = 0 if spent == 0 else 100

    initial = html.escape((user["display_name"] or user["username"] or "U").strip()[:1].upper())
    display_escaped = html.escape(user["display_name"])
    budget_escaped = html.escape(format_rupiah(daily_budget))
    spent_escaped = html.escape(format_rupiah(spent))

    with st.sidebar:
        st.markdown(
            f"""
            <div class="mma-side-profile">
              <div class="mma-side-avatar">{initial}</div>
              <div>
                <div class="mma-side-name">{display_escaped}</div>
                <div class="mma-side-sub">Budget harian {budget_escaped}</div>
              </div>
            </div>
            <div class="mma-side-cart">
              <div class="mma-side-cart-top">
                <span>Keranjang ({qty} item)</span>
                <strong>{spent_escaped}</strong>
              </div>
              <div class="mma-side-track">
                <div class="mma-side-fill" style="width:{pct}%;"></div>
              </div>
              <div class="mma-side-cap">Terpakai {pct}% dari budget</div>
            </div>
            <div class="mma-side-label">Menu</div>
            """,
            unsafe_allow_html=True,
        )

        current_page = st.session_state["active_page"]
        for key, label, icon in NAV_ITEMS:
            is_active = current_page == label
            if st.button(
                label,
                key=key,
                icon=icon,
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                if not is_active:
                    st.session_state["active_page"] = label
                    st.rerun()

        if st.button(
            "Keluar",
            key="btn_logout",
            icon=":material/logout:",
            type="secondary",
            use_container_width=True,
        ):
            st.session_state.pop("user_id", None)
            st.session_state.pop("active_page", None)
            st.toast("Anda telah keluar dari akun")
            st.rerun()

    return st.session_state["active_page"]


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

    halaman = _render_sidebar_navigation(session_factory, user)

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
