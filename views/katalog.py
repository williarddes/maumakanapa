"""Halaman Katalog 44 Menu UI/Depok, Pengacak Menu, Keranjang, Favorit, dan Laporan Harga."""

from __future__ import annotations

import html

import streamlit as st

from core.budget import hitung_total_keranjang, status_budget
from core.guidance import format_rupiah
from core.hours import calc_price_age_days, format_price_age_label, jakarta_now
from core.randomizer import acak_menu, hitung_kombinasi_termurah, kombinasi_kenyang
from core.schedule_dates import hari_ini_jakarta, senin_minggu_ini
from db.repositories import cart_repo, catalog_repo, plan_repo
from views.session import require_user_session


@st.dialog("Detail Warung dan Daftar Menu")
def _show_vendor_dialog(session_factory, user_id: int, vendor_id: int) -> None:
    require_user_session(user_id)
    with session_factory() as session:
        res = catalog_repo.get_vendor_with_menus(session, vendor_id)
    if res is None:
        st.error("Warung tidak ditemukan.")
        return
    vendor, menus = res
    hours = f"{vendor.open_time} - {vendor.close_time}" if (vendor.open_time and vendor.close_time) else "Jam buka belum dicatat"
    st.markdown(f"### {vendor.name}")
    st.caption(f"Area {vendor.area_name} · {vendor.location_note} · Jam operasional: {hours}")
    for m in menus:
        c1, c2 = st.columns([3, 1])
        with c1:
            st.write(f"**{m.name}** — {format_rupiah(m.price_max)} ({m.kcal or '?'} kkal)")
        with c2:
            if st.button("Tambah", key=f"v_add_{vendor_id}_{m.id}", use_container_width=True):
                with session_factory() as session:
                    cart_repo.add_or_increment_cart(session, user_id, m.id, 1)
                st.toast(f"{m.name} ditambahkan ke keranjang")
                st.rerun()


@st.dialog("Lapor Perubahan Harga")
def _show_price_report_dialog(session_factory, user_id: int, menu_id: int, menu_name: str) -> None:
    require_user_session(user_id)
    st.write(f"Laporkan harga terbaru untuk **{menu_name}**")
    with st.form(f"form_report_{menu_id}"):
        note = st.text_area(
            "Catatan perubahan harga (wajib diisi, paling banyak 300 karakter)",
            max_chars=300,
            placeholder="Misal: Harga sekarang naik jadi Rp18.000 per porsi",
        )
        ok = st.form_submit_button("Kirim Laporan", type="primary")
    if ok:
        try:
            with session_factory() as session:
                cart_repo.create_price_report(session, user_id, menu_id, note)
            st.toast("Terima kasih, laporan harga sudah dicatat")
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))


