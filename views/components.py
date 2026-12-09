"""Komponen antarmuka Streamlit bersama: tema, helper format, WhatsApp, dan footer."""

from __future__ import annotations

import base64
from datetime import date
import html
from pathlib import Path

import streamlit as st

from core.guidance import format_rupiah
from core.hours import MEAL_LABELS_ID

LOGO_PATH = Path(__file__).resolve().parent.parent / "assets" / "logo.svg"

TIM_SERIBU_PERAK: list[tuple[str, str]] = [
    ("Williard Desnine", "Ketua · Front end, logika, pengujian, dan pengembangan web"),
    ("Nichlous Osler", "Back end dan perbaikan bug"),
    ("Razan Adli Amirta", "Menambah fitur, back end, dan database"),
]

STATUS_BADGE_MAP: dict[str, tuple[str, str, str]] = {
    "aman": ("Aman", "#ECFDF5", "#15803D"),
    "hati-hati": ("Hati-hati", "#FFF2E6", "#C2410C"),
    "over": ("Melebihi budget", "#FEF2F2", "#B91C1C"),
}


def inject_custom_css() -> None:
    """Suntikkan gaya ringan serasi palet Mau Makan Apa."""
    st.markdown(
        """
        <style>
        .mma-card {
            background: #FFFFFF;
            border: 1px solid rgba(31, 41, 55, 0.1);
            border-radius: 14px;
            padding: 14px 16px;
            margin-bottom: 10px;
        }
        .mma-card-today {
            background: #FFF2E6;
            border: 2px solid #F97316;
        }
        .mma-pill {
            display: inline-block;
            padding: 2px 10px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 700;
        }
        .mma-today-pill {
            background: #FACC15;
            color: #1F2937;
            padding: 2px 8px;
            border-radius: 999px;
            font-size: 11px;
            font-weight: 800;
        }
        .mma-footer-wrap {
            margin-top: 2.5rem;
            padding: 1.25rem 1.5rem;
            background-color: #FDF4E7;
            border-top: 1px solid #1F2937;
            border-radius: 0 0 12px 12px;
            color: #1F2937;
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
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
        for nama, peran in TIM_SERIBU_PERAK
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
            <div class="mma-footer-team-head">Tim Seribu Perak</div>
            {members_html}
          </div>
        </footer>
        """,
        unsafe_allow_html=True,
    )
