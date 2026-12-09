"""Halaman Jadwal Makan Mingguan (papan 7 hari lengkap, multi-minggu, jam makan WIB, panduan)."""

from __future__ import annotations

from datetime import date, time
from dataclasses import replace
import html

import streamlit as st

from core.budget import ringkasan_mingguan, status_budget
from core.guidance import buat_panduan, format_rupiah
from core.hours import (
    MEAL_LABELS_ID,
    MEAL_TIME_BOUNDS,
    MEAL_TIME_DEFAULTS,
    jakarta_now,
)
from core.planner import MEAL_SLOTS, buat_jadwal_mingguan
from core.models import MenuItem
from core.schedule_dates import (
    DAY_NAMES_ID,
    format_rentang_minggu_id,
    format_tanggal_id,
    hari_ini_jakarta,
    senin_minggu_depan,
    senin_minggu_ini,
    tanggal_hari_dalam_minggu,
)
from db.repositories import catalog_repo, plan_repo
from views.components import build_whatsapp_schedule_text, render_status_pill_html
from views.session import require_user_session

MEAL_ICONS: dict[str, str] = {
    "sarapan": "🌅",
    "siang": "☀️",
    "malam": "🌙",
}


def _parse_hhmm(hhmm: str | None, fallback: time) -> time:
    if not hhmm:
        return fallback
    try:
        h, m = hhmm.split(":")
        return time(int(h), int(m))
    except Exception:
        return fallback


@st.dialog("Konfirmasi Isi Ulang Jadwal")
def _confirm_overwrite_generate(session_factory, user: dict, week_start: date) -> None:
    require_user_session(user["id"])
    st.write("Jadwal minggu ini sudah memiliki beberapa slot terisi. Timpa semua slot dengan rekomendasi baru?")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Batal", use_container_width=True):
            st.rerun()
    with col2:
        if st.button("Ya, Isi Ulang", type="primary", use_container_width=True):
            _run_auto_generate(session_factory, user, week_start, overwrite=True)
            st.rerun()


@st.dialog("Konfirmasi Reset Jadwal Minggu Ini")
def _confirm_clear_week(session_factory, user_id: int, week_start: date) -> None:
    require_user_session(user_id)
    st.warning(
        f"Seluruh slot pada minggu **{format_rentang_minggu_id(week_start)}** akan dikosongkan. "
        "Jadwal minggu lain tidak terpengaruh."
    )
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Batal", use_container_width=True):
            st.rerun()
    with col2:
        if st.button("Ya, Reset Minggu Ini", type="primary", use_container_width=True):
            with session_factory() as session:
                plan_repo.clear_week_plan(session, user_id, week_start)
            st.toast("Jadwal minggu ini berhasil direset")
            st.rerun()


@st.dialog("Konfirmasi Hapus Slot")
def _confirm_delete_slot(session_factory, user_id: int, week_start: date, day_idx: int, slot_type: str) -> None:
    require_user_session(user_id)
    st.write(f"Hapus menu **{MEAL_LABELS_ID[slot_type]}** pada hari **{DAY_NAMES_ID[day_idx]}**?")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Batal", use_container_width=True):
            st.rerun()
    with col2:
        if st.button("Ya, Hapus", type="primary", use_container_width=True):
            with session_factory() as session:
                plan_repo.delete_meal_slot(session, user_id, week_start, day_idx, slot_type)
            st.toast("Slot berhasil dihapus")
            st.rerun()


