"""T9-T13: Pengujian kontrak API Flask, validasi galat, dan isolasi pengunjung."""


def test_t9_menu_valid_query_invalid_dan_paginasi(client):
    assert client.get("/health").status_code == 200
    assert client.get("/api/areas").status_code == 200

    res_ok = client.get("/api/menu?segment=kampus_ui&urut=harga&page=1&limit=5")
    assert res_ok.status_code == 200
    body = res_ok.get_json()
    assert len(body["data"]) <= 5
    assert body["meta"]["limit"] == 5

    res_unknown = client.get("/api/menu?parameter_aneh=123")
    assert res_unknown.status_code == 400
    assert res_unknown.get_json()["error"]["code"] == "INVALID_QUERY"

    res_limit = client.get("/api/menu?limit=100")
    assert res_limit.status_code == 400
    assert res_limit.get_json()["error"]["code"] == "INVALID_QUERY"

    res_oob = client.get("/api/menu?page=999")
    assert res_oob.status_code == 200
    assert res_oob.get_json()["data"] == []


def test_t10_validasi_cart_400_404_415(client):
    for bad_qty in (0, 21):
        res = client.post("/api/cart", json={"menu_item_id": 1, "qty": bad_qty})
        assert res.status_code == 400
        err = res.get_json()["error"]
        assert err["code"] == "VALIDATION_ERROR"
        assert err["details"][0]["field"] == "qty"

    res_missing = client.post("/api/cart", json={"menu_item_id": 999999, "qty": 1})
    assert res_missing.status_code == 404
    assert res_missing.get_json()["error"]["code"] == "NOT_FOUND"

    res_non_json = client.post("/api/cart", data="menu_item_id=1", content_type="text/plain")
    assert res_non_json.status_code == 415
    assert res_non_json.get_json()["error"]["code"] == "UNSUPPORTED_MEDIA_TYPE"

    res_non_int = client.get("/api/menu/bukan-angka")
    assert res_non_int.status_code == 400


def test_t11_alur_cart_budget_dan_isolasi_dua_pengunjung(client, client2):
    res_add = client.post("/api/cart", json={"menu_item_id": 1, "qty": 2})
    assert res_add.status_code == 201
    cart_body = res_add.get_json()
    assert cart_body["total_qty"] == 2
    assert cart_body["total"] == cart_body["data"][0]["menu"]["price_max"] * 2

    res_budget = client.get("/api/budget")
    assert res_budget.status_code == 200
    assert res_budget.get_json()["spent"] == cart_body["total"]

    # Pengunjung kedua tidak boleh melihat keranjang pengunjung pertama
    res_c2 = client2.get("/api/cart")
    assert res_c2.status_code == 200
    assert res_c2.get_json()["data"] == []
    assert res_c2.get_json()["total"] == 0


def test_t12_randomize_budget_kurang_dan_mode_kenyang(client):
    client.put("/api/budget", json={"daily_budget": 10000})
    res_low = client.post(
        "/api/randomize",
        json={"meals": ["sarapan", "siang", "malam"], "mode": "acak"},
    )
    assert res_low.status_code == 200
    low_body = res_low.get_json()
    assert low_body["data"] is None
    assert low_body["reason"] == "BUDGET_TIDAK_CUKUP"
    assert low_body["cheapest_total"] > 10000
    assert low_body["shortfall"] == low_body["cheapest_total"] - 10000

    client.put("/api/budget", json={"daily_budget": 65000, "target_kcal": 2000})
    res_kenyang = client.post(
        "/api/randomize",
        json={"meals": ["sarapan", "siang", "malam"], "mode": "kenyang"},
    )
    assert res_kenyang.status_code == 200
    k_body = res_kenyang.get_json()
    assert k_body["data"] is not None
    assert k_body["data"]["total"] <= 65000
    assert k_body["data"]["total_kcal"] <= 2000


def test_t13_rute_tak_dikenal_dan_method_not_allowed(client):
    res_404 = client.get("/api/tidak-ada")
    assert res_404.status_code == 404
    err = res_404.get_json()["error"]
    assert err["code"] == "NOT_FOUND"
    assert "Traceback" not in res_404.get_data(as_text=True)

    res_405 = client.post("/health", json={})
    assert res_405.status_code == 405
    assert res_405.get_json()["error"]["code"] == "METHOD_NOT_ALLOWED"


def test_p1_pages_vendor_wishlist_plan_dan_checkout_links(client):
    assert client.get("/").status_code == 200
    assert client.get("/akun").status_code == 200

    res_vendor = client.get("/api/vendors/1")
    assert res_vendor.status_code == 200
    assert len(res_vendor.get_json()["data"]["menus"]) >= 1

    assert client.put("/api/wishlist/1", json={}).status_code == 200
    assert 1 in client.get("/api/wishlist").get_json()["ids"]
    assert client.delete("/api/wishlist/1").status_code == 200

    res_plan = client.put("/api/plan/0/siang", json={"menu_item_id": 1})
    assert res_plan.status_code == 200
    assert res_plan.get_json()["data"][0]["slots"]["siang"]["id"] == 1

    res_gen = client.post("/api/plan/generate", json={"overwrite": False})
    assert res_gen.status_code == 200
    assert res_gen.get_json()["data"][0]["slots"]["siang"]["id"] == 1

    assert client.delete("/api/plan/0/siang").status_code == 200

    client.post("/api/cart", json={"menu_item_id": 1, "qty": 1})
    links = client.get("/api/checkout-links").get_json()["data"]
    assert len(links) == 1
    assert "gofood.co.id" in links[0]["gofood_url"]
    assert client.post("/api/checkout-links", json={"vendor_id": links[0]["vendor_id"], "platform": "gofood"}).status_code == 201


def test_validasi_integer_overflow_64_bit_tidak_500(client):
    huge = "999999999999999999999999"
    assert client.get(f"/api/menu?harga_maks={huge}").status_code == 400
    assert client.get(f"/api/menu?page={huge}").status_code == 400
    assert client.get(f"/api/menu/{huge}").status_code == 400
    assert client.put("/api/budget", json={"daily_budget": int(huge)}).status_code == 400
    assert client.post("/api/cart", json={"menu_item_id": int(huge), "qty": 1}).status_code == 400

