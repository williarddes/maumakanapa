import json
import random
import uuid
from flask import Flask, jsonify, render_template, request
from db import DAYS_OF_WEEK, get_connection, init_db

app = Flask(__name__)
app.config["JSON_AS_ASCII"] = False

# Ensure DB exists on startup
init_db()


def row_to_dict(row):
    return dict(row) if row is not None else None


def buat_jadwal_otomatis(kandidat, budget):
    """Isi jadwal sesuai prioritas, sambil menyisihkan biaya slot berikutnya."""
    prioritas = ["Makan Siang", "Sarapan", "Makan Malam"]
    jadwal = {slot: None for slot in prioritas}
    if not kandidat:
        return jadwal

    harga_minimum = min(menu["default_price"] for menu in kandidat)
    jumlah_makan = min(3, budget // harga_minimum)
    sisa = budget
    terpilih = []
    for i in range(jumlah_makan):
        # Cadangkan harga termurah agar slot berikutnya tetap dapat terisi.
        cadangan = harga_minimum * (jumlah_makan - i - 1)
        pilihan = [menu for menu in kandidat if menu["default_price"] <= sisa - cadangan]
        # Dahulukan Makanan Berat dari menu yang sudah lolos preferensi dan budget.
        makanan_berat = [menu for menu in pilihan if menu["category"] == "Makanan Berat"]
        if makanan_berat:
            pilihan = makanan_berat
        # Utamakan menu berbeda jika masih sesuai budget.
        pilihan_baru = [menu for menu in pilihan if menu["id"] not in terpilih]
        if pilihan_baru:
            pilihan = pilihan_baru
        menu = random.choice(pilihan)
        jadwal[prioritas[i]] = menu
        terpilih.append(menu["id"])
        sisa -= menu["default_price"]
    return jadwal


def get_full_state(conn):
    cart_rows = conn.execute(
        """
        SELECT c.id AS cart_id, c.food_id, c.quantity, c.note,
               f.name, f.location_name, f.area_code, f.default_price, f.price_min,
               f.price_max, f.calories, f.image_url, f.warung_name
        FROM cart_items c
        JOIN foods f ON f.id = c.food_id
        ORDER BY c.created_at DESC, c.id DESC
        """
    ).fetchall()
    cart_items = [dict(r) for r in cart_rows]
    subtotal = sum(item["default_price"] * item["quantity"] for item in cart_items)
    cart_calories = sum(item["calories"] * item["quantity"] for item in cart_items)
    cart_count = sum(item["quantity"] for item in cart_items)

    wishlist_rows = conn.execute(
        """
        SELECT w.id AS wishlist_id, w.food_id,
               f.name, f.location_name, f.area_code, f.default_price, f.price_min,
               f.price_max, f.calories, f.image_url, f.warung_name, f.special_tags
        FROM wishlist_items w
        JOIN foods f ON f.id = w.food_id
        ORDER BY w.created_at DESC, w.id DESC
        """
    ).fetchall()
    wishlist_items = [dict(r) for r in wishlist_rows]
    wishlist_ids = [item["food_id"] for item in wishlist_items]

    sched_rows = conn.execute(
        """
        SELECT m.id, m.day_of_week, m.day_index, m.meal_slot, m.food_id,
               m.custom_title, m.estimated_cost, m.calories,
               f.image_url, f.location_name, f.warung_name
        FROM meal_schedule m
        LEFT JOIN foods f ON f.id = m.food_id
        ORDER BY m.day_index ASC,
                 CASE m.meal_slot
                     WHEN 'Sarapan' THEN 1
                     WHEN 'Makan Siang' THEN 2
                     WHEN 'Makan Malam' THEN 3
                     ELSE 4
                 END
        """
    ).fetchall()
    schedule_by_day = {}
    for full_day, short_day, idx in DAYS_OF_WEEK:
        schedule_by_day[full_day] = {
            "day": full_day,
            "short": short_day,
            "day_index": idx,
            "slots": [],
            "total_cost": 0,
            "total_calories": 0,
        }
    for r in sched_rows:
        item = dict(r)
        d = schedule_by_day.get(item["day_of_week"])
        if d:
            d["slots"].append(item)
            d["total_cost"] += item["estimated_cost"] or 0
            d["total_calories"] += item["calories"] or 0

    budget_row = dict(conn.execute("SELECT * FROM budget_settings WHERE id = 1").fetchone())
    daily_budget = max(budget_row["daily_budget"], 0)
    spent_today = max(budget_row["spent_today"], 0)
    remaining = daily_budget - spent_today
    percent_used = round((spent_today / daily_budget) * 100, 1) if daily_budget > 0 else 100
    budget = {
        "daily_budget": daily_budget,
        "spent_today": spent_today,
        "remaining": remaining,
        "percent_used": min(max(percent_used, 0), 100),
        "is_over_budget": remaining < 0,
        "calorie_goal": budget_row["calorie_goal"],
    }

    profile = dict(conn.execute("SELECT * FROM user_profile WHERE id = 1").fetchone())

    order_rows = conn.execute(
        "SELECT * FROM orders ORDER BY id DESC LIMIT 15"
    ).fetchall()
    orders = []
    for r in order_rows:
        o = dict(r)
        try:
            o["items"] = json.loads(o["items_json"])
        except Exception:
            o["items"] = []
        orders.append(o)

    return {
        "cart": {
            "items": cart_items,
            "subtotal": subtotal,
            "total_calories": cart_calories,
            "count": cart_count,
        },
        "wishlist": {
            "items": wishlist_items,
            "ids": wishlist_ids,
        },
        "schedule": list(schedule_by_day.values()),
        "budget": budget,
        "profile": profile,
        "orders": orders,
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/state", methods=["GET"])
def api_state():
    conn = get_connection()
    try:
        return jsonify(get_full_state(conn))
    finally:
        conn.close()


@app.route("/api/foods", methods=["GET"])
def api_foods():
    q = (request.args.get("q") or "").strip().lower()
    zone = (request.args.get("zone") or "all").strip()
    area = (request.args.get("area") or "all").strip().lower()
    tag = (request.args.get("tag") or "").strip()
    category = (request.args.get("category") or "").strip()
    max_price = request.args.get("max_price", type=int)
    max_cal = request.args.get("max_cal", type=int)
    wishlist_only = request.args.get("wishlist_only") == "1"

    conn = get_connection()
    try:
        query = "SELECT f.* FROM foods f"
        conditions = []
        params = []

        if wishlist_only:
            query += " JOIN wishlist_items w ON w.food_id = f.id"

        if zone in ("dalam_kampus", "luar_kampus"):
            conditions.append("f.zone_type = ?")
            params.append(zone)

        if area and area != "all":
            conditions.append("LOWER(f.area_code) = ?")
            params.append(area)

        if tag:
            if tag == "Vegetarian":
                conditions.append("f.is_vegetarian = 1")
            elif tag == "Pedas":
                conditions.append("f.is_spicy = 1")
            else:
                conditions.append("LOWER(f.special_tags) LIKE ?")
                params.append(f"%{tag.lower()}%")

        if category and category != "all":
            conditions.append("LOWER(f.category) LIKE ?")
            params.append(f"%{category.lower()}%")

        if max_price is not None and max_price > 0:
            conditions.append("f.default_price <= ?")
            params.append(max_price)

        if max_cal is not None and max_cal > 0:
            conditions.append("f.calories <= ?")
            params.append(max_cal)

        if q:
            like = f"%{q}%"
            conditions.append(
                "(LOWER(f.name) LIKE ? OR LOWER(f.description) LIKE ? OR "
                "LOWER(f.location_name) LIKE ? OR LOWER(f.warung_name) LIKE ? OR "
                "LOWER(f.category) LIKE ? OR LOWER(f.special_tags) LIKE ?)"
            )
            params.extend([like, like, like, like, like, like])

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY CASE WHEN f.zone_type = 'dalam_kampus' THEN 0 ELSE 1 END, f.rating DESC, f.default_price ASC"

        rows = conn.execute(query, params).fetchall()
        foods = [dict(r) for r in rows]
        return jsonify({"foods": foods, "count": len(foods)})
    finally:
        conn.close()


@app.route("/api/randomizer", methods=["GET"])
def api_randomizer():
    area = (request.args.get("area") or "all").strip().lower()
    food_type = (request.args.get("food_type") or "all").strip().lower()
    max_cal = request.args.get("max_cal", type=int)

    conn = get_connection()
    try:
        budget_row = dict(conn.execute("SELECT * FROM budget_settings WHERE id = 1").fetchone())
        remaining = budget_row["daily_budget"] - budget_row["spent_today"]
        effective_budget = max(remaining, 0)

        base_query = "SELECT * FROM foods WHERE 1=1"
        params = []
        if area and area != "all":
            base_query += " AND LOWER(area_code) = ?"
            params.append(area)
        if food_type and food_type != "all":
            if food_type == "vegetarian":
                base_query += " AND is_vegetarian = 1"
            elif food_type == "pedas":
                base_query += " AND is_spicy = 1"
            else:
                base_query += " AND (LOWER(category) LIKE ? OR LOWER(name) LIKE ? OR LOWER(special_tags) LIKE ?)"
                like = f"%{food_type}%"
                params.extend([like, like, like])
        if max_cal and max_cal > 0:
            base_query += " AND calories <= ?"
            params.append(max_cal)

        candidates = [dict(r) for r in conn.execute(base_query, params).fetchall()]
        if not candidates:
            return jsonify({
                "error": "Tidak ada menu yang sesuai dengan filter yang dipilih. Coba ubah lokasi atau jenis makanan."
            }), 404

        affordable = [f for f in candidates if f["default_price"] <= effective_budget]
        within_budget = True
        if not affordable:
            within_budget = False
            candidates_sorted = sorted(candidates, key=lambda x: x["default_price"])
            pool = candidates_sorted[:5]
        else:
            pool = affordable

        picked = random.choice(pool)
        # Try finding a drink/snack combo if plenty of remaining budget exists
        combo_addon = None
        leftover_after_pick = effective_budget - picked["default_price"]
        if within_budget and leftover_after_pick >= 10000:
            addons = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM foods WHERE id != ? AND default_price <= ? AND (category IN ('Minuman & Kopi', 'Jajanan Pasar & Roti', 'Cemilan & Snack'))",
                    (picked["id"], leftover_after_pick),
                ).fetchall()
            ]
            if addons:
                combo_addon = random.choice(addons)

        return jsonify(
            {
                "food": picked,
                "combo_addon": combo_addon,
                "remaining_budget": remaining,
                "within_budget": within_budget,
                "message": (
                    f"Pas banget sama sisa budgetmu Rp{effective_budget:,}!".replace(",", ".")
                    if within_budget
                    else f"Sisa budgetmu Rp{effective_budget:,}, ini opsi paling hemat mendekati sisa uangmu!".replace(",", ".")
                ),
            }
        )
    finally:
        conn.close()


