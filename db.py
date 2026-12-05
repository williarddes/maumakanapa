import json
import os
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "maumakanapa.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


SEED_FOODS = [
    # --- DALAM KAMPUS UI ---
    {
        "name": "Nasi Ayam Geprek Sambal Matah",
        "slug": "nasi-ayam-geprek-fasilkom",
        "description": "Ayam crispy digeprek dadakan dengan sambal matah segar atau sambal bawang level 1-5, lengkap dengan nasi hangat dan lalapan.",
        "zone_type": "dalam_kampus",
        "location_name": "Kantin Fasilkom / Kutek",
        "area_code": "fasilkom",
        "category": "Makanan Berat",
        "special_tags": "Pedas,Hemat,Cepat Saji",
        "is_vegetarian": 0,
        "is_spicy": 1,
        "price_min": 15000,
        "price_max": 20000,
        "default_price": 18000,
        "calories": 450,
        "rating": 4.9,
        "prep_time": "10 mnt",
        "image_url": "/static/images/foods/ayam-geprek.svg",
        "warung_name": "Warung Geprek Pacil",
    },
    {
        "name": "Mie Ayam Bakso Mas Kumis",
        "slug": "mie-ayam-bakso-fib",
        "description": "Mie kenyal racikan sendiri dengan topping ayam kecap manis gurih, sawi hijau segar, pangsit goreng, dan 2 bakso urat.",
        "zone_type": "dalam_kampus",
        "location_name": "Kantin FIB (Kansas)",
        "area_code": "fib",
        "category": "Mie & Bakso",
        "special_tags": "Hemat,Street Food",
        "is_vegetarian": 0,
        "is_spicy": 0,
        "price_min": 12000,
        "price_max": 16000,
        "default_price": 14000,
        "calories": 420,
        "rating": 4.8,
        "prep_time": "8 mnt",
        "image_url": "/static/images/foods/mie-ayam.svg",
        "warung_name": "Mie Ayam Mas Kumis Kansas",
    },
    {
        "name": "Nasi Warteg Komplit Katek",
        "slug": "nasi-warteg-teknik",
        "description": "Pilihan lauk mahasiswa Teknik: nasi pulen dengan telur dadar krispi, orek tempe manis, sayur sop/tumis kangkung, dan sambal terasi.",
        "zone_type": "dalam_kampus",
        "location_name": "Kantin Teknik (Katek)",
        "area_code": "teknik",
        "category": "Warteg & Rumahan",
        "special_tags": "Hemat,Cepat Saji",
        "is_vegetarian": 0,
        "is_spicy": 0,
        "price_min": 12000,
        "price_max": 18000,
        "default_price": 15000,
        "calories": 520,
        "rating": 4.7,
        "prep_time": "5 mnt",
        "image_url": "/static/images/foods/nasi-warteg.svg",
        "warung_name": "Warteg Bu Tini Katek",
    },
    {
        "name": "Soto Ayam Lamongan",
        "slug": "soto-ayam-vokasi",
        "description": "Kuah kuning gurih kaya rempah dengan suwiran ayam kampung, soun, kol, telur rebus setengah, dan taburan koya melimpah.",
        "zone_type": "dalam_kampus",
        "location_name": "Kantin Vokasi UI",
        "area_code": "vokasi",
        "category": "Soto & Kuah",
        "special_tags": "Hemat",
        "is_vegetarian": 0,
        "is_spicy": 0,
        "price_min": 14000,
        "price_max": 18000,
        "default_price": 16000,
        "calories": 380,
        "rating": 4.8,
        "prep_time": "7 mnt",
        "image_url": "/static/images/foods/soto-ayam.svg",
        "warung_name": "Soto Lamongan Cak Hadi Vokasi",
    },
    {
        "name": "Gado-Gado Betawi Bu Sri",
        "slug": "gado-gado-fib",
        "description": "Sayuran rebus segar, tahu tempe goreng, lontong, dan siraman bumbu kacang ulek dadakan yang kental dan gurih. Cocok untuk vegetarian!",
        "zone_type": "dalam_kampus",
        "location_name": "Kantin FIB (Kansas)",
        "area_code": "fib",
        "category": "Warteg & Rumahan",
        "special_tags": "Vegetarian,Hemat",
        "is_vegetarian": 1,
        "is_spicy": 0,
        "price_min": 13000,
        "price_max": 17000,
        "default_price": 15000,
        "calories": 390,
        "rating": 4.8,
        "prep_time": "10 mnt",
        "image_url": "/static/images/foods/gado-gado.svg",
        "warung_name": "Gado-Gado Bu Sri Kansas",
    },
    {
        "name": "Nasi Goreng Gila Mba Yanti",
        "slug": "nasgor-gila-ekonomi",
        "description": "Nasi goreng smoky dengan topping bakso, sosis, ayam suwir, orak-arik telur, dan sambal cabai rawit nendang.",
        "zone_type": "dalam_kampus",
        "location_name": "Kantin Ekonomi (FEB)",
        "area_code": "ekonomi",
        "category": "Makanan Berat",
        "special_tags": "Pedas,Street Food",
        "is_vegetarian": 0,
        "is_spicy": 1,
        "price_min": 16000,
        "price_max": 22000,
        "default_price": 18000,
        "calories": 580,
        "rating": 4.7,
        "prep_time": "12 mnt",
        "image_url": "/static/images/foods/nasi-goreng.svg",
        "warung_name": "Nasgor Mba Yanti FEB",
    },
    {
        "name": "Paket Ayam Bakar Madu",
        "slug": "ayam-bakar-hukum",
        "description": "Paha/dada ayam bakar olesan madu dan kecap manis, disajikan dengan nasi hangat, tahu tempe bacem, dan sambal bajak.",
        "zone_type": "dalam_kampus",
        "location_name": "Kantin Hukum (FHUI)",
        "area_code": "hukum",
        "category": "Makanan Berat",
        "special_tags": "Cepat Saji",
        "is_vegetarian": 0,
        "is_spicy": 0,
        "price_min": 18000,
        "price_max": 24000,
        "default_price": 20000,
        "calories": 490,
        "rating": 4.8,
        "prep_time": "12 mnt",
        "image_url": "/static/images/foods/ayam-bakar.svg",
        "warung_name": "Dapur FHUI",
    },
    {
        "name": "Tahu Tek & Pecel Sayur",
        "slug": "tahu-tek-fasilkom",
        "description": "Tahu goreng hangat, lontong, kentang, tauge segar, dan kerupuk disiram bumbu kacang petis vegetarian yang nikmat.",
        "zone_type": "dalam_kampus",
        "location_name": "Kantin Fasilkom",
        "area_code": "fasilkom",
        "category": "Warteg & Rumahan",
        "special_tags": "Vegetarian,Hemat",
        "is_vegetarian": 1,
        "is_spicy": 0,
        "price_min": 11000,
        "price_max": 15000,
        "default_price": 13000,
        "calories": 360,
        "rating": 4.6,
        "prep_time": "8 mnt",
        "image_url": "/static/images/foods/gado-gado.svg",
        "warung_name": "Warung Pecel Balairung",
    },
    {
        "name": "Chicken Katsu Curry Don",
        "slug": "katsu-curry-teknik",
        "description": "Rice bowl chicken katsu renyah disiram saus kari Jepang hangat dengan potongan wortel dan kentang.",
        "zone_type": "dalam_kampus",
        "location_name": "Kantin Teknik (Katek)",
        "area_code": "teknik",
        "category": "Cepat Saji",
        "special_tags": "Cepat Saji",
        "is_vegetarian": 0,
        "is_spicy": 0,
        "price_min": 22000,
        "price_max": 28000,
        "default_price": 24000,
        "calories": 610,
        "rating": 4.8,
        "prep_time": "10 mnt",
        "image_url": "/static/images/foods/katsu-don.svg",
        "warung_name": "Katek Bento House",
    },
    {
        "name": "Es Kopi Susu Gula Aren Pacil",
        "slug": "es-kopi-susu-fasilkom",
        "description": "Espresso house blend dipadu susu fresh milk creamy dan gula aren organik. Penyelamat ngantuk saat ngoding di Fasilkom!",
        "zone_type": "dalam_kampus",
        "location_name": "Area Fasilkom",
        "area_code": "fasilkom",
        "category": "Minuman & Kopi",
        "special_tags": "Hemat,Café",
        "is_vegetarian": 1,
        "is_spicy": 0,
        "price_min": 12000,
        "price_max": 16000,
        "default_price": 15000,
        "calories": 190,
        "rating": 4.9,
        "prep_time": "5 mnt",
        "image_url": "/static/images/foods/kopi-susu.svg",
        "warung_name": "Kopi Kode Fasilkom",
    },
    {
        "name": "Dimsum Mentai Hangat (4 pcs)",
        "slug": "dimsum-mentai-vokasi",
        "description": "Dimsum ayam udang lembut dengan topping saus mentai torch dan taburan nori gurih.",
        "zone_type": "dalam_kampus",
        "location_name": "Kantin Vokasi UI",
        "area_code": "vokasi",
        "category": "Cemilan & Snack",
        "special_tags": "Cepat Saji,Hemat",
        "is_vegetarian": 0,
        "is_spicy": 0,
        "price_min": 15000,
        "price_max": 20000,
        "default_price": 17000,
        "calories": 310,
        "rating": 4.7,
        "prep_time": "8 mnt",
        "image_url": "/static/images/foods/dimsum.svg",
        "warung_name": "Dimsum Vokasi Corner",
    },
    {
        "name": "Nasi Uduk Komplit Pagi",
        "slug": "nasi-uduk-ekonomi",
        "description": "Sarapan favorit anak UI: nasi uduk wangi santan, bihun goreng, telur balado/semur, tempe orek, dan kerupuk bawang.",
        "zone_type": "dalam_kampus",
        "location_name": "Kantin Ekonomi (FEB)",
        "area_code": "ekonomi",
        "category": "Warteg & Rumahan",
        "special_tags": "Hemat,Cepat Saji",
        "is_vegetarian": 0,
        "is_spicy": 0,
        "price_min": 10000,
        "price_max": 14000,
        "default_price": 12000,
        "calories": 430,
        "rating": 4.8,
        "prep_time": "5 mnt",
        "image_url": "/static/images/foods/nasi-warteg.svg",
        "warung_name": "Pojok Sarapan FEB",
    },
    # --- LUAR KAMPUS UI (KUTEK, KUKUSAN, BAREL, MARGONDA, BEJI) ---
    {
        "name": "Warteg Bahari Kutek (Telur & Orek)",
        "slug": "warteg-bahari-kutek",
        "description": "Penyelamat akhir bulan anak kos Kutek! Nasi hangat dengan telur balado, orek tempe basah, tumis buncis, dan es teh tawar.",
        "zone_type": "luar_kampus",
        "location_name": "Kutek (Kukusan Teknik)",
        "area_code": "kutek",
        "category": "Warteg & Rumahan",
        "special_tags": "Hemat,Pedas",
        "is_vegetarian": 0,
        "is_spicy": 1,
        "price_min": 10000,
        "price_max": 15000,
        "default_price": 12000,
        "calories": 460,
        "rating": 4.8,
        "prep_time": "5 mnt",
        "image_url": "/static/images/foods/nasi-warteg.svg",
        "warung_name": "Warteg Bahari Kutek",
    },
    {
        "name": "Seblak Jeletot Kang Asep",
        "slug": "seblak-kukusan",
        "description": "Seblak kuah kencur pedas nampol isi kerupuk warna-warni, makaroni, ceker/sosis, bakso, sawi, dan telur kocok.",
        "zone_type": "luar_kampus",
        "location_name": "Kukusan",
        "area_code": "kukusan",
        "category": "Street Food",
        "special_tags": "Pedas,Street Food,Hemat",
        "is_vegetarian": 0,
        "is_spicy": 1,
        "price_min": 12000,
        "price_max": 18000,
        "default_price": 15000,
        "calories": 480,
        "rating": 4.7,
        "prep_time": "12 mnt",
        "image_url": "/static/images/foods/seblak.svg",
        "warung_name": "Seblak Kang Asep Kukusan",
    },
    {
        "name": "Ayam Penyet Cabe Ijo Barel",
        "slug": "ayam-penyet-barel",
        "description": "Ayam goreng ungkep bumbu kuning disajikan dengan sambal cabe ijo khas Barel, tahu tempe, dan kol goreng.",
        "zone_type": "luar_kampus",
        "location_name": "Barel (Belakang Rel)",
        "area_code": "barel",
        "category": "Street Food",
        "special_tags": "Pedas,Street Food,Hemat",
        "is_vegetarian": 0,
        "is_spicy": 1,
        "price_min": 16000,
        "price_max": 22000,
        "default_price": 18000,
        "calories": 530,
        "rating": 4.8,
        "prep_time": "12 mnt",
        "image_url": "/static/images/foods/ayam-geprek.svg",
        "warung_name": "Penyetan Mas Bro Barel",
    },
    {
        "name": "Sate Taichan & Lontong Beji",
        "slug": "sate-taichan-beji",
        "description": "10 tusuk sate dada ayam panggang gurih jeruk nipis dengan sambal rawit super pedas, kaldu bubuk, dan lontong.",
        "zone_type": "luar_kampus",
        "location_name": "Beji, Depok",
        "area_code": "beji",
        "category": "Street Food",
        "special_tags": "Pedas,Street Food",
        "is_vegetarian": 0,
        "is_spicy": 1,
        "price_min": 18000,
        "price_max": 25000,
        "default_price": 20000,
        "calories": 410,
        "rating": 4.7,
        "prep_time": "15 mnt",
        "image_url": "/static/images/foods/sate-taichan.svg",
        "warung_name": "Taichan Senayan Beji",
    },
    {
        "name": "Brown Sugar Boba & Kopi Susu",
        "slug": "boba-kopi-margonda",
        "description": "Minuman segar kekinian di Margonda: susu segar dengan pearl boba hangat gula aren atau espresso shot pilihan.",
        "zone_type": "luar_kampus",
        "location_name": "Margonda Raya",
        "area_code": "margonda",
        "category": "Minuman & Kopi",
        "special_tags": "Café",
        "is_vegetarian": 1,
        "is_spicy": 0,
        "price_min": 18000,
        "price_max": 26000,
        "default_price": 22000,
        "calories": 280,
        "rating": 4.8,
        "prep_time": "8 mnt",
        "image_url": "/static/images/foods/boba-drink.svg",
        "warung_name": "Kopi & Boba Margonda",
    },
    {
        "name": "Matcha Latte & Croissant Brunch",
        "slug": "matcha-croissant-margonda",
        "description": "Menu café buat nugas/skripsian di Margonda: butter croissant renyah dipadu iced ceremonial matcha latte creamy.",
        "zone_type": "luar_kampus",
        "location_name": "Margonda Raya",
        "area_code": "margonda",
        "category": "Café & Coffee Shop",
        "special_tags": "Café,Vegetarian",
        "is_vegetarian": 1,
        "is_spicy": 0,
        "price_min": 28000,
        "price_max": 38000,
        "default_price": 32000,
        "calories": 440,
        "rating": 4.9,
        "prep_time": "10 mnt",
        "image_url": "/static/images/foods/cafe-brunch.svg",
        "warung_name": "Ruang Nugas Café Margonda",
    },
    {
        "name": "Bakpao Cokelat & Kue Cubit Set",
        "slug": "jajanan-pasar-kutek",
        "description": "Paket jajanan hangat sore hari di Kutek: 2 bakpao lembut isi cokelat lumer & kacang hijau plus 6 kue cubit setengah matang.",
        "zone_type": "luar_kampus",
        "location_name": "Kutek (Kukusan Teknik)",
        "area_code": "kutek",
        "category": "Jajanan Pasar & Roti",
        "special_tags": "Vegetarian,Hemat,Street Food",
        "is_vegetarian": 1,
        "is_spicy": 0,
        "price_min": 8000,
        "price_max": 14000,
        "default_price": 10000,
        "calories": 290,
        "rating": 4.7,
        "prep_time": "6 mnt",
        "image_url": "/static/images/foods/jajanan-pasar.svg",
        "warung_name": "Jajanan Subuh & Sore Kutek",
    },
    {
        "name": "Risoles Mayo & Pastel Sayur (4 pcs)",
        "slug": "risoles-pastel-kukusan",
        "description": "Cemilan favorit rapat himpunan: risoles isi telur & mayo gurih serta pastel isi wortel kentang bihun renyah.",
        "zone_type": "luar_kampus",
        "location_name": "Kukusan",
        "area_code": "kukusan",
        "category": "Jajanan Pasar & Roti",
        "special_tags": "Vegetarian,Hemat",
        "is_vegetarian": 1,
        "is_spicy": 0,
        "price_min": 10000,
        "price_max": 15000,
        "default_price": 12000,
        "calories": 340,
        "rating": 4.8,
        "prep_time": "5 mnt",
        "image_url": "/static/images/foods/jajanan-pasar.svg",
        "warung_name": "Kue Basah Ibu Ida Kukusan",
    },
    {
        "name": "Pecel Lele & Tahu Tempe Barel",
        "slug": "pecel-lele-barel",
        "description": "Lele goreng garing, tahu tempe hangat, lalapan timun kemangi, sambal tomat terasi khas tenda Barel, dan nasi uduk.",
        "zone_type": "luar_kampus",
        "location_name": "Barel (Belakang Rel)",
        "area_code": "barel",
        "category": "Street Food",
        "special_tags": "Pedas,Street Food,Hemat",
        "is_vegetarian": 0,
        "is_spicy": 1,
        "price_min": 14000,
        "price_max": 19000,
        "default_price": 16000,
        "calories": 470,
        "rating": 4.7,
        "prep_time": "12 mnt",
        "image_url": "/static/images/foods/pecel-lele.svg",
        "warung_name": "Pecel Lele Lamongan Barel",
    },
    {
        "name": "Spaghetti Aglio Olio & Lemon Tea",
        "slug": "aglio-olio-margonda",
        "description": "Pasta spaghetti tumis bawang putih, olive oil, jamur champignon, paprika, dan chili flakes lengkap dengan iced lemon tea.",
        "zone_type": "luar_kampus",
        "location_name": "Margonda Raya",
        "area_code": "margonda",
        "category": "Café & Coffee Shop",
        "special_tags": "Café,Vegetarian",
        "is_vegetarian": 1,
        "is_spicy": 1,
        "price_min": 26000,
        "price_max": 35000,
        "default_price": 29000,
        "calories": 510,
        "rating": 4.8,
        "prep_time": "15 mnt",
        "image_url": "/static/images/foods/cafe-brunch.svg",
        "warung_name": "Bistro Margonda 88",
    },
    {
        "name": "Paket Anak Kos Indomie Telur + Es Teh",
        "slug": "indomie-telur-kutek",
        "description": "Warmindo andalan begadang nugas! Indomie goreng/rebus double atau jumbo pakai telur setengah matang, sawi, kornet, dan es teh manis.",
        "zone_type": "luar_kampus",
        "location_name": "Kutek (Kukusan Teknik)",
        "area_code": "kutek",
        "category": "Kebutuhan Harian",
        "special_tags": "Hemat,Cepat Saji,Pedas",
        "is_vegetarian": 0,
        "is_spicy": 1,
        "price_min": 11000,
        "price_max": 15000,
        "default_price": 13000,
        "calories": 490,
        "rating": 4.9,
        "prep_time": "7 mnt",
        "image_url": "/static/images/foods/mie-ayam.svg",
        "warung_name": "Warmindo 24 Jam Kutek",
    },
    {
        "name": "Salad Buah & Granola Bowl",
        "slug": "salad-buah-beji",
        "description": "Potongan buah segar (apel, melon, anggur, mangga, stroberi) dengan saus yogurt madu rendah lemak dan granola renyah.",
        "zone_type": "luar_kampus",
        "location_name": "Beji, Depok",
        "area_code": "beji",
        "category": "Cemilan & Snack",
        "special_tags": "Vegetarian,Hemat",
        "is_vegetarian": 1,
        "is_spicy": 0,
        "price_min": 18000,
        "price_max": 25000,
        "default_price": 20000,
        "calories": 310,
        "rating": 4.8,
        "prep_time": "8 mnt",
        "image_url": "/static/images/foods/salad-bowl.svg",
        "warung_name": "Fresh Bowl Beji",
    },
    {
        "name": "Nasi Goreng Kambing / Ayam Beji",
        "slug": "nasgor-beji",
        "description": "Nasi goreng bumbu rempah kebuli dengan potongan daging ayam atau kambing empuk, acar segar, dan emping melinjo.",
        "zone_type": "luar_kampus",
        "location_name": "Beji, Depok",
        "area_code": "beji",
        "category": "Street Food",
        "special_tags": "Street Food",
        "is_vegetarian": 0,
        "is_spicy": 0,
        "price_min": 18000,
        "price_max": 26000,
        "default_price": 21000,
        "calories": 590,
        "rating": 4.7,
        "prep_time": "12 mnt",
        "image_url": "/static/images/foods/nasi-goreng.svg",
        "warung_name": "Nasgor Kebuli Bang Jali Beji",
    },
    {
        "name": "Paket Stok Kos (Mie + Telur + Roti)",
        "slug": "paket-stok-kos-kukusan",
        "description": "Bundling kebutuhan harian kos: 3 bungkus mie instan, 4 butir telur ayam, dan 1 pack roti tawar kupas untuk sarapan darurat.",
        "zone_type": "luar_kampus",
        "location_name": "Kukusan",
        "area_code": "kukusan",
        "category": "Kebutuhan Harian",
        "special_tags": "Hemat",
        "is_vegetarian": 1,
        "is_spicy": 0,
        "price_min": 22000,
        "price_max": 30000,
        "default_price": 25000,
        "calories": 720,
        "rating": 4.8,
        "prep_time": "10 mnt",
        "image_url": "/static/images/foods/stok-kos.svg",
        "warung_name": "Toko Kelontong Berkah Kukusan",
    },
    {
        "name": "Crispy Chicken Burger & Fries",
        "slug": "burger-fries-margonda",
        "description": "Burger roti brioche lembut isi fillet ayam crispy, keju cheddar leleh, selada segar, saus mayo pedas, dan kentang goreng.",
        "zone_type": "luar_kampus",
        "location_name": "Margonda Raya",
        "area_code": "margonda",
        "category": "Cepat Saji",
        "special_tags": "Cepat Saji",
        "is_vegetarian": 0,
        "is_spicy": 0,
        "price_min": 20000,
        "price_max": 28000,
        "default_price": 24000,
        "calories": 560,
        "rating": 4.6,
        "prep_time": "10 mnt",
        "image_url": "/static/images/foods/burger-fries.svg",
        "warung_name": "Depok Burger Joint Margonda",
    },
    {
        "name": "Angkringan Nasi Kucing & Wedang Jahe",
        "slug": "angkringan-barel",
        "description": "Paket angkringan malam anak kos: 2 nasi kucing (teri & orek), sate telur puyuh, tempe bacem, dan wedang jahe hangat.",
        "zone_type": "luar_kampus",
        "location_name": "Barel (Belakang Rel)",
        "area_code": "barel",
        "category": "Street Food",
        "special_tags": "Street Food,Hemat",
        "is_vegetarian": 0,
        "is_spicy": 0,
        "price_min": 10000,
        "price_max": 16000,
        "default_price": 13000,
        "calories": 370,
        "rating": 4.8,
        "prep_time": "7 mnt",
        "image_url": "/static/images/foods/sate-taichan.svg",
        "warung_name": "Angkringan Mas Adit Barel",
    },
]


