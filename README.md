# Mau Makan Apa? — Edisi Anak Kos dan Mahasiswa UI

Mahasiswa UI dan anak kos di sekitar Depok (Kutek, Kukusan, Barel, Margonda, Beji) sering kesulitan memutuskan menu makan harian karena informasi harga, lokasi kantin, dan perkiraan kalori tersebar di banyak tempat. Aplikasi web berbasis Python ini menyatukan pencarian menu, pemantau budget harian, pengacak menu otomatis sesuai sisa uang, dan jadwal makan mingguan dalam satu antarmuka responsif tanpa login.

## Daftar Fitur

### Prioritas Wajib (P0)
- **Sorotan utama jadwal makan mingguan (`#jadwal`, `#scheduleBoard`):** Papan jadwal Senin–Minggu menjadi fokus utama beranda (kolom hari ini tersorot, status budget harian `aman` / `hati-hati` / `over`, serta ringkasan 7 hari dan rata-rata biaya/kalori per hari), dilengkapi tampilan tab per hari dan *Seminggu sekilas* di layar HP (`< 700 px`).
- **Kartu Hari ini (`#todayCard`) dan Panduan pola makan (`#guidanceCard`):** Menampilkan status waktu makan real-time zona WIB (`Sudah lewat` / `Sekarang` / `Nanti`) berdasarkan `MEAL_WINDOWS` serta hingga 3 panduan pola makan yang dihitung otomatis di `core/guidance.py` dari slot jadwal berkalori (*perkiraan kalori bukan saran gizi medis*).
- **Pencarian real-time dan filter gabungan:** Pencarian instan dengan penundaan 300 ms, chip cepat (**Buka sekarang**, **Vegetarian**, **Pedas**, **Hemat**, **Kampus UI**), serta panel **Filter** lanjutan untuk area fakultas UI/Depok, waktu makan, jenis hidangan, dan batas harga atau kalori di bagian `#katalog`.
- **Pengacak menu sesuai sisa budget (`acak_menu`):** Memilih kombinasi sarapan, siang, dan malam secara acak yang dijamin tidak melampaui sisa budget harian.
- **Katalog dalam dan luar kampus UI:** Menampilkan 44 menu ilustratif pada 15 warung/kantin di 11 area dengan range harga, label **usia cek harga** (`price_updated_at`), dan perkiraan kalori (`kkal`).
- **Budget harian, keranjang, dan favorit dalam drawer kanan:** Tersimpan di SQLite per pengunjung anonim melalui cookie sesi bertanda tangan (`HttpOnly`, `SameSite=Lax`), memakai satu istilah konsisten **Favorit**, dan dapat dibuka dari mana saja lewat tombol **Keranjang** maupun **Ubah budget**.
- **Navigasi responsif dan PWA dasar:** Mendukung tampilan laptop (`>= 1100 px`), tablet (`700–1099 px`), dan HP (`< 700 px`) dengan *bottom navigation bar* 4 menu (`Jadwal`, `Menu`, `Keranjang`, `Akun`), logo SVG burung hantu orisinal, aset maskot WebP ringan di empty state jadwal, metadata Open Graph, serta `manifest.json`.

### Prioritas Lanjutan (P1)
- **Mode paling mengenyangkan (`kombinasi_kenyang`):** Algoritma *dynamic programming* knapsack berkelompok untuk memaksimalkan total perkiraan kalori dalam batas sisa budget dan target kalori.
- **Jadwal mingguan otomatis dan bagikan WhatsApp:** Mengisi slot Senin–Minggu otomatis lewat satu tombol cerdas (dengan konfirmasi saat jadwal sudah terisi), tombol **Salin ke WhatsApp**, serta endpoint `/api/plan*` yang menyertakan `summary`, `guidance`, dan `meal_windows`.
- **Laporan perubahan harga (`POST /api/price-reports`):** Tombol **"Harga sudah berubah?"** pada detail menu untuk mencatat laporan harga pengguna ke tabel `price_report` (dibatasi maksimal 10 laporan per pengunjung per hari dengan status `429`, dan dapat diekspor ke CSV lewat `python scripts/export_price_reports.py`).
- **Halaman detail warung dan akun (`/akun`):** Melihat daftar menu per warung, mengubah preferensi budget dan target kalori, serta mereset data sesi (dengan dialog konfirmasi).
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
│   ├── templates/           # Templat Jinja (base, index, akun, partials/schedule_hero, schedule_board, randomizer)
│   └── static/
│       ├── manifest.json    # Konfigurasi PWA dasar
│       ├── css/             # tokens.css, base.css, components.css, responsive.css
│       ├── js/              # Modul ES: main, api, state, utils, components/
│       └── img/             # Logo SVG, ikon PWA, og-image, maskot WebP, ilustrasi menu
├── core/                    # Logika Python murni (models, budget, randomizer, planner, hours, guidance)
├── repo/                    # Akses SQLite terparameter (db, menu_repo, cart_repo, plan_repo)
├── data/                    # schema.sql, seed.sql, lembar_data.csv (44 menu)
├── scripts/                 # init_db.py, cleanup_visitors.py, dan export_price_reports.py
├── tests/                   # Pengujian pytest (unit, repo, API, regresi Tahap 1-4)
├── docs/                    # Kontrak API dan arsip prototipe lama
├── .github/workflows/ci.yml # GitHub Actions CI untuk pytest
├── .env.example
├── LICENSE
├── requirements.txt         # Dependensi runtime Flask
└── requirements-dev.txt     # Dependensi pengujian (pytest, pytest-cov)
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
4. *(Opsional)* Salin `.env.example` menjadi `.env` dan isi `SECRET_KEY` dengan nilai acak. Untuk demo produksi lokal lewat HTTP biasa (tanpa HTTPS), setel `SESSION_COOKIE_SECURE=0`.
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