@app.route("/api/cart", methods=["POST"])
def api_cart_add():
    data = request.get_json(silent=True) or {}
    food_id = data.get("food_id")
    qty = int(data.get("quantity", 1))
    if not food_id or qty < 1:
        return jsonify({"error": "food_id dan quantity valid diperlukan"}), 400

    conn = get_connection()
    try:
        food = conn.execute("SELECT id FROM foods WHERE id = ?", (food_id,)).fetchone()
        if not food:
            return jsonify({"error": "Menu tidak ditemukan"}), 404

        existing = conn.execute("SELECT quantity FROM cart_items WHERE food_id = ?", (food_id,)).fetchone()
        if existing:
            conn.execute(
                "UPDATE cart_items SET quantity = quantity + ? WHERE food_id = ?",
                (qty, food_id),
            )
        else:
            conn.execute(
                "INSERT INTO cart_items (food_id, quantity) VALUES (?, ?)",
                (food_id, qty),
            )
        conn.commit()
        return jsonify(get_full_state(conn))
    finally:
        conn.close()


@app.route("/api/cart/<int:food_id>", methods=["PATCH", "DELETE"])
def api_cart_modify(food_id):
    conn = get_connection()
    try:
        if request.method == "DELETE":
            conn.execute("DELETE FROM cart_items WHERE food_id = ?", (food_id,))
        else:
            data = request.get_json(silent=True) or {}
            if "delta" in data:
                existing = conn.execute("SELECT quantity FROM cart_items WHERE food_id = ?", (food_id,)).fetchone()
                if existing:
                    new_qty = existing["quantity"] + int(data["delta"])
                    if new_qty <= 0:
                        conn.execute("DELETE FROM cart_items WHERE food_id = ?", (food_id,))
                    else:
                        conn.execute("UPDATE cart_items SET quantity = ? WHERE food_id = ?", (new_qty, food_id))
            elif "quantity" in data:
                new_qty = int(data["quantity"])
                if new_qty <= 0:
                    conn.execute("DELETE FROM cart_items WHERE food_id = ?", (food_id,))
                else:
                    conn.execute("UPDATE cart_items SET quantity = ? WHERE food_id = ?", (new_qty, food_id))
        conn.commit()
        return jsonify(get_full_state(conn))
    finally:
        conn.close()


