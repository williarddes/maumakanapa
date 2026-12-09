"""Pengujian halaman perencana jadwal makan minggu depan (/jadwal)."""


def test_halaman_jadwal_render_lengkap(client):
    res = client.get("/jadwal")
    assert res.status_code == 200
    html = res.get_data(as_text=True)

    assert 'data-page="jadwal"' in html
    assert 'id="jadwalApp"' in html
    assert 'id="jadwalRangeTitle"' in html
    assert 'id="jadwalDaysGrid"' in html
    assert 'id="jadwalSlotDialog"' in html
    assert 'id="jadwalCopyDialog"' in html
    assert 'id="jadwalWeeklyBudgetInput"' in html
    assert 'data-aksi="jadwal-confirm-reset-week"' in html
    assert 'data-aksi="jadwal-copy-weekdays"' in html
    assert 'data-aksi="jadwal-copy-all"' in html


def test_navbar_dan_sidebar_tautkan_halaman_jadwal(client):
    res = client.get("/")
    assert res.status_code == 200
    html = res.get_data(as_text=True)
    assert 'href="/jadwal"' in html
