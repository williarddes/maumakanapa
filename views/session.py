"""Pembersihan data antarakun dan batas waktu sesi Streamlit."""

from time import monotonic

import streamlit as st

IDLE_TIMEOUT = 30 * 60
SESSION_TIMEOUT = 12 * 60 * 60


def clear_user_session() -> None:
    """Buang state akun lama; pilihan tema hanya preferensi tampilan sesi browser."""
    for key in list(st.session_state):
        if key != "dark_mode":
            del st.session_state[key]


def start_user_session(user_id: int) -> None:
    clear_user_session()
    st.session_state["user_id"] = user_id
    st.session_state["auth_started_at"] = monotonic()
    st.session_state["auth_last_activity"] = monotonic()


def session_expired() -> bool:
    now = monotonic()
    started = st.session_state.get("auth_started_at", 0)
    last = st.session_state.get("auth_last_activity", 0)
    if now - started >= SESSION_TIMEOUT or now - last >= IDLE_TIMEOUT:
        return True
    st.session_state["auth_last_activity"] = now
    return False


def require_user_session(user_id: int) -> None:
    """Dialog bisa rerun sendiri, sehingga harus memeriksa autentikasi kembali."""
    if st.session_state.get("user_id") != user_id or session_expired():
        clear_user_session()
        st.rerun()