def _run_auto_generate(session_factory, user: dict, week_start: date, *, overwrite: bool) -> None:
    with session_factory() as session:
        kandidat = catalog_repo.list_candidates_by_meal_times(session, list(MEAL_SLOTS))
        existing_days = plan_repo.get_weekly_plan_data(
            session, user["id"], week_start, daily_budget=user["daily_budget"]
        )
        existing_map = {}
        menu_cache = {}
        for d in existing_days:
            day_slots = {}
            for w in MEAL_SLOTS:
                s = d["slots"].get(w)
                if s:
                    mid = s.get("menu_item_id")
                    if mid not in menu_cache:
                        menu_cache[mid] = catalog_repo.get_menu_by_id(session, mid) if mid else None
                    if menu_cache[mid] is not None:
                        day_slots[w] = replace(menu_cache[mid], name=s["name"], price_max=s["est_cost"], kcal=s["kcal"])
                    else:
                        day_slots[w] = MenuItem(
                            id=-s["slot_id"], vendor_id=0, name=s["name"], jenis="lainnya",
                            price_min=s["est_cost"], price_max=s["est_cost"], kcal=s["kcal"],
                            is_vegetarian=False, is_spicy=False, meal_sarapan=w == "sarapan",
                            meal_siang=w == "siang", meal_malam=w == "malam", photo=None,
                            price_updated_at="",
                        )
            if day_slots:
                existing_map[d["day_of_week"]] = day_slots

        results = buat_jadwal_mingguan(
            kandidat,
            user["daily_budget"],
            existing_plan=existing_map,
            overwrite=overwrite,
        )
        kurang_map = plan_repo.apply_generated_week(
            session, user["id"], week_start, results, overwrite=overwrite
        )
    if kurang_map:
        st.toast("Jadwal diperbarui, sebagian hari melebihi budget harian")
    else:
        st.toast("Jadwal mingguan berhasil disusun otomatis")


def _today_slot_status(slot_type: str, cur_hhmm: str, meal_time_str: str | None) -> tuple[str, str]:
    low, high = MEAL_TIME_BOUNDS[slot_type]
    start_s = meal_time_str or f"{low.hour:02d}:{low.minute:02d}"
    end_s = f"{high.hour:02d}:{high.minute:02d}"
    if cur_hhmm > end_s:
        return "Sudah lewat", "#F3F6F6"
    if start_s <= cur_hhmm <= end_s:
        return "Sekarang", "#E7F3F8"
    return f"Nanti ({start_s.replace(':', '.')})", "#ECFDF5"


