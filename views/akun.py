"""Halaman Autentikasi (Daftar/Masuk) dan Pengaturan Akun pengguna."""

from __future__ import annotations

import base64
from pathlib import Path

import streamlit as st

from core.budget import hitung_total_keranjang, status_budget
from core.guidance import format_rupiah
from core.schedule_dates import senin_minggu_ini
from core.validation import MAX_COST, MAX_IMPORT_BYTES, MAX_PASSWORD_LEN
from db.repositories import cart_repo, plan_repo, user_repo
from views.components import render_avatar_html
from views.session import clear_user_session, require_user_session, start_user_session


def render_auth_gate(session_factory) -> None:
    """Tampilkan form Masuk dan Daftar sebelum mengakses aplikasi."""
    assets = Path(__file__).resolve().parent.parent / "assets"
    st.markdown("<style>" + (assets / "auth.css").read_text(encoding="utf-8") + "</style>", unsafe_allow_html=True)
    hungry = base64.b64encode((assets / "maskot-lapar.png").read_bytes()).decode("ascii")
    sad = base64.b64encode((assets / "maskot-sedih.png").read_bytes()).decode("ascii")

    with st.container(key="auth_shell"):
        with st.container(key="auth_brand"):
            st.title("Mau Makan Apa?")
            st.caption("Teman makan anak kampus.")
        with st.container(key="auth_layout"):
            col_intro, col_form = st.columns([1.05, 1], gap="large", vertical_alignment="top")
            with col_intro:
                st.markdown(
                    f"""
                    <section class="mma-auth-intro" aria-label="Rencanakan makan sesuai uang saku">
                      <div class="mma-auth-copy">
                        <p class="mma-auth-eyebrow">Mulai dari rencana kecil.</p>
                        <h2>Makan teratur.<br><span class="mma-auth-accent">Dompet tetap aman.</span></h2>
                        <p class="mma-auth-description">Susun jadwal makan, cari menu sekitar UI, dan jaga uang sakumu.</p>
                      </div>
                      <div class="mma-auth-scene">
                        <img class="mma-auth-mascot is-hungry" src="data:image/png;base64,{hungry}"
                             alt="Maskot burung hantu biru membayangkan sepiring nasi dan telur" width="330" height="330">
                        <img class="mma-auth-mascot is-sad" src="data:image/png;base64,{sad}"
                             alt="Maskot burung hantu biru menunggu kamu mencoba lagi" width="330" height="330">
                      </div>
                      <p class="mma-auth-note">Biar sibuk kuliah, makan jangan lupa.</p>
                    </section>
                    """,
                    unsafe_allow_html=True,
                )
            with col_form, st.container(key="auth_form"):
                st.subheader("Selamat datang!")
                st.caption("Rencana makan yang rapi dimulai dari sini.")
                tab_masuk, tab_daftar = st.tabs(["Masuk", "Daftar Akun Baru"])

                with tab_masuk:
                    with st.form("form_masuk"):
                        username = st.text_input("Username", placeholder="Username kamu", max_chars=30)
                        password = st.text_input("Password", type="password", placeholder="Minimal 8 karakter", max_chars=MAX_PASSWORD_LEN)
                        submitted = st.form_submit_button("Masuk", type="primary", use_container_width=True)
                    if submitted:
                        with session_factory() as session:
                            user = user_repo.authenticate_user(session, username=username, password=password)
                        if user is None:
                            st.error("Tidak dapat masuk. Periksa username/password atau coba lagi setelah 15 menit jika sudah gagal 5 kali.")
                        else:
                            start_user_session(user["id"])
                            st.toast(f"Selamat datang kembali, {user['display_name']}!")
                            st.rerun()

                with tab_daftar:
                    with st.form("form_daftar"):
                        new_user = st.text_input("Username (unik, 3-30 karakter)", placeholder="contoh: razan_fasilkom", max_chars=30)
                        new_display = st.text_input("Nama tampilan", placeholder="contoh: Razan Adli", max_chars=50)
                        new_pw = st.text_input("Password (minimal 8 karakter)", type="password", max_chars=MAX_PASSWORD_LEN)
                        new_pw2 = st.text_input("Ulangi password", type="password", max_chars=MAX_PASSWORD_LEN)
                        init_daily = st.number_input("Budget harian awal (Rp)", min_value=0, max_value=10_000_000, value=50_000, step=5000)
                        submitted_reg = st.form_submit_button("Daftar Sekarang", type="primary", use_container_width=True)

                    if submitted_reg:
                        if new_pw != new_pw2:
                            st.error("Konfirmasi password tidak cocok.")
                        else:
                            try:
                                with session_factory() as session:
                                    created = user_repo.register_user(
                                        session,
                                        username=new_user,
                                        password=new_pw,
                                        display_name=new_display or new_user,
                                        daily_budget=int(init_daily),
                                    )
                                start_user_session(created["id"])
                                st.toast("Akun berhasil dibuat!")
                                st.rerun()
                            except ValueError as exc:
                                st.error(str(exc))

                st.markdown(
                    '<p class="mma-auth-form-note">Jadwal, budget, dan menu favoritmu tersimpan di akunmu.</p>',
                    unsafe_allow_html=True,
                )


