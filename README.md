# Mau Makan Apa? — Edisi Anak Kos dan Mahasiswa UI

<<<<<<< HEAD
Mahasiswa UI dan anak kos di sekitar Depok (Kutek, Kukusan, Barel, Margonda, Beji) sering kesulitan memutuskan menu makan harian karena informasi harga, lokasi kantin, dan perkiraan kalori tersebar di banyak tempat. Aplikasi web berbasis Python ini menyatukan pencarian menu, pemantau budget harian, pengacak menu otomatis sesuai sisa uang, dan jadwal makan mingguan dalam satu antarmuka responsif tanpa login.

## Daftar Fitur

### Prioritas Wajib (P0)
- **Pencarian real-time dan filter gabungan:** Pencarian instan dengan penundaan 300 ms serta penyaringan berdasarkan Vegetarian, Pedas, waktu makan, lokasi fakultas UI/Depok, dan batas harga atau kalori.
- **Maskot dan pengacak menu sesuai sisa budget (`acak_menu`):** Memilih kombinasi sarapan, siang, dan malam secara acak yang dijamin tidak melampaui sisa budget harian.
- **Katalog dalam dan luar kampus UI:** Menampilkan 44 menu ilustratif pada 15 warung/kantin di 11 area dengan range harga dan perkiraan kalori (`kkal`).
- **Budget harian dengan progress bar:** Menghitung sisa uang secara konservatif menggunakan harga maksimum (`price_max`), disertai status `aman`, `hati-hati` (>= 80%), dan `over`.
- **Keranjang, wishlist, dan jadwal mingguan:** Tersimpan di SQLite per pengunjung anonim melalui cookie sesi bertanda tangan (`HttpOnly`, `SameSite=Lax`).
- **Navigasi responsif:** Mendukung tampilan laptop (`>= 1100 px`), tablet (`700–1099 px`), dan HP (`< 700 px`) dengan bottom navigation bar.

### Prioritas Lanjutan (P1)
- **Mode paling mengenyangkan (`kombinasi_kenyang`):** Algoritma *dynamic programming* knapsack berkelompok untuk memaksimalkan total perkiraan kalori dalam batas sisa budget dan target kalori.
- **Jadwal mingguan otomatis:** Mengisi jadwal Senin–Minggu secara otomatis tanpa mengulang menu kemarin pada waktu makan yang sama.
- **Halaman detail warung dan akun (`/akun`):** Melihat daftar menu per warung, mengubah preferensi budget dan target kalori, serta mereset data sesi.
- **Tautan checkout GoFood dan GrabFood (`/api/checkout-links`):** Membuka pencarian warung di GoFood/GrabFood dan mencatat riwayat klik pada `checkout_log`.

## Arsitektur Sistem

Aplikasi menerapkan arsitektur monolit tiga lapis agar logika bisnis murni di `core/` dapat diuji terpisah tanpa server maupun database:

```text
Browser (Jinja + Vanilla JS ES Modules)
   │  GET / , GET /akun , fetch JSON /api/...
   ▼
app/ (Flask Blueprint, validasi query/JSON, cookie visitor_id anonim, galat JSON seragam)
   ├──▶ core/ (Logika Python murni: models, budget, randomizer, planner — tanpa Flask/SQL)
   └──▶ repo/ (Kueri SQLite terparameter dengan PRAGMA foreign_keys = ON)
          │
          ▼
     data/makanapa.db (dibuat dari data/schema.sql + data/seed.sql)
```

## Struktur Proyek

```text
.
├── app/
│   ├── __init__.py          # Application factory create_app()
│   ├── errors.py            # Penanganan galat JSON seragam
│   ├── routes_api.py        # Blueprint REST API /api/* dan /health
│   ├── routes_pages.py      # Halaman GET / dan GET /akun
│   ├── visitor.py           # Pengunjung anonim lewat cookie sesi
│   ├── templates/           # Templat Jinja (base, index, akun, partials/)
│   └── static/
│       ├── css/             # tokens.css, base.css, components.css, responsive.css
│       ├── js/              # Modul ES: main, api, state, utils, components/
│       └── img/             # Maskot burung hantu dan ilustrasi SVG menu
├── core/                    # Logika Python murni (models, budget, randomizer, planner)
├── repo/                    # Akses SQLite terparameter (db, menu_repo, cart_repo, plan_repo)
├── data/                    # schema.sql, seed.sql, lembar_data.csv
├── scripts/init_db.py       # Skrip pembuat dan pengisi database SQLite
├── tests/                   # Pengujian pytest (T1-T13)
├── docs/                    # Kontrak API dan arsip prototipe lama
├── .github/workflows/ci.yml # GitHub Actions CI untuk pytest
├── .env.example
├── LICENSE
└── requirements.txt
```

