"""Pengujian logo, favicon, meta OG, WebP maskot, dan manifest PWA (Tahap 3)."""

from pathlib import Path


def test_tahap3_meta_favicon_manifest_dan_webp_di_html(client):
    res = client.get("/")
    assert res.status_code == 200
    html = res.get_data(as_text=True)

    assert '<meta name="description"' in html
    assert '<meta name="theme-color" content="#C2410C"' in html
    assert 'property="og:title"' in html
    assert 'property="og:description"' in html
    assert 'property="og:image"' in html
    assert 'og-image.png' in html
    assert 'rel="icon"' in html
    assert 'favicon.svg' in html
    assert 'favicon-32x32.png' in html
    assert 'apple-touch-icon.png' in html
    assert 'rel="manifest" href="/static/manifest.json"' in html
    assert '/static/img/logo.svg' in html


def test_tahap3_aset_tersedia_dan_webp_terkompres():
    img_dir = Path(__file__).resolve().parent.parent / "app" / "static" / "img"
    manifest_path = Path(__file__).resolve().parent.parent / "app" / "static" / "manifest.json"

    for fname in (
        "logo.svg",
        "favicon.svg",
        "favicon-32x32.png",
        "apple-touch-icon.png",
        "icon-192.png",
        "icon-512.png",
        "og-image.png",
        "owl-mascot.webp",
        "owl-mascot@2x.webp",
    ):
        assert (img_dir / fname).is_file(), f"Hilang: {fname}"

    assert manifest_path.is_file()
    assert (img_dir / "owl-mascot.webp").stat().st_size < 35_000
    assert (img_dir / "owl-mascot@2x.webp").stat().st_size < 35_000

    planner_js = (
        Path(__file__).resolve().parent.parent
        / "app"
        / "static"
        / "js"
        / "components"
        / "planner.js"
    ).read_text(encoding="utf-8")
    assert "/static/img/owl-mascot.webp" in planner_js
    assert "/static/img/owl-mascot@2x.webp" in planner_js
