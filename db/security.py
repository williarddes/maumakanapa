"""Keamanan password (scrypt + salt acak + hmac.compare_digest)."""

from __future__ import annotations

import hashlib
import hmac
import os

from core.validation import validasi_password

_SCRYPT_N = 16384
_SCRYPT_R = 8
_SCRYPT_P = 5


def hash_password(password: str) -> str:
    """Validasi password lalu hasilkan hash scrypt bersalt acak."""
    valid = validasi_password(password)
    salt = os.urandom(16)
    digest = hashlib.scrypt(
        valid.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
    )
    return f"scrypt${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verifikasi password terhadap hash scrypt secara constant-time."""
    if not isinstance(password, str) or not isinstance(stored_hash, str):
        return False
    try:
        validasi_password(password)
    except ValueError:
        return False
    parts = stored_hash.split("$")
    if parts[0] != "scrypt":
        return False
    try:
        if len(parts) == 3:
            n, r, p = 16384, 8, 1  # Hash dari versi sebelumnya tetap bisa dipakai.
        elif len(parts) == 6:
            n, r, p = map(int, parts[1:4])
            if (n, r, p) != (_SCRYPT_N, _SCRYPT_R, _SCRYPT_P):
                return False
        else:
            return False
        salt = bytes.fromhex(parts[-2])
        expected = bytes.fromhex(parts[-1])
        if len(salt) != 16 or len(expected) != 64:
            return False
    except ValueError:
        return False
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=n,
        r=r,
        p=p,
    )
    return hmac.compare_digest(digest, expected)
