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
PRIORITAS_MAKAN = ["Makan Siang", "Sarapan", "Makan Malam"]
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
# Harga dan estimasi kalori ditampilkan per menu dari daftar MENU.
WARUNG = [
    {"nama": "Bakso Bu’e, Kantin Fasilkom lama", "jarak_m": 670},
    {"nama": "Massagi, Kansas FIB", "jarak_m": 710},
    {"nama": "Bakso Pak Kumis, Kansas FIB", "jarak_m": 710},
    {"nama": "Mie Ayam Metal, Kantek", "jarak_m": 820},
    {"nama": "Raso Bundo, Sejiwa Psikologi", "jarak_m": 810},
    {"nama": "TJ Noodles, Sejiwa Psikologi", "jarak_m": 810},
    {"nama": "Soto Mukhlis, Sejiwa Psikologi", "jarak_m": 810},
    {"nama": "Raos Pisan, Sejiwa Psikologi", "jarak_m": 810},
    {"nama": "Kanlam, Sejiwa Psikologi", "jarak_m": 810},
    {"nama": "Kazuko Bento, Sejiwa Psikologi", "jarak_m": 810},
]


# ============================================================
# 3. FUNGSI LOGIKA PYTHON
# ============================================================
def rupiah(angka):
    """Ubah angka jadi format rupiah, contoh: 12000 -> 'Rp12.000'."""
    return "Rp" + f"{angka:,.0f}".replace(",", ".")


def pilih_menu(waktu, kategori, batas_harga=None):
    """Pilih menu acak sesuai waktu, kategori, dan batas harga jika diberikan."""
    kandidat = [m for m in MENU if m["waktu"] == waktu or m["waktu"] == "Semua"]
    if kategori != "Semua":
        kandidat = [m for m in kandidat if m["kategori"] == kategori]
    if batas_harga is not None:
        kandidat = [m for m in kandidat if m["harga"] <= batas_harga]
    if not kandidat:
        return None
    return random.choice(kandidat)


def buat_jadwal(kategori, budget=None):
    """Bikin jadwal acak; jika ada budget, isi sesuai prioritas dan batas uang."""
    if budget is None:
        return {waktu: pilih_menu(waktu, kategori) for waktu in WAKTU_MAKAN}

    jadwal = {waktu: None for waktu in PRIORITAS_MAKAN}
    harga_minimum = []
    for waktu in PRIORITAS_MAKAN:
        kandidat = [m for m in MENU if m["waktu"] == waktu or m["waktu"] == "Semua"]
        if kategori != "Semua":
            kandidat = [m for m in kandidat if m["kategori"] == kategori]
        if not kandidat:
            break
        termurah = kandidat[0]["harga"]
        for menu in kandidat:
            if menu["harga"] < termurah:
                termurah = menu["harga"]
        harga_minimum.append(termurah)

    # Hitung berapa waktu makan yang dapat diisi, mulai dari makan siang.
    jumlah_makan = 0
    sisa = budget
    for harga in harga_minimum:
        if harga > sisa:
            break
        jumlah_makan += 1
        sisa -= harga

    sisa = budget
    for i in range(jumlah_makan):
        # Sisihkan biaya termurah agar waktu makan berikutnya tetap terjangkau.
        cadangan = sum(harga_minimum[i + 1:jumlah_makan])
        menu = pilih_menu(PRIORITAS_MAKAN[i], kategori, sisa - cadangan)
        jadwal[PRIORITAS_MAKAN[i]] = menu
        sisa -= menu["harga"]
    return jadwal


def hitung_total(jadwal):
    """Jumlahkan harga dari semua menu di jadwal."""
    return sum(menu["harga"] for menu in jadwal.values() if menu is not None)


def hitung_kalori(jadwal):
    """Jumlahkan batas bawah dan atas estimasi kalori menu yang terpilih."""
    total_minimum = 0
    total_maksimum = 0
    for menu in jadwal.values():
        if menu is not None:
            # Contoh: '300–450 kkal' dipecah menjadi angka 300 dan 450.
            minimum, maksimum = menu["kalori"].replace(" kkal", "").split("–")
            total_minimum += int(minimum)
            total_maksimum += int(maksimum)
    return total_minimum, total_maksimum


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
    budget = st.session_state.budget if st.session_state.sesuai_budget else None
    st.session_state.jadwal = buat_jadwal(st.session_state.kategori, budget)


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


