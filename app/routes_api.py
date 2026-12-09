"""Blueprint API JSON untuk katalog, budget, acak menu, keranjang, wishlist, dan jadwal."""

from __future__ import annotations

from flask import Blueprint, g, jsonify, request

from app.errors import ApiError
from app.visitor import get_db
from core.budget import hitung_total_keranjang, ringkasan_mingguan, status_budget
from core.guidance import buat_panduan
from core.hours import MEAL_WINDOWS, calc_price_age_days, format_price_age_label, jakarta_now
from core.planner import MEAL_SLOTS, buat_jadwal_mingguan
from core.randomizer import acak_menu, hitung_kombinasi_termurah, kombinasi_kenyang
from repo import cart_repo, menu_repo, plan_repo

api_bp = Blueprint("api", __name__)

ALLOWED_SEGMENTS = {"kampus_ui", "luar_kampus"}
ALLOWED_JENIS = {"nasi", "mie", "ayam", "sup", "minuman", "jajanan", "cafe", "lainnya"}
ALLOWED_MEALS = {"sarapan", "siang", "malam"}
ALLOWED_SORTS = {"harga", "kkal", "nama"}
SQLITE_MAX_INT = (1 << 63) - 1
MAX_DAILY_BUDGET = 10_000_000
ALLOWED_MENU_PARAMS = {
    "q",
    "area",
    "segment",
    "jenis",
    "vegetarian",
    "pedas",
    "favorit",
    "buka_sekarang",
    "harga_maks",
    "kkal_maks",
    "waktu",
    "urut",
    "page",
    "limit",
}


def _require_json_body() -> dict:
    if not request.is_json:
        raise ApiError(
            415,
            "UNSUPPORTED_MEDIA_TYPE",
            "Permintaan yang mengubah data wajib bertipe application/json",
        )
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError(400, "VALIDATION_ERROR", "Body JSON tidak valid")
    return data


def _parse_int_id(raw_value: str, field_name: str = "id") -> int:
    if not (raw_value.isascii() and raw_value.isdigit()):
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            "Data tidak valid",
            [{"field": field_name, "message": f"{field_name} harus berupa bilangan bulat positif"}],
        )
    value = int(raw_value)
    if value < 1 or value > SQLITE_MAX_INT:
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            "Data tidak valid",
            [{"field": field_name, "message": f"{field_name} harus di antara 1 sampai {SQLITE_MAX_INT}"}],
        )
    return value


def _parse_non_neg_int(raw: str, param_name: str, max_val: int = SQLITE_MAX_INT) -> int:
    try:
        val = int(raw)
    except (TypeError, ValueError) as exc:
        raise ApiError(
            400,
            "INVALID_QUERY",
            f"Parameter {param_name} harus berupa bilangan bulat",
            [{"field": param_name, "message": "Harus bilangan bulat 0 atau lebih"}],
        ) from exc
    if val < 0 or val > max_val:
        raise ApiError(
            400,
            "INVALID_QUERY",
            f"Parameter {param_name} di luar rentang yang diizinkan",
            [{"field": param_name, "message": "Harus bilangan bulat 0 sampai batas 64-bit"}],
        )
    return val


def _parse_bool_query(raw: str, param_name: str) -> bool:
    lowered = raw.lower()
    if lowered == "true":
        return True
    if lowered == "false":
        return False
    raise ApiError(
        400,
        "INVALID_QUERY",
        f"Parameter {param_name} harus bernilai true atau false",
        [{"field": param_name, "message": "Nilai valid: true atau false"}],
    )


def _serialize_menu(item, wishlist_ids: set[int], today=None) -> dict:
    age_days = calc_price_age_days(item.price_updated_at, today=today)
    return item.to_dict(
        in_wishlist=item.id in wishlist_ids,
        price_age_days=age_days,
        price_age_label=format_price_age_label(age_days),
    )


