-- Seed data awal Mau Makan Apa? (data ilustratif terstruktur siap verifikasi lapangan)
-- 11 area (6 kampus_ui, 5 luar_kampus), 15 warung/kantin, 44 menu.

INSERT OR IGNORE INTO area (id, slug, name, segment, note) VALUES
(1, 'fasilkom', 'Fasilkom', 'kampus_ui', 'Kantin Fasilkom dan Balairung UI'),
(2, 'fib', 'FIB', 'kampus_ui', 'Kantin Sastra (Kansas) FIB UI'),
(3, 'teknik', 'Teknik', 'kampus_ui', 'Kantin Teknik (Katek) FTUI'),
(4, 'ekonomi', 'Ekonomi', 'kampus_ui', 'Kantin FEB UI'),
(5, 'hukum', 'Hukum', 'kampus_ui', 'Kantin FHUI'),
(6, 'vokasi', 'Vokasi', 'kampus_ui', 'Kantin Program Pendidikan Vokasi UI'),
(7, 'kutek', 'Kutek', 'luar_kampus', 'Kukusan Teknik, Depok'),
(8, 'kukusan', 'Kukusan', 'luar_kampus', 'Kukusan Kelurahan, Depok'),
(9, 'barel', 'Barel', 'luar_kampus', 'Belakang Rel Stasiun UI'),
(10, 'margonda', 'Margonda', 'luar_kampus', 'Koridor Margonda Raya, Depok'),
(11, 'beji', 'Beji', 'luar_kampus', 'Kecamatan Beji, Depok');

INSERT OR IGNORE INTO vendor (id, name, area_id, vendor_type, location_note, open_time, close_time) VALUES
(1, 'Warung Geprek Pacil', 1, 'kantin', 'Kantin Fasilkom UI gedung lama', '07:30', '17:00'),
(2, 'Kopi Kode Fasilkom', 1, 'kedai_minuman', 'Selasar Fasilkom UI', '07:30', '18:00'),
(3, 'Mie Ayam Mas Kumis Kansas', 2, 'kantin', 'Kantin Sastra FIB UI', '08:00', '16:30'),
(4, 'Gado-Gado Bu Sri Kansas', 2, 'kantin', 'Kantin Sastra FIB UI', '08:30', '16:00'),
(5, 'Warteg Bu Tini Katek', 3, 'kantin', 'Kantin Teknik FTUI', '07:00', '17:30'),
(6, 'Katek Bento House', 3, 'kantin', 'Kantin Teknik FTUI', '09:00', '17:00'),
(7, 'Pojok Sarapan & Nasgor FEB', 4, 'kantin', 'Kantin FEB UI', '07:00', '16:30'),
(8, 'Dapur FHUI', 5, 'kantin', 'Kantin Fakultas Hukum UI', '08:00', '16:30'),
(9, 'Soto Lamongan Cak Hadi', 6, 'kantin', 'Kantin Vokasi UI', '07:30', '16:30'),
(10, 'Warteg Bahari Kutek', 7, 'warung', 'Jl. K.H.M. Usman, Kutek', '06:00', '22:00'),
(11, 'Warmindo 24 Jam Kutek', 7, 'warung', 'Dekat gerbang Kutek', '00:00', '23:59'),
(12, 'Seblak & Kue Basah Kukusan', 8, 'jajanan', 'Jl. Kukusan Raya', '07:00', '21:30'),
(13, 'Penyetan & Angkringan Barel', 9, 'warung', 'Seberang rel Stasiun UI', '10:00', '23:30'),
(14, 'Ruang Nugas Cafe Margonda', 10, 'cafe', 'Jl. Margonda Raya No. 320', '08:00', '23:00'),
(15, 'Taichan & Fresh Bowl Beji', 11, 'warung', 'Jl. Nusantara Raya, Beji', '10:00', '22:00');

INSERT OR IGNORE INTO menu_item (
    id, vendor_id, name, jenis, price_min, price_max, kcal,
    is_vegetarian, is_spicy, meal_sarapan, meal_siang, meal_malam,
    photo, price_updated_at, is_active
) VALUES
-- Fasilkom (1, 2)
(1, 1, 'Nasi Ayam Geprek Sambal Matah', 'ayam', 15000, 18000, 450, 0, 1, 0, 1, 1, '/static/img/foods/ayam-geprek.svg', '2026-12-06', 1),
(2, 1, 'Tahu Tek dan Pecel Sayur', 'nasi', 11000, 14000, 360, 1, 0, 1, 1, 0, '/static/img/foods/gado-gado.svg', '2026-12-06', 1),
(3, 1, 'Nasi Telur Dadar Krispi', 'nasi', 10000, 12000, 390, 1, 0, 1, 1, 1, '/static/img/foods/nasi-warteg.svg', '2026-12-06', 1),
(4, 2, 'Es Kopi Susu Gula Aren Pacil', 'minuman', 12000, 15000, 190, 1, 0, 1, 1, 1, '/static/img/foods/kopi-susu.svg', '2026-12-06', 1),
(5, 2, 'Roti Bakar Keju Cokelat', 'jajanan', 10000, 12000, 310, 1, 0, 1, 1, 1, '/static/img/foods/jajanan-pasar.svg', '2026-12-06', 1),