@st.dialog("Konfirmasi Reset Data Akun")
def _confirm_reset_account(session_factory, user_id: int) -> None:
    require_user_session(user_id)
    st.warning("Semua jadwal makan mingguan, keranjang, favorit, dan riwayat akun Anda akan dihapus permanen.")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Batal", use_container_width=True):
            st.rerun()
    with col2:
        if st.button("Ya, Reset Semua", type="primary", use_container_width=True):
            with session_factory() as session:
                user_repo.reset_user_data(session, user_id)
            start_user_session(user_id)
            st.toast("Seluruh data akun berhasil direset")
            st.rerun()


def render_akun_page(session_factory, user: dict) -> None:
    """Halaman profil, foto profil, preferensi budget/kalori, riwayat tautan pesan, dan impor jadwal."""
    st.title("Akun dan Preferensi")
    st.caption(f"Masuk sebagai **{user['display_name']}** (`@{user['username']}`)")

    st.subheader("Foto profil")
    col_av_prev, col_av_form = st.columns([0.9, 2.1])
    with col_av_prev:
        avatar_html = render_avatar_html(user["username"], user.get("avatar_bytes"), size_px=72)
        status_av = "Foto tersimpan permanen di akun Anda." if user.get("avatar_bytes") else "Menggunakan inisial username."
        st.markdown(
            f'<div style="display:flex;align-items:center;gap:14px;">{avatar_html}'
            f'<div style="font-size:13px;color:var(--mma-muted);">{status_av}</div></div>',
            unsafe_allow_html=True,
        )
    with col_av_form:
        uploaded = st.file_uploader(
            "Pilih foto",
            type=["png", "jpg", "jpeg", "webp"],
            key=f"avatar_uploader_{user['id']}",
            max_upload_size=2,
            help="Maksimal 2 MB. Foto akan di-crop persegi dari tengah ke ukuran 256x256.",
        )
        col_btn_save, col_btn_del = st.columns(2)
        with col_btn_save:
            if st.button("Simpan foto", type="primary", use_container_width=True):
                if uploaded is None:
                    st.error("Pilih file foto terlebih dahulu sebelum menyimpan.")
                else:
                    try:
                        with session_factory() as session:
                            user_repo.update_user_avatar(session, user["id"], uploaded.getvalue())
                        st.toast("Foto profil berhasil disimpan")
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))
        with col_btn_del:
            if st.button(
                "Hapus foto",
                use_container_width=True,
                disabled=user.get("avatar_bytes") is None,
            ):
                with session_factory() as session:
                    user_repo.update_user_avatar(session, user["id"], None)
                st.toast("Foto profil dihapus")
                st.rerun()

    st.divider()

    col_prefs, col_stats = st.columns([1.2, 1])

    with col_prefs:
        st.subheader("Preferensi Budget dan Kalori")
        with st.form("form_preferensi_akun"):
            display_name = st.text_input("Nama tampilan", value=user["display_name"], max_chars=50)
            daily_budget = st.number_input(
                "Budget harian (Rp)",
                min_value=0,
                max_value=10_000_000,
                value=int(user["daily_budget"]),
                step=1000,
            )
            weekly_val = user["weekly_budget"] if user["weekly_budget"] is not None else min(MAX_COST, int(user["daily_budget"]) * 7)
            use_custom_weekly = st.checkbox(
                "Atur batas budget mingguan terpisah (di luar 7 × budget harian)",
                value=(user["weekly_budget"] is not None),
            )
            weekly_budget_input = st.number_input(
                "Budget mingguan khusus (Rp)",
                min_value=0,
                max_value=10_000_000,
                value=int(weekly_val),
                step=5000,
            )
            target_kcal = st.number_input(
                "Target kalori harian (kkal)",
                min_value=500,
                max_value=6000,
                value=int(user["target_kcal"]),
                step=100,
            )
            st.caption("Perkiraan kalori hanya sebagai acuan mode Kenyang, bukan saran gizi medis.")
            save_btn = st.form_submit_button("Simpan Preferensi", type="primary")

        if save_btn:
            try:
                with session_factory() as session:
                    user_repo.update_user_preferences(
                        session,
                        user["id"],
                        display_name=display_name,
                        daily_budget=int(daily_budget),
                        weekly_budget=int(weekly_budget_input) if use_custom_weekly else None,
                        target_kcal=int(target_kcal),
                    )
                st.toast("Preferensi akun berhasil disimpan")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))

    with col_stats:
        st.subheader("Status Keranjang & Sesi")
        with session_factory() as session:
            entries = cart_repo.get_cart_entries(session, user["id"])
            logs = cart_repo.list_checkout_logs(session, user["id"])
        spent, total_kcal, total_qty = hitung_total_keranjang(entries)
        stat = status_budget(user["daily_budget"], spent)
        st.metric("Item di keranjang", f"{total_qty} item", f"{total_kcal} kkal", delta_color="off", delta_arrow="off")
        warna_status = {"aman": "green", "hati-hati": "orange", "over": "red"}
        st.metric("Total keranjang", format_rupiah(spent), f"Status: {stat['status']}",
                  delta_color=warna_status[stat["status"]], delta_arrow="off")

        st.divider()
        col_out, col_rst = st.columns(2)
        with col_out:
            if st.button("Keluar", use_container_width=True):
                clear_user_session()
                st.toast("Anda telah keluar dari akun")
                st.rerun()
        with col_rst:
            if st.button("Reset Data Akun", use_container_width=True):
                _confirm_reset_account(session_factory, user["id"])

    st.subheader("Riwayat Tautan Pesan (GoFood / GrabFood)")
    if not logs:
        st.info("Belum ada tautan pesan yang dibuka pada akun ini.")
    else:
        for log in logs:
            st.markdown(
                f"- **{log['platform'].upper()}** · {log['vendor_name']} ({log['area_name']}) — `{log['clicked_at']}`"
            )

    with st.expander("Impor Jadwal Lama (JSON)"):
        st.caption("Jika Anda memiliki ekspor JSON dari versi sebelumnya, tempel di sini untuk dimasukkan ke minggu berjalan.")
        raw_json = st.text_area("Tempel JSON jadwal", height=120, max_chars=MAX_IMPORT_BYTES)
        if st.button("Impor ke Minggu Ini"):
            if not raw_json.strip():
                st.error("Tempel data JSON terlebih dahulu.")
            else:
                try:
                    with session_factory() as session:
                        count = plan_repo.import_legacy_schedule_json(
                            session,
                            user["id"],
                            senin_minggu_ini(),
                            raw_json,
                        )
                    st.toast(f"Berhasil mengimpor {count} slot jadwal")
                    st.rerun()
                except ValueError as exc:
                    st.error(f"Gagal mengimpor JSON: {exc}")