def _plan_response(days_data: list[dict], daily_budget: int) -> dict:
    weekly_total = sum(d["total_price_max"] for d in days_data)
    return {
        "data": days_data,
        "summary": ringkasan_mingguan(weekly_total, daily_budget),
        "guidance": buat_panduan(days_data),
        "meal_windows": {k: list(v) for k, v in MEAL_WINDOWS.items()},
    }


def _cart_payload(conn):
    entries = cart_repo.get_cart_entries(conn, g.visitor_id)
    total_harga, total_kcal, total_qty = hitung_total_keranjang(entries)
    wishlist_ids = cart_repo.get_wishlist_ids(conn, g.visitor_id)
    budget = status_budget(g.visitor["daily_budget"], total_harga)
    items = [
        {
            "menu": entry.menu.to_dict(in_wishlist=entry.menu.id in wishlist_ids),
            "qty": entry.qty,
            "line_total": entry.line_total,
            "line_kcal": entry.line_kcal,
        }
        for entry in entries
    ]
    return {
        "data": items,
        "total": total_harga,
        "total_kcal": total_kcal,
        "total_qty": total_qty,
        "budget": budget,
    }


@api_bp.get("/health")
def health():
    return jsonify({"status": "ok"}), 200


@api_bp.get("/api/areas")
def list_areas():
    conn = get_db()
    areas = menu_repo.list_areas(conn)
    return jsonify(
        {
            "data": [
                {
                    "slug": a.slug,
                    "name": a.name,
                    "segment": a.segment,
                    "note": a.note,
                    "menu_count": a.menu_count,
                }
                for a in areas
            ]
        }
    )


