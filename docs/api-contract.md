# Kontrak API JSON — Mau Makan Apa?

Semua respons menggunakan JSON dengan penamaan field `snake_case`, nominal uang dalam integer rupiah, dan format tanggal `YYYY-MM-DD`. Permintaan `POST`, `PUT`, dan `PATCH` wajib menggunakan header `Content-Type: application/json` (selain itu dijawab `415 UNSUPPORTED_MEDIA_TYPE`).

## Daftar Endpoint

| Metode | Path | Fungsi | Kode Sukses | Kode Galat |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/health` | Cek server aktif | `200` | - |
| `GET` | `/api/areas` | Daftar area kampus UI dan Depok beserta jumlah menu | `200` | - |
| `GET` | `/api/menu` | Cari, saring, urutkan, dan paginasi katalog menu | `200` | `400` |
| `GET` | `/api/menu/{id}` | Detail satu menu dan warungnya | `200` | `400`, `404` |
| `GET` | `/api/vendors/{id}` | Detail warung beserta daftar menunya | `200` | `400`, `404` |
| `GET` | `/api/budget` | Status budget harian pengunjung saat ini | `200` | - |
| `PUT` | `/api/budget` | Ubah `daily_budget` dan `target_kcal` | `200` | `400`, `415` |
| `GET` | `/api/cart` | Isi keranjang, total harga maksimum, kalori, dan status budget | `200` | - |
| `POST` | `/api/cart` | Tambah menu ke keranjang (`menu_item_id`, `qty`) | `201` | `400`, `404`, `415` |
| `PATCH` | `/api/cart/{menu_id}` | Ubah jumlah item (`qty` 1..20) | `200` | `400`, `404`, `415` |
| `DELETE` | `/api/cart/{menu_id}` | Hapus satu item dari keranjang | `200` | `400`, `404` |
| `DELETE` | `/api/cart` | Kosongkan keranjang | `200` | - |
| `GET` | `/api/wishlist` | Daftar menu favorit | `200` | - |
| `PUT` | `/api/wishlist/{menu_id}` | Tambah menu ke wishlist (idempoten) | `200` | `400`, `404` |
| `DELETE` | `/api/wishlist/{menu_id}` | Hapus menu dari wishlist | `200` | `400` |
| `POST` | `/api/randomize` | Usulan menu (`mode`: `acak` atau `kenyang`) | `200` | `400`, `415` |
| `GET` | `/api/plan` | Jadwal makan Senin–Minggu | `200` | - |
| `PUT` | `/api/plan/{hari}/{waktu}` | Isi satu slot jadwal (`hari`: `0..6`, `waktu`: `sarapan/siang/malam`) | `200` | `400`, `404`, `415` |
| `DELETE` | `/api/plan/{hari}/{waktu}` | Kosongkan satu slot jadwal | `200` | `400` |
| `POST` | `/api/plan/generate` | Isi jadwal mingguan otomatis tanpa pengulangan berurutan | `200` | `400`, `415` |
| `GET` | `/api/checkout-links` | Tautan pencarian GoFood dan GrabFood per warung di keranjang | `200` | - |
| `POST` | `/api/checkout-links` | Catat klik tautan ke `checkout_log` | `201` | `400`, `404`, `415` |
| `POST` | `/api/visitor/reset` | Reset keranjang, wishlist, jadwal, log, dan budget sesi | `200` | `415` |

## Filter favorit dan waktu makan

`GET /api/menu?favorit=true` membatasi hasil ke wishlist pengunjung saat ini.
Filter lain, urutan, jumlah hasil, dan paginasi tetap diterapkan pada hasil tersebut.
Nilai `favorit` menerima `true` atau `false`.

Pilihan menu untuk slot jadwal diambil melalui `GET /api/menu?waktu=sarapan`,
`waktu=siang`, atau `waktu=malam`. Penyimpanan slot juga memvalidasi ketersediaan
waktu menu; ketidaksesuaian menghasilkan `400 VALIDATION_ERROR` tanpa mengubah jadwal.

## Pengacak tanpa kombinasi yang sesuai

`POST /api/randomize` mengembalikan `data: null` dan `reason`:

- `TIDAK_ADA_KANDIDAT`: salah satu waktu makan tidak memiliki menu yang sesuai.
- `BUDGET_TIDAK_CUKUP`: harga kombinasi termurah melebihi sisa budget, dengan nilai `shortfall` positif.
- `TARGET_KALORI_TIDAK_SESUAI`: budget mencukupi kombinasi termurah, tetapi tidak ada
  kombinasi yang memenuhi batas kalori sekaligus sisa budget. Respons menyertakan `target_kcal`.