@app.route("/api/wishlist/toggle", methods=["POST"])
def api_wishlist_toggle():
    data = request.get_json(silent=True) or {}
    food_id = data.get("food_id")
    if not food_id:
        return jsonify({"error": "food_id diperlukan"}), 400

    conn = get_connection()
    try:
        existing = conn.execute("SELECT id FROM wishlist_items WHERE food_id = ?", (food_id,)).fetchone()
        if existing:
            conn.execute("DELETE FROM wishlist_items WHERE food_id = ?", (food_id,))
            added = False
        else:
            conn.execute("INSERT INTO wishlist_items (food_id) VALUES (?)", (food_id,))
            added = True
        conn.commit()
        state = get_full_state(conn)
        state["toggled_added"] = added
        return jsonify(state)
    finally:
        conn.close()


@app.route("/api/schedule", methods=["POST"])
def api_schedule_update():
    data = request.get_json(silent=True) or {}
    day_of_week = data.get("day_of_week")
    meal_slot = data.get("meal_slot")
    food_id = data.get("food_id")

    valid_days = {d[0]: d[2] for d in DAYS_OF_WEEK}
    if day_of_week not in valid_days or meal_slot not in ("Sarapan", "Makan Siang", "Makan Malam"):
        return jsonify({"error": "Hari atau slot makan tidak valid"}), 400

    conn = get_connection()
    try:
        if food_id is None:
            conn.execute(
                """
                INSERT INTO meal_schedule (day_of_week, day_index, meal_slot, food_id, custom_title, estimated_cost, calories)
                VALUES (?, ?, ?, NULL, '', 0, 0)
                ON CONFLICT(day_of_week, meal_slot) DO UPDATE SET
                    food_id = NULL, custom_title = '', estimated_cost = 0, calories = 0
                """,
                (day_of_week, valid_days[day_of_week], meal_slot),
            )
        else:
            food = conn.execute(
                "SELECT id, name, default_price, calories FROM foods WHERE id = ?",
                (food_id,),
            ).fetchone()
            if not food:
                return jsonify({"error": "Menu tidak ditemukan"}), 404
            conn.execute(
                """
                INSERT INTO meal_schedule (day_of_week, day_index, meal_slot, food_id, custom_title, estimated_cost, calories)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(day_of_week, meal_slot) DO UPDATE SET
                    food_id = excluded.food_id,
                    custom_title = excluded.custom_title,
                    estimated_cost = excluded.estimated_cost,
                    calories = excluded.calories
                """,
                (
                    day_of_week,
                    valid_days[day_of_week],
                    meal_slot,
                    food["id"],
                    food["name"],
                    food["default_price"],
                    food["calories"],
                ),
            )
        conn.commit()
        return jsonify(get_full_state(conn))
    finally:
        conn.close()