## Cara Menjalankan dari Nol

1. Pastikan **Python 3.11+** terpasang di komputer Anda.
2. Buat virtual environment dan aktifkan:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
   *(Linux/macOS: `source .venv/bin/activate`)*
3. Pasang dependensi:
   ```powershell
   pip install -r requirements.txt
   ```
4. *(Opsional)* Salin `.env.example` menjadi `.env` dan isi `SECRET_KEY` dengan nilai acak.
5. Inisialisasi database SQLite:
   ```powershell
   python scripts/init_db.py
   ```
6. Jalankan server Flask:
   ```powershell
   flask --app app run --debug
   ```
7. Buka `http://127.0.0.1:5000` di browser.

## Cara Menjalankan Tes

Jalankan seluruh pengujian unit, repositori, dan kontrak API dengan `pytest`:

```powershell
pytest -v --cov=core --cov=repo --cov=app
```

## Sumber Data dan Pengumpulan

- Data awal di [data/seed.sql](data/seed.sql) dan [data/lembar_data.csv](data/lembar_data.csv) mencakup 11 area (6 area dalam kampus UI: Fasilkom, FIB, Teknik, Ekonomi, Hukum, Vokasi; 5 area luar kampus: Kutek, Kukusan, Barel, Margonda, Beji), 15 warung/kantin, dan 44 menu bertanggal pengecekan `2026-12-06`.
- Seluruh angka harga dan perkiraan kalori pada seed awal merupakan data ilustratif terstruktur yang siap diverifikasi silang dengan survei lapangan tim.

## Konsep Baru yang Dipelajari

- Pemisahan arsitektur tiga lapis (*HTTP -> Pure Python Core -> Parameterized SQLite Repo*) dengan *application factory* Flask.
- Penanganan sesi pengunjung anonim tanpa login menggunakan cookie bertanda tangan (`HttpOnly`, `SameSite=Lax`).
- Algoritma *dynamic programming* knapsack berkelompok (`kombinasi_kenyang`) dan pemangkasan kandidat linear (`acak_menu`).
- Pengujian otomatis berbasis `pytest` (termasuk pengujian properti 1000 seed dan perbandingan *brute force* dengan `itertools.product`) serta CI lewat GitHub Actions.
- Modul ES JavaScript tanpa *bundler* dengan *event delegation* dan *URL state synchronization* (`history.replaceState`).

## Anggota Kelompok dan Kontribusi

- **Williard Desnine** — Lapisan `app/` (rute API, error handler, cookie pengunjung anonim), lapisan `repo/`, skema & seed database, dan kontrak API.
- **Razan Adli Amirta** — Lapisan `core/` (`models`, `budget`, `randomizer`, `planner`), rangkaian uji `pytest` (T1–T13), GitHub Actions CI, dan dokumentasi teknis.
- **Nicholas Osler** — Antarmuka Jinja, sistem desain CSS (`tokens`, `base`, `components`, `responsive`), modul ES frontend, aset visual, dan validasi pengguna.

## Penggunaan AI dan Sumber Aset

Penyusunan struktur kode, pemfaktoran ulang antarmuka menggunakan panduan desain `unslop` (oleh Damir Sokolovsky / `@heydamir`, CC BY 4.0), dan dokumen rancangan awal dibantu oleh asisten AI (Claude dan Gemini/Antigravity) sebagai alat bantu penulisan kode, sementara seluruh anggota kelompok memeriksa, memahami, dan menguji setiap modul sebelum presentasi. Ilustrasi maskot burung hantu berjaket almamater kuning di `app/static/img/owl-mascot.jpg` dibuat menggunakan generator gambar AI, dan ilustrasi menu di `app/static/img/foods/*.svg` dibuat dalam bentuk vektor SVG lokal tanpa mengambil foto berhak cipta dari mockup.

## Tautan Video Demonstrasi

- Video YouTube: *(akan ditambahkan setelah perekaman dan unggahan selesai)*

## Batasan Aplikasi

- Angka kalori bersifat **perkiraan umum** dan bukan saran gizi atau medis.
- Tidak ada integrasi pemesanan atau pembayaran langsung dari dalam aplikasi; fitur checkout hanya membuka tautan pencarian eksternal ke GoFood atau GrabFood.
- Tidak ada peta interaktif, pelacakan GPS, ataupun sistem login pengguna.
=======
Aplikasi web untuk membantu mahasiswa mencari makanan sekitar UI dan Depok,
menyusun jadwal makan mingguan, serta mencatat rencana belanja dan pengeluaran.

