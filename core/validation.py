"""Validasi batas nilai dan kebersihan input pengguna (tanpa ketergantungan UI/DB)."""

from __future__ import annotations

from io import BytesIO
import re

MAX_MENU_NAME_LEN = 60
MAX_NOTE_LEN = 300
MAX_COST = 10_000_000
MIN_PASSWORD_LEN = 8
MAX_PASSWORD_LEN = 128
MAX_KCAL = 5000
MAX_IMPORT_BYTES = 64 * 1024
MAX_AVATAR_BYTES = 2 * 1024 * 1024
MAX_AVATAR_PIXELS = 16_000_000
AVATAR_SIZE = 256

_MENU_TEXT_RE = re.compile(r"^[A-Za-z0-9À-ÿ\s.,'\"()/+:&\-]+$")
_DISPLAY_NAME_RE = re.compile(r"^[A-Za-z0-9À-ÿ\s.,'\"()/+:&_ \-]+$")
_USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,30}$")


def validasi_nama_menu(nama: object) -> str:
    """Validasi nama menu: wajib isi, tidak hanya spasi, <= 60 karakter, tanpa emoji/simbol aneh."""
    if not isinstance(nama, str):
        raise ValueError("Nama menu harus berupa teks")
    cleaned = " ".join(nama.split())
    if not cleaned:
        raise ValueError("Nama menu tidak boleh kosong atau hanya spasi")
    if len(cleaned) > MAX_MENU_NAME_LEN:
        raise ValueError(f"Nama menu paling banyak {MAX_MENU_NAME_LEN} karakter")
    if not _MENU_TEXT_RE.fullmatch(cleaned):
        raise ValueError("Nama menu tidak boleh mengandung emoji atau karakter aneh")
    return cleaned


def validasi_biaya(biaya: object) -> int:
    """Validasi biaya estimasi/budget: bilangan bulat 0 sampai Rp10.000.000."""
    if isinstance(biaya, bool) or not isinstance(biaya, int):
        raise ValueError("Biaya harus berupa bilangan bulat")
    if biaya < 0:
        raise ValueError("Biaya tidak boleh negatif")
    if biaya > MAX_COST:
        raise ValueError(f"Biaya tidak boleh melebihi Rp{MAX_COST:,}".replace(",", "."))
    return biaya


def validasi_catatan(catatan: object) -> str:
    """Validasi catatan opsional: maksimal 300 karakter tanpa karakter kontrol."""
    if catatan is None:
        return ""
    if not isinstance(catatan, str):
        raise ValueError("Catatan harus berupa teks")
    cleaned = catatan.strip()
    if len(cleaned) > MAX_NOTE_LEN:
        raise ValueError(f"Catatan paling banyak {MAX_NOTE_LEN} karakter")
    if cleaned and not _MENU_TEXT_RE.fullmatch(cleaned):
        raise ValueError("Catatan mengandung karakter atau emoji yang tidak diizinkan")
    return cleaned


def validasi_username(username: object) -> str:
    """Validasi username akun: 3-30 karakter huruf/angka/._-."""
    if not isinstance(username, str):
        raise ValueError("Username harus berupa teks")
    cleaned = username.strip()
    if not _USERNAME_RE.fullmatch(cleaned):
        raise ValueError("Username harus 3-30 karakter (huruf, angka, titik, garis bawah, atau hubung)")
    return cleaned


def validasi_display_name(display_name: object) -> str:
    """Validasi nama tampilan akun (1-50 karakter)."""
    if not isinstance(display_name, str):
        raise ValueError("Nama tampilan harus berupa teks")
    cleaned = " ".join(display_name.split())
    if not cleaned:
        raise ValueError("Nama tampilan tidak boleh kosong")
    if len(cleaned) > 50:
        raise ValueError("Nama tampilan paling banyak 50 karakter")
    if not _DISPLAY_NAME_RE.fullmatch(cleaned):
        raise ValueError("Nama tampilan mengandung karakter yang tidak diizinkan")
    return cleaned


def validasi_password(password: object) -> str:
    """Validasi password akun minimal 8 karakter dan tidak hanya spasi."""
    if not isinstance(password, str):
        raise ValueError("Password harus berupa teks")
    if len(password) < MIN_PASSWORD_LEN:
        raise ValueError(f"Password minimal {MIN_PASSWORD_LEN} karakter")
    if len(password) > MAX_PASSWORD_LEN:
        raise ValueError(f"Password maksimal {MAX_PASSWORD_LEN} karakter")
    if not password.strip():
        raise ValueError("Password tidak boleh hanya berisi spasi")
    try:
        password.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("Karakter password tidak valid") from exc
    return password


def proses_foto_profil(raw_bytes: object) -> bytes:
    """Validasi (< 2 MB, gambar valid), crop persegi dari tengah, resize 256x256, dan simpan PNG."""
    if not isinstance(raw_bytes, (bytes, bytearray)) or not raw_bytes:
        raise ValueError("File foto masih kosong")
    data = bytes(raw_bytes)
    if len(data) > MAX_AVATAR_BYTES:
        raise ValueError("Ukuran foto maksimal 2 MB. Pilih gambar lain yang lebih kecil.")

    from PIL import Image, ImageOps, UnidentifiedImageError

    try:
        with Image.open(BytesIO(data), formats=["PNG", "JPEG", "WEBP"]) as opened:
            w, h = opened.size
            if w <= 0 or h <= 0 or w * h > MAX_AVATAR_PIXELS:
                raise ValueError("Dimensi foto maksimal 16 megapiksel")
            opened.load()
            img = ImageOps.exif_transpose(opened)
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGBA" if "A" in img.getbands() else "RGB")
            w, h = img.size
            if w <= 0 or h <= 0:
                raise ValueError("Dimensi gambar tidak valid")
            side = min(w, h)
            left = (w - side) // 2
            top = (h - side) // 2
            cropped = img.crop((left, top, left + side, top + side))
            resized = cropped.resize((AVATAR_SIZE, AVATAR_SIZE), Image.Resampling.LANCZOS)
            resized.info.clear()
            out = BytesIO()
            resized.save(out, format="PNG", optimize=True)
            return out.getvalue()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        if "Ukuran foto" in str(exc) or "Dimensi" in str(exc):
            raise
        raise ValueError("File bukan gambar yang valid (gunakan PNG, JPG, JPEG, atau WEBP)") from exc
