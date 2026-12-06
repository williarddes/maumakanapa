"""Regresi bug 1 (favorit), 3 (waktu makan), dan 5 (alasan pengacak gagal)."""

import pytest


@pytest.mark.parametrize("query,expected_ids", [
    ("harga_maks=15000", [26]),
    ("q=ayam", [1]),
    ("q=ayam&harga_maks=15000", []),
    ("area=fib", [9]),
    ("vegetarian=true&urut=harga", [26, 9]),
    ("pedas=true", [1]),
    ("waktu=sarapan", [26]),
    ("segment=kampus_ui&urut=harga", [9, 1]),
])
def test_favorit_mengikuti_filter_lain(client, query, expected_ids):
    for menu_id in [1, 9, 26]:
        assert client.put(f"/api/wishlist/{menu_id}", json={}).status_code == 200
    response = client.get(f"/api/menu?favorit=true&{query}")
    assert response.status_code == 200
    result = response.get_json()
    assert [item["id"] for item in result["data"]] == expected_ids
    assert result["meta"]["total"] == len(expected_ids)
    assert all(item["in_wishlist"] for item in result["data"])


def test_favorit_urut_paginasi_dan_penghapusan(client):
    for menu_id in [1, 9, 26]:
        client.put(f"/api/wishlist/{menu_id}", json={})
    for page, menu_id in [(1, 26), (2, 9), (3, 1)]:
        result = client.get(f"/api/menu?favorit=true&urut=harga&limit=1&page={page}").get_json()
        assert [item["id"] for item in result["data"]] == [menu_id]
        assert result["meta"]["total"] == 3
        assert result["meta"]["total_pages"] == 3
    client.delete("/api/wishlist/9")
    result = client.get("/api/menu?favorit=true&urut=harga").get_json()
    assert [item["id"] for item in result["data"]] == [26, 1]


def test_favorit_tetap_terpisah_antar_pengunjung(client, client2):
    client.put("/api/wishlist/9", json={})
    result = client2.get("/api/menu?favorit=true").get_json()
    assert result["data"] == []
    assert result["meta"]["total"] == 0
    assert client.get("/api/menu?favorit=false").get_json()["meta"]["total"] == 44
    assert client.get("/api/menu?favorit=bukan-boolean").status_code == 400


@pytest.mark.parametrize("waktu", ["siang", "malam"])
def test_menu_khusus_sarapan_ditolak_di_slot_lain(client, waktu):
    # Menu 1 tersedia siang/malam; menu 15 hanya tersedia untuk sarapan.
    assert client.put(f"/api/plan/0/{waktu}", json={"menu_item_id": 1}).status_code == 200
    before = client.get("/api/plan").get_json()
    response = client.put(f"/api/plan/0/{waktu}", json={"menu_item_id": 15})
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "VALIDATION_ERROR"
    assert client.get("/api/plan").get_json() == before
    assert client.put("/api/plan/0/sarapan", json={"menu_item_id": 15}).status_code == 200


@pytest.mark.parametrize("waktu", ["sarapan", "siang", "malam"])
def test_daftar_pilihan_hanya_menu_yang_tersedia(client, waktu):
    result = client.get(f"/api/menu?waktu={waktu}&limit=50").get_json()
    assert result["data"]
    assert all(waktu in item["meal_times"] for item in result["data"])
    if waktu != "sarapan":
        assert 15 not in [item["id"] for item in result["data"]]


def test_target_kalori_dibedakan_dari_kekurangan_uang(client):
    client.put("/api/budget", json={"daily_budget": 100000, "target_kcal": 500})
    response = client.post("/api/randomize", json={
        "meals": ["sarapan", "siang", "malam"],
        "mode": "kenyang", "filters": {"jenis": "nasi"},
    })
    assert response.status_code == 200
    result = response.get_json()
    assert result["data"] is None
    assert result["reason"] == "TARGET_KALORI_TIDAK_SESUAI"
    assert result["target_kcal"] == 500


def test_budget_yang_kurang_tetap_dilaporkan_sebagai_budget(client):
    client.put("/api/budget", json={"daily_budget": 10000, "target_kcal": 500})
    result = client.post("/api/randomize", json={
        "meals": ["sarapan", "siang", "malam"],
        "mode": "kenyang", "filters": {"jenis": "nasi"},
    }).get_json()
    assert result["data"] is None
    assert result["reason"] == "BUDGET_TIDAK_CUKUP"
    assert result["shortfall"] == result["cheapest_total"] - 10000
    assert result["shortfall"] > 0


def test_kombinasi_valid_500_kkal_masih_bisa_dipilih(client):
    client.put("/api/budget", json={"daily_budget": 100000, "target_kcal": 500})
    result = client.post("/api/randomize", json={
        "meals": ["sarapan", "siang", "malam"], "mode": "kenyang",
    }).get_json()
    assert result["data"] is not None
    assert result["data"]["total_kcal"] <= 500
    assert result["data"]["total"] <= 100000


def test_kandidat_kosong_tetap_dilaporkan_sebagai_kandidat(client):
    result = client.post("/api/randomize", json={
        "meals": ["sarapan", "siang", "malam"],
        "mode": "kenyang", "filters": {"area": "vokasi", "vegetarian": True},
    }).get_json()
    assert result["data"] is None
    assert result["reason"] == "TIDAK_ADA_KANDIDAT"