Versi aktif menggunakan **Python + Flask** untuk backend, **SQLite** untuk
database, dan **HTML, CSS, serta JavaScript** untuk frontend.

## Fitur

- Katalog makanan dengan pencarian dan filter lokasi, kategori, harga, serta kalori.
- Pengacak rekomendasi menu dengan mempertimbangkan sisa budget.
- Keranjang makanan dan daftar favorit.
- Pengaturan menu sarapan, makan siang, dan makan malam untuk setiap hari.
- Pengaturan budget, pencatatan pengeluaran, profil, dan alamat.
- Simulasi checkout dan riwayat pesanan lokal.

## Instalasi dan menjalankan

Siapkan Python 3. Perintah berikut digunakan pada macOS atau Linux.

Jika belum memiliki proyek di komputer:

```bash
git clone https://github.com/williarddes/maumakanapa.git
cd maumakanapa
```

Dari folder proyek, buat dan aktifkan virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Jika `.venv` sudah tersedia, cukup jalankan perintah aktivasi. Instal Flask,
lalu jalankan aplikasi:

```bash
python -m pip install "Flask>=3.0.0"
python app.py
```

SQLite diakses melalui modul bawaan Python `sqlite3`, tanpa instalasi tambahan.

Buka **http://localhost:5000/** di browser. Biarkan terminal tetap berjalan
selama aplikasi digunakan. Tekan `Ctrl+C` untuk menghentikan server.

Untuk menjalankan kembali setelah terminal ditutup atau komputer direstart:

```bash
cd ~/Documents/maumakanapa
source .venv/bin/activate
python app.py
```

Sesuaikan lokasi folder jika proyek disimpan di tempat lain. Jika browser tidak
bisa terhubung, pastikan server masih berjalan dan periksa pesan di terminal.
Jika port 5000 sedang digunakan, hentikan aplikasi lain yang memakai port itu
atau sesuaikan port pada `app.run(...)` di `app.py`.

## File utama

| File atau folder | Fungsi |
| --- | --- |
| `app.py` | Server Flask, route API, dan logika aplikasi. |
| `db.py` | Koneksi SQLite, pembuatan tabel, dan pengisian data awal. |
| `maumakanapa.db` | Database aktif yang menyimpan katalog dan perubahan pengguna. |
| `templates/index.html` | Halaman frontend yang disajikan Flask. |
| `static/css/style.css` | Tampilan aplikasi aktif. |
| `static/js/app.js` | Interaksi halaman dan permintaan API melalui `fetch()`. |
| `static/images/` | Gambar makanan dan maskot. |

## Alur data dan API

JavaScript mengirim permintaan ke API pada server Flask yang sama. Backend
membaca atau memperbarui SQLite, lalu mengembalikan JSON untuk ditampilkan
oleh frontend. Contohnya, `/api/foods` diakses melalui
`http://localhost:5000/api/foods` saat aplikasi berjalan secara lokal.

| Metode | Endpoint | Fungsi |
| --- | --- | --- |
| `GET` | `/api/state` | Budget, profil, jadwal, keranjang, favorit, dan riwayat terbaru. |
| `GET` | `/api/foods` | Katalog makanan dan hasil pencarian atau filter. |
| `GET` | `/api/randomizer` | Rekomendasi menu acak. |
| `POST` | `/api/cart` | Menambahkan makanan ke keranjang. |
| `PATCH`, `DELETE` | `/api/cart/<food_id>` | Mengubah jumlah atau menghapus makanan dari keranjang. |
| `POST` | `/api/wishlist/toggle` | Menambah atau menghapus favorit. |
| `POST` | `/api/schedule` | Menyimpan atau mengosongkan satu slot jadwal. |
| `POST` | `/api/budget` | Memperbarui budget, pengeluaran, atau target kalori. |
| `POST` | `/api/checkout` | Mencatat simulasi pesanan dan memperbarui pengeluaran. |
| `POST` | `/api/profile` | Memperbarui profil, alamat, atau preferensi. |

## Penyimpanan data

Data disimpan dalam file SQLite `maumakanapa.db`. Saat server mulai,
`init_db()` menyiapkan tabel yang diperlukan dan mengisi data awal sesuai
kondisi tabel, termasuk katalog makanan serta contoh profil, jadwal,
keranjang, pengeluaran, dan riwayat pesanan.

Perubahan melalui aplikasi disimpan ke database sehingga dapat digunakan
kembali saat server dijalankan berikutnya.
>>>>>>> cc6dd63aac78bc143544f395519f76f686403e86