@api_bp.get("/api/menu")
def list_menus():
    unknown_keys = set(request.args.keys()) - ALLOWED_MENU_PARAMS
    if unknown_keys:
        raise ApiError(
            400,
            "INVALID_QUERY",
            "Parameter pencarian tidak dikenal",
            [{"field": k, "message": "Parameter tidak valid"} for k in sorted(unknown_keys)],
        )

    conn = get_db()
    filters: dict = {}

    if "q" in request.args:
        q_val = request.args.get("q", "").strip()
        if len(q_val) > 100:
            raise ApiError(
                400,
                "INVALID_QUERY",
                "Kata kunci maksimal 100 karakter",
                [{"field": "q", "message": "Panjang maksimal 100 karakter"}],
            )
        if q_val:
            filters["q"] = q_val

    if "area" in request.args and request.args["area"].strip():
        area_slug = request.args["area"].strip().lower()
        if not menu_repo.area_slug_exists(conn, area_slug):
            raise ApiError(
                400,
                "INVALID_QUERY",
                "Area tidak dikenal",
                [{"field": "area", "message": "Slug area tidak terdaftar"}],
            )
        filters["area"] = area_slug

    if "segment" in request.args and request.args["segment"].strip():
        seg = request.args["segment"].strip()
        if seg not in ALLOWED_SEGMENTS:
            raise ApiError(
                400,
                "INVALID_QUERY",
                "Segment tidak valid",
                [{"field": "segment", "message": "Pilih kampus_ui atau luar_kampus"}],
            )
        filters["segment"] = seg

    if "jenis" in request.args and request.args["jenis"].strip():
        jenis = request.args["jenis"].strip()
        if jenis not in ALLOWED_JENIS:
            raise ApiError(
                400,
                "INVALID_QUERY",
                "Jenis makanan tidak valid",
                [{"field": "jenis", "message": "Nilai jenis tidak dikenal"}],
            )
        filters["jenis"] = jenis

    if "vegetarian" in request.args and request.args["vegetarian"].strip():
        if _parse_bool_query(request.args["vegetarian"].strip(), "vegetarian"):
            filters["vegetarian"] = True

    if "pedas" in request.args and request.args["pedas"].strip():
        if _parse_bool_query(request.args["pedas"].strip(), "pedas"):
            filters["pedas"] = True

    if "favorit" in request.args and request.args["favorit"].strip():
        if _parse_bool_query(request.args["favorit"].strip(), "favorit"):
            filters["wishlist_visitor_id"] = g.visitor_id

    if "buka_sekarang" in request.args and request.args["buka_sekarang"].strip():
        if _parse_bool_query(request.args["buka_sekarang"].strip(), "buka_sekarang"):
            hhmm, _ = jakarta_now()
            filters["open_now_hhmm"] = hhmm

    if "harga_maks" in request.args and request.args["harga_maks"].strip():
        filters["harga_maks"] = _parse_non_neg_int(request.args["harga_maks"].strip(), "harga_maks")

    if "kkal_maks" in request.args and request.args["kkal_maks"].strip():
        filters["kkal_maks"] = _parse_non_neg_int(request.args["kkal_maks"].strip(), "kkal_maks")

    if "waktu" in request.args and request.args["waktu"].strip():
        waktu = request.args["waktu"].strip()
        if waktu not in ALLOWED_MEALS:
            raise ApiError(
                400,
                "INVALID_QUERY",
                "Waktu makan tidak valid",
                [{"field": "waktu", "message": "Pilih sarapan, siang, atau malam"}],
            )
        filters["waktu"] = waktu

    urut = request.args.get("urut", "nama").strip() or "nama"
    if urut not in ALLOWED_SORTS:
        raise ApiError(
            400,
            "INVALID_QUERY",
            "Urutan tidak valid",
            [{"field": "urut", "message": "Pilih harga, kkal, atau nama"}],
        )

    page = 1
    if "page" in request.args and request.args["page"].strip():
        page = _parse_non_neg_int(request.args["page"].strip(), "page")
        if page < 1:
            raise ApiError(
                400,
                "INVALID_QUERY",
                "Parameter page minimal 1",
                [{"field": "page", "message": "Minimal 1"}],
            )

    limit = 12
    if "limit" in request.args and request.args["limit"].strip():
        limit = _parse_non_neg_int(request.args["limit"].strip(), "limit")
        if limit < 1 or limit > 50:
            raise ApiError(
                400,
                "INVALID_QUERY",
                "Parameter limit harus 1 sampai 50",
                [{"field": "limit", "message": "Rentang 1 sampai 50"}],
            )

    if (page - 1) * limit > SQLITE_MAX_INT:
        raise ApiError(
            400,
            "INVALID_QUERY",
            "Parameter page terlalu besar",
            [{"field": "page", "message": "Nilai page melebihi batas"}],
        )

    items, total = menu_repo.query_menus(conn, filters, urut=urut, page=page, limit=limit)
    wishlist_ids = cart_repo.get_wishlist_ids(conn, g.visitor_id)
    total_pages = (total + limit - 1) // limit if total > 0 else 0
    _, today = jakarta_now()

    return jsonify(
        {
            "data": [_serialize_menu(item, wishlist_ids, today=today) for item in items],
            "meta": {
                "page": page,
                "limit": limit,
                "total": total,
                "total_pages": total_pages,
            },
        }
    )


@api_bp.get("/api/menu/<menu_id_raw>")
def get_menu_detail(menu_id_raw: str):
    menu_id = _parse_int_id(menu_id_raw, "menu_id")
    conn = get_db()
    item = menu_repo.get_menu_by_id(conn, menu_id)
    if item is None:
        raise ApiError(404, "NOT_FOUND", "Menu tidak ditemukan")
    wishlist_ids = cart_repo.get_wishlist_ids(conn, g.visitor_id)
    _, today = jakarta_now()
    return jsonify({"data": _serialize_menu(item, wishlist_ids, today=today)})


@api_bp.get("/api/vendors/<vendor_id_raw>")
def get_vendor_detail(vendor_id_raw: str):
    vendor_id = _parse_int_id(vendor_id_raw, "vendor_id")
    conn = get_db()
    res = menu_repo.get_vendor_with_menus(conn, vendor_id)
    if res is None:
        raise ApiError(404, "NOT_FOUND", "Warung atau kantin tidak ditemukan")
    vendor, menus = res
    wishlist_ids = cart_repo.get_wishlist_ids(conn, g.visitor_id)
    return jsonify(
        {
            "data": {
                "id": vendor.id,
                "name": vendor.name,
                "vendor_type": vendor.vendor_type,
                "area": {
                    "slug": vendor.area_slug,
                    "name": vendor.area_name,
                    "segment": vendor.segment,
                },
                "location_note": vendor.location_note,
                "open_time": vendor.open_time,
                "close_time": vendor.close_time,
                "menus": [m.to_dict(in_wishlist=m.id in wishlist_ids) for m in menus],
            }
        }
    )


