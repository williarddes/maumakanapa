"""
Mau Makan Apa? - Perencana jadwal makan harian mahasiswa
Jalankan dengan:  streamlit run app.py
"""

import random
import streamlit as st

# ============================================================
# 1. PENGATURAN HALAMAN (harus jadi perintah Streamlit pertama)
# ============================================================
st.set_page_config(page_title="Mau Makan Apa?", page_icon="🍜", layout="wide")

# Warna utama (sesuai palet)
KREM, ORANYE, HIJAU, MERAH = "#FFFBF5", "#F97316", "#22C55E", "#EF4444"

# ============================================================
# 2. "DATABASE" SEDERHANA (list of dictionaries)
#    Ganti dengan data warung asli di sekitar kampus kamu!
# ============================================================
WAKTU_MAKAN = ["Sarapan", "Makan Siang", "Makan Malam"]
IKON = {"Sarapan": "🌅", "Makan Siang": "☀️", "Makan Malam": "🌙"}

# Daftar menu. kategori: "Hemat" (murah) atau "Kenyang" (porsi besar)
MENU = [
    {"waktu": "Sarapan", "nama": "Nasi Uduk", "harga": 8000, "warung": "Warung Bu Ani", "kategori": "Hemat"},
    {"waktu": "Sarapan", "nama": "Bubur Ayam", "harga": 10000, "warung": "Bubur Kang Asep", "kategori": "Hemat"},
    {"waktu": "Sarapan", "nama": "Nasi Kuning Komplit", "harga": 15000, "warung": "Warung Bu Ani", "kategori": "Kenyang"},
    {"waktu": "Sarapan", "nama": "Lontong Sayur + Telur", "harga": 14000, "warung": "Bubur Kang Asep", "kategori": "Kenyang"},
    {"waktu": "Makan Siang", "nama": "Nasi Telur Dadar + Sayur", "harga": 12000, "warung": "Warteg Bahari", "kategori": "Hemat"},
    {"waktu": "Makan Siang", "nama": "Mie Ayam", "harga": 13000, "warung": "Mie Ayam Pak Jon", "kategori": "Hemat"},
    {"waktu": "Makan Siang", "nama": "Ayam Geprek + Nasi", "harga": 18000, "warung": "Geprek Jaya", "kategori": "Kenyang"},
    {"waktu": "Makan Siang", "nama": "Nasi Rames Komplit", "harga": 20000, "warung": "Warteg Bahari", "kategori": "Kenyang"},
    {"waktu": "Makan Malam", "nama": "Nasi Goreng", "harga": 12000, "warung": "Nasgor Abang", "kategori": "Hemat"},
    {"waktu": "Makan Malam", "nama": "Soto Ayam", "harga": 14000, "warung": "Soto Lamongan Cak Man", "kategori": "Hemat"},
    {"waktu": "Makan Malam", "nama": "Pecel Lele + Nasi", "harga": 18000, "warung": "Pecel Lele Mas Eko", "kategori": "Kenyang"},
    {"waktu": "Makan Malam", "nama": "Nasi Ayam Bakar", "harga": 22000, "warung": "Pecel Lele Mas Eko", "kategori": "Kenyang"},
]

# Daftar warung sekitar kampus (jarak dalam meter dari gerbang kampus)
WARUNG = [
    {"nama": "Warung Bu Ani", "jarak_m": 150, "harga_rata": 11500, "rating": 4.5, "andalan": "Nasi uduk & nasi kuning"},
    {"nama": "Bubur Kang Asep", "jarak_m": 300, "harga_rata": 12000, "rating": 4.3, "andalan": "Bubur ayam"},
    {"nama": "Warteg Bahari", "jarak_m": 250, "harga_rata": 16000, "rating": 4.2, "andalan": "Nasi rames"},
    {"nama": "Mie Ayam Pak Jon", "jarak_m": 400, "harga_rata": 13000, "rating": 4.6, "andalan": "Mie ayam"},
    {"nama": "Geprek Jaya", "jarak_m": 200, "harga_rata": 18000, "rating": 4.4, "andalan": "Ayam geprek"},
    {"nama": "Nasgor Abang", "jarak_m": 500, "harga_rata": 12000, "rating": 4.1, "andalan": "Nasi goreng"},
    {"nama": "Soto Lamongan Cak Man", "jarak_m": 600, "harga_rata": 14000, "rating": 4.7, "andalan": "Soto ayam"},
    {"nama": "Pecel Lele Mas Eko", "jarak_m": 350, "harga_rata": 20000, "rating": 4.0, "andalan": "Pecel lele & ayam bakar"},
]


# ============================================================
# 3. FUNGSI LOGIKA PYTHON
# ============================================================
def rupiah(angka):
    """Ubah angka jadi format rupiah, contoh: 12000 -> 'Rp12.000'."""
    return "Rp" + f"{angka:,.0f}".replace(",", ".")