Pasang dependensi pengembangan terlebih dahulu lalu jalankan seluruh pengujian unit, repositori, API, dan regresi dengan `pytest`:

```powershell
pip install -r requirements-dev.txt
pytest -v --cov=core --cov=repo --cov=app
```

## Sumber Data dan Pengumpulan

- Data awal di [data/seed.sql](data/seed.sql) dan [data/lembar_data.csv](data/lembar_data.csv) sudah disinkronkan agar sama-sama memuat 11 area (6 area dalam kampus UI: Fasilkom, FIB, Teknik, Ekonomi, Hukum, Vokasi; 5 area luar kampus: Kutek, Kukusan, Barel, Margonda, Beji), 15 warung/kantin, dan 44 menu bertanggal pengecekan `2026-12-06`.
- Seluruh angka harga dan perkiraan kalori pada seed awal tetap ditandai sebagai data ilustratif terstruktur (`Ilustrasi awal tim`) sampai tim melakukan survei langsung di lapangan.

## Konsep Baru yang Dipelajari

- Pemisahan arsitektur tiga lapis (*HTTP -> Pure Python Core -> Parameterized SQLite Repo*) dengan *application factory* Flask.
- Penanganan sesi pengunjung anonim tanpa login menggunakan cookie bertanda tangan (`HttpOnly`, `SameSite=Lax`).
- Algoritma *dynamic programming* knapsack berkelompok (`kombinasi_kenyang`) dan pemangkasan kandidat linear (`acak_menu`).
- Pengujian otomatis berbasis `pytest` (termasuk pengujian properti 1000 seed dan perbandingan *brute force* dengan `itertools.product`) serta CI lewat GitHub Actions.
- Modul ES JavaScript tanpa *bundler* dengan *event delegation* dan *URL state synchronization* (`history.replaceState`).

## Anggota Kelompok dan Kontribusi

- **Williard Desnine** — Lapisan `app/` (rute API, error handler, cookie pengunjung anonim), lapisan `repo/`, skema & seed database, dan kontrak API.
- **Razan Adli Amirta** — Lapisan `core/` (`models`, `budget`, `randomizer`, `planner`), rangkaian uji `pytest` (T1–T13), GitHub Actions CI, dan dokumentasi teknis.
- **Nichlous Osler** — Antarmuka Jinja, sistem desain CSS (`tokens`, `base`, `components`, `responsive`), modul ES frontend, aset visual, validasi pengguna, perbaikan bug, dan juga simplifikasi kode.

## Penggunaan AI dan Sumber Aset

Penyusunan struktur kode, pemfaktoran ulang antarmuka menggunakan panduan desain `unslop` (oleh Damir Sokolovsky / `@heydamir`, CC BY 4.0), perbaikan bug dan validasi API, penyederhanaan antarmuka web, penambahan fitur jam buka/laporan harga/ringkasan mingguan, serta penulisan suite pengujian dibantu oleh asisten AI (Claude dan Gemini/Antigravity) sebagai alat bantu pengembangan. Seluruh anggota kelompok memeriksa, memahami, dan menguji setiap modul sebelum rilis. Untuk aset visual:
- Logo SVG burung hantu + mangkuk/sendok orisinal di `app/static/img/logo.svg`, `favicon.svg`, ikon PNG, dan `og-image.png` dibuat berbantuan AI menggunakan palet tokens aplikasi (`#C2410C` dan `#FACC15`) tanpa meniru logo resmi UI (makara) maupun merek lain.
- Maskot burung hantu berjaket almamater kuning dihasilkan lewat generator gambar AI dan dikompres ke format WebP (`app/static/img/owl-mascot.webp` dan `owl-mascot@2x.webp`).
- Ilustrasi menu di `app/static/img/foods/*.svg` dibuat dalam bentuk vektor SVG lokal tanpa mengambil foto berhak cipta dari pihak ketiga.

## Tautan Video Demonstrasi

- Video YouTube: *(akan ditambahkan setelah perekaman dan unggahan selesai)*

## Batasan Aplikasi

- Angka kalori bersifat **perkiraan umum** dan bukan saran gizi atau medis.
- Tidak ada integrasi pemesanan atau pembayaran langsung dari dalam aplikasi; fitur checkout hanya membuka tautan pencarian eksternal ke GoFood atau GrabFood.
- Tidak ada peta interaktif, pelacakan GPS, ataupun sistem login pengguna.
