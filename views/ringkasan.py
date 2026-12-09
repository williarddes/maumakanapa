"""Halaman Ringkasan Biaya Mingguan dan Perbandingan Antar Minggu."""

from __future__ import annotations

import streamlit as st

from core.budget import ringkasan_mingguan, status_budget
from core.guidance import format_rupiah
from core.schedule_dates import format_rentang_minggu_id, hari_ini_jakarta, senin_minggu_ini
from db.repositories import plan_repo


def render_ringkasan_page(session_factory, user: dict) -> None:
    """Tampilkan rincian biaya per hari, per minggu, dan daftar minggu tersimpan."""
    st.title("Ringkasan Biaya Makan")
    st.caption("Pantau pengeluaran makan mingguan terhadap budget harian dan mingguan Anda.")

    today_wib = hari_ini_jakarta()
    default_week = st.session_state.get("selected_week_start", senin_minggu_ini(today_wib))

    with session_factory() as session:
        saved_weeks = plan_repo.list_user_weeks(session, user["id"])
        if default_week not in saved_weeks:
            all_weeks = sorted({*saved_weeks, default_week})
        else:
            all_weeks = saved_weeks

        selected_week = st.selectbox(
            "Pilih minggu yang ingin ditinjau",
            options=all_weeks,
            index=all_weeks.index(default_week),
            format_func=lambda w: format_rentang_minggu_id(w),
        )
        days = plan_repo.get_weekly_plan_data(
            session, user["id"], selected_week, daily_budget=user["daily_budget"]
        )

    weekly_total = sum(d["total_price_max"] for d in days)
    weekly_kcal = sum(d["total_kcal"] for d in days)

    if user["weekly_budget"] is not None:
        stat = status_budget(user["weekly_budget"], weekly_total)
        summary = {
            "weekly_total": weekly_total,
            "weekly_budget": user["weekly_budget"],
            "remaining": stat["remaining"],
            "percent": stat["percent"],
            "status": stat["status"],
        }
    else:
        summary = ringkasan_mingguan(weekly_total, user["daily_budget"])

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Biaya Mingguan", format_rupiah(summary["weekly_total"]))
    warna_status = {"aman": "green", "hati-hati": "orange", "over": "red"}
    c2.metric("Batas Budget Mingguan", format_rupiah(summary["weekly_budget"]),
              f"Status: {summary['status']}", delta_color=warna_status[summary["status"]], delta_arrow="off")
    c3.metric("Total Kalori Mingguan", f"{weekly_kcal} kkal")
    st.progress(min(1.0, max(0.0, summary["percent"] / 100.0)))

    st.subheader("Rincian Per Hari")
    table_rows = []
    for d in days:
        table_rows.append(
            {
                "Hari": d["day_name"],
                "Sarapan": d["slots"]["sarapan"]["name"] if d["slots"].get("sarapan") else "-",
                "Makan Siang": d["slots"]["siang"]["name"] if d["slots"].get("siang") else "-",
                "Makan Malam": d["slots"]["malam"]["name"] if d["slots"].get("malam") else "-",
                "Total Biaya": format_rupiah(d["total_price_max"]),
                "Total Kalori": f"{d['total_kcal']} kkal",
                "Status": d["status"] or "kosong",
            }
        )
    st.dataframe(table_rows, use_container_width=True, hide_index=True)

    if len(all_weeks) > 1:
        st.subheader("Perbandingan Antar Minggu")
        with session_factory() as session:
            for w in all_weeks:
                w_days = plan_repo.get_weekly_plan_data(
                    session, user["id"], w, daily_budget=user["daily_budget"]
                )
                w_tot = sum(x["total_price_max"] for x in w_days)
                st.write(f"- **{format_rentang_minggu_id(w)}**: {format_rupiah(w_tot)}")
