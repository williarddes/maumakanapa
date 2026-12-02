"""
Mau Makan Apa? - Perencana jadwal makan harian mahasiswa
Jalankan dari folder proyek dengan:  streamlit run dump/app.py
"""

import random
import base64
from pathlib import Path
import streamlit as st

# ============================================================
# 1. PENGATURAN HALAMAN (harus jadi perintah Streamlit pertama)
# ============================================================
st.set_page_config(page_title="Mau Makan Apa?", page_icon="🍜", layout="wide")

# Warna utama (sesuai palet)
LATAR, BIRU, HIJAU, MERAH = "#F8FAFC", "#2563EB", "#16A34A", "#DC2626"

# ============================================================
# 2. "DATABASE" SEDERHANA (list of dictionaries)
#    Ganti dengan data warung asli di sekitar kampus kamu!
# ============================================================
WAKTU_MAKAN = ["Sarapan", "Makan Siang", "Makan Malam"]
IKON = {"Sarapan": "🌅", "Makan Siang": "☀️", "Makan Malam": "🌙"}

# Data dari Daftar_40_Menu_Sekitar_Fasilkom_UI.xlsx (2 Desember 2026).
# Harga belum dikonfirmasi ulang; harga Sejiwa berasal dari buku menu 2024.
# Kalori berupa rentang estimasi porsi umum, bukan informasi gizi resmi.
# Waktu "Semua" berarti boleh menjadi rekomendasi untuk tiga waktu makan.
# Jam buka dan ketersediaan sarapan/makan malam belum diverifikasi.
# Kategori belum ditentukan; filter sementara hanya memakai "Semua".
# S1: https://id.scribd.com/document/1049773997/WKI-Daftar-Kantin-Dan-Kopma-Di-Universitas-Indonesia
# S2: https://trem.ui.ac.id/wp-content/uploads/2025/04/BUKU-MENU-KANTIN-FPSI-UI-2024.pdf
MENU = [
    {"waktu": "Semua", "nama": "Bakso halus", "harga": 16000,
     "warung": "Bakso Bu’e, Kantin Fasilkom lama", "kategori": "Belum tersedia", "kalori": "300–450 kkal",
     "tahun_harga": "Tidak tercantum", "sumber_harga": "S1", "catatan_porsi": "Porsi umum; berat dan resep belum diukur."},
    {"waktu": "Semua", "nama": "Bakso urat", "harga": 16000,
     "warung": "Bakso Bu’e, Kantin Fasilkom lama", "kategori": "Belum tersedia", "kalori": "350–500 kkal",
     "tahun_harga": "Tidak tercantum", "sumber_harga": "S1", "catatan_porsi": "Porsi umum; berat dan resep belum diukur."},
    {"waktu": "Semua", "nama": "Mie ayam", "harga": 14000,
     "warung": "Massagi, Kansas FIB", "kategori": "Belum tersedia", "kalori": "400–550 kkal",
     "tahun_harga": "Tidak tercantum", "sumber_harga": "S1", "catatan_porsi": "Porsi umum; berat dan resep belum diukur."},
    {"waktu": "Semua", "nama": "Mie ayam bakso", "harga": 16000,
     "warung": "Massagi, Kansas FIB", "kategori": "Belum tersedia", "kalori": "500–650 kkal",
     "tahun_harga": "Tidak tercantum", "sumber_harga": "S1", "catatan_porsi": "Porsi umum; berat dan resep belum diukur."},
    {"waktu": "Semua", "nama": "Bakso urat", "harga": 15000,
     "warung": "Bakso Pak Kumis, Kansas FIB", "kategori": "Belum tersedia", "kalori": "350–500 kkal",
     "tahun_harga": "Tidak tercantum", "sumber_harga": "S1", "catatan_porsi": "Porsi umum; berat dan resep belum diukur."},
    {"waktu": "Semua", "nama": "Bakso telur", "harga": 16000,
     "warung": "Bakso Pak Kumis, Kansas FIB", "kategori": "Belum tersedia", "kalori": "400–550 kkal",
     "tahun_harga": "Tidak tercantum", "sumber_harga": "S1", "catatan_porsi": "Porsi umum; berat dan resep belum diukur."},
    {"waktu": "Semua", "nama": "Mie yamin", "harga": 16000,
     "warung": "Mie Ayam Metal, Kantek", "kategori": "Belum tersedia", "kalori": "450–600 kkal",
     "tahun_harga": "Tidak tercantum", "sumber_harga": "S1", "catatan_porsi": "Porsi umum; berat dan resep belum diukur."},
    {"waktu": "Semua", "nama": "Mie yamin ++", "harga": 18000,
     "warung": "Mie Ayam Metal, Kantek", "kategori": "Belum tersedia", "kalori": "550–750 kkal",
     "tahun_harga": "Tidak tercantum", "sumber_harga": "S1", "catatan_porsi": "Porsi umum; berat dan resep belum diukur."},
    {"waktu": "Semua", "nama": "Nasi + ayam goreng + sayur + sambal", "harga": 15000,
     "warung": "Raso Bundo, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "550–700 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi mencakup nasi matang sekitar 200 g, lauk, sayur, dan sambal."},
    {"waktu": "Semua", "nama": "Nasi + gulai ayam + sayur + sambal", "harga": 15000,
     "warung": "Raso Bundo, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "550–750 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi mencakup nasi matang sekitar 200 g, lauk, sayur, dan sambal."},
    {"waktu": "Semua", "nama": "Nasi + telur dadar + sayur + sambal", "harga": 12000,
     "warung": "Raso Bundo, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "450–650 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi mencakup nasi matang sekitar 200 g, lauk, sayur, dan sambal."},
    {"waktu": "Semua", "nama": "Nasi + rendang + sayur + sambal", "harga": 18000,
     "warung": "Raso Bundo, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "500–700 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi mencakup nasi matang sekitar 200 g, lauk, sayur, dan sambal."},
    {"waktu": "Semua", "nama": "Mie ayam original", "harga": 17000,
     "warung": "TJ Noodles, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "400–550 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Porsi umum; berat dan resep belum diukur."},
    {"waktu": "Semua", "nama": "Nasi goreng biasa", "harga": 15000,
     "warung": "TJ Noodles, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "500–700 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Porsi umum; berat dan resep belum diukur."},
    {"waktu": "Semua", "nama": "Nasi goreng spesial", "harga": 18000,
     "warung": "TJ Noodles, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "650–850 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Porsi umum; berat dan resep belum diukur."},
    {"waktu": "Semua", "nama": "Soto Betawi ayam", "harga": 15000,
     "warung": "Soto Mukhlis, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "250–400 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi tanpa nasi; nasi termasuk harga atau tidak perlu dikonfirmasi."},
    {"waktu": "Semua", "nama": "Soto Betawi daging", "harga": 18000,
     "warung": "Soto Mukhlis, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "300–450 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi tanpa nasi; nasi termasuk harga atau tidak perlu dikonfirmasi."},
    {"waktu": "Semua", "nama": "Soto Lamongan ayam", "harga": 15000,
     "warung": "Soto Mukhlis, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "200–350 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi tanpa nasi; nasi termasuk harga atau tidak perlu dikonfirmasi."},
    {"waktu": "Semua", "nama": "Baso aci original", "harga": 18000,
     "warung": "Raos Pisan, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "350–500 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Porsi umum; berat dan resep belum diukur."},
    {"waktu": "Semua", "nama": "Baso aci mix", "harga": 20000,
     "warung": "Raos Pisan, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "450–650 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Porsi umum; berat dan resep belum diukur."},
    {"waktu": "Semua", "nama": "Nasi + telur balado + sayur + sambal", "harga": 12000,
     "warung": "Raso Bundo, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "400–550 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi mencakup nasi matang sekitar 200 g, lauk, sayur, dan sambal."},
    {"waktu": "Semua", "nama": "Nasi + ikan kembung + sayur + sambal", "harga": 15000,
     "warung": "Raso Bundo, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "500–650 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi mencakup nasi matang sekitar 200 g, lauk, sayur, dan sambal."},
    {"waktu": "Semua", "nama": "Chicken cordon bleu", "harga": 23000,
     "warung": "Kanlam, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "400–600 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi lauk tanpa nasi; kelengkapan menu perlu dikonfirmasi."},
    {"waktu": "Semua", "nama": "Ayam fillet", "harga": 18000,
     "warung": "Kanlam, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "250–450 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi lauk tanpa nasi; kelengkapan menu perlu dikonfirmasi."},
    {"waktu": "Semua", "nama": "Ayam panggang", "harga": 20000,
     "warung": "Kanlam, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "200–350 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi lauk tanpa nasi; kelengkapan menu perlu dikonfirmasi."},
    {"waktu": "Semua", "nama": "Ayam Hainan", "harga": 22000,
     "warung": "Kanlam, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "200–350 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi lauk tanpa nasi; kelengkapan menu perlu dikonfirmasi."},
    {"waktu": "Semua", "nama": "Beef teriyaki paket komplit", "harga": 22000,
     "warung": "Kazuko Bento, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "550–750 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi mengasumsikan paket mencakup nasi; isi paket perlu dikonfirmasi."},
    {"waktu": "Semua", "nama": "Chicken teriyaki paket komplit", "harga": 20000,
     "warung": "Kazuko Bento, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "500–700 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi mengasumsikan paket mencakup nasi; isi paket perlu dikonfirmasi."},
    {"waktu": "Semua", "nama": "Paket egg roll", "harga": 16000,
     "warung": "Kazuko Bento, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "500–700 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi mengasumsikan paket mencakup nasi; isi paket perlu dikonfirmasi."},
    {"waktu": "Semua", "nama": "Paket shrimp roll", "harga": 16000,
     "warung": "Kazuko Bento, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "500–700 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi mengasumsikan paket mencakup nasi; isi paket perlu dikonfirmasi."},
    {"waktu": "Semua", "nama": "Paket ebi furai", "harga": 16000,
     "warung": "Kazuko Bento, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "500–700 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi mengasumsikan paket mencakup nasi; isi paket perlu dikonfirmasi."},
    {"waktu": "Semua", "nama": "Mie ayam topping katsu", "harga": 24000,
     "warung": "TJ Noodles, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "650–850 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Porsi umum; berat dan resep belum diukur."},
    {"waktu": "Semua", "nama": "Mie ayam mozzarella", "harga": 30000,
     "warung": "TJ Noodles, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "600–850 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Porsi umum; berat dan resep belum diukur."},
    {"waktu": "Semua", "nama": "Mie tek-tek goreng", "harga": 20000,
     "warung": "TJ Noodles, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "500–700 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Porsi umum; berat dan resep belum diukur."},
    {"waktu": "Semua", "nama": "Mie tek-tek spesial", "harga": 23000,
     "warung": "TJ Noodles, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "650–850 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Porsi umum; berat dan resep belum diukur."},
    {"waktu": "Semua", "nama": "Soto Lamongan daging", "harga": 18000,
     "warung": "Soto Mukhlis, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "250–400 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi tanpa nasi; nasi termasuk harga atau tidak perlu dikonfirmasi."},
    {"waktu": "Semua", "nama": "Sop ayam", "harga": 15000,
     "warung": "Soto Mukhlis, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "200–350 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi tanpa nasi; nasi termasuk harga atau tidak perlu dikonfirmasi."},
    {"waktu": "Semua", "nama": "Sop daging", "harga": 18000,
     "warung": "Soto Mukhlis, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "250–400 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi tanpa nasi; nasi termasuk harga atau tidak perlu dikonfirmasi."},
    {"waktu": "Semua", "nama": "Sop iga", "harga": 27000,
     "warung": "Soto Mukhlis, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "300–500 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi tanpa nasi; nasi termasuk harga atau tidak perlu dikonfirmasi."},
    {"waktu": "Semua", "nama": "Sop buntut", "harga": 30000,
     "warung": "Soto Mukhlis, Sejiwa Psikologi", "kategori": "Belum tersedia", "kalori": "350–550 kkal",
     "tahun_harga": "2024", "sumber_harga": "S2", "catatan_porsi": "Estimasi tanpa nasi; nasi termasuk harga atau tidak perlu dikonfirmasi."},
]

# Jarak garis lurus dalam meter dari Fasilkom UI gedung baru, bukan rute jalan kaki.
# Harga rata-rata, rating, dan menu andalan belum tersedia dalam spreadsheet.
WARUNG = [
    {"nama": "Bakso Bu’e, Kantin Fasilkom lama", "jarak_m": 670, "harga_rata": "Belum tersedia", "rating": "Belum tersedia", "andalan": "Belum tersedia"},
    {"nama": "Massagi, Kansas FIB", "jarak_m": 710, "harga_rata": "Belum tersedia", "rating": "Belum tersedia", "andalan": "Belum tersedia"},
    {"nama": "Bakso Pak Kumis, Kansas FIB", "jarak_m": 710, "harga_rata": "Belum tersedia", "rating": "Belum tersedia", "andalan": "Belum tersedia"},
    {"nama": "Mie Ayam Metal, Kantek", "jarak_m": 820, "harga_rata": "Belum tersedia", "rating": "Belum tersedia", "andalan": "Belum tersedia"},
    {"nama": "Raso Bundo, Sejiwa Psikologi", "jarak_m": 810, "harga_rata": "Belum tersedia", "rating": "Belum tersedia", "andalan": "Belum tersedia"},
    {"nama": "TJ Noodles, Sejiwa Psikologi", "jarak_m": 810, "harga_rata": "Belum tersedia", "rating": "Belum tersedia", "andalan": "Belum tersedia"},
    {"nama": "Soto Mukhlis, Sejiwa Psikologi", "jarak_m": 810, "harga_rata": "Belum tersedia", "rating": "Belum tersedia", "andalan": "Belum tersedia"},
    {"nama": "Raos Pisan, Sejiwa Psikologi", "jarak_m": 810, "harga_rata": "Belum tersedia", "rating": "Belum tersedia", "andalan": "Belum tersedia"},
    {"nama": "Kanlam, Sejiwa Psikologi", "jarak_m": 810, "harga_rata": "Belum tersedia", "rating": "Belum tersedia", "andalan": "Belum tersedia"},
    {"nama": "Kazuko Bento, Sejiwa Psikologi", "jarak_m": 810, "harga_rata": "Belum tersedia", "rating": "Belum tersedia", "andalan": "Belum tersedia"},
]


# ============================================================
# 3. FUNGSI LOGIKA PYTHON
# ============================================================
def rupiah(angka):
    """Ubah angka jadi format rupiah, contoh: 12000 -> 'Rp12.000'."""
    return "Rp" + f"{angka:,.0f}".replace(",", ".")


def pilih_menu(waktu, kategori):
    """Pilih satu menu acak untuk satu waktu makan, sesuai filter kategori."""
    kandidat = [m for m in MENU if m["waktu"] == waktu or m["waktu"] == "Semua"]
    if kategori != "Semua":
        kandidat = [m for m in kandidat if m["kategori"] == kategori]
    return random.choice(kandidat)


def buat_jadwal(kategori):
    """Bikin jadwal 3x makan: {'Sarapan': menu, 'Makan Siang': menu, ...}."""
    return {waktu: pilih_menu(waktu, kategori) for waktu in WAKTU_MAKAN}


def hitung_total(jadwal):
    """Jumlahkan harga dari semua menu di jadwal."""
    return sum(menu["harga"] for menu in jadwal.values())


def cari_jarak(nama_warung):
    """Cari jarak (meter) sebuah warung dari daftar WARUNG."""
    for w in WARUNG:
        if w["nama"] == nama_warung:
            return w["jarak_m"]
    return 0


def acak_ulang():
    """
    Dipanggil saat tombol ditekan (callback).
    Hanya mengganti jadwal di session_state, jadi input budget TIDAK ikut reset.
    """
    st.session_state.jadwal = buat_jadwal(st.session_state.kategori)


# ============================================================
# 4. TAMPILAN (CSS custom + fungsi penampil)
# ============================================================
def pasang_css(status_aman):
    """Baca CSS tampilan. Warna progress bar mengikuti status budget."""
    warna_status = HIJAU if status_aman else MERAH
    with open(Path(__file__).with_name("style.css"), encoding="utf-8") as file:
        css = file.read()
    st.markdown(
        f"<style>:root {{ --warna-status: {warna_status}; --biru: {BIRU}; --latar: {LATAR}; }}"
        + css + "</style>",
        unsafe_allow_html=True,
    )


def tampilkan_ringkasan(budget, total):
    """Bagian 'Status Dompet': 3 metrik, progress bar, dan notifikasi."""
    sisa = budget - total
    aman = sisa >= 0

    st.subheader("💰 Status Dompet", anchor="dompet")
    st.caption("Pantau rencana pengeluaran untuk tiga waktu makan hari ini.")
    kol1, kol2, kol3 = st.columns(3)
    kol1.metric("Total Budget", rupiah(budget))
    kol2.metric("Estimasi Pengeluaran", rupiah(total))
    # Delta diawali tanda minus -> Streamlit otomatis menampilkannya merah
    kol3.metric("Sisa Uang", rupiah(sisa), delta="Aman" if aman else "-Over budget")

    # Progress bar maksimal 100% walau pengeluaran melebihi budget
    st.progress(min(total / budget, 1.0))

    if aman:
        st.success(f"Budget aman! Kamu masih punya sisa {rupiah(sisa)} 🎉")
    else:
        st.error(f"Over budget {rupiah(-sisa)}. Coba acak ulang menu.")


def tampilkan_jadwal(jadwal):
    """Bagian jadwal makan: 3 kolom (Sarapan, Makan Siang, Makan Malam)."""
    st.subheader("🍽️ Jadwal Makan Hari Ini", anchor="jadwal")
    st.caption("Tiga waktu makan, satu rencana. Acak ulang untuk pilihan menu lainnya.")
    kolom = st.columns(3)
    for kol, waktu in zip(kolom, WAKTU_MAKAN):
        menu = jadwal[waktu]
        kol.markdown(
            f'<div class="kartu kartu-jadwal">'
            f'<div class="kartu-waktu">{IKON[waktu]} {waktu}</div>'
            f'<div class="kartu-menu">{menu["nama"]}</div>'
            f'<div class="kartu-harga">{rupiah(menu["harga"])}</div>'
            f'<div class="kartu-info">📍 {menu["warung"]} • {cari_jarak(menu["warung"])} m garis lurus dari Fasilkom gedung baru</div>'
            f"</div>",
            unsafe_allow_html=True,
        )
    st.button("🎲 Acak Ulang Menu", on_click=acak_ulang, type="secondary")


def tampilkan_warung():
    """Bagian rekomendasi warung: bisa diurutkan, tampil sebagai kartu atau tabel."""
    st.subheader("📍 Warung Sekitar Kampus", anchor="warung")
    st.caption("Temukan tempat makan di sekitar Fasilkom UI.")
    urutan = st.selectbox(
        "Urutkan berdasarkan",
        ["Jarak terdekat"],  # Harga rata-rata dan rating belum tersedia.
    )
    # Tiap pilihan = (nama kolom pengurut, apakah dibalik)
    kunci = {
        "Harga termurah": ("harga_rata", False),
        "Jarak terdekat": ("jarak_m", False),
        "Rating tertinggi": ("rating", True),
    }[urutan]
    daftar = sorted(WARUNG, key=lambda w: w[kunci[0]], reverse=kunci[1])

    tab_kartu, tab_tabel = st.tabs(["Kartu", "Tabel"])

    with tab_kartu:
        kolom = st.columns(3)
        for i, w in enumerate(daftar):
            harga = w["harga_rata"]
            if harga != "Belum tersedia":
                harga = "± " + rupiah(harga)
            kolom[i % 3].markdown(
                f'<div class="kartu kartu-warung">'
                f'<div class="kartu-menu">{w["nama"]}</div>'
                f'<div class="kartu-harga">{harga}</div>'
                f'<div class="kartu-info">⭐ {w["rating"]} • 📍 {w["jarak_m"]} m garis lurus</div>'
                f'<div class="kartu-info">Andalan: {w["andalan"]}</div>'
                f"</div>",
                unsafe_allow_html=True,
            )

    with tab_tabel:
        baris = [
            {"Warung": w["nama"], "Harga rata-rata": w["harga_rata"],
             "Jarak garis lurus (m)": w["jarak_m"], "Rating": w["rating"], "Andalan": w["andalan"]}
            for w in daftar
        ]
        st.dataframe(baris, hide_index=True)


# ============================================================
# 5. PROGRAM UTAMA (urutan tampilan di halaman)
# ============================================================
# Gambar disertakan dalam HTML supaya terbaca tanpa server aset tambahan.
maskot = {}
for nama in ["lapar", "tidur"]:
    with open(Path(__file__).parent / "assets" / f"maskot-{nama}.png", "rb") as file:
        maskot[nama] = base64.b64encode(file.read()).decode("ascii")

# Tautan hanya untuk berpindah bagian halaman; input dan aksi tetap memakai Streamlit.
st.markdown(f"""
<header class="header-halaman" id="beranda">
    <a class="brand" href="#beranda" target="_self"><span aria-hidden="true">🍜</span> Mau Makan Apa?</a>
    <nav aria-label="Navigasi utama">
        <a href="#pengaturan" target="_self">Pengaturan</a>
        <a href="#dompet" target="_self">Budget</a>
        <a href="#jadwal" target="_self">Jadwal Makan</a>
        <a href="#warung" target="_self">Tempat Makan</a>
    </nav>
</header>
<section class="banner" aria-label="Rencanakan makan harian">
    <div class="maskot-banner maskot-kiri" aria-hidden="true">
        <img class="maskot-gambar" src="data:image/png;base64,{maskot['lapar']}" alt="" width="1254" height="1254">
    </div>
    <div class="banner-isi">
        <span class="label-banner">TEMAN MAKAN MAHASISWA</span>
        <h1>Mau Makan Apa?<br><span class="judul-biru">Sesuaikan dengan Dompetmu.</span></h1>
        <p>Susun jadwal makan sesuai budget harianmu dan temukan<br class="baris-desktop">
        pilihan makanan di sekitar kampus. Biar makan enak, dompet tetap tenang.</p>
        <a class="tombol-banner" href="#pengaturan" target="_self">Atur Jadwal Makan <span aria-hidden="true">↗</span></a>
        <span class="catatan-banner">Mulai dari budget, lanjut ke menu favoritmu.</span>
    </div>
    <div class="maskot-banner maskot-kanan" aria-hidden="true">
        <img class="maskot-gambar" src="data:image/png;base64,{maskot['tidur']}" alt="" width="1254" height="1254">
    </div>
</section>
<div class="panduan" aria-label="Cara menggunakan aplikasi">
    <article class="kartu-panduan">
        <span class="nomor-panduan">01</span>
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 8V5a2 2 0 0 0-2-2H5a3 3 0 0 0 0 6h15v11H5a3 3 0 0 1-3-3V6m18 7h-5v4h5"/></svg>
        <h2>Tentukan Budget</h2><p>Sesuaikan anggaran makan harian dengan isi dompetmu.</p>
    </article>
    <article class="kartu-panduan">
        <span class="nomor-panduan">02</span>
        <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 11h18m-13 5 3 3 5-5"/></svg>
        <h2>Buat Jadwal</h2><p>Dapatkan pilihan menu untuk sarapan, makan siang, dan malam.</p>
    </article>
    <article class="kartu-panduan">
        <span class="nomor-panduan">03</span>
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="3"/></svg>
        <h2>Cek Tempat Makan</h2><p>Jelajahi warung sekitar kampus dan cek jaraknya.</p>
    </article>
</div>
""", unsafe_allow_html=True)

# Parameter key= membuat nilai input tersimpan di session_state.
with st.container(border=True, key="pengaturan"):
    st.subheader("⚙️ Pengaturan Makan", anchor="pengaturan")
    st.caption("Mulai rencana makanmu dari sini. Tentukan budget, lalu buat jadwal.")
    kol1, kol2 = st.columns(2)
    with kol1:
        budget = st.number_input("Budget Harian (Rp)", min_value=10000, max_value=500000,
                                 value=40000, step=5000, key="budget")
    with kol2:
        kategori = st.selectbox("Kategori Makanan", ["Semua"], key="kategori", disabled=True,
                                help="Kategori Hemat/Kenyang belum tersedia dalam spreadsheet.")
    st.button("Buat Jadwal Makan", on_click=acak_ulang, type="primary")

# Bikin jadwal pertama kali, atau ganti jadwal lama jika datanya sudah berubah.
if "jadwal" not in st.session_state or any(menu not in MENU for menu in st.session_state.jadwal.values()):
    st.session_state.jadwal = buat_jadwal(kategori)

jadwal = st.session_state.jadwal
total = hitung_total(jadwal)

pasang_css(status_aman=total <= budget)

with st.container(key="ringkasan"):
    tampilkan_ringkasan(budget, total)
with st.container(key="jadwal"):
    tampilkan_jadwal(jadwal)
with st.container(key="warung"):
    tampilkan_warung()

st.caption("Harga belum dikonfirmasi ulang; kalori merupakan estimasi. "
           "Jarak dihitung secara garis lurus dari Fasilkom UI gedung baru, bukan rute berjalan kaki. "
           "Jam buka dan ketersediaan menu untuk tiap waktu makan belum diverifikasi.")
st.markdown('<footer class="footer-halaman">Mau Makan Apa? <span>Rencanakan makanmu, nikmati harimu.</span></footer>',
            unsafe_allow_html=True)
