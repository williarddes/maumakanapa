# Mau Makan Apa

Aplikasi perencana jadwal makan mingguan, panduan pola makan mahasiswa, dan pencari menu sesuai uang saku di sekitar kampus UI Depok. Proyek DDP1 Gasal 2026/2027, Fasilkom Universitas Indonesia (**Tim Makan Terus**).

Aplikasi dibangun dengan **Streamlit**, **SQLAlchemy**, dan **SQLite** (siap beralih ke **PostgreSQL** lewat `DATABASE_URL`).

**# Nama Anggota**
1. Williard Desnine - 2606860271
2. Razan Adli Amirta - 2606860063
3. Nichlous Osler - 2606859912

## Fitur Utama

1. **Autentikasi Akun & Isolasi Data:**
   - Daftar akun baru, Masuk, dan Keluar dengan sesi persisten.
   - Password di-hash menggunakan `hashlib.scrypt` dengan salt acak 16-byte dan dibandingkan memakai `hmac.compare_digest`.
   - Seluruh data jadwal, keranjang, favorit, dan riwayat terisolasi per `user_id`.
2. **Jadwal Makan Mingguan (7 Hari × 3 Slot) Multi-Minggu:**
   - Pemilih minggu (**Minggu Ini**, **Minggu Depan** yang dihitung tepat `hari_ini + (7 - hari_ini.weekday())` dalam zona waktu `Asia/Jakarta`, serta pemilih tanggal yang otomatis men-snap ke hari Senin).
   - Validasi jam makan per slot (**Sarapan** `05.00-10.00`, **Makan Siang** `11.00-15.00`, **Makan Malam** `17.30-21.30`) dengan urutan `sarapan < siang < malam` dan jarak minimal 3 jam.
   - Tombol **Isi Otomatis**, salin jadwal satu hari ke hari lain, **Salin ke WhatsApp**, serta dialog konfirmasi saat reset atau menimpa jadwal.
   - Kartu **Hari Ini (WIB)** dan **Panduan Pola Makan** yang disusun otomatis dari slot jadwal (perkiraan kalori bukan merupakan saran gizi medis).
3. **Katalog 44 Menu UI/Depok & Pengacak Menu:**
   - 44 menu ilustratif dari 15 warung/kantin di 11 area sekitar UI Depok (`data/seed.sql`).
   - Pencarian dan filter area, waktu makan, jenis, vegetarian, pedas, warung buka sekarang (WIB), serta batas harga/kalori.
   - Pengacak menu (*Acak Aja* & kombinasi kenyang DP terhadap sisa budget), keranjang belanja, daftar favorit, tautan pencarian GoFood/GrabFood, dan lapor perubahan harga (maks. 10 laporan/hari WIB per user).
4. **Ringkasan Biaya & Pengaturan Akun:**
   - Rincian pengeluaran per hari, per minggu, perbandingan antar minggu tersimpan, ubah budget harian/mingguan dan preferensi diet, serta jalur **Impor Jadwal JSON** dari data aplikasi lama.
5. **Tampilan Terang dan Gelap:**
   - Tema biru dengan logo burung hantu, halaman login, dan tampilan responsif.
   - Gunakan sakelar **Mode gelap** di bagian atas halaman. Default-nya terang; pilihan tetap digunakan saat masuk/keluar akun selama sesi browser yang sama.

## Dependensi Baru & Stack

- `streamlit==1.68.0` — Antarmuka web Python interaktif (`app.py`, `views/`).
- `SQLAlchemy==2.1.10` — Lapisan ORM & query terparameter untuk SQLite dan PostgreSQL (`db/`).
- `pytest==8.3.5` dan `pytest-cov==6.0.0` (di `requirements-dev.txt`) — Pengujian unit, DB, dan `streamlit.testing.v1.AppTest`.

## Struktur Folder