@app.route("/api/schedule/generate", methods=["POST"])
def api_schedule_generate():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Kirim hari dan budget dalam objek JSON."}), 400

    day_of_week = data.get("day_of_week")
    budget = data.get("budget")
    valid_days = {d[0]: d[2] for d in DAYS_OF_WEEK}
    if not isinstance(day_of_week, str) or day_of_week not in valid_days:
        return jsonify({"error": "Pilih hari yang valid untuk menyusun jadwal."}), 400
    if type(budget) is not int or budget < 0:
        return jsonify({"error": "Budget jadwal harus berupa bilangan bulat nol atau lebih."}), 400

    conn = get_connection()
    try:
        # Minuman, camilan, dan stok bahan tidak menggantikan menu makan utama.
        kategori_utama = ["Makanan Berat", "Mie & Bakso", "Warteg & Rumahan",
                          "Soto & Kuah", "Street Food", "Cepat Saji"]
        kandidat = [dict(r) for r in conn.execute("SELECT * FROM foods WHERE default_price > 0").fetchall()]
        kandidat = [menu for menu in kandidat if menu["category"] in kategori_utama]
        profile = conn.execute("SELECT dietary_pref FROM user_profile WHERE id = 1").fetchone()
        preferensi = profile["dietary_pref"]
        if preferensi == "Vegetarian":
            kandidat = [menu for menu in kandidat if menu["is_vegetarian"]]
        elif preferensi == "Hemat Anak Kos":
            kandidat = [menu for menu in kandidat if menu["default_price"] <= 16000]
        elif preferensi == "Pedas Lovers":
            kandidat = [menu for menu in kandidat if menu["is_spicy"]]
        if not kandidat:
            return jsonify({"error": "Tidak ada menu makan utama yang sesuai preferensimu. Coba ubah preferensi di Pengaturan."}), 404

        jadwal = buat_jadwal_otomatis(kandidat, budget)
        menu_terpilih = [menu for menu in jadwal.values() if menu is not None]
        if not menu_terpilih:
            minimum = min(menu["default_price"] for menu in kandidat)
            minimum_rupiah = f"Rp{minimum:,}".replace(",", ".")
            return jsonify({"error": f"Budget belum cukup untuk satu menu. Siapkan minimal {minimum_rupiah} sesuai preferensimu."}), 400

        for slot, menu in jadwal.items():
            conn.execute(
                """
                INSERT INTO meal_schedule (day_of_week, day_index, meal_slot, food_id, custom_title, estimated_cost, calories)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(day_of_week, meal_slot) DO UPDATE SET
                    food_id = excluded.food_id, custom_title = excluded.custom_title,
                    estimated_cost = excluded.estimated_cost, calories = excluded.calories
                """,
                (day_of_week, valid_days[day_of_week], slot,
                 menu["id"] if menu else None, menu["name"] if menu else "-",
                 menu["default_price"] if menu else 0, menu["calories"] if menu else 0),
            )
        conn.commit()
        result = get_full_state(conn)
        result["generated_schedule"] = {
            "day_of_week": day_of_week, "budget": budget, "preference": preferensi,
            "filled_slots": len(menu_terpilih),
            "total_cost": sum(menu["default_price"] for menu in menu_terpilih),
            "total_calories": sum(menu["calories"] for menu in menu_terpilih),
        }
        return jsonify(result)
    finally:
        conn.close()


