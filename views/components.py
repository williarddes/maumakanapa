"""Komponen antarmuka Streamlit bersama: tema, navigasi sidebar, WhatsApp, dan footer."""

from __future__ import annotations

import base64
from datetime import date
import html
from pathlib import Path

import streamlit as st

from core.guidance import format_rupiah
from core.hours import MEAL_LABELS_ID
from views.session import clear_user_session

LOGO_PATH = Path(__file__).resolve().parent.parent / "assets" / "logo-burung-hantu.png"

TIM_MAKAN_TERUS: list[tuple[str, str]] = [
    ("Williard Desnine", "Ketua · Front end, logika, pengujian, dan pengembangan web"),
    ("Nichlous Osler", "Back end, perbaikan bug, dan UI/UX"),
    ("Razan Adli Amirta", "Menambah fitur, back end, dan database"),
]

NAV_ITEMS: tuple[tuple[str, str, str], ...] = (
    ("nav_jadwal", "Jadwal Mingguan", ":material/calendar_month:"),
    ("nav_katalog", "Katalog & Pengacak", ":material/restaurant:"),
    ("nav_ringkasan", "Ringkasan Biaya", ":material/receipt_long:"),
    ("nav_akun", "Akun", ":material/person:"),
)

STATUS_BADGE_MAP: dict[str, tuple[str, str, str]] = {
    "aman": ("Aman", "#ECFDF5", "#15803D"),
    "hati-hati": ("Hati-hati", "#FFF2E6", "#C2410C"),
    "over": ("Melebihi budget", "#FEF2F2", "#B91C1C"),
}


def inject_custom_css() -> None:
    """Muat gaya bersama supaya login, sidebar, dan seluruh halaman memakai tema yang sama."""
    css_path = Path(__file__).resolve().parent.parent / "assets" / "app.css"
    css = css_path.read_text(encoding="utf-8")
    if st.session_state.get("dark_mode", False):
        css += (css_path.parent / "dark.css").read_text(encoding="utf-8")
    st.markdown("<style>" + css + "</style>", unsafe_allow_html=True)


def render_avatar_html(
    username: str,
    avatar_bytes: bytes | None = None,
    *,
    size_px: int = 40,
) -> str:
    """Bangun HTML avatar bulat (foto base64 jika tersedia, atau inisial biru #117DA5)."""
    if avatar_bytes:
        b64 = base64.b64encode(avatar_bytes).decode("ascii")
        alt = html.escape(f"Foto profil {username}")
        return (
            f'<img src="data:image/png;base64,{b64}" alt="{alt}" '
            f'style="width:{size_px}px;height:{size_px}px;min-width:{size_px}px;'
            f'border-radius:50%;object-fit:cover;display:block;flex-shrink:0;" />'
        )
    initial = html.escape((username or "U").strip()[:1].upper())
    font_size = max(14, round(size_px * 0.4))
    return (
        f'<div style="width:{size_px}px;height:{size_px}px;min-width:{size_px}px;'
        f"border-radius:50%;background:#117DA5;color:#FFFFFF;font-weight:800;"
        f"font-size:{font_size}px;display:flex;align-items:center;justify-content:center;"
        f'flex-shrink:0;">{initial}</div>'
    )