@api_bp.get("/api/budget")
def get_budget():
    conn = get_db()
    entries = cart_repo.get_cart_entries(conn, g.visitor_id)
    total_harga, _, _ = hitung_total_keranjang(entries)
    return jsonify(status_budget(g.visitor["daily_budget"], total_harga))


@api_bp.put("/api/budget")
def update_budget():
    data = _require_json_body()
    allowed_fields = {"daily_budget", "target_kcal"}
    unknown = set(data.keys()) - allowed_fields
    if unknown:
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            "Field tidak dikenal",
            [{"field": k, "message": "Field tidak diizinkan"} for k in sorted(unknown)],
        )

    daily_budget = None
    target_kcal = None
    details = []

    if "daily_budget" in data:
        val = data["daily_budget"]
        if isinstance(val, bool) or not isinstance(val, int) or val < 0 or val > MAX_DAILY_BUDGET:
            details.append({"field": "daily_budget", "message": f"Budget harian harus antara 0 sampai {MAX_DAILY_BUDGET:,}".replace(",", ".")})
        else:
            daily_budget = val

    if "target_kcal" in data:
        val = data["target_kcal"]
        if isinstance(val, bool) or not isinstance(val, int) or val < 500 or val > 6000:
            details.append({"field": "target_kcal", "message": "Target kkal harus antara 500 sampai 6000"})
        else:
            target_kcal = val

    if daily_budget is None and target_kcal is None and not details:
        details.append({"field": "daily_budget", "message": "Isi daily_budget atau target_kcal"})

    if details:
        raise ApiError(400, "VALIDATION_ERROR", "Data tidak valid", details)

    conn = get_db()
    g.visitor = cart_repo.update_visitor_budget(
        conn,
        g.visitor_id,
        daily_budget=daily_budget,
        target_kcal=target_kcal,
    )
    entries = cart_repo.get_cart_entries(conn, g.visitor_id)
    total_harga, _, _ = hitung_total_keranjang(entries)
    return jsonify(
        {
            **status_budget(g.visitor["daily_budget"], total_harga),
            "target_kcal": g.visitor["target_kcal"],
        }
    )


@api_bp.get("/api/cart")
def get_cart():
    conn = get_db()
    return jsonify(_cart_payload(conn))


@api_bp.post("/api/cart")
def add_to_cart():
    data = _require_json_body()
    menu_item_id = data.get("menu_item_id")
    qty = data.get("qty", 1)

    details = []
    if isinstance(menu_item_id, bool) or not isinstance(menu_item_id, int) or menu_item_id < 1 or menu_item_id > SQLITE_MAX_INT:
        details.append({"field": "menu_item_id", "message": "menu_item_id harus bilangan bulat positif"})
    if isinstance(qty, bool) or not isinstance(qty, int) or qty < 1 or qty > 20:
        details.append({"field": "qty", "message": "Jumlah harus 1 sampai 20"})
    if details:
        raise ApiError(400, "VALIDATION_ERROR", "Data tidak valid", details)

    conn = get_db()
    if menu_repo.get_menu_by_id(conn, menu_item_id) is None:
        raise ApiError(404, "NOT_FOUND", "Menu tidak ditemukan")

    cart_repo.add_or_increment_cart(conn, g.visitor_id, menu_item_id, qty)
    return jsonify(_cart_payload(conn)), 201


