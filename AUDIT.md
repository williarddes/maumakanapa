# AUDIT REPOSITORI — Mau Makan Apa?

Tanggal audit: 2026-12-09  
Branch: `main` (commit `344d934`, bersih terhadap `origin/main`)  
Status tes awal: `pytest -v` → **67 passed**, smoke test `create_app()` (`GET /`, `/akun`, `/api/plan`, `/api/menu`) → **200 OK**.

---

## a. Ringkasan Arsitektur (Saat Ini)

1. **Stack:** Python 3.14 + Flask 3.1.3 + SQLite (`sqlite3`) + Jinja2 + Vanilla JS ES Modules (tanpa bundler) + CSS murni (`tokens.css`, `base.css`, `components.css`, `responsive.css`).
2. **Entry point & port:** `app/__init__.py` (`create_app()`), dijalankan lewat `flask --app app run --debug` (port default `5000`). Tidak ada `app.py` maupun Streamlit aktif (hanya arsip prototipe di `docs/archive/`).
3. **Arsitektur 3 lapis:**
   - `app/`: Blueprint halaman (`routes_pages.py`), REST API JSON (`routes_api.py`), sesi anonim berbasis signed cookie `visitor_id` (`visitor.py`), error handler seragam (`errors.py`), templat Jinja, dan aset statis.
   - `core/`: Logika Python murni tanpa Flask/SQL (`models.py`, `budget.py`, `randomizer.py`, `planner.py`, `hours.py`, `guidance.py`).
   - `repo/`: Akses SQLite terparameter dengan `PRAGMA foreign_keys = ON` (`db.py`, `menu_repo.py`, `cart_repo.py`, `plan_repo.py`).
4. **Penyimpanan data:** SQLite `data/makanapa.db` dari `data/schema.sql` + `data/seed.sql` (11 area UI/Depok, 15 warung, 44 menu, `visitor`, `cart_item`, `wishlist`, `meal_plan`, `checkout_log`, `price_report`). State filter disinkronkan lewat query string URL; `localStorage` tidak dipakai di kode aktif (hanya ada di arsip `docs/archive/script.js`).
5. **Dependensi:** `requirements.txt` berisi `Flask==3.1.3` (dan dependensi intinya); `requirements-dev.txt` berisi `pytest==8.3.5` dan `pytest-cov==6.0.0`.

---

## b. Daftar Bug & Celah yang Ditemukan

| ID | Lokasi (`file:baris`) | Langkah Reproduksi | Hasil Seharusnya | Hasil Sebenarnya | Keparahan | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **B1** | `data/schema.sql:71-77`, `repo/plan_repo.py:13-38` | Simpan jadwal untuk minggu ini, lalu coba buat/simpan jadwal berbeda untuk minggu depan (`week_start`). | Jadwal tersimpan terpisah per tanggal Senin (`week_start` `YYYY-MM-DD`) sehingga minggu ini dan minggu depan tidak saling menimpa. | Tabel `meal_plan` ber-PK `(visitor_id, day_of_week, meal_time)` tanpa `week_start`; sistem hanya bisa menyimpan satu minggu dan perubahan akan menimpa minggu tersebut. | **Tinggi** | **Diperbaiki** (`db/models.py`: `MealPlan` + `week_start`, `core/schedule_dates.py`) |
| **B2** | `core/hours.py:13-17`, `data/schema.sql:71-77` | Coba atur jam makan kustom per slot (mis. sarapan 07:00, makan siang 12:30, malam 19:00) atau uji validasi urutan `sarapan < siang < malam` dengan jarak min. 3 jam. | Pengguna bisa mengisi `meal_time` dalam rentang valid (`05.00-10.00`, `11.00-15.00`, `17.30-21.30`) dan sistem menolak selisih < 3 jam. | Jam makan bersifat konstanta statis `MEAL_WINDOWS`; tidak ada input/penyimpanan jam makan kustom maupun validasi jarak 3 jam. | **Sedang** | **Diperbaiki** (`core/hours.py`, `db/models.py`: `MealSlot.meal_time`, `db/repositories/plan_repo.py`) |
| **B3** | `app/visitor.py:29-42`, `data/schema.sql:47-53` | Isi jadwal/budget di browser A, hapus cookie atau buka browser/perangkat lain, lalu buka aplikasi kembali. | Pengguna bisa Daftar/Masuk dengan username & password agar data permanen lintas sesi/perangkat dan terisolasi per akun. | Identitas hanya memakai cookie anonim `visitor_id` UUID tanpa autentikasi; data tidak bisa diakses dari perangkat lain atau setelah cookie hilang. | **Tinggi** | **Diperbaiki** (`db/security.py`, `db/repositories/user_repo.py`, `views/akun.py`) |
| **B4** | `repo/cart_repo.py:229-236` | Kirim 10 laporan harga pada malam hari setelah pukul 00:00 WIB tetapi sebelum 07:00 WIB. | Kuota 10 laporan/hari dihitung berdasarkan tanggal `Asia/Jakarta` (WIB). | Query memakai `date(created_at) = date('now')` (UTC), sehingga reset harian terjadi pukul 07:00 WIB, bukan 00:00 WIB. | **Rendah** | **Diperbaiki** (`db/repositories/cart_repo.py`: batas awal hari WIB `Asia/Jakarta`) |
| **B5** | `core/planner.py:44-50` | Panggil `buat_jadwal_mingguan` dengan kandidat menu yang tersedia untuk `siang` dan `malam`. | Sebaiknya menghindari pemilihan menu yang sama persis untuk siang dan malam di hari yang sama bila masih ada alternatif. | Hanya mengecualikan menu hari kemarin pada slot waktu yang sama (`kemarin.get(w)`), sehingga menu yang sama bisa terpilih di siang dan malam pada hari yang sama. | **Rendah** | **Diperbaiki** (`core/planner.py`: hindari duplikat slot hari yang sama bila ada alternatif) |
| **B6** | `app/static/js/main.js:159-168` | Di halaman `/akun`, masukkan `daily_budget` lebih dari `10000000` (mis. lewat dev tools/bypass HTML `max`) lalu submit. | Validasi JS klien konsisten dengan `budget.js:62` (rentang `0..10.000.000`). | `initAkunPage` hanya mengecek `daily_budget < 0`, tidak mengecek `> 10_000_000` (walau server `routes_api.py:390` tetap menolak dengan `400`). | **Rendah** | **Diperbaiki / Digantikan UI Streamlit** (`core/validation.py` + `views/akun.py` batas `0..10.000.000`) |
| **B7** | `app/static/js/components/dialog.js:131-165` | Buka dialog `edit-plan-slot` untuk waktu makan yang kebetulan memiliki 0 kandidat menu, lalu tekan `Simpan jadwal`. | Tombol simpan dinonaktifkan atau menampilkan pesan bahwa daftar menu kosong. | `Number(select?.value)` bernilai `0` dan mengirim `PUT /api/plan/...` dengan `menu_item_id: 0` sehingga memicu `400 VALIDATION_ERROR`. | **Rendah** | **Diperbaiki / Digantikan UI Streamlit** (`views/jadwal.py` mendukung input katalog maupun menu bebas tervalidasi) |
| **B8** | `app/static/js/components/hero.js:91-106` | Aktifkan filter `Vegetarian` di bagian `#katalog`, lalu gulir ke pengacak dan klik `Acak aja`. | Pengacak hanya memakai filter yang terlihat pada bar pengacak, atau menampilkan indikator filter aktif dengan jelas. | `runRandomizer` ikut mengirim `filters.vegetarian` dan `filters.pedas` dari `#katalog` secara diam-diam. | **Rendah** | **Diperbaiki / Digantikan UI Streamlit** (`views/katalog.py` memisahkan tab filter katalog dan pengacak menu) |

