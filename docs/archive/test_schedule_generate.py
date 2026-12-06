import importlib
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

import db


class JadwalOtomatisTest(unittest.TestCase):
    def setUp(self):
        # Semua perubahan selama pengujian masuk ke database sementara.
        self.folder = tempfile.TemporaryDirectory(prefix="makanapa-jadwal-")
        self.path_asli = db.DB_PATH
        db.DB_PATH = Path(self.folder.name) / "test.db"
        db.init_db()
        self.program = importlib.import_module("app")
        self.client = self.program.app.test_client()

    def tearDown(self):
        db.DB_PATH = self.path_asli
        self.folder.cleanup()

    def buat(self, budget, hari="Senin"):
        return self.client.post("/api/schedule/generate", json={
            "day_of_week": hari, "budget": budget,
        })

    def test_prioritas_dan_slot_yang_tidak_terjangkau(self):
        for budget, jumlah in [(36000, 3), (15000, 1), (24000, 2)]:
            with self.subTest(budget=budget):
                response = self.buat(budget)
                self.assertEqual(response.status_code, 200)
                result = response.get_json()
                ringkasan = result["generated_schedule"]
                self.assertEqual(ringkasan["filled_slots"], jumlah)
                self.assertLessEqual(ringkasan["total_cost"], budget)
                hari = next(d for d in result["schedule"] if d["day"] == "Senin")
                slot = {s["meal_slot"]: s for s in hari["slots"]}
                for i, waktu in enumerate(["Makan Siang", "Sarapan", "Makan Malam"]):
                    if i < jumlah:
                        self.assertIsNotNone(slot[waktu]["food_id"])
                    else:
                        self.assertIsNone(slot[waktu]["food_id"])
                        self.assertEqual(slot[waktu]["custom_title"], "-")
                        self.assertEqual(slot[waktu]["estimated_cost"], 0)
                        self.assertEqual(slot[waktu]["calories"], 0)
                self.assertEqual(hari["total_cost"], ringkasan["total_cost"])
                self.assertEqual(hari["total_calories"], ringkasan["total_calories"])

    def test_hanya_hari_yang_dipilih_berubah_dan_tetap_tersimpan(self):
        for hari, _, _ in db.DAYS_OF_WEEK:
            before = self.client.get("/api/state").get_json()
            response = self.buat(40000, hari)
            self.assertEqual(response.status_code, 200)
            after = response.get_json()
            for key in ["budget", "cart", "wishlist", "profile", "orders"]:
                self.assertEqual(before[key], after[key])
            for awal, akhir in zip(before["schedule"], after["schedule"]):
                if awal["day"] != hari:
                    self.assertEqual(awal, akhir)
            loaded = self.program.app.test_client().get("/api/state").get_json()
            self.assertEqual(loaded["schedule"], after["schedule"])
            jadwal = next(d for d in after["schedule"] if d["day"] == hari)
            self.assertEqual(len(jadwal["slots"]), 3)

    def test_semua_preferensi_dan_budget(self):
        for preferensi in ["Semua Menu", "Vegetarian", "Hemat Anak Kos", "Pedas Lovers"]:
            with closing(db.get_connection()) as conn, conn:
                conn.execute("UPDATE user_profile SET dietary_pref=? WHERE id=1", (preferensi,))
                makanan = [dict(row) for row in conn.execute("SELECT * FROM foods")]
            for budget in [15000, 26000, 40000, 100000]:
                for _ in range(3):
                    response = self.buat(budget)
                    self.assertEqual(response.status_code, 200)
                    result = response.get_json()
                    self.assertLessEqual(result["generated_schedule"]["total_cost"], budget)
                    hari = next(d for d in result["schedule"] if d["day"] == "Senin")
                    for slot in hari["slots"]:
                        if slot["food_id"] is None:
                            continue
                        menu = next(m for m in makanan if m["id"] == slot["food_id"])
                        self.assertIn(menu["category"], ["Makanan Berat", "Mie & Bakso", "Warteg & Rumahan", "Soto & Kuah", "Street Food", "Cepat Saji"])
                        if preferensi == "Vegetarian":
                            self.assertEqual(menu["is_vegetarian"], 1)
                        elif preferensi == "Hemat Anak Kos":
                            self.assertLessEqual(menu["default_price"], 16000)
                        elif preferensi == "Pedas Lovers":
                            self.assertEqual(menu["is_spicy"], 1)

    def test_input_salah_dan_budget_kurang_tidak_menghapus_jadwal(self):
        before = self.client.get("/api/state").get_json()["schedule"]
        payloads = [None, [], {"day_of_week": [], "budget": 40000},
                    {"day_of_week": "Hari salah", "budget": 40000}]
        for budget in [None, "40000", True, -1, 1.5, 0, 11999]:
            payloads.append({"day_of_week": "Senin", "budget": budget})
        for payload in payloads:
            with self.subTest(payload=payload):
                response = self.client.post("/api/schedule/generate", json=payload)
                self.assertEqual(response.status_code, 400)
                self.assertIn("error", response.get_json())
                self.assertEqual(self.client.get("/api/state").get_json()["schedule"], before)

    def test_makanan_berat_diutamakan_tanpa_mengurangi_jumlah_slot(self):
        with closing(db.get_connection()) as conn:
            kategori = {row["id"]: row["category"] for row in conn.execute("SELECT id, category FROM foods")}
        result = self.buat(100000).get_json()
        hari = next(d for d in result["schedule"] if d["day"] == "Senin")
        self.assertTrue(all(kategori[slot["food_id"]] == "Makanan Berat" for slot in hari["slots"]))
        # Dengan budget kecil, slot tetap diisi semaksimal mungkin.
        result = self.buat(40000).get_json()
        self.assertEqual(result["generated_schedule"]["filled_slots"], 3)
        self.assertLessEqual(result["generated_schedule"]["total_cost"], 40000)

    def test_street_food_dan_cepat_saji_tetap_bisa_dipilih(self):
        with closing(db.get_connection()) as conn:
            makanan = [dict(row) for row in conn.execute("SELECT * FROM foods")]
        for kategori in ["Street Food", "Cepat Saji"]:
            kandidat = [menu for menu in makanan if menu["category"] == kategori]
            jadwal = self.program.buat_jadwal_otomatis(kandidat, 100000)
            self.assertTrue(all(menu is not None and menu["category"] == kategori for menu in jadwal.values()))

    def test_preferensi_tanpa_menu_tidak_mengganti_jadwal(self):
        with closing(db.get_connection()) as conn, conn:
            conn.execute("UPDATE user_profile SET dietary_pref='Vegetarian' WHERE id=1")
            conn.execute("UPDATE foods SET is_vegetarian=0")
        before = self.client.get("/api/state").get_json()["schedule"]
        self.assertEqual(self.buat(40000).status_code, 404)
        self.assertEqual(self.client.get("/api/state").get_json()["schedule"], before)

    def test_katalog_kosong(self):
        with closing(db.get_connection()) as conn, conn:
            conn.execute("DELETE FROM foods")
        self.assertEqual(self.buat(40000).status_code, 404)


if __name__ == "__main__":
    unittest.main()