```text
maumakanapa/
├── app.py                      # Entry point Streamlit (auth gate, navigasi, footer)
├── assets/
│   ├── logo-burung-hantu.png   # Logo dan favicon transparan
│   ├── maskot-lapar.png        # Maskot halaman login
│   ├── maskot-sedih.png        # Maskot saat form login menampilkan kesalahan
│   ├── app.css                 # Gaya bersama seluruh halaman
│   ├── auth.css                # Gaya halaman masuk/daftar
│   └── dark.css                # Warna mode gelap
├── .streamlit/
│   └── config.toml             # Tema dasar terang dengan aksen biru
├── core/                       # Logika bisnis murni (tanpa import streamlit/SQL)
│   ├── budget.py               # Status budget harian & ringkasan mingguan
│   ├── guidance.py             # Panduan pola makan otomatis & format Rupiah
│   ├── hours.py                # Zona waktu WIB, jam buka warung, validasi jam makan
│   ├── models.py               # Dataclass MenuItem, CartEntry, PlannedSlot
│   ├── planner.py              # Generator jadwal mingguan bebas duplikat
│   ├── randomizer.py           # Pengacak menu & DP kombinasi_kenyang
│   ├── schedule_dates.py       # Perhitungan Senin minggu ini/depan & format tanggal ID
│   └── validation.py           # Validasi server-side nama menu, biaya, catatan, username, password
├── db/                         # Lapisan database SQLAlchemy
│   ├── engine.py               # Engine, init_db, seed_catalog_if_empty, resolver DATABASE_URL
│   ├── models.py               # Tabel ORM (users, meal_plans, meal_slots, area, vendor, menu_item, dll.)
│   ├── security.py             # Hashing & verifikasi password (scrypt + compare_digest)
│   └── repositories/           # Query terparameter per user_id
│       ├── cart_repo.py
│       ├── catalog_repo.py
│       ├── plan_repo.py
│       └── user_repo.py
├── views/                      # Antarmuka halaman Streamlit
│   ├── akun.py                 # Halaman Daftar/Masuk, preferensi akun, impor JSON
│   ├── components.py           # CSS ringan, format WhatsApp, footer Tim Makan Terus
│   ├── jadwal.py               # Jadwal mingguan, jam makan, Hari Ini, Panduan
│   ├── katalog.py              # Katalog 44 menu, pengacak, keranjang, favorit, lapor harga
│   └── ringkasan.py            # Ringkasan biaya harian/mingguan & histori minggu
├── data/
│   ├── schema.sql              # Skema sumber seed katalog awal
│   └── seed.sql                # 11 area, 15 warung, 44 menu awal
├── scripts/
│   └── export_price_reports.py # Ekspor laporan perubahan harga ke CSV
├── tests/                      # Pengujian pytest & AppTest
├── requirements.txt
└── requirements-dev.txt
```

## Cara Install dan Menjalankan

1. Buat dan aktifkan virtual environment Python (minimal Python 3.11):

```bash
python -m venv .venv
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Linux/macOS:
source .venv/bin/activate
```

2. Pasang seluruh dependensi:

```bash
pip install -r requirements.txt -r requirements-dev.txt
```

3. Jalankan aplikasi Streamlit (port default `8501`):

```bash
streamlit run app.py
```

Database lokal `data/maumakanapa.db` dan katalog awal otomatis dibuat saat pertama kali aplikasi dijalankan. Data akun dan jadwal dari aplikasi versi lama (sebelum migrasi) tidak otomatis berpindah; pengguna dapat mengimpor file jadwal JSON lama lewat menu **Akun -> Impor Jadwal dari JSON**.

## Cara Menjalankan Test

```bash
pytest -v
```

Untuk memeriksa coverage modul inti dan database:

```bash
pytest -v --cov=core --cov=db
```

Untuk mengekspor laporan harga pengguna ke CSV:

```bash
python scripts/export_price_reports.py --output data/price_reports.csv
```

## Catatan Deployment & Beralih ke PostgreSQL

Secara bawaan aplikasi memakai SQLite (`data/maumakanapa.db`). Untuk produksi (misalnya Streamlit Community Cloud atau server VPS) dengan **PostgreSQL**:

1. Pasang driver PostgreSQL yang sesuai di `requirements.txt` (misalnya `psycopg2-binary` atau `psycopg[binary]`).
2. Atur environment variable `DATABASE_URL` atau tambahkan di `.streamlit/secrets.toml` (jangan di-commit ke Git):

```toml
DATABASE_URL = "postgresql+psycopg2://USER:PASSWORD@HOST:5432/NAMA_DB"
```

Saat dijalankan, `db/engine.py` otomatis mendeteksi `DATABASE_URL`, membuat seluruh tabel skema, dan mengisi 44 data katalog awal bila tabel masih kosong.

**Link Youtube**
https://youtu.be/Q4D8bomvQkU?si=Za8J_TWs1qhLVr8m
