import { getState } from "../state.js";
import { esc, formatHargaRingkas, iconSvg, labelJenis } from "../utils.js";

function renderMenuCard(item, inWishlist) {
  const kcalText = item.kcal !== null && item.kcal !== undefined
    ? `Perkiraan ${item.kcal} kkal`
    : "Kalori belum dicatat";

  const tags = [];
  if (item.is_vegetarian) tags.push('<span class="tag-meta is-veg">Vegetarian</span>');
  if (item.is_spicy) tags.push('<span class="tag-meta is-spicy">Pedas</span>');
  tags.push(`<span class="tag-meta">${esc(labelJenis(item.jenis))}</span>`);

  const imgSrc = item.photo || "/static/img/foods/nasi-warteg.svg";

  return `
    <article class="food-card" data-aksi="open-detail" data-menu-id="${item.id}">
      <div class="food-card-head">
        <h3 class="food-title">${esc(item.name)}</h3>
        <button
          type="button"
          class="icon-btn ${inWishlist ? "is-saved" : ""}"
          data-aksi="toggle-wishlist"
          data-menu-id="${item.id}"
          aria-label="${inWishlist ? "Hapus dari favorit" : "Simpan ke favorit"}"
          aria-pressed="${inWishlist ? "true" : "false"}"
        >
          ${iconSvg("heart")}
        </button>
      </div>

      <div class="food-body">
        <img class="food-thumb" src="${esc(imgSrc)}" alt="${esc(item.name)}" width="64" height="64" loading="lazy" />
        <div class="food-meta">
          <span class="food-vendor">${esc(item.vendor.name)} · ${esc(item.area.name)}</span>
          <span class="food-price tabular">${esc(formatHargaRingkas(item.price_min, item.price_max))}</span>
          <span class="food-kcal tabular">${esc(kcalText)}</span>
          <span class="food-kcal">${esc(item.price_age_label || `Dicek ${item.price_updated_at}`)}</span>
        </div>
      </div>

      <div class="food-tags">${tags.join("")}</div>

      <div class="food-actions">
        <button type="button" class="detail-text-link" data-aksi="open-detail" data-menu-id="${item.id}">Detail</button>
        <button type="button" class="btn btn-primary btn-compact" data-aksi="add-cart" data-menu-id="${item.id}">Tambah</button>
      </div>
    </article>
  `;
}

export function renderMenuGrid() {
  const grid = document.getElementById("menuGrid");
  const pag = document.getElementById("menuPagination");
  if (!grid || !pag) return;

  const { menu, wishlist } = getState();

  if (menu.status === "loading") {
    grid.innerHTML = Array.from({ length: 6 }, () => '<div class="skeleton-card" aria-hidden="true"></div>').join("");
    pag.innerHTML = "";
    return;
  }

  if (menu.status === "error") {
    grid.innerHTML = `
      <div class="state-box" style="grid-column: 1 / -1;">
        <p>Gagal memuat daftar menu.</p>
        <button type="button" class="btn btn-primary" data-aksi="retry-menu">Coba lagi</button>
      </div>
    `;
    pag.innerHTML = "";
    return;
  }

  const items = menu.data;
  if (!items || items.length === 0) {
    grid.innerHTML = `
      <div class="state-box" style="grid-column: 1 / -1;">
        <p>Belum ada menu yang cocok. Coba kata kunci lain atau Reset filter.</p>
        <button type="button" class="btn btn-primary" data-aksi="reset-all">Reset filter</button>
      </div>
    `;
    pag.innerHTML = "";
    return;
  }

  const wishSet = new Set(wishlist.ids);
  grid.innerHTML = items.map((item) => renderMenuCard(item, wishSet.has(item.id))).join("");

  if (menu.meta.total_pages <= 1) {
    pag.innerHTML = "";
  } else {
    const { page, total_pages } = menu.meta;
    pag.innerHTML = `
      <button type="button" class="btn btn-secondary btn-compact" data-aksi="page-prev" ${page <= 1 ? "disabled" : ""}>Sebelumnya</button>
      <span class="page-info-text">Halaman ${page} dari ${total_pages}</span>
      <button type="button" class="btn btn-secondary btn-compact" data-aksi="page-next" ${page >= total_pages ? "disabled" : ""}>Berikutnya</button>
    `;
  }
}
