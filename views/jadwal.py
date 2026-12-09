"""Halaman Jadwal Makan Mingguan (sorotan utama, multi-minggu, jam makan WIB, panduan)."""

from __future__ import annotations

from datetime import date, time
import html

import streamlit as st

from core.budget import ringkasan_mingguan
from core.guidance import buat_panduan, format_rupiah
from core.hours import (
    MEAL_LABELS_ID,
    MEAL_TIME_BOUNDS,
    MEAL_TIME_DEFAULTS,
    jakarta_now,
)
from core.planner import MEAL_SLOTS, buat_jadwal_mingguan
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
                if s and s.get("menu_item_id"):
                    mid = s["menu_item_id"]
                    if mid not in menu_cache:
                        menu_cache[mid] = catalog_repo.get_menu_by_id(session, mid)
                    if menu_cache[mid] is not None:
                        day_slots[w] = menu_cache[mid]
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
        return "Sudah lewat", "#FDF4E7"
    if f"{low.hour:02d}:{low.minute:02d}" <= cur_hhmm <= end_s:
        return "Sekarang", "#FFF2E6"
    return f"Nanti ({start_s.replace(':', '.')})", "#ECFDF5"


def render_jadwal_page(session_factory, user: dict) -> None:
    """Halaman utama jadwal makan 7 hari dengan pemilihan minggu dan panduan pola makan."""
    today_wib = hari_ini_jakarta()
    cur_hhmm, _ = jakarta_now()
    minggu_ini = senin_minggu_ini(today_wib)
    minggu_depan = senin_minggu_depan(today_wib)

    if "selected_week_start" not in st.session_state:
        st.session_state["selected_week_start"] = minggu_ini

    st.title("Mau makan apa minggu ini?")
    st.caption(
        "Jadwal 7 hari disesuaikan dengan budget dan kalorimu (zona waktu WIB). "
        "Data tersimpan permanen per akun dan per minggu."
    )

    # Pilih minggu (Minggu Ini / Minggu Depan / Tanggal Bebas -> snap ke Senin)
    col_w1, col_w2, col_w3 = st.columns([1, 1, 1.4])
    with col_w1:
        if st.button(
            f"Minggu Ini ({format_tanggal_id(minggu_ini, singkat=True)})",
            type="primary" if st.session_state["selected_week_start"] == minggu_ini else "secondary",
            use_container_width=True,
        ):
            st.session_state["selected_week_start"] = minggu_ini
            st.rerun()
    with col_w2:
        if st.button(
            f"Minggu Depan ({format_tanggal_id(minggu_depan, singkat=True)})",
            type="primary" if st.session_state["selected_week_start"] == minggu_depan else "secondary",
            use_container_width=True,
        ):
            st.session_state["selected_week_start"] = minggu_depan
            st.rerun()
    with col_w3:
        picked_date = st.date_input(
            "Atau pilih tanggal minggu lain",
            value=st.session_state["selected_week_start"],
            label_visibility="collapsed",
        )
        picked_monday = senin_minggu_ini(picked_date)
        if picked_monday != st.session_state["selected_week_start"]:
            st.session_state["selected_week_start"] = picked_monday
            st.rerun()

    week_start: date = st.session_state["selected_week_start"]
    st.info(f"**Minggu terpilih:** {format_rentang_minggu_id(week_start)}")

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
        from core.budget import status_budget

        custom_stat = status_budget(user["weekly_budget"], weekly_total)
        summary = {
            "weekly_total": weekly_total,
            "weekly_budget": user["weekly_budget"],
            "remaining": custom_stat["remaining"],
            "percent": custom_stat["percent"],
            "status": custom_stat["status"],
        }

    # Baris aksi cepat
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

    if st.session_state.get("show_wa_box"):
        wa_text = build_whatsapp_schedule_text(days, summary, week_start=week_start)
        st.code(wa_text, language=None)
        st.caption("Salin teks di atas dan tempel langsung ke WhatsApp.")

    # Ringkasan minggu ini
    filled_days = [d for d in days if any(d["slots"].get(w) for w in MEAL_SLOTS)]
    avg_cost = round(sum(d["total_price_max"] for d in filled_days) / len(filled_days)) if filled_days else 0
    avg_kcal = round(sum(d["total_kcal"] for d in filled_days) / len(filled_days)) if filled_days else 0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total 7 Hari", format_rupiah(summary["weekly_total"]), f"dari {format_rupiah(summary['weekly_budget'])}")
    m2.metric("Sisa Budget Mingguan", format_rupiah(summary["remaining"]), f"Terpakai {summary['percent']}%")
    m3.metric("Rata-rata Biaya / Hari", format_rupiah(avg_cost))
    m4.metric("Rata-rata Kalori / Hari", f"{avg_kcal} kkal")
    st.progress(min(1.0, max(0.0, summary["percent"] / 100.0)))

    st.divider()

    # Tampilan Jadwal 7 Hari (Tab per hari + highlight Hari Ini)
    if not has_any_slot:
        st.info(
            f"Jadwal minggu {format_rentang_minggu_id(week_start)} masih kosong. "
            f"Klik **Isi Otomatis** atau pilih tab hari di bawah untuk mengisi slot secara manual."
        )

    is_current_week = week_start == minggu_ini
    today_idx = today_wib.weekday()
    tab_labels = []
    for idx, d in enumerate(days):
        tgl_singkat = format_tanggal_id(tanggal_hari_dalam_minggu(week_start, idx), singkat=True)
        marker = " (Hari Ini)" if (is_current_week and idx == today_idx) else ""
        tab_labels.append(f"{d['day_name']} {tgl_singkat}{marker}")

    tabs = st.tabs(tab_labels)
    menu_by_time = {
        w: [m for m in catalog_menus if w in m.meal_times]
        for w in MEAL_SLOTS
    }

    for idx, tab in enumerate(tabs):
        with tab:
            d = days[idx]
            tgl_penuh = format_tanggal_id(tanggal_hari_dalam_minggu(week_start, idx))
            is_today = is_current_week and idx == today_idx
            pill_html = render_status_pill_html(d["status"])
            today_tag = ' <span class="mma-today-pill">HARI INI</span>' if is_today else ""

            st.markdown(
                f"### {html.escape(d['day_name'])}, {html.escape(tgl_penuh)}{today_tag} {pill_html}",
                unsafe_allow_html=True,
            )
            st.caption(
                f"Total hari: **{format_rupiah(d['total_price_max'])}** · "
                f"**{d['total_kcal']} kkal** (Batas harian: {format_rupiah(user['daily_budget'])})"
            )

            # Tampilkan 3 slot waktu makan pada hari ini
            cols_slot = st.columns(3)
            for s_idx, waktu in enumerate(MEAL_SLOTS):
                slot = d["slots"].get(waktu)
                with cols_slot[s_idx]:
                    low, high = MEAL_TIME_BOUNDS[waktu]
                    window_lbl = f"{low.hour:02d}.{low.minute:02d}–{high.hour:02d}.{high.minute:02d}"
                    card_cls = "mma-card mma-card-today" if is_today else "mma-card"
                    if slot:
                        kcal_lbl = f"{slot['kcal']} kkal" if slot["kcal"] is not None else "Kalori belum dicatat"
                        note_html = f"<br/><small>{html.escape(slot['note'])}</small>" if slot.get("note") else ""
                        st.markdown(
                            f'<div class="{card_cls}">'
                            f'<small><strong>{html.escape(MEAL_LABELS_ID[waktu])}</strong> · Jam {html.escape(slot["meal_time"].replace(":", "."))}</small>'
                            f'<div style="font-size:15px;font-weight:700;margin:4px 0;">{html.escape(slot["name"])}</div>'
                            f'<div>{html.escape(format_rupiah(slot["est_cost"]))} · {html.escape(kcal_lbl)}</div>'
                            f"{note_html}</div>",
                            unsafe_allow_html=True,
                        )
                        if st.button("Hapus Slot", key=f"del_{week_start}_{idx}_{waktu}", use_container_width=True):
                            _confirm_delete_slot(session_factory, user["id"], week_start, idx, waktu)
                    else:
                        st.markdown(
                            f'<div class="{card_cls}">'
                            f'<small><strong>{html.escape(MEAL_LABELS_ID[waktu])}</strong> · ({window_lbl})</small>'
                            f'<div style="color:#4B5563;margin:8px 0;">Slot masih kosong</div>'
                            f"</div>",
                            unsafe_allow_html=True,
                        )

            # Form ubah/isi slot dengan validasi jam makan & urutan 3 jam
            with st.expander(f"Isi atau Ubah Slot ({d['day_name']})", expanded=not any(d["slots"].values())):
                chosen_slot = st.selectbox(
                    "Pilih waktu makan",
                    options=list(MEAL_SLOTS),
                    format_func=lambda w: MEAL_LABELS_ID[w],
                    key=f"sel_slot_{week_start}_{idx}",
                )
                existing_slot = d["slots"].get(chosen_slot)
                catalog_opts = menu_by_time[chosen_slot]
                option_labels = ["Tulis menu kustom sendiri"] + [
                    f"{m.name} ({format_rupiah(m.price_max)}, {m.kcal or '?'} kkal)"
                    for m in catalog_opts
                ]

                default_idx = 0
                if existing_slot and existing_slot.get("menu_item_id"):
                    for c_i, m in enumerate(catalog_opts, start=1):
                        if m.id == existing_slot["menu_item_id"]:
                            default_idx = c_i
                            break

                src_choice = st.selectbox(
                    "Ambil dari katalog atau tulis sendiri",
                    options=list(range(len(option_labels))),
                    index=default_idx,
                    format_func=lambda i: option_labels[i],
                    key=f"src_menu_{week_start}_{idx}_{chosen_slot}",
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

                with st.form(f"form_slot_{week_start}_{idx}_{chosen_slot}"):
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
                                idx,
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

            # Fitur salin hari ini ke hari lain
            if any(d["slots"].values()):
                with st.expander(f"Salin Jadwal {d['day_name']} ke Hari Lain"):
                    other_days = [i for i in range(7) if i != idx]
                    targets = st.multiselect(
                        "Pilih hari tujuan",
                        options=other_days,
                        format_func=lambda i: DAY_NAMES_ID[i],
                        key=f"copy_targets_{week_start}_{idx}",
                    )
                    overwrite_copy = st.checkbox(
                        "Timpa slot yang sudah terisi di hari tujuan",
                        value=False,
                        key=f"copy_over_{week_start}_{idx}",
                    )
                    if st.button("Salin Jadwal Hari Ini", key=f"btn_copy_{week_start}_{idx}"):
                        if not targets:
                            st.warning("Pilih minimal satu hari tujuan.")
                        else:
                            try:
                                with session_factory() as session:
                                    copied = plan_repo.copy_day_slots(
                                        session,
                                        user["id"],
                                        week_start,
                                        idx,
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
                f'<strong>{html.escape(MEAL_LABELS_ID[waktu])}</strong>'
                f'<span class="mma-pill" style="background:#FFFFFF;color:#1F2937;">{html.escape(status_lbl)}</span>'
                f"</div>"
                f'<div style="font-weight:600;margin-top:4px;">{html.escape(title)}</div>'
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
