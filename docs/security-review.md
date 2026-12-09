# Audit kode dan perbaikan — 9 Desember 2026

Audit ini mencakup entry point Streamlit, autentikasi, state sesi, validasi input,
repositori SQLAlchemy, foto profil, jadwal, pengacak, keranjang, dan ekspor laporan.
Perbaikan posisi kartu budget yang sudah dikerjakan sebelumnya tetap dipertahankan.
README tidak diubah.

## Keamanan akun

- **Data antarakun:** keluar, login berhasil, dan reset akun membersihkan seluruh
  state Streamlit. Hasil pengacak, draf formulir, dan state widget password dari
  akun sebelumnya tidak diteruskan ke akun berikutnya.
- **Batas login:** setelah 5 kegagalan berturut-turut, akun dikunci selama 15 menit.
  Penghitung disimpan di database dan diperbarui secara atomik, sehingga membuat
  sesi/browser baru tidak mereset hitungan. Login berhasil mereset hitungan.
  Pesan kegagalan tidak membedakan username salah, password salah, dan akun terkunci.
- **Password:** tetap memakai salt acak 16 byte, scrypt, dan `hmac.compare_digest`.
  Hash baru mencatat parameter `N=16384, r=8, p=5`, salah satu konfigurasi minimum
  yang didokumentasikan OWASP. Hash format lama (`N=16384, r=8, p=1`) tetap dapat
  diverifikasi dan diganti otomatis setelah login berhasil. Password baru dibatasi
  8–128 karakter; tidak dipotong diam-diam. Hash rusak ditolak dengan aman.
- **Username tidak dikenal:** verifikasi hash dummy menghindari jalur langsung
  yang jauh lebih cepat daripada pemeriksaan password akun biasa. Ini bukan jaminan
  waktu respons jaringan identik untuk setiap keadaan.
- **Sesi:** sesi berakhir setelah 30 menit tanpa interaksi atau maksimal 12 jam.
  Pemeriksaan dilakukan saat aplikasi menerima interaksi berikutnya.
  Dialog yang bisa rerun secara terpisah juga memeriksa sesi sebelum membaca atau mengubah data.
- **Database lama:** inisialisasi menambahkan kolom penghitung login dan waktu kunci;
  tidak menghapus atau membuat ulang tabel akun maupun jadwal. Cache koneksi dibedakan
  berdasarkan URL database agar pergantian konfigurasi tidak memakai koneksi lama.
- **Konfigurasi:** CORS dan XSRF tetap aktif; traceback aplikasi tidak ditampilkan
  kepada pengunjung. Parameter SQL disembunyikan pada pesan kesalahan SQLAlchemy.
  File database pendamping dan ekspor laporan tidak dimasukkan ke Git secara normal.

## Foto profil dan input

- Foto dibatasi 2 MB dan 16 megapiksel. Dimensi diperiksa **sebelum** decoding penuh,
  sehingga file kecil dengan dimensi ekstrem ditolak.
- Format yang dibuka dibatasi PNG/JPEG/WEBP. Foto dikonversi menjadi PNG 256×256 dan
  metadata dibuang sebelum disimpan.
- JSON dibatasi 64 KB, maksimal 7 hari tanpa hari duplikat; jenis nilai, biaya,
  kalori (0–5000), ID katalog, dan waktu makan diperiksa di server.
- ID slot dari aplikasi lama tidak dianggap sebagai ID menu katalog.
- Menu tidak aktif/tidak ada ditolak saat ditambahkan ke keranjang, favorit, laporan,
  atau jadwal. Menu khusus sarapan tidak dapat disimpan sebagai makan malam.
- Ekspor CSV menetralkan teks yang diawali penanda formula spreadsheet.

## Konsistensi fitur

- Impor JSON, penggantian beberapa slot, penyimpanan hasil generator, dan penambahan
  usulan ke keranjang memakai transaksi: gagal satu bagian berarti seluruh perubahan
  operasi tersebut dibatalkan.
- Penggantian beberapa slot memeriksa kombinasi jam baru, bukan jam lama pada slot
  yang memang akan diganti. Salin hari menghapus duplikasi tujuan dan memvalidasi
  semua tujuan sebelum mengubah data.
- Perubahan keranjang satu akun diserialkan agar permintaan bersamaan tidak
  menghilangkan penambahan jumlah. Batas laporan harga 10 per hari WIB juga
  diperiksa setelah penguncian akun untuk mencegah permintaan bersamaan melampaui batas.
- Hasil pengacak dibuang ketika akun, tanggal, isi keranjang, budget, target kalori,
  mode, lokasi, jenis, atau waktu makan berubah. Hasil yang telah diterapkan juga dibuang.
- Mode kenyang mengurangi kalori keranjang dari target harian. DP memakai harga
  asli sehingga kombinasi terjangkau tidak ditolak karena pembulatan biaya.
- Generator memperhitungkan biaya menu kustom dan perubahan estimasi biaya manual.
- Preferensi tidak error ketika budget harian besar menghasilkan 7 × budget harian
  di atas batas kolom budget mingguan kustom.
- Label persentase budget menampilkan pemakaian sebenarnya di atas 100%; hanya
  panjang batang progres yang dibatasi. Status "Nanti" mengikuti jam makan yang dipilih.

## Pengujian

```bash
python -m pytest -q
python -m pip check
```

Pengujian memakai database sementara, bukan akun/database pengguna. Tes mencakup
hash lama dan baru, kunci login lintas sesi, percobaan bersamaan, migrasi skema lama,
isolasi baca/ubah/hapus antarakun, foto ekstrem, metadata, rollback impor/generator,
duplikasi hari, CSV, perbandingan DP dengan brute force, dan alur Streamlit AppTest.

## Batas audit dan deployment

Ini audit kode lokal dan pengujian SQLite, bukan jaminan aplikasi bebas semua bug
atau penetration test terhadap hosting. PostgreSQL dan banyak instance server belum
diuji langsung. Pemeriksaan dependensi lokal memakai `pip check`; ini memeriksa
kecocokan paket, **bukan** pemindaian lengkap semua CVE dependensi transitif.

Untuk akses publik, login harus dilayani lewat **HTTPS**. Pembatasan per akun di
aplikasi tidak menggantikan rate limit koneksi/pendaftaran di reverse proxy atau
hosting, yang diperlukan untuk mengurangi spam pendaftaran dan serangan volume
besar. Jangan menonaktifkan XSRF/CORS untuk memperbaiki konfigurasi deployment.
Database dan backup yang berisi akun harus dibatasi aksesnya. Tidak ada penambahan
SSO, MFA, atau mekanisme pemulihan password dalam perubahan ini.

## Acuan

- [OWASP — Password Storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
- [OWASP — Authentication](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html)
- [Pillow — Image.open dan decompression bombs](https://pillow.readthedocs.io/en/stable/reference/Image.html)
- [Streamlit — Konfigurasi server dan error](https://docs.streamlit.io/develop/api-reference/configuration/config.toml)