@api_bp.patch("/api/cart/<menu_id_raw>")
def patch_cart_item(menu_id_raw: str):
    data = _require_json_body()
    menu_id = _parse_int_id(menu_id_raw, "menu_id")
    qty = data.get("qty")
    if isinstance(qty, bool) or not isinstance(qty, int) or qty < 1 or qty > 20:
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            "Data tidak valid",
            [{"field": "qty", "message": "Jumlah harus 1 sampai 20"}],
        )

    conn = get_db()
    if not cart_repo.set_cart_qty(conn, g.visitor_id, menu_id, qty):
        raise ApiError(404, "NOT_FOUND", "Menu tidak ada di keranjang")
    return jsonify(_cart_payload(conn))


@api_bp.delete("/api/cart/<menu_id_raw>")
def delete_cart_item(menu_id_raw: str):
    if request.content_length and not request.is_json:
        raise ApiError(415, "UNSUPPORTED_MEDIA_TYPE", "Permintaan harus bertipe application/json")
    menu_id = _parse_int_id(menu_id_raw, "menu_id")
    conn = get_db()
    if not cart_repo.remove_cart_item(conn, g.visitor_id, menu_id):
        raise ApiError(404, "NOT_FOUND", "Menu tidak ada di keranjang")
    return jsonify(_cart_payload(conn))


@api_bp.delete("/api/cart")
def delete_cart():
    if request.content_length and not request.is_json:
        raise ApiError(415, "UNSUPPORTED_MEDIA_TYPE", "Permintaan harus bertipe application/json")
    conn = get_db()
    cart_repo.clear_cart(conn, g.visitor_id)
    return jsonify(_cart_payload(conn))


@api_bp.get("/api/wishlist")
def get_wishlist():
    conn = get_db()
    items = cart_repo.get_wishlist_items(conn, g.visitor_id)
    return jsonify(
        {
            "data": [item.to_dict(in_wishlist=True) for item in items],
            "ids": [item.id for item in items],
        }
    )


@api_bp.put("/api/wishlist/<menu_id_raw>")
def put_wishlist(menu_id_raw: str):
    if request.content_length and not request.is_json:
        raise ApiError(415, "UNSUPPORTED_MEDIA_TYPE", "Permintaan harus bertipe application/json")
    menu_id = _parse_int_id(menu_id_raw, "menu_id")
    conn = get_db()
    if menu_repo.get_menu_by_id(conn, menu_id) is None:
        raise ApiError(404, "NOT_FOUND", "Menu tidak ditemukan")
    cart_repo.add_wishlist(conn, g.visitor_id, menu_id)
    items = cart_repo.get_wishlist_items(conn, g.visitor_id)
    return jsonify(
        {
            "data": [item.to_dict(in_wishlist=True) for item in items],
            "ids": [item.id for item in items],
        }
    )


@api_bp.delete("/api/wishlist/<menu_id_raw>")
def delete_wishlist(menu_id_raw: str):
    if request.content_length and not request.is_json:
        raise ApiError(415, "UNSUPPORTED_MEDIA_TYPE", "Permintaan harus bertipe application/json")
    menu_id = _parse_int_id(menu_id_raw, "menu_id")
    conn = get_db()
    cart_repo.remove_wishlist(conn, g.visitor_id, menu_id)
    items = cart_repo.get_wishlist_items(conn, g.visitor_id)
    return jsonify(
        {
            "data": [item.to_dict(in_wishlist=True) for item in items],
            "ids": [item.id for item in items],
        }
    )


def _validate_randomize_filters(raw_filters: dict | None, conn) -> dict:
    if raw_filters is None:
        return {}
    if not isinstance(raw_filters, dict):
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            "Data tidak valid",
            [{"field": "filters", "message": "filters harus berupa objek"}],
        )
    out: dict = {}
    if raw_filters.get("area"):
        area_slug = str(raw_filters["area"]).strip().lower()
        if not menu_repo.area_slug_exists(conn, area_slug):
            raise ApiError(400, "VALIDATION_ERROR", "Area tidak dikenal")
        out["area"] = area_slug
    if raw_filters.get("segment"):
        seg = str(raw_filters["segment"]).strip()
        if seg not in ALLOWED_SEGMENTS:
            raise ApiError(400, "VALIDATION_ERROR", "Segment tidak valid")
        out["segment"] = seg
    if raw_filters.get("jenis"):
        jenis = str(raw_filters["jenis"]).strip()
        if jenis not in ALLOWED_JENIS:
            raise ApiError(400, "VALIDATION_ERROR", "Jenis makanan tidak valid")
        out["jenis"] = jenis
    if raw_filters.get("vegetarian") is True:
        out["vegetarian"] = True
    if raw_filters.get("pedas") is True:
        out["pedas"] = True
    return out


