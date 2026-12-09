"""Pengujian footer dua kolom responsif (Tugas 3)."""


def test_footer_muncul_di_semua_halaman_dengan_tim_lengkap(client):
    for route in ("/", "/jadwal", "/akun"):
        res = client.get(route)
        assert res.status_code == 200
        html = res.get_data(as_text=True)

        assert '<footer class="site-footer"' in html
        assert "Mau Makan Apa" in html
        assert (
            "Makan siang sesuai uang saku. Proyek DDP1 Gasal 2026/2027, Fasilkom Universitas Indonesia. Bukan aplikasi resmi UI."
            in html
        )
        assert "Tim Seribu Perak" in html
        assert "Williard Desnine" in html
        assert "Ketua · Front end, logika, pengujian, dan pengembangan web" in html
        assert "Nichlous Osler" in html
        assert "Back end dan perbaikan bug" in html
        assert "Razan Adli Amirta" in html
        assert "Menambah fitur, back end, dan database" in html