def render_sidebar(
    user: dict,
    *,
    cart_qty: int = 0,
    cart_spent: int = 0,
    avatar_bytes: bytes | None = None,
) -> str:
    """Render navigasi sidebar (kartu profil, ringkasan keranjang, menu pill, dan keluar)."""
    if "active_page" not in st.session_state:
        st.session_state["active_page"] = "Jadwal Mingguan"

    daily_budget = int(user["daily_budget"])
    if daily_budget > 0:
        pct = min(100, round(cart_spent / daily_budget * 100))
    else:
        pct = 0 if cart_spent == 0 else 100

    username_raw = str(user.get("username") or user.get("display_name") or "User")
    avatar_html = render_avatar_html(username_raw, avatar_bytes, size_px=40)
    username_escaped = html.escape(username_raw)
    budget_escaped = html.escape(format_rupiah(daily_budget))
    spent_escaped = html.escape(format_rupiah(cart_spent))

    with st.sidebar:
        st.markdown(
            f"""
            <div class="mma-side-brand">
              <strong>Mau Makan Apa?</strong>
              <span>Teman makan anak kampus.</span>
            </div>
            <div class="mma-side-profile">
              {avatar_html}
              <div class="mma-side-meta">
                <div class="mma-side-name">{username_escaped}</div>
                <div class="mma-side-sub">Budget harian {budget_escaped}</div>
              </div>
            </div>
            <div class="mma-side-cart">
              <div class="mma-side-cart-top">
                <span>Keranjang ({cart_qty} item)</span>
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
            btn_key = f"{key}_active" if is_active else key
            if st.button(
                label,
                key=btn_key,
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
            clear_user_session()
            st.toast("Anda telah keluar dari akun")
            st.rerun()

    return st.session_state["active_page"]


def render_status_pill_html(status: str | None) -> str:
    if not status or status not in STATUS_BADGE_MAP:
        return ""
    label, bg, fg = STATUS_BADGE_MAP[status]
    return (
        f'<span class="mma-pill" style="background:{bg};color:{fg};">'
        f"{html.escape(label)}</span>"
    )


def build_whatsapp_schedule_text(
    days: list[dict],
    summary: dict | None = None,
    week_start: date | None = None,
) -> str:
    """Bangun teks jadwal mingguan siap tempel ke WhatsApp."""
    if not days:
        return ""
    header = "*Jadwal Makan Mingguan (Mau Makan Apa)*"
    if week_start is not None:
        header += f" - Minggu {week_start.isoformat()}"
    lines = [header, ""]
    for d in days:
        slots = d.get("slots", {})
        s = slots.get("sarapan")
        l = slots.get("siang")
        m = slots.get("malam")
        s_txt = f"{s['name']} ({format_rupiah(s['price_max'])})" if s else "-"
        l_txt = f"{l['name']} ({format_rupiah(l['price_max'])})" if l else "-"
        m_txt = f"{m['name']} ({format_rupiah(m['price_max'])})" if m else "-"
        lines.append(f"*{d['day_name']}* ({format_rupiah(d['total_price_max'])})")
        lines.append(f"- {MEAL_LABELS_ID['sarapan']}: {s_txt}")
        lines.append(f"- {MEAL_LABELS_ID['siang']}: {l_txt}")
        lines.append(f"- {MEAL_LABELS_ID['malam']}: {m_txt}")
        lines.append("")
    if summary:
        lines.append(
            f"Total 7 hari: {format_rupiah(summary['weekly_total'])} "
            f"(Budget 7 hari: {format_rupiah(summary['weekly_budget'])})"
        )
    return "\n".join(lines).strip()


def _logo_data_uri() -> str:
    if not LOGO_PATH.exists():
        return ""
    raw = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{raw}"


def render_footer() -> None:
    """Render footer tim dua kolom dengan warna yang mengikuti tema aplikasi."""
    logo_uri = _logo_data_uri()
    logo_img = (
        f'<img src="{logo_uri}" alt="Logo Mau Makan Apa" width="40" height="40" '
        f'style="vertical-align:middle;margin-right:8px;object-fit:contain;mix-blend-mode:multiply;" />'
        if logo_uri
        else ""
    )
    members_html = "".join(
        f'<div class="mma-footer-member"><strong>{html.escape(nama)}</strong> - {html.escape(peran)}</div>'
        for nama, peran in TIM_MAKAN_TERUS
    )

    st.markdown(
        f"""
        <footer class="mma-footer-wrap">
          <div>
            <div class="mma-footer-title">{logo_img}Mau Makan Apa</div>
            <p style="font-size:13px;line-height:1.5;margin:0;">
              Makan siang sesuai uang saku. Proyek DDP1 Gasal 2026/2027,
              Fasilkom Universitas Indonesia. Bukan aplikasi resmi UI.
            </p>
          </div>
          <div>
            <div class="mma-footer-team-head">Tim Makan Terus</div>
            {members_html}
          </div>
        </footer>
        """,
        unsafe_allow_html=True,
    )