def _render_summary_card(summary: dict, user: dict, avg_cost: int, avg_kcal: int) -> None:
    status = summary["status"]
    if status == "aman":
        bar_color = "var(--mma-safe)"
        status_text = f"Aman · sisa {format_rupiah(summary['remaining'])}"
        pill_bg, pill_fg = "#ECFDF5", "#15803D"
    elif status == "hati-hati":
        bar_color = "var(--mma-warning)"
        status_text = f"Hati-hati · sisa {format_rupiah(summary['remaining'])}"
        pill_bg, pill_fg = "#FFF2E6", "#C2410C"
    else:
        bar_color = "var(--mma-danger)"
        status_text = f"Melebihi budget · lebih {format_rupiah(abs(summary['remaining']))}"
        pill_bg, pill_fg = "#FEF2F2", "#B91C1C"

    pct_width = min(100, max(0, int(summary["percent"])))
    budget_note = (
        f"Budget kustom 7 hari"
        if user["weekly_budget"] is not None
        else f"Budget 7 hari ({format_rupiah(user['daily_budget'])} per hari)"
    )

    st.markdown(
        f"""
        <div class="mma-summary-card">
          <div class="mma-summary-budget">
            <div class="mma-summary-head">
              <span>{html.escape(budget_note)}</span>
            <span style="color:{bar_color};">{summary['percent']}%</span>
            </div>
            <div class="mma-summary-total">
              <strong>{html.escape(format_rupiah(summary['weekly_total']))}</strong>
              <span>dari {html.escape(format_rupiah(summary['weekly_budget']))}</span>
            </div>
            <div class="mma-progress-track" role="img" aria-label="Terpakai {pct_width}% dari budget 7 hari">
              <div class="mma-progress-bar" style="width:{pct_width}%;background:{bar_color};"></div>
            </div>
            <div>
              <span class="mma-pill" style="background:{pill_bg};color:{pill_fg};">
                {html.escape(status_text)}
              </span>
            </div>
          </div>
          <div class="mma-summary-stats">
            <div class="mma-summary-stat">
              <small>Rata-rata biaya</small>
              <strong>{html.escape(format_rupiah(avg_cost))} / hari</strong>
            </div>
            <div class="mma-summary-stat">
              <small>Rata-rata kalori</small>
              <strong>{avg_kcal} kkal / hari</strong>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_schedule_board(
    days: list[dict],
    week_start: date,
    is_current_week: bool,
    today_idx: int,
    daily_budget: int,
) -> None:
    st.markdown(
        """
        <div class="mma-board-head">
          <div>
            <h2 style="margin:0;font-size:22px;font-weight:800;color:var(--mma-ink);">Jadwal makan 7 hari</h2>
            <p style="margin:2px 0 0 0;font-size:13.5px;color:var(--mma-muted);">
              Ringkasan Senin sampai Minggu. Gunakan panel ubah slot di bawah untuk mengganti menu atau jam makan.
            </p>
          </div>
          <div class="mma-board-legend">
            <span class="mma-legend-item">
              <span class="mma-legend-dot" style="background:var(--mma-safe);"></span>
              <span>Aman (&lt; 80% budget)</span>
            </span>
            <span class="mma-legend-item">
              <span class="mma-legend-dot" style="background:var(--mma-warning);"></span>
              <span>Hati-hati (&ge; 80%)</span>
            </span>
            <span class="mma-legend-item">
              <span class="mma-legend-dot" style="background:var(--mma-danger);"></span>
              <span>Melebihi budget</span>
            </span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Kolom label (kiri)
    row_labels_html = [
        '<div class="mma-day-col">'
        '<div class="mma-day-head" style="background:var(--mma-soft);">'
        '<span class="mma-day-name">Waktu</span>'
        '<span class="mma-day-date">Rentang WIB</span>'
        "</div>"
    ]
    for waktu in MEAL_SLOTS:
        low, high = MEAL_TIME_BOUNDS[waktu]
        win_txt = f"{low.hour:02d}.{low.minute:02d} – {high.hour:02d}.{high.minute:02d}"
        row_labels_html.append(
            f'<div class="mma-row-label">'
            f"<strong>{MEAL_ICONS[waktu]} {html.escape(MEAL_LABELS_ID[waktu])}</strong>"
            f"<small>{html.escape(win_txt)}</small>"
            f"</div>"
        )
    row_labels_html.append(
        f'<div class="mma-row-label is-total">'
        f"<strong>Total harian</strong>"
        f"<small>maks. {html.escape(format_rupiah(daily_budget))}</small>"
        f"</div></div>"
    )

    # 7 Kolom Hari (Senin - Minggu)
    day_cols_html: list[str] = []
    mobile_cards_html: list[str] = []

    for idx, d in enumerate(days):
        tgl_singkat = format_tanggal_id(tanggal_hari_dalam_minggu(week_start, idx), singkat=True)
        is_today = is_current_week and idx == today_idx
        col_cls = "mma-day-col is-today" if is_today else "mma-day-col"
        today_pill = '<span class="mma-today-pill">HARI INI</span>' if is_today else ""

        cells: list[str] = [
            f'<div class="{col_cls}">'
            f'<div class="mma-day-head">'
            f'<span class="mma-day-name">{html.escape(d["day_name"])}</span>'
            f'<span class="mma-day-date">{html.escape(tgl_singkat)}</span>'
            f"{today_pill}"
            f"</div>"
        ]

        mob_rows: list[str] = []
        for waktu in MEAL_SLOTS:
            slot = d["slots"].get(waktu)
            if slot:
                jam_txt = slot["meal_time"].replace(":", ".")
                kcal_txt = f"{slot['kcal']} kkal" if slot["kcal"] is not None else "Kalori belum dicatat"
                cells.append(
                    f'<div class="mma-slot-cell">'
                    f'<span class="mma-slot-time">{html.escape(jam_txt)}</span>'
                    f'<div class="mma-slot-title">{html.escape(slot["name"])}</div>'
                    f'<div class="mma-slot-meta"><strong>{html.escape(format_rupiah(slot["est_cost"]))}</strong> · {html.escape(kcal_txt)}</div>'
                    f"</div>"
                )
                mob_rows.append(
                    f'<div class="mma-mob-row">'
                    f"<span><strong>{html.escape(MEAL_LABELS_ID[waktu])}</strong> ({html.escape(jam_txt)}): {html.escape(slot['name'])}</span>"
                    f"<strong>{html.escape(format_rupiah(slot['est_cost']))}</strong>"
                    f"</div>"
                )
            else:
                cells.append('<div class="mma-slot-cell is-empty">Kosong</div>')
                mob_rows.append(
                    f'<div class="mma-mob-row" style="color:var(--mma-muted);">'
                    f"<span>{html.escape(MEAL_LABELS_ID[waktu])}: Kosong</span>"
                    f"<span>-</span>"
                    f"</div>"
                )

        pill_html = render_status_pill_html(d["status"])
        cells.append(
            f'<div class="mma-total-cell">'
            f'<strong>{html.escape(format_rupiah(d["total_price_max"]))}</strong>'
            f'<small>{d["total_kcal"]} kkal</small>'
            f"{pill_html}"
            f"</div></div>"
        )
        day_cols_html.append("".join(cells))

        mob_cls = "mma-mob-day is-today" if is_today else "mma-mob-day"
        mobile_cards_html.append(
            f'<div class="{mob_cls}">'
            f'<div class="mma-mob-day-head">'
            f'<div><strong>{html.escape(d["day_name"])}, {html.escape(tgl_singkat)}</strong> {today_pill}</div>'
            f"<div>{pill_html}</div>"
            f"</div>"
            f'{"".join(mob_rows)}'
            f'<div style="display:flex;justify-content:space-between;margin-top:6px;padding-top:6px;border-top:1px solid rgba(31,41,55,0.08);font-size:12.5px;">'
            f"<span>Total harian ({d['total_kcal']} kkal)</span>"
            f'<strong>{html.escape(format_rupiah(d["total_price_max"]))}</strong>'
            f"</div></div>"
        )

    desktop_board = f'<div class="mma-board-scroll"><div class="mma-board-grid">{"".join(row_labels_html)}{"".join(day_cols_html)}</div></div>'
    mobile_board = f'<div class="mma-board-mobile">{"".join(mobile_cards_html)}</div>'
    st.markdown(desktop_board + mobile_board, unsafe_allow_html=True)
    st.caption("Harga memakai batas atas rentang harga, perkiraan kalori bukan saran gizi medis.")


def render_jadwal_page(session_factory, user: dict) -> None:
    """Halaman utama jadwal makan 7 hari dengan papan mingguan lengkap, jam makan WIB, dan panduan."""
    today_wib = hari_ini_jakarta()
    cur_hhmm, _ = jakarta_now()
    minggu_ini = senin_minggu_ini(today_wib)
    minggu_depan = senin_minggu_depan(today_wib)

    if "selected_week_start" not in st.session_state:
        st.session_state["selected_week_start"] = minggu_ini

    week_start: date = st.session_state["selected_week_start"]
    is_current_week = week_start == minggu_ini
    today_idx = today_wib.weekday()

    with session_factory() as session:
        days = plan_repo.get_weekly_plan_data(
            session,
            user["id"],
            week_start,
            daily_budget=user["daily_budget"],
        )
        catalog_menus, _ = catalog_repo.query_menus(session, limit=200)

    has_any_slot = any(
        d["slots"].get(w) is not None for d in days for w in MEAL_SLOTS
    )
    weekly_total = sum(d["total_price_max"] for d in days)
    summary = ringkasan_mingguan(weekly_total, user["daily_budget"])
    if user["weekly_budget"] is not None:
        custom_stat = status_budget(user["weekly_budget"], weekly_total)
        summary = {
            "weekly_total": weekly_total,
            "weekly_budget": user["weekly_budget"],
            "remaining": custom_stat["remaining"],
            "percent": custom_stat["percent"],
            "status": custom_stat["status"],
        }

    filled_days = [d for d in days if any(d["slots"].get(w) for w in MEAL_SLOTS)]
    avg_cost = round(sum(d["total_price_max"] for d in filled_days) / len(filled_days)) if filled_days else 0
    avg_kcal = round(sum(d["total_kcal"] for d in filled_days) / len(filled_days)) if filled_days else 0

    if week_start == minggu_ini:
        chip_prefix = "Minggu ini"
    elif week_start == minggu_depan:
        chip_prefix = "Minggu depan"
    else:
        chip_prefix = "Minggu pilihan"

    # Header dan kontrol memakai lebar penuh; ringkasan budget berada di atas papan jadwal.
    st.markdown(
        f'<span class="mma-date-chip">{html.escape(chip_prefix)} · {html.escape(format_rentang_minggu_id(week_start))}</span>',
        unsafe_allow_html=True,
    )
    st.title("Mau makan apa minggu ini?")
    st.write(
        "Jadwal 7 hari yang sudah disesuaikan dengan budget dan kalorimu (zona waktu WIB). "
        "Ikuti urutannya: uang aman, makan jadi teratur."
    )

    col_w1, col_w2, col_w3 = st.columns([1, 1, 1.15])
    with col_w1:
        if st.button(
            f"Minggu Ini ({format_tanggal_id(minggu_ini, singkat=True)})",
            type="primary" if week_start == minggu_ini else "secondary",
            use_container_width=True,
        ):
            st.session_state["selected_week_start"] = minggu_ini
            st.rerun()
    with col_w2:
        if st.button(
            f"Minggu Depan ({format_tanggal_id(minggu_depan, singkat=True)})",
            type="primary" if week_start == minggu_depan else "secondary",
            use_container_width=True,
        ):
            st.session_state["selected_week_start"] = minggu_depan
            st.rerun()
    with col_w3:
        picked_date = st.date_input(
            "Pilih minggu lain",
            value=week_start,
            label_visibility="collapsed",
        )
        picked_monday = senin_minggu_ini(picked_date)
        if picked_monday != week_start:
            st.session_state["selected_week_start"] = picked_monday
            st.rerun()

    col_a1, col_a2, col_a3 = st.columns(3)
    with col_a1:
        if st.button("Isi Otomatis", type="primary", use_container_width=True):
            if has_any_slot:
                _confirm_overwrite_generate(session_factory, user, week_start)
            else:
                _run_auto_generate(session_factory, user, week_start, overwrite=False)
                st.rerun()
    with col_a2:
        if st.button("Salin ke WhatsApp", use_container_width=True):
            st.session_state["show_wa_box"] = not st.session_state.get("show_wa_box", False)
    with col_a3:
        if st.button("Reset Minggu Ini", use_container_width=True, disabled=not has_any_slot):
            _confirm_clear_week(session_factory, user["id"], week_start)

    _render_summary_card(summary, user, avg_cost, avg_kcal)

    if st.session_state.get("show_wa_box"):
        wa_text = build_whatsapp_schedule_text(days, summary, week_start=week_start)
        st.code(wa_text, language=None)
        st.caption("Salin teks di atas dan tempel langsung ke WhatsApp.")

    if not has_any_slot:
        st.info(
            f"Jadwal {chip_prefix.lower()} ({format_rentang_minggu_id(week_start)}) masih kosong. "
            "Klik **Isi Otomatis** di atas atau isi slot secara manual lewat panel pengisian di bawah papan."
        )

    # Papan Jadwal 7 Hari Penuh (tampilan seperti sebelumnya + diperbagus & responsif)
    _render_schedule_board(days, week_start, is_current_week, today_idx, user["daily_budget"])

    # Panel Interaktif Ubah / Isi Slot & Salin ke Hari Lain
    default_edit_day = today_idx if is_current_week else 0
    with st.expander("Isi, Ubah, Hapus Slot, atau Salin Jadwal ke Hari Lain", expanded=not has_any_slot):
        sel_col1, sel_col2 = st.columns(2)
        with sel_col1:
            chosen_day = st.selectbox(
                "Pilih hari",
                options=list(range(7)),
                index=default_edit_day,
                format_func=lambda i: (
                    f"{DAY_NAMES_ID[i]}, {format_tanggal_id(tanggal_hari_dalam_minggu(week_start, i), singkat=True)}"
                    + (" (Hari Ini)" if (is_current_week and i == today_idx) else "")
                ),
                key=f"edit_day_{week_start}",
            )
        with sel_col2:
            chosen_slot = st.selectbox(
                "Pilih waktu makan",
                options=list(MEAL_SLOTS),
                format_func=lambda w: MEAL_LABELS_ID[w],
                key=f"edit_slot_{week_start}",
            )

        day_obj = days[chosen_day]
        existing_slot = day_obj["slots"].get(chosen_slot)
        menu_by_time = {w: [m for m in catalog_menus if w in m.meal_times] for w in MEAL_SLOTS}
        catalog_opts = menu_by_time[chosen_slot]
        option_labels = ["Tulis menu kustom sendiri"] + [
            f"{m.name} ({format_rupiah(m.price_max)}, {m.kcal or '?'} kkal)"
            for m in catalog_opts
        ]

        default_cat_idx = 0
        if existing_slot and existing_slot.get("menu_item_id"):
            for c_i, m in enumerate(catalog_opts, start=1):
                if m.id == existing_slot["menu_item_id"]:
                    default_cat_idx = c_i
                    break

        src_choice = st.selectbox(
            "Ambil dari katalog atau tulis sendiri",
            options=list(range(len(option_labels))),
            index=default_cat_idx,
            format_func=lambda i: option_labels[i],
            key=f"src_menu_{week_start}_{chosen_day}_{chosen_slot}",
        )

        selected_cat = catalog_opts[src_choice - 1] if src_choice > 0 else None
        init_name = selected_cat.name if selected_cat else (existing_slot["name"] if existing_slot else "")
        init_cost = selected_cat.price_max if selected_cat else (existing_slot["est_cost"] if existing_slot else 15000)
        init_kcal = selected_cat.kcal if selected_cat else (existing_slot["kcal"] if existing_slot else 400)
        init_time = _parse_hhmm(
            existing_slot["meal_time"] if existing_slot else None,
            MEAL_TIME_DEFAULTS[chosen_slot],
        )
        init_note = existing_slot.get("note", "") if existing_slot else ""

        with st.form(f"form_slot_{week_start}_{chosen_day}_{chosen_slot}"):
            f_name = st.text_input("Nama menu (paling banyak 60 karakter)", value=init_name[:60], max_chars=60)
            c1, c2, c3 = st.columns(3)
            with c1:
                f_cost = st.number_input("Estimasi biaya (Rp)", min_value=0, max_value=10_000_000, value=int(init_cost), step=1000)
            with c2:
                f_time = st.time_input("Jam makan", value=init_time)
            with c3:
                f_kcal = st.number_input("Perkiraan kalori (kkal)", min_value=0, max_value=5000, value=int(init_kcal or 0), step=50)
            f_note = st.text_input("Catatan (opsional, paling banyak 300 karakter)", value=init_note, max_chars=300)
            save_slot = st.form_submit_button("Simpan Slot", type="primary")

        if save_slot:
            try:
                with session_factory() as session:
                    plan_repo.upsert_meal_slot(
                        session,
                        user["id"],
                        week_start,
                        chosen_day,
                        chosen_slot,
                        meal_time=f_time,
                        menu_name=f_name,
                        est_cost=int(f_cost),
                        kcal=int(f_kcal) if f_kcal > 0 else None,
                        note=f_note,
                        menu_item_id=selected_cat.id if (selected_cat and f_name.strip() == selected_cat.name[:60].strip()) else None,
                    )
                st.toast("Slot jadwal berhasil disimpan")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))

        if existing_slot:
            if st.button(
                f"Hapus Slot {MEAL_LABELS_ID[chosen_slot]} ({DAY_NAMES_ID[chosen_day]})",
                key=f"del_{week_start}_{chosen_day}_{chosen_slot}",
            ):
                _confirm_delete_slot(session_factory, user["id"], week_start, chosen_day, chosen_slot)

        if any(day_obj["slots"].values()):
            st.divider()
            st.markdown(f"**Salin Jadwal {DAY_NAMES_ID[chosen_day]} ke Hari Lain**")
            other_days = [i for i in range(7) if i != chosen_day]
            targets = st.multiselect(
                "Pilih hari tujuan",
                options=other_days,
                format_func=lambda i: DAY_NAMES_ID[i],
                key=f"copy_targets_{week_start}_{chosen_day}",
            )
            overwrite_copy = st.checkbox(
                "Timpa slot yang sudah terisi di hari tujuan",
                value=False,
                key=f"copy_over_{week_start}_{chosen_day}",
            )
            if st.button("Salin Jadwal Hari Ini", key=f"btn_copy_{week_start}_{chosen_day}"):
                if not targets:
                    st.warning("Pilih minimal satu hari tujuan.")
                else:
                    try:
                        with session_factory() as session:
                            copied = plan_repo.copy_day_slots(
                                session,
                                user["id"],
                                week_start,
                                chosen_day,
                                targets,
                                overwrite=overwrite_copy,
                            )
                        st.toast(f"Berhasil menyalin {copied} slot")
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))

    st.divider()

    # Baris bawah: Hari Ini + Panduan Pola Makan
    col_today, col_guide = st.columns(2)
    with col_today:
        st.subheader(f"Hari Ini · {DAY_NAMES_ID[today_idx]}, {format_tanggal_id(today_wib)}")
        with session_factory() as session:
            cur_week_days = (
                days
                if is_current_week
                else plan_repo.get_weekly_plan_data(
                    session, user["id"], minggu_ini, daily_budget=user["daily_budget"]
                )
            )
        today_data = cur_week_days[today_idx]
        for waktu in MEAL_SLOTS:
            slot = today_data["slots"].get(waktu)
            status_lbl, bg_col = _today_slot_status(waktu, cur_hhmm, slot["meal_time"] if slot else None)
            title = slot["name"] if slot else "Slot kosong"
            cost_txt = format_rupiah(slot["est_cost"]) if slot else "-"
            st.markdown(
                f'<div class="mma-card" style="background:{bg_col};">'
                f'<div style="display:flex;justify-content:space-between;align-items:center;">'
                f'<strong>{MEAL_ICONS[waktu]} {html.escape(MEAL_LABELS_ID[waktu])}</strong>'
                f'<span class="mma-pill" style="background:var(--mma-surface);color:var(--mma-ink);">{html.escape(status_lbl)}</span>'
                f"</div>"
                f'<div style="font-weight:700;margin-top:4px;">{html.escape(title)}</div>'
                f"<small>{html.escape(cost_txt)}</small></div>",
                unsafe_allow_html=True,
            )

    with col_guide:
        st.subheader("Panduan Pola Makan")
        panduan = buat_panduan(days)
        if not panduan:
            st.info("Isi jadwal dengan menu yang memiliki data kalori untuk melihat panduan pola makan.")
        else:
            for item in panduan:
                st.markdown(
                    f'<div class="mma-card">'
                    f'<strong>{html.escape(item["judul"])}</strong>'
                    f'<p style="margin:4px 0 0 0;font-size:14px;">{html.escape(item["isi"])}</p>'
                    f"</div>",
                    unsafe_allow_html=True,
                )
        st.caption("Perkiraan kalori bukan saran gizi medis. Harga memakai batas atas rentang harga.")
