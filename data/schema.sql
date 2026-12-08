PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS area (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    segment TEXT NOT NULL CHECK (segment IN ('kampus_ui', 'luar_kampus')),
    note TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS vendor (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    area_id INTEGER NOT NULL REFERENCES area(id) ON DELETE RESTRICT,
    vendor_type TEXT NOT NULL CHECK (vendor_type IN ('kantin', 'warung', 'cafe', 'kedai_minuman', 'jajanan')),
    location_note TEXT NOT NULL DEFAULT '',
    open_time TEXT,
    close_time TEXT
);

CREATE TABLE IF NOT EXISTS menu_item (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vendor_id INTEGER NOT NULL REFERENCES vendor(id) ON DELETE RESTRICT,
    name TEXT NOT NULL,
    jenis TEXT NOT NULL CHECK (jenis IN ('nasi', 'mie', 'ayam', 'sup', 'minuman', 'jajanan', 'cafe', 'lainnya')),
    price_min INTEGER NOT NULL CHECK (price_min >= 0),
    price_max INTEGER NOT NULL CHECK (price_max >= price_min),
    kcal INTEGER CHECK (kcal IS NULL OR kcal >= 0),
    is_vegetarian INTEGER NOT NULL DEFAULT 0 CHECK (is_vegetarian IN (0, 1)),
    is_spicy INTEGER NOT NULL DEFAULT 0 CHECK (is_spicy IN (0, 1)),
    meal_sarapan INTEGER NOT NULL DEFAULT 0 CHECK (meal_sarapan IN (0, 1)),
    meal_siang INTEGER NOT NULL DEFAULT 1 CHECK (meal_siang IN (0, 1)),
    meal_malam INTEGER NOT NULL DEFAULT 1 CHECK (meal_malam IN (0, 1)),
    photo TEXT,
    price_updated_at TEXT NOT NULL CHECK (
        length(price_updated_at) = 10 AND
        substr(price_updated_at, 5, 1) = '-' AND
        substr(price_updated_at, 8, 1) = '-'
    ),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);

CREATE INDEX IF NOT EXISTS idx_menu_vendor ON menu_item(vendor_id);
CREATE INDEX IF NOT EXISTS idx_menu_jenis ON menu_item(jenis);
CREATE INDEX IF NOT EXISTS idx_menu_price_max ON menu_item(price_max);

CREATE TABLE IF NOT EXISTS visitor (
    id TEXT PRIMARY KEY,
    daily_budget INTEGER NOT NULL DEFAULT 50000 CHECK (daily_budget >= 0),
    target_kcal INTEGER NOT NULL DEFAULT 2000 CHECK (target_kcal >= 500),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    last_seen_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS cart_item (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    visitor_id TEXT NOT NULL REFERENCES visitor(id) ON DELETE CASCADE,
    menu_item_id INTEGER NOT NULL REFERENCES menu_item(id) ON DELETE RESTRICT,
    qty INTEGER NOT NULL DEFAULT 1 CHECK (qty BETWEEN 1 AND 20),
    added_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (visitor_id, menu_item_id)
);

CREATE TABLE IF NOT EXISTS wishlist (
    visitor_id TEXT NOT NULL REFERENCES visitor(id) ON DELETE CASCADE,
    menu_item_id INTEGER NOT NULL REFERENCES menu_item(id) ON DELETE RESTRICT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (visitor_id, menu_item_id)
);

CREATE TABLE IF NOT EXISTS meal_plan (
    visitor_id TEXT NOT NULL REFERENCES visitor(id) ON DELETE CASCADE,
    day_of_week INTEGER NOT NULL CHECK (day_of_week BETWEEN 0 AND 6),
    meal_time TEXT NOT NULL CHECK (meal_time IN ('sarapan', 'siang', 'malam')),
    menu_item_id INTEGER NOT NULL REFERENCES menu_item(id) ON DELETE RESTRICT,
    PRIMARY KEY (visitor_id, day_of_week, meal_time)
);

CREATE TABLE IF NOT EXISTS checkout_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    visitor_id TEXT NOT NULL REFERENCES visitor(id) ON DELETE CASCADE,
    vendor_id INTEGER NOT NULL REFERENCES vendor(id) ON DELETE RESTRICT,
    platform TEXT NOT NULL CHECK (platform IN ('gofood', 'grabfood')),
    clicked_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS price_report (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    visitor_id TEXT NOT NULL REFERENCES visitor(id) ON DELETE CASCADE,
    menu_item_id INTEGER NOT NULL REFERENCES menu_item(id) ON DELETE RESTRICT,
    catatan TEXT NOT NULL CHECK (length(catatan) BETWEEN 1 AND 300),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