---

## c. Risiko Lain (Validasi, Keamanan, Kode Mati, Duplikasi)

1. **Validasi & Keamanan (Sudah Baik pada Arsitektur Saat Ini):**
   - Seluruh query SQLite di `repo/` memakai parameter `?` dan `escape_like()` (`repo/db.py:17-23`).
   - Seluruh interpolasi HTML di JS memakai `esc()`, dan Jinja auto-escape aktif.
   - `SECRET_KEY` diwajibkan di luar mode debug/test (`app/__init__.py:33-39`), dan cookie bertanda `HttpOnly`, `SameSite=Lax`.
   - Tidak ada file `.db`, secret, maupun password di-commit ke Git (`.gitignore` sudah mengecualikan `*.db`, `.env`, `.venv/`).
2. **Kode Mati & Arsip:**
   - Folder `docs/archive/` masih menyimpan prototipe lama (`script.js` berbasis `localStorage`, `.streamlit/config.toml` lama, `test_schedule_generate.py` berbasis `unittest`, dan aset `dump/`).
   - Pencarian istilah merek lama di seluruh file aktif sudah bersih (seluruh kemunculan hanya bagian dari kata `"maksimal"`).
3. **Kesesuaian Waktu & Bahasa:**
   - `core/hours.py` sudah memakai `ZoneInfo("Asia/Jakarta")` (fallback `+07:00`) dan `planner.js` memakai `Intl.DateTimeFormat` `timeZone: "Asia/Jakarta"` serta array nama hari/bulan Bahasa Indonesia.
4. **Dependensi:**
   - `streamlit` belum terpasang di `.venv` maupun tercantum di `requirements.txt`.

---

## d. Keputusan Migrasi ke Streamlit (Perlu Konfirmasi Sebelum Tahap 1–4)

Repositori saat ini **sudah berupa aplikasi web Python (Flask + SQLite + Jinja + ES Modules)** dengan fitur luas di luar jadwal semata (katalog 44 menu UI/Depok, filter buka sekarang/vegetarian/pedas/area/harga/kkal, pengacak acak & DP `kombinasi_kenyang`, keranjang, favorit, tautan GoFood/GrabFood, laporan harga, papan jadwal 7 hari, hari ini, panduan pola makan, dan ringkasan WhatsApp).

Sementara itu, instruksi migrasi pada permintaan terbaru meminta:
1. Mengubah entry point menjadi **Streamlit (`streamlit run app.py`)** (menghapus/mengganti server Flask lama).
2. Menambahkan **autentikasi user (`users`, Daftar/Masuk/Keluar)** serta skema `meal_plans` (per `week_start`) dan `meal_slots` (input bebas `menu_name`, `est_cost`, `meal_time` dengan validasi jam makan & jarak 3 jam).
3. Menambahkan branding **Tim Seribu Perak** dan footer dua kolom di setiap halaman Streamlit.

Karena perubahan ini berisiko **menghapus atau menggantikan seluruh antarmuka Flask (`app/templates`, `app/static/js`, `app/routes_api.py`) serta mengubah skema database**, keputusan cakupan fitur perlu dikonfirmasi terlebih dahulu sebelum kode diubah (sesuai instruksi Tahap 0).