-- FIB (3, 4)
(6, 3, 'Mie Ayam Bakso Mas Kumis', 'mie', 13000, 16000, 420, 0, 0, 0, 1, 1, '/static/img/foods/mie-ayam.svg', '2026-12-06', 1),
(7, 3, 'Mie Yamin Manis Pedas', 'mie', 13000, 15000, 440, 0, 1, 0, 1, 1, '/static/img/foods/mie-ayam.svg', '2026-12-06', 1),
(8, 3, 'Es Teh Manis Jumbo', 'minuman', 4000, 5000, 90, 1, 0, 1, 1, 1, '/static/img/foods/kopi-susu.svg', '2026-12-06', 1),
(9, 4, 'Gado-Gado Betawi Bu Sri', 'nasi', 13000, 16000, 390, 1, 0, 0, 1, 0, '/static/img/foods/gado-gado.svg', '2026-12-06', 1),
(10, 4, 'Ketoprak Telur Ceplok', 'nasi', 12000, 15000, 430, 1, 1, 1, 1, 0, '/static/img/foods/gado-gado.svg', '2026-12-06', 1),

-- Teknik (5, 6)
(11, 5, 'Nasi Warteg Komplit Katek', 'nasi', 12000, 16000, 520, 0, 0, 1, 1, 1, '/static/img/foods/nasi-warteg.svg', '2026-12-06', 1),
(12, 5, 'Nasi Sayur Lodeh Tempe Goreng', 'nasi', 10000, 13000, 410, 1, 0, 1, 1, 1, '/static/img/foods/nasi-warteg.svg', '2026-12-06', 1),
(13, 6, 'Chicken Katsu Curry Don', 'ayam', 22000, 25000, 610, 0, 0, 0, 1, 1, '/static/img/foods/katsu-don.svg', '2026-12-06', 1),
(14, 6, 'Chicken Teriyaki Rice Bowl', 'ayam', 19000, 22000, 540, 0, 0, 0, 1, 1, '/static/img/foods/katsu-don.svg', '2026-12-06', 1),

-- Ekonomi (7)
(15, 7, 'Nasi Uduk Komplit Pagi', 'nasi', 10000, 13000, 430, 0, 0, 1, 0, 0, '/static/img/foods/nasi-warteg.svg', '2026-12-06', 1),
(16, 7, 'Nasi Goreng Gila Mba Yanti', 'nasi', 16000, 19000, 580, 0, 1, 0, 1, 1, '/static/img/foods/nasi-goreng.svg', '2026-12-06', 1),
(17, 7, 'Bubur Ayam Spesial FEB', 'sup', 10000, 12000, 320, 0, 0, 1, 0, 0, '/static/img/foods/soto-ayam.svg', '2026-12-06', 1),

-- Hukum (8)
(18, 8, 'Paket Ayam Bakar Madu', 'ayam', 18000, 22000, 490, 0, 0, 0, 1, 1, '/static/img/foods/ayam-bakar.svg', '2026-12-06', 1),
(19, 8, 'Sop Iga Kuah Bening', 'sup', 24000, 28000, 510, 0, 0, 0, 1, 1, '/static/img/foods/soto-ayam.svg', '2026-12-06', 1),
(20, 8, 'Lontong Sayur Medan', 'nasi', 12000, 14000, 390, 1, 1, 1, 0, 0, '/static/img/foods/gado-gado.svg', '2026-12-06', 1),

-- Vokasi (9)
(21, 9, 'Soto Ayam Lamongan Koya', 'sup', 14000, 17000, 380, 0, 0, 1, 1, 1, '/static/img/foods/soto-ayam.svg', '2026-12-06', 1),
(22, 9, 'Dimsum Mentai Hangat 4 pcs', 'jajanan', 15000, 18000, 310, 0, 0, 1, 1, 1, '/static/img/foods/dimsum.svg', '2026-12-06', 1),
(23, 9, 'Rawon Daging Surabaya', 'sup', 19000, 23000, 470, 0, 0, 0, 1, 1, '/static/img/foods/soto-ayam.svg', '2026-12-06', 1),