@app.route("/api/budget", methods=["POST"])
def api_budget_update():
    data = request.get_json(silent=True) or {}
    conn = get_connection()
    try:
        current = dict(conn.execute("SELECT * FROM budget_settings WHERE id = 1").fetchone())
        daily_budget = int(data.get("daily_budget", current["daily_budget"]))
        spent_today = int(data.get("spent_today", current["spent_today"]))
        calorie_goal = int(data.get("calorie_goal", current["calorie_goal"]))

        if data.get("reset_spent"):
            spent_today = 0

        daily_budget = max(0, daily_budget)
        spent_today = max(0, spent_today)
        calorie_goal = max(500, calorie_goal)

        conn.execute(
            """
            UPDATE budget_settings
            SET daily_budget = ?, spent_today = ?, calorie_goal = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = 1
            """,
            (daily_budget, spent_today, calorie_goal),
        )
        conn.commit()
        return jsonify(get_full_state(conn))
    finally:
        conn.close()


@app.route("/api/checkout", methods=["POST"])
def api_checkout():
    data = request.get_json(silent=True) or {}
    platform = data.get("platform", "GoFood")
    if platform not in ("GoFood", "GrabFood"):
        platform = "GoFood"

    conn = get_connection()
    try:
        cart_rows = conn.execute(
            """
            SELECT c.food_id, c.quantity, f.name, f.default_price, f.location_name
            FROM cart_items c
            JOIN foods f ON f.id = c.food_id
            """
        ).fetchall()
        if not cart_rows:
            return jsonify({"error": "Keranjang masih kosong!"}), 400

        profile = dict(conn.execute("SELECT * FROM user_profile WHERE id = 1").fetchone())
        delivery_area = (data.get("delivery_area") or profile["kos_area"]).strip()
        delivery_address = (data.get("delivery_address") or profile["kos_address"]).strip()

        items = [
            {
                "food_id": r["food_id"],
                "name": r["name"],
                "qty": r["quantity"],
                "price": r["default_price"],
                "location": r["location_name"],
            }
            for r in cart_rows
        ]
        total_amount = sum(i["price"] * i["qty"] for i in items)
        prefix = "GF" if platform == "GoFood" else "GR"
        order_code = f"UI-{prefix}-{uuid.uuid4().hex[:4].upper()}"

        conn.execute(
            """
            INSERT INTO orders (order_code, platform, delivery_area, delivery_address, items_json, total_amount, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                order_code,
                platform,
                delivery_area,
                delivery_address,
                json.dumps(items),
                total_amount,
                "Pesanan Diteruskan ke " + platform,
            ),
        )
        conn.execute(
            "UPDATE budget_settings SET spent_today = spent_today + ?, updated_at = CURRENT_TIMESTAMP WHERE id = 1",
            (total_amount,),
        )
        conn.execute("DELETE FROM cart_items")
        conn.commit()

        state = get_full_state(conn)
        state["last_order"] = {
            "order_code": order_code,
            "platform": platform,
            "delivery_area": delivery_area,
            "delivery_address": delivery_address,
            "total_amount": total_amount,
            "items": items,
        }
        return jsonify(state)
    finally:
        conn.close()


@app.route("/api/profile", methods=["POST"])
def api_profile_update():
    data = request.get_json(silent=True) or {}
    conn = get_connection()
    try:
        current = dict(conn.execute("SELECT * FROM user_profile WHERE id = 1").fetchone())
        name = (data.get("name") or current["name"]).strip()
        faculty = (data.get("faculty") or current["faculty"]).strip()
        npm_year = (data.get("npm_year") or current["npm_year"]).strip()
        kos_area = (data.get("kos_area") or current["kos_area"]).strip()
        kos_address = (data.get("kos_address") or current["kos_address"]).strip()
        dietary_pref = (data.get("dietary_pref") or current["dietary_pref"]).strip()

        conn.execute(
            """
            UPDATE user_profile
            SET name = ?, faculty = ?, npm_year = ?, kos_area = ?, kos_address = ?, dietary_pref = ?
            WHERE id = 1
            """,
            (name, faculty, npm_year, kos_area, kos_address, dietary_pref),
        )
        conn.commit()
        return jsonify(get_full_state(conn))
    finally:
        conn.close()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
