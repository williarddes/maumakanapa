# Mau Makan Apa?

Aplikasi perencana makan mahasiswa menggunakan Python dan Streamlit.

Jalankan dari folder proyek:

```bash
python -m pip install -r requirements.txt
python -m streamlit run dump/app.py
```

Jika menggunakan virtual environment yang sudah tersedia:

```bash
.venv/bin/python -m streamlit run dump/app.py
```

Tampilan aplikasi berada di `dump/style.css`. Tema komponen Streamlit berada
di `.streamlit/config.toml`. Banner menampilkan maskot kelaparan di kiri dan
tertidur di kanan, dengan animasi naik-turun 40 px dan sedikit rotasi. Gambar
berada di `dump/assets/`. Pada layar kecil kedua maskot berpindah ke bawah teks.
Animasi mengikuti preferensi pengurangan gerakan perangkat.

`index.html`, `style.css`, dan `script.js` di root merupakan prototipe HTML
terpisah. Aplikasi Streamlit menggunakan data dan logika di `dump/app.py`.

Untuk membagikan aplikasi lewat Streamlit Community Cloud:

1. Push branch `fitur/nichlous` ke GitHub.
2. Masuk ke https://share.streamlit.io dan pilih **Create app**.
3. Pilih repository `williarddes/maumakanapa`, branch `fitur/nichlous`,
   dan main file path `dump/app.py`.
4. Deploy aplikasi, lalu bagikan URL `streamlit.app` yang diberikan.

Jika memakai branch lain setelah merge, sesuaikan pilihan branch saat deploy.
