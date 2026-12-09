"""Pengujian branding Mau Makan Apa, bebas istilah MAKSI, serta logo & favicon."""

from pathlib import Path
import re


def test_branding_tanpa_maksi_dan_alt_logo_sesuai(client):
    for route in ("/", "/jadwal", "/akun"):
        res = client.get(route)
        assert res.status_code == 200
        html = res.get_data(as_text=True)
        assert not re.search(r"\bmaksi\b", html, re.IGNORECASE)
        assert "Mau Makan Apa" in html
        assert 'alt="Logo Mau Makan Apa"' in html
        assert 'href="/static/img/favicon.svg"' in html


def test_tidak_ada_kata_maksi_di_kode_sumber():
    root = Path(__file__).resolve().parent.parent
    skip_parts = {".git", "__pycache__", ".pytest_cache", ".venv"}
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in skip_parts for part in path.parts):
            continue
        if path.suffix.lower() in {".db", ".pyc", ".png", ".webp", ".jpg"}:
            continue
        if path.name == "test_tugas2_branding.py":
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        assert not re.search(r"\bmaksi\b", text, re.IGNORECASE), f"Sisa kata MAKSI di {path}"