@api_bp.post("/api/randomize")
def randomize_menu():
    data = _require_json_body()
    meals = data.get("meals", ["siang"])
    mode = data.get("mode", "acak")
    raw_filters = data.get("filters")

    details = []
    if (
        not isinstance(meals, list)
        or not meals
        or any(not isinstance(m, str) or m not in ALLOWED_MEALS for m in meals)
    ):
        details.append({"field": "meals", "message": "Pilih minimal satu dari sarapan, siang, malam"})
    if mode not in ("acak", "kenyang"):
        details.append({"field": "mode", "message": "mode harus acak atau kenyang"})
    if details:
        raise ApiError(400, "VALIDATION_ERROR", "Data tidak valid", details)

    # Hilangkan duplikasi sambil mempertahankan urutan
    unique_meals = list(dict.fromkeys(meals))

    conn = get_db()
    filters = _validate_randomize_filters(raw_filters, conn)
    entries = cart_repo.get_cart_entries(conn, g.visitor_id)
    spent, _, _ = hitung_total_keranjang(entries)
    remaining = max(0, g.visitor["daily_budget"] - spent)

    kandidat = menu_repo.list_candidates_by_meal_times(conn, unique_meals, filters)
    cheapest = hitung_kombinasi_termurah(kandidat)

    if cheapest is None:
        return jsonify(
            {
                "data": None,
                "reason": "TIDAK_ADA_KANDIDAT",
                "cheapest_total": 0,
                "shortfall": 0,
            }
        )

    if mode == "kenyang":
        picked = kombinasi_kenyang(kandidat, remaining, g.visitor["target_kcal"], unit=100)
        if picked is None:
            # Cek apakah penyebabnya budget kurang atau target_kcal terlalu kecil
            kandidat_kcal = {
                w: [m for m in items if m.kcal is not None]
                for w, items in kandidat.items()
            }
            cheapest_kcal = hitung_kombinasi_termurah(kandidat_kcal)
            if cheapest_kcal is None:
                return jsonify(
                    {
                        "data": None,
                        "reason": "TIDAK_ADA_KANDIDAT",
                        "cheapest_total": cheapest,
                        "shortfall": max(0, cheapest - remaining),
                    }
                )
            if cheapest_kcal <= remaining:
                return jsonify(
                    {
                        "data": None,
                        "reason": "TARGET_KALORI_TIDAK_SESUAI",
                        "target_kcal": g.visitor["target_kcal"],
                        "cheapest_total": cheapest_kcal,
                        "shortfall": 0,
                    }
                )
            return jsonify(
                {
                    "data": None,
                    "reason": "BUDGET_TIDAK_CUKUP",
                    "cheapest_total": cheapest_kcal,
                    "shortfall": max(0, cheapest_kcal - remaining),
                }
            )
    else:
        picked = acak_menu(kandidat, remaining)
        if picked is None:
            return jsonify(
                {
                    "data": None,
                    "reason": "BUDGET_TIDAK_CUKUP",
                    "cheapest_total": cheapest,
                    "shortfall": max(0, cheapest - remaining),
                }
            )

    wishlist_ids = cart_repo.get_wishlist_ids(conn, g.visitor_id)
    total_cost = sum(item.price_max for item in picked.values())
    total_kcal = sum(item.kcal or 0 for item in picked.values())
    return jsonify(
        {
            "data": {
                "items": {
                    w: item.to_dict(in_wishlist=item.id in wishlist_ids)
                    for w, item in picked.items()
                },
                "total": total_cost,
                "total_kcal": total_kcal,
                "remaining_after": remaining - total_cost,
                "mode": mode,
            }
        }
    )