def tampilkan_jadwal(jadwal, sesuai_budget=False):
    """Tampilkan tiga kolom waktu makan; urutannya mengikuti mode budget."""
    st.subheader("🍽️ Jadwal Makan Hari Ini", anchor="jadwal")
    if sesuai_budget:
        st.caption("Prioritas: makan siang → sarapan → makan malam. Slot di luar budget ditandai '-'.")
    else:
        st.caption("Tiga waktu makan, satu rencana. Acak ulang untuk pilihan menu lainnya.")
    kolom = st.columns(3)
    urutan = PRIORITAS_MAKAN if sesuai_budget else WAKTU_MAKAN
    for kol, waktu in zip(kolom, urutan):
        menu = jadwal[waktu]
        if menu is None:
            kol.markdown(
                f'<div class="kartu kartu-jadwal">'
                f'<div class="kartu-waktu">{IKON[waktu]} {waktu}</div>'
                f'<div class="kartu-menu">-</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
            continue
        kol.markdown(
            f'<div class="kartu kartu-jadwal">'
            f'<div class="kartu-waktu">{IKON[waktu]} {waktu}</div>'
            f'<div class="kartu-menu">{menu["nama"]}</div>'
            f'<div class="kartu-harga">{rupiah(menu["harga"])}</div>'
            f'<div class="kartu-kalori">🔥 Estimasi kalori: {menu["kalori"]}</div>'
            f'<div class="kartu-info">📍 {menu["warung"]} • {cari_jarak(menu["warung"])} m garis lurus dari Fasilkom gedung baru</div>'
            f"</div>",
            unsafe_allow_html=True,
        )
    st.button("🎲 Acak Ulang Menu", on_click=acak_ulang, type="secondary")


def tampilkan_kalori(jadwal):
    """Ringkasan kalori jadwal dan informasi kebutuhan energi usia mahasiswa."""
    minimum, maksimum = hitung_kalori(jadwal)
    jumlah_makan = sum(1 for menu in jadwal.values() if menu is not None)

    st.subheader("🔥 Ringkasan Kalori", anchor="kalori")
    st.caption("Estimasi energi dari menu di jadwal makanmu hari ini.")
    kol1, kol2 = st.columns(2)
    with kol1:
        with st.container(border=True, key="total_kalori"):
            st.metric("Total estimasi kalori", f"{minimum}–{maksimum} kkal")
            st.markdown(f"**{jumlah_makan} dari 3 waktu makan** terisi di jadwal.")
            st.caption("Hanya menjumlahkan menu yang terpilih; slot '-' tidak dihitung. "
                       "Camilan, minuman, dan makanan lain di luar jadwal belum termasuk. "
                       "Nilai dapat berbeda menurut porsi dan cara memasak.")
    with kol2:
        with st.container(border=True, key="fakta_kalori"):
            st.markdown("💡 **Fun fact: berapa kalori yang dibutuhkan mahasiswa?**")
            st.write("Kebutuhan energi tidak sama untuk semua mahasiswa. "
                     "Berikut acuan AKG Kemenkes untuk kelompok usia yang umum saat kuliah:")
            st.markdown("| Usia | Laki-laki | Perempuan |\n"
                        "| --- | --- | --- |\n"
                        "| 16–18 tahun | 2.650 kkal/hari | 2.100 kkal/hari |\n"
                        "| 19–29 tahun | 2.650 kkal/hari | 2.250 kkal/hari |")
            st.caption("Ini acuan kelompok, bukan target pribadi. Kebutuhan tiap orang "
                       "dipengaruhi usia, jenis kelamin, ukuran tubuh, aktivitas, dan kondisi fisiologis. "
                       "Budget yang cukup untuk membeli menu belum tentu memenuhi kebutuhan energi harian.")
            st.markdown("[Sumber: Kemenkes — Permenkes No. 28 Tahun 2019, Lampiran I]"
                        "(https://jdih.kemkes.go.id/storage/documents/pdfs/2019permenkes028.pdf)")


def tampilkan_warung():
    """Bagian rekomendasi warung: bisa diurutkan, tampil sebagai kartu atau tabel."""
    st.subheader("📍 Warung Sekitar Kampus", anchor="warung")
    st.caption("Temukan tempat makan di sekitar Fasilkom UI.")
    urutan = st.selectbox(
        "Urutkan berdasarkan",
        ["Jarak terdekat", "Rata-rata harga termurah", "Rata-rata kalori terendah"],
    )
    daftar = [w.copy() for w in WARUNG]  # Nilai rata-rata tidak mengubah data asli.
    for w in daftar:
        total_harga = 0
        total_kalori = 0
        jumlah_menu = 0
        for menu in MENU:
            if menu["warung"] == w["nama"]:
                total_harga += menu["harga"]
                # Gunakan titik tengah rentang, misalnya 300–450 menjadi 375 kkal.
                minimum, maksimum = menu["kalori"].replace(" kkal", "").split("–")
                total_kalori += (int(minimum) + int(maksimum)) / 2
                jumlah_menu += 1
        # Warung tanpa data menu ditempatkan terakhir saat diurutkan berdasarkan rata-rata.
        w["rata_harga"] = total_harga / jumlah_menu if jumlah_menu else float("inf")
        w["rata_kalori"] = total_kalori / jumlah_menu if jumlah_menu else float("inf")

    kunci = "jarak_m"
    if urutan == "Rata-rata harga termurah":
        kunci = "rata_harga"
        st.caption("Urutan warung berdasarkan rata-rata harga seluruh menu yang tercatat, dari termurah.")
    elif urutan == "Rata-rata kalori terendah":
        kunci = "rata_kalori"
        st.caption("Urutan warung berdasarkan rata-rata titik tengah estimasi kalori seluruh menu yang tercatat, dari terendah.")

    # Selection Sort: cari nilai terkecil dari bagian yang belum terurut.
    for i in range(len(daftar) - 1):
        terkecil = i
        for j in range(i + 1, len(daftar)):
            if daftar[j][kunci] < daftar[terkecil][kunci]:
                terkecil = j

        # Tukar warung dengan nilai terkecil ke posisi berikutnya.
        sementara = daftar[i]
        daftar[i] = daftar[terkecil]
        daftar[terkecil] = sementara

    tab_kartu, tab_tabel = st.tabs(["Kartu", "Tabel"])

    with tab_kartu:
        kolom = st.columns(3)
        for i, w in enumerate(daftar):
            info_rata = ""
            if urutan == "Rata-rata harga termurah" and w["rata_harga"] != float("inf"):
                info_rata = f'<div class="kartu-info">Rata-rata harga menu: {rupiah(w["rata_harga"])}</div>'
            elif urutan == "Rata-rata kalori terendah" and w["rata_kalori"] != float("inf"):
                info_rata = f'<div class="kartu-kalori">🔥 Rata-rata estimasi kalori: {w["rata_kalori"]:.0f} kkal/menu</div>'
            isi_menu = ""
            for menu in MENU:
                if menu["warung"] == w["nama"]:
                    isi_menu += (
                        f'<div class="menu-warung">'
                        f'<div class="menu-warung-nama">{menu["nama"]}</div>'
                        f'<div class="kartu-info">Harga: {rupiah(menu["harga"])}</div>'
                        f'<div class="kartu-kalori">🔥 Estimasi kalori: {menu["kalori"]}</div>'
                        f'</div>'
                    )
            kolom[i % 3].markdown(
                f'<div class="kartu kartu-warung">'
                f'<div class="kartu-menu">{w["nama"]}</div>'
                f'<div class="kartu-info">📍 {w["jarak_m"]} m garis lurus dari Fasilkom gedung baru</div>'
                f'{info_rata}'
                f'{isi_menu}'
                f"</div>",
                unsafe_allow_html=True,
            )

    with tab_tabel:
        baris = []
        for w in daftar:
            for menu in MENU:
                if menu["warung"] == w["nama"]:
                    baris.append({
                        "Warung": w["nama"], "Menu": menu["nama"],
                        "Harga (Rp)": menu["harga"], "Estimasi kalori": menu["kalori"],
                        "Jarak garis lurus (m)": w["jarak_m"],
                    })
        st.dataframe(baris, hide_index=True, height="content")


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
    sesuai_budget = st.toggle("Sesuaikan dengan budget", value=False, key="sesuai_budget",
                              help="Total rekomendasi dibatasi budget. Prioritas: makan siang, sarapan, lalu makan malam.")
    minimum_budget = 15000 if sesuai_budget else 10000
    if "budget" not in st.session_state:
        st.session_state.budget = 40000
    if st.session_state.budget < minimum_budget:
        st.session_state.budget = minimum_budget
    kol1, kol2 = st.columns(2)
    with kol1:
        budget = st.number_input("Budget Harian (Rp)", min_value=minimum_budget, max_value=500000,
                                 step=5000, key="budget")
    with kol2:
        kategori = st.selectbox("Kategori Makanan", ["Semua"], key="kategori", disabled=True,
                                help="Kategori Hemat/Kenyang belum tersedia dalam spreadsheet.")
    st.button("Buat Jadwal Makan", on_click=acak_ulang, type="primary")

# Perubahan budget langsung menyesuaikan jadwal ketika toggle aktif.
pengaturan_jadwal = (kategori, sesuai_budget, budget if sesuai_budget else None)
if ("jadwal" not in st.session_state
        or st.session_state.get("pengaturan_jadwal") != pengaturan_jadwal
        or any(menu is not None and menu not in MENU for menu in st.session_state.jadwal.values())):
    st.session_state.jadwal = buat_jadwal(kategori, budget if sesuai_budget else None)
st.session_state.pengaturan_jadwal = pengaturan_jadwal

jadwal = st.session_state.jadwal
total = hitung_total(jadwal)

pasang_css(status_aman=total <= budget)

with st.container(key="ringkasan"):
    tampilkan_ringkasan(budget, total)
with st.container(key="jadwal"):
    tampilkan_jadwal(jadwal, sesuai_budget)
with st.container(key="kalori"):
    tampilkan_kalori(jadwal)
with st.container(key="warung"):
    tampilkan_warung()

st.caption("Harga belum dikonfirmasi ulang; kalori merupakan estimasi. "
           "Jarak dihitung secara garis lurus dari Fasilkom UI gedung baru, bukan rute berjalan kaki. "
           "Jam buka dan ketersediaan menu untuk tiap waktu makan belum diverifikasi.")
st.markdown('<footer class="footer-halaman">Mau Makan Apa? <span>Rencanakan makanmu, nikmati harimu.</span></footer>',
            unsafe_allow_html=True)
