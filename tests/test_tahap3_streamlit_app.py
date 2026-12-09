"""Pengujian integrasi Streamlit AppTest: autentikasi, alur jadwal, isolasi user, dan branding."""

from __future__ import annotations

from pathlib import Path
import re
import pytest
from streamlit.testing.v1 import AppTest

import app as streamlit_app_module


ROOT_DIR = Path(__file__).resolve().parent.parent


@pytest.fixture()
def isolated_app_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    db_path = tmp_path / "streamlit_app_test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path.as_posix()}")
    streamlit_app_module.get_db_resources.clear()
    return db_path


def test_auth_gate_daftar_keluar_masuk_dan_isolasi_user(isolated_app_db: Path):
    at = AppTest.from_file(str(ROOT_DIR / "app.py"), default_timeout=20)
    at.run()

    assert not at.exception
    assert any("Mau Makan Apa" in t.value for t in at.title)
    footer_html = "\n".join(m.value for m in at.markdown)
    assert "Tim Makan Terus" in footer_html
    assert "Williard Desnine" in footer_html
    assert "Nichlous Osler" in footer_html
    assert "Razan Adli Amirta" in footer_html

    # Tab Daftar Akun Baru -> isi form daftar lalu submit
    assert len(at.text_input) >= 6
    at.text_input[2].set_value("williard_ui")
    at.text_input[3].set_value("Williard")
    at.text_input[4].set_value("rahasia123")
    at.text_input[5].set_value("rahasia123")
    daftar_btn = next(b for b in at.button if b.label == "Daftar Sekarang")
    daftar_btn.click().run()

    assert not at.exception
    assert not at.error
    sidebar_html = "\n".join(m.value for m in at.sidebar.markdown)
    assert "williard_ui" in sidebar_html
    assert "Budget harian" in sidebar_html

    # Generate jadwal otomatis di halaman Jadwal Mingguan
    gen_btn = next(b for b in at.button if "Isi Otomatis" in b.label)
    gen_btn.click().run()
    assert not at.exception
    main_html = "\n".join(m.value for m in at.markdown)
    assert "mma-board-grid" in main_html
    assert "mma-summary-card" in main_html

    # Keluar dari akun
    keluar_btn = next(b for b in at.sidebar.button if b.label == "Keluar")
    keluar_btn.click().run()
    assert not at.exception
    assert any("Masuk" in t.label for t in at.tabs)

    # Masuk kembali dengan akun yang sama -> data tetap ada
    at.text_input[0].set_value("williard_ui")
    at.text_input[1].set_value("rahasia123")
    masuk_btn = next(b for b in at.button if b.label == "Masuk")
    masuk_btn.click().run()

    assert not at.exception
    assert not at.error
    sidebar_html_after = "\n".join(m.value for m in at.sidebar.markdown)
    assert "williard_ui" in sidebar_html_after
    assert any("Mau makan apa minggu ini?" in t.value for t in at.title)
    assert any("Reset Minggu Ini" in b.label for b in at.button)


def test_navigasi_halaman_katalog_ringkasan_akun(isolated_app_db: Path):
    at = AppTest.from_file(str(ROOT_DIR / "app.py"), default_timeout=20)
    at.run()

    at.text_input[2].set_value("razan_fasilkom")
    at.text_input[3].set_value("Razan Adli")
    at.text_input[4].set_value("sandikuat99")
    at.text_input[5].set_value("sandikuat99")
    next(b for b in at.button if b.label == "Daftar Sekarang").click().run()
    assert not at.exception
    assert not at.error

    # Pindah ke Katalog & Pengacak
    next(b for b in at.sidebar.button if b.label == "Katalog & Pengacak").click().run()
    assert not at.exception
    assert any("Katalog Menu UI & Kos Depok" in t.value for t in at.title)

    # Pindah ke Ringkasan Biaya
    next(b for b in at.sidebar.button if b.label == "Ringkasan Biaya").click().run()
    assert not at.exception
    assert any("Ringkasan Biaya Makan" in t.value for t in at.title)

    # Pindah ke Akun
    next(b for b in at.sidebar.button if b.label == "Akun").click().run()
    assert not at.exception
    assert any("Akun dan Preferensi" in t.value for t in at.title)
    assert any(b.label == "Simpan foto" for b in at.button)
    assert any(b.label == "Hapus foto" for b in at.button)


def test_tema_default_terang_dan_pilihan_tetap_saat_login_logout(isolated_app_db: Path):
    at = AppTest.from_file(str(ROOT_DIR / "app.py"), default_timeout=20).run()
    assert at.toggle(key="dark_mode").value is False
    at.toggle(key="dark_mode").set_value(True).run()
    assert not at.exception
    assert "--mma-bg: #101E24" in "\n".join(m.value for m in at.markdown)

    at.text_input[2].set_value("uji_tema")
    at.text_input[3].set_value("Uji Tema")
    at.text_input[4].set_value("CobaTema2026")
    at.text_input[5].set_value("CobaTema2026")
    next(b for b in at.button if b.label == "Daftar Sekarang").click().run()
    assert not at.exception
    assert at.toggle(key="dark_mode").value is True

    next(b for b in at.sidebar.button if b.label == "Keluar").click().run()
    assert not at.exception
    assert "user_id" not in at.session_state
    assert at.toggle(key="dark_mode").value is True
    at.toggle(key="dark_mode").set_value(False).run()
    assert "--mma-bg: #101E24" not in "\n".join(m.value for m in at.markdown)

    # Pilihan sesi satu browser tidak mengganti default sesi lain.
    fresh = AppTest.from_file(str(ROOT_DIR / "app.py"), default_timeout=20).run()
    assert fresh.toggle(key="dark_mode").value is False


def test_render_avatar_html_inisial_dan_base64():
    from views.components import render_avatar_html

    init_html = render_avatar_html("rajan123", None, size_px=40)
    assert "#117DA5" in init_html
    assert ">R<" in init_html

    sample_bytes = b"sample-png-bytes"
    img_html = render_avatar_html("rajan123", sample_bytes, size_px=40)
    assert "data:image/png;base64," in img_html
    assert "object-fit:cover" in img_html


def test_branding_logo_maskot_dan_zero_brand_lama():
    from PIL import Image
    from views.components import LOGO_PATH, _logo_data_uri

    logo_path = ROOT_DIR / "assets" / "logo-burung-hantu.png"
    assert logo_path.exists()
    assert LOGO_PATH == logo_path
    assert logo_path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    with Image.open(logo_path) as image:
        assert image.mode == "RGBA"
        assert image.getchannel("A").getextrema() == (0, 255)
    assert _logo_data_uri().startswith("data:image/png;base64,")

    legacy_brand = "ma" + "ksi"
    pattern = re.compile(rf"\b{legacy_brand}\b", re.IGNORECASE)
    for folder in ("core", "db", "views", "scripts"):
        for py_file in (ROOT_DIR / folder).rglob("*.py"):
            content = py_file.read_text(encoding="utf-8")
            assert not pattern.search(content), f"Ditemukan istilah merek lama di {py_file}"

    assert not pattern.search((ROOT_DIR / "app.py").read_text(encoding="utf-8"))
