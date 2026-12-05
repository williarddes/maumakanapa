# Mau Makan Apa?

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
