"""Pengujian HTML dan penyederhanaan antarmuka Tahap 2."""


def test_tahap2_beranda_sederhana_dan_satu_istilah_favorit(client):
    res = client.get("/")
    assert res.status_code == 200
    html = res.get_data(as_text=True)

    # Bagian duplikat sudah dihapus
    assert "Rekomendasi berdasarkan area" not in html
    assert "Jelajahi jenis hidangan" not in html
    assert "Navigasi akun" not in html

    # Istilah diseragamkan ke Favorit (tidak ada Wishlist)
    assert "Wishlist" not in html
    assert "Favorit" in html

    # Filter lanjutan tertutup secara default dan panel jadwal lama (#plannerDetails) sudah diganti papan utama
    assert 'id="advancedFilterPanel"' in html
    assert 'id="plannerDetails"' not in html
    assert 'id="scheduleBoard"' in html
    assert 'id="confirmDialog"' in html


def test_tahap2_akun_satu_kolom_dan_konfirmasi_reset(client):
    res = client.get("/akun")
    assert res.status_code == 200
    html = res.get_data(as_text=True)
    assert 'class="akun-stack"' in html
    assert 'data-aksi="confirm-reset-visitor"' in html
    assert 'id="confirmDialog"' in html