def render_katalog_page(session_factory, user: dict) -> None:
    """Halaman pencarian, filter, pengacak menu, detail menu/warung, dan keranjang/favorit."""
    st.title("Katalog Menu UI & Kos Depok")
    st.caption("44 menu ilustratif dari 15 kantin/warung di 11 area sekitar UI dan Depok.")

    cur_hhmm, today_wib = jakarta_now()

    with session_factory() as session:
        areas = catalog_repo.list_areas(session)
        cart_entries = cart_repo.get_cart_entries(session, user["id"])
        wishlist_items = cart_repo.get_wishlist_items(session, user["id"])
        wishlist_ids = {m.id for m in wishlist_items}

    spent, cart_kcal, cart_qty = hitung_total_keranjang(cart_entries)
    remaining = max(0, user["daily_budget"] - spent)

    tab_katalog, tab_acak, tab_keranjang = st.tabs([
        "Cari & Filter Menu",
        "Pengacak Menu",
        f"Keranjang ({cart_qty}) & Favorit ({len(wishlist_items)})",
    ])

    with tab_katalog:
        c_q, c_sort = st.columns([2.2, 1])
        with c_q:
            q = st.text_input("Cari nama menu atau warung", placeholder="Contoh: ayam geprek, fasilkom, warteg")
        with c_sort:
            urut = st.selectbox(
                "Urutkan",
                options=["nama", "harga", "kkal"],
                format_func=lambda x: {"nama": "Nama A-Z", "harga": "Harga termurah", "kkal": "Kalori terendah"}[x],
            )

        f1, f2, f3, f4 = st.columns(4)
        with f1:
            buka_sekarang = st.checkbox("Buka sekarang (WIB)")
        with f2:
            vegetarian = st.checkbox("Vegetarian")
        with f3:
            pedas = st.checkbox("Pedas")
        with f4:
            favorit_only = st.checkbox("Hanya Favorit")

        with st.expander("Filter Lanjutan (Area, Waktu, Jenis, Batas Harga/Kalori)"):
            a1, a2, a3 = st.columns(3)
            with a1:
                area_opts = [""] + [a.slug for a in areas]
                area_names = {a.slug: a.name for a in areas}
                area_sel = st.selectbox(
                    "Area",
                    options=area_opts,
                    format_func=lambda s: "Semua area" if not s else area_names.get(s, s),
                )
            with a2:
                waktu_sel = st.selectbox(
                    "Waktu makan",
                    options=["", "sarapan", "siang", "malam"],
                    format_func=lambda w: {"": "Semua waktu", "sarapan": "Sarapan", "siang": "Siang", "malam": "Malam"}[w],
                )
            with a3:
                jenis_sel = st.selectbox(
                    "Jenis hidangan",
                    options=["", "nasi", "ayam", "mie", "sup", "minuman", "jajanan", "cafe", "lainnya"],
                    format_func=lambda j: "Semua jenis" if not j else j.capitalize(),
                )
            b1, b2 = st.columns(2)
            with b1:
                harga_batas = st.number_input("Harga paling tinggi (Rp, 0 = tanpa batas)", min_value=0, max_value=500_000, value=0, step=5000)
            with b2:
                kkal_batas = st.number_input("Kalori paling tinggi (kkal, 0 = tanpa batas)", min_value=0, max_value=3000, value=0, step=100)

        filters: dict = {}
        if q.strip():
            filters["q"] = q.strip()
        if buka_sekarang:
            filters["open_now_hhmm"] = cur_hhmm
        if vegetarian:
            filters["vegetarian"] = True
        if pedas:
            filters["pedas"] = True
        if favorit_only:
            filters["wishlist_user_id"] = user["id"]
        if area_sel:
            filters["area"] = area_sel
        if waktu_sel:
            filters["waktu"] = waktu_sel
        if jenis_sel:
            filters["jenis"] = jenis_sel
        if harga_batas > 0:
            filters["harga_maks"] = int(harga_batas)
        if kkal_batas > 0:
            filters["kkal_maks"] = int(kkal_batas)

        with session_factory() as session:
            items, total = catalog_repo.query_menus(session, filters, urut=urut, page=1, limit=50)

        st.caption(f"Menampilkan {len(items)} dari {total} menu.")
        if not items:
            st.warning("Tidak ada menu yang cocok dengan filter tersebut.")
        else:
            cols = st.columns(2)
            for idx, item in enumerate(items):
                with cols[idx % 2]:
                    age_days = calc_price_age_days(item.price_updated_at, today=today_wib)
                    age_label = format_price_age_label(age_days)
                    kcal_text = f"{item.kcal} kkal" if item.kcal is not None else "Kalori belum dicatat"
                    badges = []
                    if item.is_vegetarian:
                        badges.append("Vegetarian")
                    if item.is_spicy:
                        badges.append("Pedas")
                    badges.append(item.jenis.capitalize())

                    st.markdown(
                        f'<div class="mma-card">'
                        f'<div style="font-size:16px;font-weight:700;">{html.escape(item.name)}</div>'
                        f'<div style="font-size:13px;color:var(--mma-muted);">{html.escape(item.vendor_name)} · {html.escape(item.area_name)}</div>'
                        f'<div style="font-weight:700;color:var(--mma-primary);margin-top:4px;">'
                        f"{html.escape(format_rupiah(item.price_min))} - {html.escape(format_rupiah(item.price_max))}</div>"
                        f'<div style="font-size:12px;color:var(--mma-muted);">{html.escape(kcal_text)} · {html.escape(age_label)} · {" · ".join(badges)}</div>'
                        f"</div>",
                        unsafe_allow_html=True,
                    )
                    b_cart, b_fav = st.columns(2)
                    with b_cart:
                        if st.button("+ Keranjang", key=f"add_c_{item.id}", use_container_width=True):
                            with session_factory() as session:
                                cart_repo.add_or_increment_cart(session, user["id"], item.id, 1)
                            st.toast(f"{item.name} masuk keranjang")
                            st.rerun()
                    with b_fav:
                        in_w = item.id in wishlist_ids
                        if st.button("Hapus Fav" if in_w else "Favorit", key=f"fav_{item.id}", use_container_width=True):
                            with session_factory() as session:
                                if in_w:
                                    cart_repo.remove_wishlist(session, user["id"], item.id)
                                else:
                                    cart_repo.add_wishlist(session, user["id"], item.id)
                            st.rerun()
                    b_vendor, b_rep = st.columns(2)
                    with b_vendor:
                        if st.button("Warung", key=f"vnd_{item.id}", use_container_width=True):
                            _show_vendor_dialog(session_factory, user["id"], item.vendor_id)
                    with b_rep:
                        if st.button("Lapor Harga", key=f"rep_{item.id}", use_container_width=True):
                            _show_price_report_dialog(session_factory, user["id"], item.id, item.name)

    with tab_acak:
        st.subheader("Acak Menu Sesuai Sisa Budget")
        remaining_kcal = max(0, user["target_kcal"] - cart_kcal)
        st.caption(f"Sisa budget harianmu (dikurangi keranjang): **{format_rupiah(remaining)}** · Sisa target kalori: **{remaining_kcal} kkal**")

        rc1, rc2, rc3 = st.columns(3)
        with rc1:
            r_area = st.selectbox(
                "Lokasi pengacak",
                options=[""] + [a.slug for a in areas],
                format_func=lambda s: "Semua lokasi (UI & Depok)" if not s else next((a.name for a in areas if a.slug == s), s),
                key="rand_area",
            )
        with rc2:
            r_jenis = st.selectbox(
                "Jenis makanan",
                options=["", "nasi", "ayam", "mie", "sup", "minuman", "jajanan", "cafe", "lainnya"],
                format_func=lambda j: "Semua jenis" if not j else j.capitalize(),
                key="rand_jenis",
            )
        with rc3:
            r_mode = st.radio(
                "Mode pengacak",
                options=["acak", "kenyang"],
                format_func=lambda m: "Acak" if m == "acak" else "Paling Mengenyangkan",
                horizontal=True,
            )
        r_meals = st.multiselect(
            "Waktu makan yang dipilih",
            options=["sarapan", "siang", "malam"],
            default=["sarapan", "siang", "malam"],
            format_func=lambda m: {"sarapan": "Sarapan", "siang": "Makan Siang", "malam": "Makan Malam"}[m],
        )

        result_context = (
            user["id"], user["daily_budget"], user["target_kcal"], today_wib,
            tuple((entry.menu.id, entry.qty) for entry in cart_entries),
            r_area, r_jenis, r_mode, tuple(r_meals),
        )
        if st.session_state.get("rand_context") != result_context:
            st.session_state.pop("rand_picked", None)
        st.session_state["rand_context"] = result_context

        if st.button("Acak Aja!", type="primary"):
            if not r_meals:
                st.error("Pilih minimal satu waktu makan.")
            else:
                r_filters = {}
                if r_area:
                    r_filters["area"] = r_area
                if r_jenis:
                    r_filters["jenis"] = r_jenis
                with session_factory() as session:
                    kandidat = catalog_repo.list_candidates_by_meal_times(session, r_meals, r_filters)
                cheapest = hitung_kombinasi_termurah(kandidat)
                if cheapest is None:
                    st.warning("Tidak ada kombinasi menu yang cocok dengan filter tersebut.")
                    st.session_state.pop("rand_picked", None)
                elif r_mode == "kenyang":
                    picked = kombinasi_kenyang(kandidat, remaining, remaining_kcal, unit=100)
                    if picked is None:
                        st.warning(
                            f"Belum ditemukan kombinasi dalam batas sisa budget {format_rupiah(remaining)} "
                            f"dan sisa target {remaining_kcal} kkal. Kombinasi termurah mulai {format_rupiah(cheapest)}."
                        )
                        st.session_state.pop("rand_picked", None)
                    else:
                        st.session_state["rand_picked"] = picked
                else:
                    picked = acak_menu(kandidat, remaining)
                    if picked is None:
                        st.warning(
                            f"Budget tidak cukup. Kombinasi termurah {format_rupiah(cheapest)}, "
                            f"kurang {format_rupiah(max(0, cheapest - remaining))}."
                        )
                        st.session_state.pop("rand_picked", None)
                    else:
                        st.session_state["rand_picked"] = picked

        picked_res = st.session_state.get("rand_picked")
        if picked_res:
            cols_r = st.columns(len(picked_res))
            total_r = 0
            kcal_r = 0
            for idx_r, (w, m) in enumerate(picked_res.items()):
                total_r += m.price_max
                kcal_r += m.kcal or 0
                with cols_r[idx_r]:
                    st.markdown(
                        f'<div class="mma-card">'
                        f'<small><strong>{w.capitalize()}</strong></small>'
                        f'<div style="font-weight:700;margin:4px 0;">{html.escape(m.name)}</div>'
                        f'<div style="font-size:13px;">{html.escape(m.vendor_name)} · {html.escape(m.area_name)}</div>'
                        f'<div style="color:var(--mma-primary);font-weight:700;">{format_rupiah(m.price_max)} · {m.kcal or "?"} kkal</div>'
                        f"</div>",
                        unsafe_allow_html=True,
                    )
            st.write(f"**Total usulan:** {format_rupiah(total_r)} ({kcal_r} kkal)")
            col_b1, col_b2 = st.columns(2)
            with col_b1:
                if st.button("Masukkan Semua ke Keranjang", use_container_width=True):
                    try:
                        with session_factory() as session:
                            cart_repo.add_cart_items(
                                session, user["id"], [m.id for m in picked_res.values()],
                                budget=user["daily_budget"],
                            )
                        st.session_state.pop("rand_picked", None)
                        st.toast("Usulan dimasukkan ke keranjang")
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))
            with col_b2:
                if st.button("Simpan ke Jadwal Hari Ini", use_container_width=True):
                    today_wib = hari_ini_jakarta()
                    w_ini = senin_minggu_ini(today_wib)
                    try:
                        with session_factory() as session:
                            plan_repo.save_day_suggestions(session, user["id"], w_ini, today_wib.weekday(), picked_res)
                        st.session_state.pop("rand_picked", None)
                        st.toast("Usulan disimpan ke jadwal hari ini")
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))

    with tab_keranjang:
        c_left, c_right = st.columns(2)
        with c_left:
            st.subheader("Keranjang")
            stat = status_budget(user["daily_budget"], spent)
            st.write(f"Total: **{format_rupiah(spent)}** ({cart_kcal} kkal) · Sisa budget harian: **{format_rupiah(stat['remaining'])}** ({stat['status']})")
            st.progress(min(1.0, max(0.0, stat["percent"] / 100.0)))

            if not cart_entries:
                st.info("Keranjang masih kosong.")
            else:
                for entry in cart_entries:
                    m = entry.menu
                    r1, r2, r3, r4 = st.columns([3, 1, 1, 1])
                    r1.write(f"**{m.name}** ({format_rupiah(m.price_max)} × {entry.qty})")
                    with r2:
                        if st.button("-", key=f"dec_{m.id}", use_container_width=True):
                            with session_factory() as session:
                                if entry.qty <= 1:
                                    cart_repo.remove_cart_item(session, user["id"], m.id)
                                else:
                                    cart_repo.set_cart_qty(session, user["id"], m.id, entry.qty - 1)
                            st.rerun()
                    with r3:
                        if st.button("+", key=f"inc_{m.id}", disabled=entry.qty >= 20, use_container_width=True):
                            with session_factory() as session:
                                cart_repo.set_cart_qty(session, user["id"], m.id, entry.qty + 1)
                            st.rerun()
                    with r4:
                        if st.button("Hapus", key=f"rem_{m.id}", use_container_width=True):
                            with session_factory() as session:
                                cart_repo.remove_cart_item(session, user["id"], m.id)
                            st.rerun()

                if st.button("Kosongkan Keranjang"):
                    with session_factory() as session:
                        cart_repo.clear_cart(session, user["id"])
                    st.toast("Keranjang dikosongkan")
                    st.rerun()

                st.subheader("Tautan Pesan GoFood & GrabFood")
                with session_factory() as session:
                    links = cart_repo.get_checkout_links_for_cart(session, user["id"])
                for lnk in links:
                    st.write(f"**{lnk['vendor_name']}** ({lnk['area_name']})")
                    g1, g2 = st.columns(2)
                    with g1:
                        st.link_button("Cari di GoFood", lnk["gofood_url"], use_container_width=True)
                    with g2:
                        if st.button("Catat Klik GoFood", key=f"lgf_{lnk['vendor_id']}"):
                            with session_factory() as session:
                                cart_repo.record_checkout_click(session, user["id"], lnk["vendor_id"], "gofood")
                            st.toast("Klik GoFood dicatat")
                    with g2:
                        st.link_button("Cari di GrabFood", lnk["grabfood_url"], use_container_width=True)

        with c_right:
            st.subheader("Favorit")
            if not wishlist_items:
                st.info("Belum ada menu yang disimpan ke favorit.")
            else:
                for item in wishlist_items:
                    f_a, f_b, f_c = st.columns([3, 1.3, 1])
                    f_a.write(f"**{item.name}** · {format_rupiah(item.price_max)}")
                    with f_b:
                        if st.button("+ Keranjang", key=f"wadd_{item.id}", use_container_width=True):
                            with session_factory() as session:
                                cart_repo.add_or_increment_cart(session, user["id"], item.id, 1)
                            st.toast("Ditambahkan ke keranjang")
                            st.rerun()
                    with f_c:
                        if st.button("Hapus", key=f"wdel_{item.id}", use_container_width=True):
                            with session_factory() as session:
                                cart_repo.remove_wishlist(session, user["id"], item.id)
                            st.rerun()