def pilih_menu(waktu, kategori):
    """Pilih satu menu acak untuk satu waktu makan, sesuai filter kategori."""
    kandidat = [m for m in MENU if m["waktu"] == waktu]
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
    """Suntik CSS lewat st.markdown. Warna progress bar mengikuti status budget."""
    warna_status = HIJAU if status_aman else MERAH
    st.markdown(
        f"""
        <style>
        .stApp {{ background-color: {KREM}; }}
        section[data-testid="stSidebar"] {{ background-color: #FFF1E0; }}
        .stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp label,
        .stApp span, [data-testid="stMetricValue"], [data-testid="stMetricLabel"] {{ color: #1F2937; }}

        /* Tombol oranye */
        div.stButton > button {{
            background-color: {ORANYE}; border: none; border-radius: 12px;
            padding: 0.6rem 1.2rem; font-weight: 700;
        }}
        div.stButton > button p {{ color: white !important; }}
        div.stButton > button:hover {{ background-color: #EA580C; }}

        /* Progress bar: hijau jika aman, merah jika over-budget */
        [data-testid="stProgress"] [role="progressbar"] > div,
        .stProgress > div > div > div > div {{ background-color: {warna_status} !important; }}

        /* Kartu metrik */
        [data-testid="stMetric"] {{
            background: white; border: 1px solid #FED7AA; border-radius: 14px; padding: 0.8rem 1rem;
        }}

        /* Kartu jadwal & warung */
        .kartu {{
            background: white; border: 1px solid #FED7AA; border-top: 5px solid {ORANYE};
            border-radius: 14px; padding: 1rem 1.2rem; margin-bottom: 1rem; color: #1F2937;
        }}
        .kartu-waktu {{ font-weight: 700; color: {ORANYE}; }}
        .kartu-menu {{ font-size: 1.25rem; font-weight: 700; margin: 0.2rem 0; }}
        .kartu-harga {{ font-size: 1.1rem; font-weight: 700; color: {ORANYE}; }}
        .kartu-info {{ font-size: 0.9rem; color: #6B7280; margin-top: 0.3rem; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def tampilkan_ringkasan(budget, total):
    """Bagian 'Status Dompet': 3 metrik, progress bar, dan notifikasi."""
    sisa = budget - total
    aman = sisa >= 0

    st.subheader("💰 Status Dompet")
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
        st.error(f"Over budget {rupiah(-sisa)}. Coba pilih kategori Hemat atau acak ulang menu.")


def tampilkan_jadwal(jadwal):
    """Bagian jadwal makan: 3 kolom (Sarapan, Makan Siang, Makan Malam)."""
    st.subheader("🍽️ Jadwal Makan Hari Ini")
    kolom = st.columns(3)
    for kol, waktu in zip(kolom, WAKTU_MAKAN):
        menu = jadwal[waktu]
        kol.markdown(
            f'<div class="kartu">'
            f'<div class="kartu-waktu">{IKON[waktu]} {waktu}</div>'
            f'<div class="kartu-menu">{menu["nama"]}</div>'
            f'<div class="kartu-harga">{rupiah(menu["harga"])}</div>'
            f'<div class="kartu-info">📍 {menu["warung"]} • {cari_jarak(menu["warung"])} m dari kampus</div>'
            f"</div>",
            unsafe_allow_html=True,
        )
    st.button("🎲 Acak Ulang Menu", on_click=acak_ulang)


def tampilkan_warung():
    """Bagian rekomendasi warung: bisa diurutkan, tampil sebagai kartu atau tabel."""
    st.subheader("📍 Warung Sekitar Kampus")
    urutan = st.selectbox(
        "Urutkan berdasarkan",
        ["Harga termurah", "Jarak terdekat", "Rating tertinggi"],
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
            kolom[i % 3].markdown(
                f'<div class="kartu">'
                f'<div class="kartu-menu">{w["nama"]}</div>'
                f'<div class="kartu-harga">± {rupiah(w["harga_rata"])}</div>'
                f'<div class="kartu-info">⭐ {w["rating"]} • 📍 {w["jarak_m"]} m</div>'
                f'<div class="kartu-info">Andalan: {w["andalan"]}</div>'
                f"</div>",
                unsafe_allow_html=True,
            )

    with tab_tabel:
        baris = [
            {"Warung": w["nama"], "Harga rata-rata": w["harga_rata"],
             "Jarak (m)": w["jarak_m"], "Rating": w["rating"], "Andalan": w["andalan"]}
            for w in daftar
        ]
        st.dataframe(baris, hide_index=True)


# ============================================================
# 5. PROGRAM UTAMA (urutan tampilan di halaman)
# ============================================================
# Sidebar: input pengguna. Parameter key= membuat nilainya tersimpan di session_state
with st.sidebar:
    st.header("⚙️ Pengaturan")
    budget = st.number_input("Budget Harian (Rp)", min_value=10000, max_value=500000,
                             value=40000, step=5000, key="budget")
    kategori = st.selectbox("Kategori Makanan", ["Semua", "Hemat", "Kenyang"], key="kategori")
    st.button("Buat Jadwal Makan", on_click=acak_ulang)

# Bikin jadwal pertama kali saja; setelah itu diingat oleh session_state
if "jadwal" not in st.session_state:
    st.session_state.jadwal = buat_jadwal(kategori)

jadwal = st.session_state.jadwal
total = hitung_total(jadwal)

pasang_css(status_aman=total <= budget)

st.title("🍜 Mau Makan Apa?")
st.caption("Atur budget harian, dapatkan jadwal makan, dan temukan warung terbaik di sekitar kampus.")

tampilkan_ringkasan(budget, total)
tampilkan_jadwal(jadwal)
tampilkan_warung()