-- Kutek (10, 11)
(24, 10, 'Warteg Bahari Telur Balado Orek', 'nasi', 10000, 13000, 460, 0, 1, 1, 1, 1, '/static/img/foods/nasi-warteg.svg', '2026-12-06', 1),
(25, 10, 'Nasi Tongkol Balado Daun Singkong', 'nasi', 12000, 15000, 480, 0, 1, 0, 1, 1, '/static/img/foods/nasi-warteg.svg', '2026-12-06', 1),
(26, 10, 'Nasi Capcay Tahu Tempe', 'nasi', 10000, 12000, 370, 1, 0, 1, 1, 1, '/static/img/foods/gado-gado.svg', '2026-12-06', 1),
(27, 11, 'Indomie Goreng Telur Kornet', 'mie', 11000, 14000, 490, 0, 1, 1, 1, 1, '/static/img/foods/mie-ayam.svg', '2026-12-06', 1),
(28, 11, 'Bakpao Cokelat dan Kue Cubit', 'jajanan', 8000, 10000, 290, 1, 0, 1, 1, 1, '/static/img/foods/jajanan-pasar.svg', '2026-12-06', 1),
(29, 11, 'Paket Stok Kos Mie Telur Roti', 'lainnya', 24000, 28000, NULL, 1, 0, 1, 1, 1, '/static/img/foods/stok-kos.svg', '2026-12-06', 1),

-- Kukusan (12)
(30, 12, 'Seblak Jeletot Kang Asep', 'mie', 12000, 16000, 480, 0, 1, 0, 1, 1, '/static/img/foods/seblak.svg', '2026-12-06', 1),
(31, 12, 'Risoles Mayo dan Pastel 4 pcs', 'jajanan', 10000, 12000, 340, 1, 0, 1, 1, 0, '/static/img/foods/jajanan-pasar.svg', '2026-12-06', 1),
(32, 12, 'Cireng Kuah Rujak', 'jajanan', 8000, 10000, 280, 1, 1, 0, 1, 1, '/static/img/foods/jajanan-pasar.svg', '2026-12-06', 1),

-- Barel (13)
(33, 13, 'Ayam Penyet Cabe Ijo Barel', 'ayam', 16000, 19000, 530, 0, 1, 0, 1, 1, '/static/img/foods/ayam-geprek.svg', '2026-12-06', 1),
(34, 13, 'Pecel Lele Lalapan Sambal Terasi', 'lainnya', 14000, 17000, 470, 0, 1, 0, 1, 1, '/static/img/foods/pecel-lele.svg', '2026-12-06', 1),
(35, 13, 'Angkringan Nasi Kucing dan Wedang', 'nasi', 10000, 13000, 370, 0, 0, 0, 0, 1, '/static/img/foods/sate-taichan.svg', '2026-12-06', 1),
(36, 13, 'Nasi Goreng Kampung Barel', 'nasi', 14000, 16000, 510, 0, 0, 0, 1, 1, '/static/img/foods/nasi-goreng.svg', '2026-12-06', 1),

-- Margonda (14)
(37, 14, 'Matcha Latte dan Croissant', 'cafe', 28000, 34000, 440, 1, 0, 1, 1, 0, '/static/img/foods/cafe-brunch.svg', '2026-12-06', 1),
(38, 14, 'Spaghetti Aglio Olio Jamur', 'cafe', 26000, 31000, 510, 1, 1, 0, 1, 1, '/static/img/foods/cafe-brunch.svg', '2026-12-06', 1),
(39, 14, 'Brown Sugar Boba Fresh Milk', 'minuman', 18000, 22000, 280, 1, 0, 0, 1, 1, '/static/img/foods/boba-drink.svg', '2026-12-06', 1),
(40, 14, 'Crispy Chicken Burger dan Fries', 'cafe', 22000, 26000, 560, 0, 0, 0, 1, 1, '/static/img/foods/burger-fries.svg', '2026-12-06', 1),

-- Beji (15)
(41, 15, 'Sate Taichan dan Lontong Beji', 'ayam', 18000, 22000, 410, 0, 1, 0, 1, 1, '/static/img/foods/sate-taichan.svg', '2026-12-06', 1),
(42, 15, 'Salad Buah Yogurt Granola', 'lainnya', 18000, 20000, 310, 1, 0, 1, 1, 1, '/static/img/foods/salad-bowl.svg', '2026-12-06', 1),
(43, 15, 'Nasi Goreng Ayam Rempah Beji', 'nasi', 18000, 22000, 590, 0, 0, 0, 1, 1, '/static/img/foods/nasi-goreng.svg', '2026-12-06', 1),
(44, 15, 'Es Jeruk Peras Murni', 'minuman', 7000, 7000, NULL, 1, 0, 1, 1, 1, '/static/img/foods/boba-drink.svg', '2026-12-06', 1);
