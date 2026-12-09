"""Validasi batas nilai dan kebersihan input pengguna (tanpa ketergantungan UI/DB)."""

from __future__ import annotations

import re

MAX_MENU_NAME_LEN = 60
MAX_NOTE_LEN = 300
MAX_COST = 10_000_000
MIN_PASSWORD_LEN = 8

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
    if not password.strip():
        raise ValueError("Password tidak boleh hanya berisi spasi")
    return password
