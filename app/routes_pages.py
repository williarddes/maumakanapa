"""Rute halaman HTML yang dirender oleh Jinja."""

from __future__ import annotations

from flask import Blueprint, g, render_template

from app.visitor import get_db
from core.budget import hitung_total_keranjang, status_budget
from repo.cart_repo import get_cart_entries, list_checkout_logs
from repo.menu_repo import list_areas

pages_bp = Blueprint("pages", __name__)


@pages_bp.get("/")
def home():
    conn = get_db()
    areas = list_areas(conn)
    kampus_areas = [a for a in areas if a.segment == "kampus_ui"]
    luar_areas = [a for a in areas if a.segment == "luar_kampus"]
    return render_template(
        "index.html",
        active_page="beranda",
        kampus_areas=kampus_areas,
        luar_areas=luar_areas,
        areas=areas,
    )


@pages_bp.get("/jadwal")
def jadwal():
    return render_template("jadwal.html", active_page="jadwal")


@pages_bp.get("/akun")
def akun():
    conn = get_db()
    entries = get_cart_entries(conn, g.visitor_id)
    total_spent, total_kcal, total_qty = hitung_total_keranjang(entries)
    budget = status_budget(g.visitor["daily_budget"], total_spent)
    checkout_logs = list_checkout_logs(conn, g.visitor_id)
    return render_template(
        "akun.html",
        active_page="akun",
        visitor=g.visitor,
        budget=budget,
        cart_qty=total_qty,
        cart_kcal=total_kcal,
        checkout_logs=checkout_logs,
    )
