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

LOGO_PATH = Path(__file__).resolve().parent.parent / "assets" / "logo.svg"

TIM_MAKAN_TERUS: list[tuple[str, str]] = [
    ("Williard Desnine", "Ketua · Front end, logika, pengujian, dan pengembangan web"),
    ("Nichlous Osler", "Back end dan perbaikan bug"),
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
    """Suntikkan gaya responsif Mau Makan Apa (sidebar modern, papan jadwal 7 hari, footer)."""
    st.markdown(
        """
        <style>
        /* --- Sidebar Navigation (Modern Card + Pill Nav) --- */
        [data-testid="stSidebar"] {
            background-color: #FDF4E7;
            border-right: 1px solid #EFE2C8;
        }
        [data-testid="stSidebarUserContent"] {
            padding-top: 0.75rem !important;
        }
        .mma-side-profile {
            display: flex;
            align-items: center;
            gap: 10px;
            background: #FFFFFF;
            border: 1px solid #EFE2C8;
            border-radius: 14px;
            padding: 10px 12px;
            height: 64px;
            box-sizing: border-box;
            box-shadow: 0 2px 8px rgba(31, 41, 55, 0.04);
            margin-bottom: 10px;
            overflow: hidden;
        }
        .mma-side-avatar {
            width: 40px;
            height: 40px;
            min-width: 40px;
            border-radius: 50%;
            background: #C2410C;
            color: #FFFFFF;
            font-weight: 800;
            font-size: 16px;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
            overflow: hidden;
        }
        .mma-side-avatar-img {
            width: 40px;
            height: 40px;
            min-width: 40px;
            border-radius: 50%;
            object-fit: cover;
            display: block;
            flex-shrink: 0;
        }
        .mma-side-meta {
            min-width: 0;
            flex: 1;
        }
        .mma-side-name {
            font-size: 14px;
            font-weight: 700;
            color: #1F2937;
            line-height: 1.2;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .mma-side-sub {
            font-size: 11.5px;
            color: #6B7280;
            margin-top: 2px;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .mma-side-cart {
            background: #F6EBD8;
            border: 1px solid #EFE2C8;
            border-radius: 14px;
            padding: 11px 13px;
            margin-bottom: 14px;
        }
        .mma-side-cart-top {
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 12.5px;
            color: #4B5563;
            margin-bottom: 7px;
        }
        .mma-side-cart-top strong {
            color: #1F2937;
            font-size: 13px;
        }
        .mma-side-track {
            width: 100%;
            height: 6px;
            background: #E5D4B7;
            border-radius: 999px;
            overflow: hidden;
            margin-bottom: 6px;
        }
        .mma-side-fill {
            height: 100%;
            background: #C2410C;
            border-radius: 999px;
        }
        .mma-side-cap {
            font-size: 11.5px;
            color: #6B7280;
        }
        .mma-side-label {
            font-size: 12px;
            font-weight: 700;
            color: #6B7280;
            margin: 4px 4px 6px 4px;
            letter-spacing: 0.02em;
        }

        /* Sidebar nav buttons via key classes */
        [data-testid="stSidebar"] .st-key-nav_jadwal button,
        [data-testid="stSidebar"] .st-key-nav_katalog button,
        [data-testid="stSidebar"] .st-key-nav_ringkasan button,
        [data-testid="stSidebar"] .st-key-nav_akun button,
        [data-testid="stSidebar"] .st-key-nav_jadwal_active button,
        [data-testid="stSidebar"] .st-key-nav_katalog_active button,
        [data-testid="stSidebar"] .st-key-nav_ringkasan_active button,
        [data-testid="stSidebar"] .st-key-nav_akun_active button {
            justify-content: flex-start !important;
            text-align: left !important;
            border-radius: 14px !important;
            padding: 0.55rem 0.9rem !important;
            min-height: 44px !important;
            transition: all 0.15s ease;
        }
        [data-testid="stSidebar"] .st-key-nav_jadwal_active button,
        [data-testid="stSidebar"] .st-key-nav_katalog_active button,
        [data-testid="stSidebar"] .st-key-nav_ringkasan_active button,
        [data-testid="stSidebar"] .st-key-nav_akun_active button {
            background: #FFFFFF !important;
            color: #C2410C !important;
            border: 1px solid #EFE2C8 !important;
            border-left: 4px solid #C2410C !important;
            box-shadow: 0 4px 12px rgba(31, 41, 55, 0.08) !important;
            font-weight: 700 !important;
        }
        [data-testid="stSidebar"] .st-key-nav_jadwal_active button *,
        [data-testid="stSidebar"] .st-key-nav_katalog_active button *,
        [data-testid="stSidebar"] .st-key-nav_ringkasan_active button *,
        [data-testid="stSidebar"] .st-key-nav_akun_active button * {
            color: #C2410C !important;
            font-weight: 700 !important;
        }
        [data-testid="stSidebar"] .st-key-nav_jadwal button,
        [data-testid="stSidebar"] .st-key-nav_katalog button,
        [data-testid="stSidebar"] .st-key-nav_ringkasan button,
        [data-testid="stSidebar"] .st-key-nav_akun button {
            background: transparent !important;
            color: #4B5563 !important;
            border: 1px solid transparent !important;
            box-shadow: none !important;
            font-weight: 500 !important;
        }
        [data-testid="stSidebar"] .st-key-nav_jadwal button:hover,
        [data-testid="stSidebar"] .st-key-nav_katalog button:hover,
        [data-testid="stSidebar"] .st-key-nav_ringkasan button:hover,
        [data-testid="stSidebar"] .st-key-nav_akun button:hover {
            background: rgba(255, 255, 255, 0.72) !important;
            color: #1F2937 !important;
        }
        [data-testid="stSidebar"] .st-key-btn_logout {
            margin-top: 1.5rem;
        }
        [data-testid="stSidebar"] .st-key-btn_logout button {
            background: #FFFFFF !important;
            color: #9A3412 !important;
            border: 1px solid #EFE2C8 !important;
            border-radius: 14px !important;
            min-height: 44px !important;
            font-weight: 600 !important;
            box-shadow: 0 1px 4px rgba(31, 41, 55, 0.04) !important;
        }
        [data-testid="stSidebar"] .st-key-btn_logout button * {
            color: #9A3412 !important;
        }
        [data-testid="stSidebar"] .st-key-btn_logout button:hover {
            background: #FFF2E6 !important;
            border-color: #C2410C !important;
        }

        /* --- Generic Cards & Pills --- */
        .mma-card {
            background: #FFFFFF;
            border: 1px solid rgba(31, 41, 55, 0.09);
            border-radius: 16px;
            padding: 14px 16px;
            margin-bottom: 10px;
            box-shadow: 0 2px 8px rgba(31, 41, 55, 0.04);
        }
        .mma-card-today {
            background: #FFF2E6;
            border: 2px solid #F97316;
        }
        .mma-pill {
            display: inline-block;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 700;
            line-height: 1.3;
        }
        .mma-today-pill {
            background: #FACC15;
            color: #1F2937;
            padding: 2px 8px;
            border-radius: 999px;
            font-size: 10.5px;
            font-weight: 800;
            display: inline-block;
            margin-top: 3px;
        }

        /* --- Hero & Summary Card --- */
        .mma-date-chip {
            display: inline-block;
            background: #FFF2E6;
            color: #C2410C;
            border: 1px solid rgba(194, 65, 12, 0.18);
            border-radius: 999px;
            padding: 4px 12px;
            font-size: 12.5px;
            font-weight: 700;
            margin-bottom: 8px;
        }
        .mma-summary-card {
            display: grid;
            grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr);
            align-items: center;
            gap: 28px;
            background: #FFFFFF;
            border: 1px solid rgba(31, 41, 55, 0.09);
            border-radius: 20px;
            padding: 22px 24px;
            box-shadow: 0 6px 20px rgba(31, 41, 55, 0.06);
        }
        .mma-summary-budget {
            min-width: 0;
        }
        .mma-summary-head {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 12px;
            font-size: 13px;
            color: #4B5563;
            font-weight: 600;
            margin-bottom: 8px;
        }
        .mma-summary-total {
            display: flex;
            align-items: baseline;
            gap: 8px;
            flex-wrap: wrap;
            margin-bottom: 10px;
        }
        .mma-summary-total strong {
            font-size: 28px;
            font-weight: 800;
            color: #1F2937;
            line-height: 1.1;
        }
        .mma-summary-total span {
            font-size: 13.5px;
            color: #6B7280;
        }
        .mma-progress-track {
            width: 100%;
            height: 9px;
            background: #F3E8D6;
            border-radius: 999px;
            overflow: hidden;
            margin-bottom: 10px;
        }
        .mma-progress-bar {
            height: 100%;
            border-radius: 999px;
        }
        .mma-summary-stats {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 20px;
            padding-left: 28px;
            border-left: 1px solid rgba(31, 41, 55, 0.08);
        }
        .mma-summary-stat small {
            display: block;
            font-size: 12px;
            color: #6B7280;
        }
        .mma-summary-stat strong {
            display: block;
            margin-top: 5px;
            font-size: 15px;
            font-weight: 700;
            color: #1F2937;
            overflow-wrap: anywhere;
        }
        @media (max-width: 640px) {
            .mma-summary-card {
                grid-template-columns: minmax(0, 1fr);
                gap: 18px;
                padding: 18px;
            }
            .mma-summary-stats {
                padding-left: 0;
                padding-top: 16px;
                border-left: 0;
                border-top: 1px solid rgba(31, 41, 55, 0.08);
            }
        }

        /* --- 7-Day Timetable Board (Desktop >= 769px) --- */
        .mma-board-head {
            display: flex;
            justify-content: space-between;
            align-items: flex-end;
            flex-wrap: wrap;
            gap: 12px;
            margin: 18px 0 12px 0;
        }
        .mma-board-legend {
            display: flex;
            flex-wrap: wrap;
            gap: 14px;
            font-size: 12.5px;
            color: #4B5563;
        }
        .mma-legend-item {
            display: inline-flex;
            align-items: center;
            gap: 6px;
        }
        .mma-legend-dot {
            width: 10px;
            height: 10px;
            border-radius: 50%;
            display: inline-block;
        }
        .mma-board-scroll {
            overflow-x: auto;
            padding: 8px 4px 12px 4px;
        }
        .mma-board-grid {
            display: grid;
            grid-template-columns: 128px repeat(7, minmax(124px, 1fr));
            gap: 8px;
            min-width: 980px;
        }
        .mma-day-col {
            display: flex;
            flex-direction: column;
            gap: 8px;
            padding: 4px;
            border-radius: 14px;
        }
        .mma-day-col.is-today {
            background: #FFF2E6;
            outline: 2px solid #F97316;
            outline-offset: 2px;
        }
        .mma-day-head {
            min-height: 68px;
            background: #FFFFFF;
            border: 1px solid rgba(31, 41, 55, 0.09);
            border-radius: 12px;
            padding: 8px 10px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            text-align: center;
        }
        .mma-day-col.is-today .mma-day-head {
            background: #C2410C;
            border-color: #C2410C;
            color: #FFFFFF;
        }
        .mma-day-name {
            font-size: 13.5px;
            font-weight: 800;
            line-height: 1.2;
        }
        .mma-day-date {
            font-size: 11.5px;
            opacity: 0.85;
            margin-top: 2px;
        }
        .mma-row-label {
            min-height: 128px;
            background: #FDF4E7;
            border: 1px solid rgba(31, 41, 55, 0.08);
            border-radius: 12px;
            padding: 10px;
            display: flex;
            flex-direction: column;
            justify-content: center;
        }
        .mma-row-label.is-total {
            min-height: 86px;
        }
        .mma-row-label strong {
            font-size: 13px;
            color: #1F2937;
        }
        .mma-row-label small {
            font-size: 11.5px;
            color: #4B5563;
            margin-top: 3px;
        }
        .mma-slot-cell {
            min-height: 128px;
            background: #FFFFFF;
            border: 1px solid rgba(31, 41, 55, 0.09);
            border-radius: 12px;
            padding: 10px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            gap: 6px;
        }
        .mma-slot-cell.is-empty {
            background: rgba(255, 255, 255, 0.6);
            border: 1px dashed rgba(31, 41, 55, 0.18);
            justify-content: center;
            align-items: center;
            text-align: center;
            color: #6B7280;
            font-size: 12px;
        }
        .mma-slot-time {
            display: inline-block;
            font-size: 11px;
            font-weight: 700;
            color: #C2410C;
            background: #FFF2E6;
            padding: 1px 7px;
            border-radius: 999px;
            align-self: flex-start;
        }
        .mma-slot-title {
            font-size: 13px;
            font-weight: 700;
            color: #1F2937;
            line-height: 1.3;
            display: -webkit-box;
            -webkit-line-clamp: 3;
            -webkit-box-orient: vertical;
            overflow: hidden;
        }
        .mma-slot-meta {
            font-size: 11.5px;
            color: #4B5563;
            line-height: 1.35;
        }
        .mma-slot-meta strong {
            color: #1F2937;
        }
        .mma-total-cell {
            min-height: 86px;
            background: #FFFFFF;
            border: 1px solid rgba(31, 41, 55, 0.09);
            border-radius: 12px;
            padding: 8px 10px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            text-align: center;
            gap: 4px;
        }
        .mma-total-cell strong {
            font-size: 13.5px;
            color: #1F2937;
        }
        .mma-total-cell small {
            font-size: 11.5px;
            color: #4B5563;
        }

        /* --- Mobile Schedule Cards (<= 768px) --- */
        .mma-board-mobile {
            display: none;
        }
        @media (max-width: 768px) {
            .mma-board-scroll {
                display: none;
            }
            .mma-board-mobile {
                display: flex;
                flex-direction: column;
                gap: 10px;
            }
            .mma-mob-day {
                background: #FFFFFF;
                border: 1px solid rgba(31, 41, 55, 0.1);
                border-radius: 16px;
                padding: 12px 14px;
            }
            .mma-mob-day.is-today {
                background: #FFF2E6;
                border: 2px solid #F97316;
            }
            .mma-mob-day-head {
                display: flex;
                justify-content: space-between;
                align-items: center;
                gap: 8px;
                margin-bottom: 8px;
                padding-bottom: 6px;
                border-bottom: 1px solid rgba(31, 41, 55, 0.08);
            }
            .mma-mob-row {
                display: flex;
                justify-content: space-between;
                gap: 8px;
                padding: 5px 0;
                font-size: 13px;
            }
        }

        /* --- Footer Dua Kolom Responsif --- */
        .mma-footer-wrap {
            margin-top: 2.5rem;
            padding: 1.25rem 1.5rem;
            background-color: #FDF4E7;
            border-top: 1px solid #1F2937;
            border-radius: 0 0 12px 12px;
            color: #1F2937;
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
            gap: 1.5rem;
        }
        .mma-footer-title {
            font-size: 16px;
            font-weight: 700;
            margin-bottom: 6px;
        }
        .mma-footer-team-head {
            font-size: 15px;
            font-weight: 700;
            text-decoration: underline;
            margin-bottom: 8px;
        }
        .mma-footer-member {
            font-size: 13px;
            margin-bottom: 4px;
            line-height: 1.4;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_avatar_html(
    username: str,
    avatar_bytes: bytes | None = None,
    *,
    size_px: int = 40,
) -> str:
    """Bangun HTML avatar bulat (foto base64 jika tersedia, atau inisial oranye #C2410C)."""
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
        f"border-radius:50%;background:#C2410C;color:#FFFFFF;font-weight:800;"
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
    return f"data:image/svg+xml;base64,{raw}"


def render_footer() -> None:
    """Render footer dua kolom (krem, garis atas hitam tipis) di bagian paling bawah halaman."""
    logo_uri = _logo_data_uri()
    logo_img = (
        f'<img src="{logo_uri}" alt="Logo Mau Makan Apa" width="32" height="32" '
        f'style="vertical-align:middle;margin-right:8px;" />'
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