DAYS_OF_WEEK = [
    ("Senin", "Sen", 0),
    ("Selasa", "Sel", 1),
    ("Rabu", "Rab", 2),
    ("Kamis", "Kam", 3),
    ("Jumat", "Jum", 4),
    ("Sabtu", "Sab", 5),
    ("Minggu", "Min", 6),
]


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS foods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            slug TEXT UNIQUE NOT NULL,
            description TEXT NOT NULL,
            zone_type TEXT NOT NULL,
            location_name TEXT NOT NULL,
            area_code TEXT NOT NULL,
            category TEXT NOT NULL,
            special_tags TEXT NOT NULL,
            is_vegetarian INTEGER DEFAULT 0,
            is_spicy INTEGER DEFAULT 0,
            price_min INTEGER NOT NULL,
            price_max INTEGER NOT NULL,
            default_price INTEGER NOT NULL,
            calories INTEGER NOT NULL,
            rating REAL DEFAULT 4.7,
            prep_time TEXT DEFAULT '10 mnt',
            image_url TEXT NOT NULL,
            warung_name TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS cart_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            food_id INTEGER NOT NULL UNIQUE REFERENCES foods(id) ON DELETE CASCADE,
            quantity INTEGER NOT NULL DEFAULT 1,
            note TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS wishlist_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            food_id INTEGER NOT NULL UNIQUE REFERENCES foods(id) ON DELETE CASCADE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS meal_schedule (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            day_of_week TEXT NOT NULL,
            day_index INTEGER NOT NULL,
            meal_slot TEXT NOT NULL,
            food_id INTEGER REFERENCES foods(id) ON DELETE SET NULL,
            custom_title TEXT DEFAULT '',
            estimated_cost INTEGER DEFAULT 0,
            calories INTEGER DEFAULT 0,
            UNIQUE(day_of_week, meal_slot)
        );

        CREATE TABLE IF NOT EXISTS budget_settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            daily_budget INTEGER NOT NULL DEFAULT 60000,
            spent_today INTEGER NOT NULL DEFAULT 20000,
            calorie_goal INTEGER NOT NULL DEFAULT 2000,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_code TEXT NOT NULL,
            platform TEXT NOT NULL,
            delivery_area TEXT NOT NULL,
            delivery_address TEXT NOT NULL,
            items_json TEXT NOT NULL,
            total_amount INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'Diproses',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS user_profile (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            name TEXT NOT NULL,
            faculty TEXT NOT NULL,
            npm_year TEXT NOT NULL,
            kos_area TEXT NOT NULL,
            kos_address TEXT NOT NULL,
            dietary_pref TEXT NOT NULL
        );
        """
    )

    # Seed foods if empty
    food_count = cur.execute("SELECT COUNT(*) FROM foods").fetchone()[0]
    if food_count == 0:
        for item in SEED_FOODS:
            cur.execute(
                """
                INSERT INTO foods (
                    name, slug, description, zone_type, location_name, area_code,
                    category, special_tags, is_vegetarian, is_spicy,
                    price_min, price_max, default_price, calories, rating,
                    prep_time, image_url, warung_name
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item["name"],
                    item["slug"],
                    item["description"],
                    item["zone_type"],
                    item["location_name"],
                    item["area_code"],
                    item["category"],
                    item["special_tags"],
                    item["is_vegetarian"],
                    item["is_spicy"],
                    item["price_min"],
                    item["price_max"],
                    item["default_price"],
                    item["calories"],
                    item["rating"],
                    item["prep_time"],
                    item["image_url"],
                    item["warung_name"],
                ),
            )

    # Seed budget settings
    cur.execute(
        """
        INSERT OR IGNORE INTO budget_settings (id, daily_budget, spent_today, calorie_goal)
        VALUES (1, 60000, 18000, 2000)
        """
    )

    # Seed profile
    cur.execute(
        """
        INSERT OR IGNORE INTO user_profile (id, name, faculty, npm_year, kos_area, kos_address, dietary_pref)
        VALUES (
            1,
            'Raka Pratama',
            'Fasilkom UI',
            'Angkatan 2024',
            'Kutek',
            'Jl. K.H.M. Usman No. 18, Kos Wisma Cendekia, Kutek, Depok',
            'Semua Menu'
        )
        """
    )

    # Seed default cart & wishlist if brand new (only when orders and cart are empty)
    has_cart = cur.execute("SELECT COUNT(*) FROM cart_items").fetchone()[0]
    has_orders = cur.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    if has_cart == 0 and has_orders == 0:
        geprek = cur.execute("SELECT id FROM foods WHERE slug = 'nasi-ayam-geprek-fasilkom'").fetchone()
        kopi = cur.execute("SELECT id FROM foods WHERE slug = 'es-kopi-susu-fasilkom'").fetchone()
        gadogado = cur.execute("SELECT id FROM foods WHERE slug = 'gado-gado-fib'").fetchone()
        if geprek:
            cur.execute("INSERT OR IGNORE INTO cart_items (food_id, quantity) VALUES (?, 1)", (geprek["id"],))
        if kopi:
            cur.execute("INSERT OR IGNORE INTO cart_items (food_id, quantity) VALUES (?, 1)", (kopi["id"],))
        if gadogado:
            cur.execute("INSERT OR IGNORE INTO wishlist_items (food_id) VALUES (?)", (gadogado["id"],))

    # Seed initial weekly schedule if empty
    has_sched = cur.execute("SELECT COUNT(*) FROM meal_schedule").fetchone()[0]
    if has_sched == 0:
        sample_meals = {
            ("Senin", "Sarapan"): "nasi-uduk-ekonomi",
            ("Senin", "Makan Siang"): "nasi-ayam-geprek-fasilkom",
            ("Senin", "Makan Malam"): "warteg-bahari-kutek",
            ("Selasa", "Sarapan"): "jajanan-pasar-kutek",
            ("Selasa", "Makan Siang"): "mie-ayam-bakso-fib",
            ("Selasa", "Makan Malam"): "pecel-lele-barel",
            ("Rabu", "Sarapan"): "es-kopi-susu-fasilkom",
            ("Rabu", "Makan Siang"): "gado-gado-fib",
            ("Rabu", "Makan Malam"): "seblak-kukusan",
            ("Kamis", "Sarapan"): "risoles-pastel-kukusan",
            ("Kamis", "Makan Siang"): "nasi-warteg-teknik",
            ("Kamis", "Makan Malam"): "sate-taichan-beji",
            ("Jumat", "Sarapan"): "nasi-uduk-ekonomi",
            ("Jumat", "Makan Siang"): "soto-ayam-vokasi",
            ("Jumat", "Makan Malam"): "ayam-penyet-barel",
            ("Sabtu", "Sarapan"): "matcha-croissant-margonda",
            ("Sabtu", "Makan Siang"): "katsu-curry-teknik",
            ("Sabtu", "Makan Malam"): "nasgor-beji",
            ("Minggu", "Sarapan"): "salad-buah-beji",
            ("Minggu", "Makan Siang"): "ayam-bakar-hukum",
            ("Minggu", "Makan Malam"): "angkringan-barel",
        }
        for full_day, _short, idx in DAYS_OF_WEEK:
            for slot in ("Sarapan", "Makan Siang", "Makan Malam"):
                slug = sample_meals.get((full_day, slot))
                row = cur.execute(
                    "SELECT id, name, default_price, calories FROM foods WHERE slug = ?",
                    (slug,),
                ).fetchone()
                if row:
                    cur.execute(
                        """
                        INSERT INTO meal_schedule (day_of_week, day_index, meal_slot, food_id, custom_title, estimated_cost, calories)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (full_day, idx, slot, row["id"], row["name"], row["default_price"], row["calories"]),
                    )

    # Seed one sample order history item if empty
    if has_orders == 0:
        sample_items = [
            {"name": "Nasi Ayam Geprek Sambal Matah", "qty": 1, "price": 18000, "location": "Kantin Fasilkom / Kutek"}
        ]
        cur.execute(
            """
            INSERT INTO orders (order_code, platform, delivery_area, delivery_address, items_json, total_amount, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "UI-GF-2041",
                "GoFood",
                "Kutek",
                "Jl. K.H.M. Usman No. 18, Kos Wisma Cendekia, Kutek, Depok",
                json.dumps(sample_items),
                18000,
                "Selesai",
            ),
        )

    conn.commit()
    conn.close()