@api_bp.get("/api/plan")
def get_plan():
    conn = get_db()
    plan_map = plan_repo.get_weekly_plan_map(conn, g.visitor_id)
    days_data = plan_repo.serialize_weekly_plan(
        plan_map,
        daily_budget=g.visitor["daily_budget"],
    )
    return jsonify(_plan_response(days_data, g.visitor["daily_budget"]))


@api_bp.put("/api/plan/<hari_raw>/<waktu>")
def put_plan_slot(hari_raw: str, waktu: str):
    data = _require_json_body()
    if not (hari_raw.isascii() and hari_raw.isdigit()) or not (0 <= int(hari_raw) <= 6):
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            "Hari harus 0 (Senin) sampai 6 (Minggu)",
            [{"field": "hari", "message": "Rentang 0 sampai 6"}],
        )
    if waktu not in ALLOWED_MEALS:
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            "Waktu makan tidak valid",
            [{"field": "waktu", "message": "Pilih sarapan, siang, atau malam"}],
        )

    menu_item_id = data.get("menu_item_id")
    if isinstance(menu_item_id, bool) or not isinstance(menu_item_id, int) or menu_item_id < 1 or menu_item_id > SQLITE_MAX_INT:
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            "Data tidak valid",
            [{"field": "menu_item_id", "message": "menu_item_id harus bilangan bulat positif"}],
        )

    conn = get_db()
    menu = menu_repo.get_menu_by_id(conn, menu_item_id)
    if menu is None:
        raise ApiError(404, "NOT_FOUND", "Menu tidak ditemukan")

    if waktu not in menu.meal_times:
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            f"Menu ini tidak tersedia untuk waktu makan {waktu}.",
            [{"field": "menu_item_id", "message": "Pilih menu yang tersedia pada waktu makan tersebut"}],
        )

    plan_repo.upsert_plan_slot(conn, g.visitor_id, int(hari_raw), waktu, menu_item_id)
    plan_map = plan_repo.get_weekly_plan_map(conn, g.visitor_id)
    days_data = plan_repo.serialize_weekly_plan(
        plan_map,
        daily_budget=g.visitor["daily_budget"],
    )
    return jsonify(_plan_response(days_data, g.visitor["daily_budget"]))


@api_bp.delete("/api/plan/<hari_raw>/<waktu>")
def delete_plan_slot(hari_raw: str, waktu: str):
    if request.content_length and not request.is_json:
        raise ApiError(415, "UNSUPPORTED_MEDIA_TYPE", "Permintaan harus bertipe application/json")
    if not (hari_raw.isascii() and hari_raw.isdigit()) or not (0 <= int(hari_raw) <= 6):
        raise ApiError(400, "VALIDATION_ERROR", "Hari harus 0 sampai 6")
    if waktu not in ALLOWED_MEALS:
        raise ApiError(400, "VALIDATION_ERROR", "Waktu makan tidak valid")

    conn = get_db()
    plan_repo.delete_plan_slot(conn, g.visitor_id, int(hari_raw), waktu)
    plan_map = plan_repo.get_weekly_plan_map(conn, g.visitor_id)
    days_data = plan_repo.serialize_weekly_plan(
        plan_map,
        daily_budget=g.visitor["daily_budget"],
    )
    return jsonify(_plan_response(days_data, g.visitor["daily_budget"]))


