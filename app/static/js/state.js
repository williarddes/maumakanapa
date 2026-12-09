const WEEKDAY_TO_INDEX = {
  Mon: 0,
  Tue: 1,
  Wed: 2,
  Thu: 3,
  Fri: 4,
  Sat: 5,
  Sun: 6,
};

export function getJakartaNowParts(date = new Date()) {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: "Asia/Jakarta",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
    weekday: "short",
  }).formatToParts(date);

  const map = {};
  parts.forEach((p) => {
    map[p.type] = p.value;
  });
  const hour = map.hour === "24" ? "00" : map.hour;
  return {
    year: Number(map.year),
    month: Number(map.month),
    day: Number(map.day),
    hhmm: `${hour}:${map.minute}`,
    dayIndex: WEEKDAY_TO_INDEX[map.weekday] ?? 0,
  };
}

const DEFAULT_FILTERS = {
  q: "",
  area: "",
  segment: "",
  jenis: "",
  vegetarian: false,
  pedas: false,
  buka_sekarang: false,
  harga_maks: null,
  kkal_maks: null,
  waktu: "",
  urut: "nama",
  page: 1,
  wishlistOnly: false,
};

const appState = {
  filters: { ...DEFAULT_FILTERS },
  menu: { status: "loading", data: [], meta: { page: 1, limit: 12, total: 0, total_pages: 0 } },
  budget: { daily_budget: 50000, spent: 0, remaining: 50000, percent: 0, status: "aman" },
  cart: { items: [], total: 0, total_kcal: 0, total_qty: 0 },
  wishlist: { items: [], ids: [] },
  plan: {
    status: "loading",
    days: [],
    summary: null,
    guidance: [],
    meal_windows: null,
    selectedDay: getJakartaNowParts().dayIndex,
  },
  randomizer: { mode: "acak", result: null },
  ui: { panel: "jadwal", cartTab: "cart" },
};

const listeners = new Set();

export function getState() {
  return appState;
}

export function subscribe(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function notify(slice = "all") {
  listeners.forEach((fn) => fn(appState, slice));
}

export function setFilters(patch, { syncUrl = true } = {}) {
  appState.filters = { ...appState.filters, ...patch };
  if (syncUrl && document.body.dataset.page === "beranda") {
    syncFiltersToUrl();
  }
  notify("filters");
}

export function resetFilters() {
  appState.filters = { ...DEFAULT_FILTERS };
  if (document.body.dataset.page === "beranda") {
    syncFiltersToUrl();
  }
  notify("filters");
}

export function readFiltersFromUrl() {
  const qs = new URLSearchParams(window.location.search);
  const f = { ...DEFAULT_FILTERS };
  if (qs.get("q")) f.q = qs.get("q");
  if (qs.get("area")) f.area = qs.get("area");
  if (qs.get("segment")) f.segment = qs.get("segment");
  if (qs.get("jenis")) f.jenis = qs.get("jenis");
  if (qs.get("vegetarian") === "true") f.vegetarian = true;
  if (qs.get("pedas") === "true") f.pedas = true;
  if (qs.get("buka_sekarang") === "true") f.buka_sekarang = true;
  if (qs.get("harga_maks")) f.harga_maks = Number(qs.get("harga_maks")) || null;
  if (qs.get("kkal_maks")) f.kkal_maks = Number(qs.get("kkal_maks")) || null;
  if (qs.get("waktu")) f.waktu = qs.get("waktu");
  if (qs.get("urut")) f.urut = qs.get("urut");
  if (qs.get("page")) f.page = Math.max(1, Number(qs.get("page")) || 1);
  if (qs.get("favorit") === "1") f.wishlistOnly = true;
  appState.filters = f;
}

export function syncFiltersToUrl() {
  const f = appState.filters;
  const qs = new URLSearchParams();
  if (f.q) qs.set("q", f.q);
  if (f.area) qs.set("area", f.area);
  if (f.segment) qs.set("segment", f.segment);
  if (f.jenis) qs.set("jenis", f.jenis);
  if (f.vegetarian) qs.set("vegetarian", "true");
  if (f.pedas) qs.set("pedas", "true");
  if (f.buka_sekarang) qs.set("buka_sekarang", "true");
  if (f.harga_maks) qs.set("harga_maks", String(f.harga_maks));
  if (f.kkal_maks) qs.set("kkal_maks", String(f.kkal_maks));
  if (f.waktu) qs.set("waktu", f.waktu);
  if (f.urut && f.urut !== "nama") qs.set("urut", f.urut);
  if (f.page > 1) qs.set("page", String(f.page));
  if (f.wishlistOnly) qs.set("favorit", "1");

  const query = qs.toString();
  const nextUrl = query ? `${window.location.pathname}?${query}` : window.location.pathname;
  window.history.replaceState(null, "", nextUrl);
}
