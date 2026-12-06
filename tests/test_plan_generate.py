"""Pengujian endpoint pembuat jadwal mingguan otomatis (/api/plan/generate)."""


def test_plan_generate_hormati_budget_dan_slot_manual(client):
    client.put("/api/budget", json={"daily_budget": 55000})
    client.put("/api/plan/0/siang", json={"menu_item_id": 1})

    res = client.post("/api/plan/generate", json={"overwrite": False})
    assert res.status_code == 200
    days = res.get_json()["data"]
    assert len(days) == 7

    # Slot manual hari Senin siang tetap dipertahankan
    assert days[0]["slots"]["siang"]["id"] == 1
    for day in days:
        assert not day["budget_kurang"]
        assert day["total_price_max"] <= 55000

    # Tersimpan di SQLite saat dimuat ulang lewat GET /api/plan
    loaded = client.get("/api/plan").get_json()["data"]
    assert loaded[0]["slots"]["siang"]["id"] == 1


def test_plan_generate_dengan_filter_vegetarian_dan_pedas(client):
    client.put("/api/budget", json={"daily_budget": 80000})
    res = client.post(
        "/api/plan/generate",
        json={"overwrite": True, "filters": {"vegetarian": True}},
    )
    assert res.status_code == 200
    for day in res.get_json()["data"]:
        for waktu in ("sarapan", "siang", "malam"):
            slot = day["slots"][waktu]
            if slot is not None:
                assert slot["is_vegetarian"] is True


def test_plan_generate_budget_kurang_tidak_hapus_slot_manual(client):
    client.put("/api/plan/2/malam", json={"menu_item_id": 1})
    client.put("/api/budget", json={"daily_budget": 10000})

    res = client.post("/api/plan/generate", json={"overwrite": False})
    assert res.status_code == 200
    days = res.get_json()["data"]
    assert days[2]["slots"]["malam"]["id"] == 1
    assert all(d["budget_kurang"] for d in days)


def test_plan_generate_validasi_input(client):
    res_415 = client.post("/api/plan/generate", data="overwrite=true", content_type="text/plain")
    assert res_415.status_code == 415

    res_bad_area = client.post(
        "/api/plan/generate",
        json={"filters": {"area": "area-tidak-ada"}},
    )
    assert res_bad_area.status_code == 400
    assert res_bad_area.get_json()["error"]["code"] == "VALIDATION_ERROR"

    res_bad_overwrite = client.post(
        "/api/plan/generate",
        json={"overwrite": "false"},
    )
    assert res_bad_overwrite.status_code == 400
    assert res_bad_overwrite.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_plan_get_deteksi_budget_kurang_setelah_reload(client):
    client.put("/api/budget", json={"daily_budget": 15000})
    client.put("/api/plan/0/siang", json={"menu_item_id": 1})  # Rp18.000 > Rp15.000
    days = client.get("/api/plan").get_json()["data"]
    assert days[0]["budget_kurang"] is True
    assert days[0]["cheapest_total"] == days[0]["total_price_max"]
    assert days[1]["budget_kurang"] is False
