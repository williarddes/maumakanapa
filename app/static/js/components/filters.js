import { getState, setFilters } from "../state.js";
import { esc, formatRupiah } from "../utils.js";

export function initSortControl(onFilterChange) {
  const sortSelect = document.getElementById("sortSelect");
  if (!sortSelect) return;
  sortSelect.value = getState().filters.urut || "nama";
  sortSelect.addEventListener("change", () => {
    setFilters({ urut: sortSelect.value, page: 1 });
    onFilterChange();
  });
}

export function syncFiltersUI() {
  const { filters, menu } = getState();

  document.querySelectorAll('[data-aksi="quick-filter"]').forEach((btn) => {
    const mode = btn.dataset.quick;
    let active = false;
    if (mode === "all") {
      active =
        !filters.q &&
        !filters.area &&
        !filters.segment &&
        !filters.jenis &&
        !filters.vegetarian &&
        !filters.pedas &&
        !filters.buka_sekarang &&
        !filters.harga_maks &&
        !filters.kkal_maks &&
        !filters.waktu &&
        !filters.wishlistOnly;
    } else if (mode === "hemat") {
      active = filters.harga_maks === 16000;
    } else if (mode === "lowcal") {
      active = filters.kkal_maks === 500;
    } else if (mode === "kampus_ui") {
      active = filters.segment === "kampus_ui";
    }
    btn.classList.toggle("is-active", active);
    btn.setAttribute("aria-pressed", String(active));
  });

  document.querySelectorAll('[data-aksi="toggle-bool"]').forEach((btn) => {
    const key = btn.dataset.filter;
    const active = Boolean(filters[key]);
    btn.classList.toggle("is-active", active);
    btn.setAttribute("aria-pressed", String(active));
  });

  document.querySelectorAll('[data-aksi="toggle-waktu"]').forEach((btn) => {
    const active = filters.waktu === btn.dataset.waktu;
    btn.classList.toggle("is-active", active);
    btn.setAttribute("aria-pressed", String(active));
  });

  document.querySelectorAll('[data-aksi="toggle-area"]').forEach((btn) => {
    const active = filters.area === btn.dataset.area;
    btn.classList.toggle("is-active", active);
    if (btn.hasAttribute("aria-pressed")) {
      btn.setAttribute("aria-pressed", String(active));
    }
  });

  document.querySelectorAll('[data-aksi="toggle-price"]').forEach((btn) => {
    const active = filters.harga_maks === Number(btn.dataset.maxprice);
    btn.classList.toggle("is-active", active);
    btn.setAttribute("aria-pressed", String(active));
  });

  document.querySelectorAll('[data-aksi="toggle-jenis"]').forEach((btn) => {
    const active = filters.jenis === btn.dataset.jenis;
    btn.classList.toggle("is-active", active);
    if (btn.hasAttribute("aria-pressed")) {
      btn.setAttribute("aria-pressed", String(active));
    }
  });

  const advCount =
    (filters.area ? 1 : 0) +
    (filters.waktu ? 1 : 0) +
    (filters.jenis ? 1 : 0) +
    (filters.harga_maks && filters.harga_maks !== 16000 ? 1 : 0) +
    (filters.kkal_maks ? 1 : 0);

  const advBadge = document.getElementById("advancedFilterBadge");
  if (advBadge) {
    advBadge.textContent = String(advCount);
    advBadge.hidden = advCount === 0;
  }

  const bar = document.getElementById("filterStatusBar");
  const summaryEl = document.getElementById("filterSummaryText");
  const totalEl = document.getElementById("menuTotalCount");
  if (!bar || !summaryEl || !totalEl) return;

  const parts = [];
  if (filters.q) parts.push(`Cari "${filters.q}"`);
  if (filters.segment === "kampus_ui") parts.push("Kampus UI");
  if (filters.area) parts.push(`Area ${filters.area}`);
  if (filters.jenis) parts.push(`Jenis ${filters.jenis}`);
  if (filters.vegetarian) parts.push("Vegetarian");
  if (filters.pedas) parts.push("Pedas");
  if (filters.buka_sekarang) parts.push("Buka sekarang");
  if (filters.waktu) parts.push(`Waktu ${filters.waktu}`);
  if (filters.harga_maks) parts.push(`Maks ${formatRupiah(filters.harga_maks)}`);
  if (filters.kkal_maks) parts.push(`Maks ${filters.kkal_maks} kkal`);
  if (filters.wishlistOnly) parts.push("Favorit");

  if (parts.length > 0) {
    bar.hidden = false;
    summaryEl.innerHTML = esc(parts.join(" · "));
    totalEl.textContent = menu.status === "ok" ? `(${menu.meta.total} menu)` : "";
  } else {
    bar.hidden = true;
  }
}