@api_bp.post("/api/plan/generate")
def generate_plan():
    data = _require_json_body()
    overwrite = data.get("overwrite", False)
    if not isinstance(overwrite, bool):
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            "Data tidak valid",
            [{"field": "overwrite", "message": "overwrite harus bernilai boolean"}],
        )
    raw_filters = data.get("filters")

    conn = get_db()
    filters = _validate_randomize_filters(raw_filters, conn)
    kandidat = menu_repo.list_candidates_by_meal_times(conn, list(MEAL_SLOTS), filters)
    existing = plan_repo.get_weekly_plan_map(conn, g.visitor_id)

    slots_needed = set(MEAL_SLOTS) if overwrite else {
        w for day in range(7) for w in MEAL_SLOTS if w not in existing.get(day, {})
    }
    if slots_needed and any(not kandidat.get(w) for w in slots_needed):
        return jsonify({"data": None, "reason": "TIDAK_ADA_KANDIDAT"})

    results = buat_jadwal_mingguan(
        kandidat,
        g.visitor["daily_budget"],
        existing_plan=existing,
        overwrite=overwrite,
    )
    kurang_map = plan_repo.apply_generated_plan(conn, g.visitor_id, results, overwrite=overwrite)
    updated_map = plan_repo.get_weekly_plan_map(conn, g.visitor_id)
    days_data = plan_repo.serialize_weekly_plan(
        updated_map,
        budget_kurang_days=kurang_map,
        daily_budget=g.visitor["daily_budget"],
    )
    return jsonify(_plan_response(days_data, g.visitor["daily_budget"]))


@api_bp.get("/api/checkout-links")
def get_checkout_links():
    conn = get_db()
    links = cart_repo.get_checkout_links_for_cart(conn, g.visitor_id)
    return jsonify({"data": links})


@api_bp.post("/api/checkout-links")
def log_checkout_link():
    data = _require_json_body()
    vendor_id = data.get("vendor_id")
    platform = data.get("platform")
    details = []
    if isinstance(vendor_id, bool) or not isinstance(vendor_id, int) or vendor_id < 1 or vendor_id > SQLITE_MAX_INT:
        details.append({"field": "vendor_id", "message": "vendor_id harus bilangan bulat positif"})
    if platform not in ("gofood", "grabfood"):
        details.append({"field": "platform", "message": "platform harus gofood atau grabfood"})
    if details:
        raise ApiError(400, "VALIDATION_ERROR", "Data tidak valid", details)

    conn = get_db()
    if menu_repo.get_vendor_with_menus(conn, vendor_id) is None:
        raise ApiError(404, "NOT_FOUND", "Warung tidak ditemukan")
    cart_repo.record_checkout_click(conn, g.visitor_id, vendor_id, platform)
    return jsonify({"data": {"recorded": True}}), 201


@api_bp.post("/api/price-reports")
def create_price_report():
    data = _require_json_body()
    menu_item_id = data.get("menu_item_id")
    catatan_raw = data.get("catatan")

    details = []
    if isinstance(menu_item_id, bool) or not isinstance(menu_item_id, int) or menu_item_id < 1 or menu_item_id > SQLITE_MAX_INT:
        details.append({"field": "menu_item_id", "message": "menu_item_id harus bilangan bulat positif"})

    catatan = catatan_raw.strip() if isinstance(catatan_raw, str) else ""
    if not isinstance(catatan_raw, str) or not catatan or len(catatan) > 300:
        details.append({"field": "catatan", "message": "Catatan harga baru wajib diisi (1 sampai 300 karakter)"})

    if details:
        raise ApiError(400, "VALIDATION_ERROR", "Data tidak valid", details)

    conn = get_db()
    if menu_repo.get_menu_by_id(conn, menu_item_id) is None:
        raise ApiError(404, "NOT_FOUND", "Menu tidak ditemukan")

    if cart_repo.count_today_price_reports(conn, g.visitor_id) >= 10:
        raise ApiError(
            429,
            "RATE_LIMITED",
            "Batas laporan harga harian (10 laporan) sudah tercapai. Silakan coba lagi besok.",
        )

    created = cart_repo.create_price_report(conn, g.visitor_id, menu_item_id, catatan)
    return jsonify({"data": {"id": created["id"], "menu_item_id": created["menu_item_id"], "catatan": created["catatan"]}}), 201


@api_bp.post("/api/visitor/reset")
def reset_visitor():
    _require_json_body()
    conn = get_db()
    g.visitor = cart_repo.reset_visitor_data(conn, g.visitor_id)
    return jsonify({"data": {"reset": True, "daily_budget": g.visitor["daily_budget"]}})
