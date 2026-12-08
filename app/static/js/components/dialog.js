import { api } from "../api.js";
import { getState, notify } from "../state.js";
import { esc, formatRangeHarga, formatRupiah, iconSvg, labelJenis } from "../utils.js";
import { showToast } from "./toast.js";

let editingSlot = null;
let pendingConfirmFn = null;

export function closeDialog(id) {
  const dlg = document.getElementById(id);
  if (dlg && dlg.open) dlg.close();
}

export function openConfirmDialog({ title = "Konfirmasi", message, okLabel = "Lanjutkan", onConfirm }) {
  const dlg = document.getElementById("confirmDialog");
  const titleEl = document.getElementById("confirmDialogTitle");
  const msgEl = document.getElementById("confirmDialogMessage");
  const okBtn = document.getElementById("confirmDialogOkBtn");
  if (!dlg || !msgEl || !okBtn) return;

  if (titleEl) titleEl.textContent = title;
  msgEl.textContent = message;
  okBtn.textContent = okLabel;
  pendingConfirmFn = onConfirm;
  dlg.showModal();
}

export async function executeConfirmAction() {
  const fn = pendingConfirmFn;
  pendingConfirmFn = null;
  closeDialog("confirmDialog");
  if (typeof fn === "function") {
    await fn();
  }
}

export async function openMenuDetail(menuId) {
  const dlg = document.getElementById("detailDialog");
  const titleEl = document.getElementById("detailDialogTitle");
  const bodyEl = document.getElementById("detailDialogBody");
  if (!dlg || !bodyEl) return;

  try {
    const { data: item } = await api.getMenuDetail(menuId);
    titleEl.textContent = item.name;
    bodyEl.innerHTML = `
      <div style="display:flex; justify-content:space-between; gap:12px; align-items:center; flex-wrap:wrap;">
        <div>
          <strong style="font-size:15px;">${esc(item.vendor.name)}</strong>
          <div style="font-size:13px; color:var(--redup);">Area ${esc(item.area.name)} · Jenis ${esc(labelJenis(item.jenis))}</div>
        </div>
        <button type="button" class="btn btn-secondary btn-compact" data-aksi="open-vendor" data-vendor-id="${item.vendor.id}">Lihat semua menu warung</button>
      </div>

      <div class="detail-grid">
        <div class="detail-stat">
          <small>Range harga</small>
          <strong class="tabular">${esc(formatRangeHarga(item.price_min, item.price_max))}</strong>
        </div>
        <div class="detail-stat">
          <small>Perkiraan kalori</small>
          <strong class="tabular">${item.kcal !== null ? `${item.kcal} kkal` : "Belum dicatat"}</strong>
        </div>
        <div class="detail-stat">
          <small>Tanggal cek harga</small>
          <strong class="tabular">${esc(item.price_age_label || item.price_updated_at)}</strong>
        </div>
      </div>

      <p class="disclaimer-note">Perkiraan kalori hanya sebagai acuan umum, bukan saran gizi medis. Budget dihitung memakai harga tertinggi (${formatRupiah(item.price_max)}). Dicek pada ${esc(item.price_updated_at)}.</p>

      <div style="margin-bottom:12px;">
        <button type="button" class="btn btn-secondary btn-compact" data-aksi="toggle-price-report">Harga sudah berubah?</button>
        <div id="priceReportFormBox" class="hidden" style="margin-top:8px; padding:10px; border:1px solid var(--garis); border-radius:var(--radius-sm); background:var(--krem);">
          <label for="priceReportNoteInput" style="display:block; font-size:12px; font-weight:600; margin-bottom:4px;">Catatan perubahan harga (opsional/maks 300 karakter)</label>
          <textarea id="priceReportNoteInput" rows="2" maxlength="300" placeholder="Misal: Sekarang naik jadi Rp18.000 per porsi" style="width:100%; padding:8px; border:1px solid var(--garis); border-radius:var(--radius-sm); font:inherit; font-size:13px;"></textarea>
          <div style="margin-top:6px; display:flex; justify-content:flex-end;">
            <button type="button" class="btn btn-primary btn-compact" data-aksi="submit-price-report" data-menu-id="${item.id}">Kirim laporan</button>
          </div>
        </div>
      </div>

      <div style="display:flex; gap:8px; justify-content:flex-end; flex-wrap:wrap;">
        <button type="button" class="btn btn-secondary" data-aksi="close-dialog" data-dialog="detailDialog">Tutup</button>
        <button type="button" class="btn btn-primary" data-aksi="add-cart-close" data-menu-id="${item.id}">Tambah ke keranjang</button>
      </div>
    `;
    dlg.showModal();
  } catch (err) {
    showToast(err.message, { error: true });
  }
}

export async function openVendorDetail(vendorId) {
  const dlg = document.getElementById("detailDialog");
  const titleEl = document.getElementById("detailDialogTitle");
  const bodyEl = document.getElementById("detailDialogBody");
  if (!dlg || !bodyEl) return;

  try {
    const { data: v } = await api.getVendorDetail(vendorId);
    titleEl.textContent = v.name;
    const hours = v.open_time && v.close_time ? `${v.open_time} - ${v.close_time}` : "Jam buka belum dicatat";
    bodyEl.innerHTML = `
      <div style="font-size:14px; color:var(--redup);">
        <div>Area ${esc(v.area.name)} · ${esc(v.location_note)}</div>
        <div>Jam operasional: ${esc(hours)}</div>
      </div>
      <div style="display:flex; flex-direction:column; gap:8px; max-height:280px; overflow-y:auto;">
        ${v.menus
          .map(
            (m) => `
          <div class="plan-slot-row">
            <div class="plan-slot-info">
              <strong>${esc(m.name)}</strong>
              <span class="tabular">${esc(formatRangeHarga(m.price_min, m.price_max))} · ${m.kcal ? `Perkiraan ${m.kcal} kkal` : "Kalori belum dicatat"}</span>
            </div>
            <button type="button" class="btn btn-primary btn-compact" data-aksi="add-cart" data-menu-id="${m.id}">Tambah</button>
          </div>
        `
          )
          .join("")}
      </div>
    `;
    if (!dlg.open) dlg.showModal();
  } catch (err) {
    showToast(err.message, { error: true });
  }
}

export async function openPlanSlotDialog(day, waktu, currentMenuId) {
  editingSlot = { day: Number(day), waktu };
  const dlg = document.getElementById("planSlotDialog");
  const subtitle = document.getElementById("planSlotSubtitle");
  const select = document.getElementById("planSlotSelect");
  if (!dlg || !select) return;

  const dayObj = getState().plan.days[editingSlot.day];
  subtitle.textContent = `Pilih menu untuk ${dayObj ? dayObj.day_name : ""} (${waktu})`;

  try {
    const firstPage = await api.getMenus({ waktu: editingSlot.waktu, limit: 50, page: 1, urut: "nama" });
    const allItems = [...(firstPage.data || [])];
    const totalPages = firstPage.meta?.total_pages || 1;
    for (let p = 2; p <= totalPages; p += 1) {
      const nextPage = await api.getMenus({ waktu: editingSlot.waktu, limit: 50, page: p, urut: "nama" });
      allItems.push(...(nextPage.data || []));
    }
    select.innerHTML = allItems
      .map(
        (m) =>
          `<option value="${m.id}" ${Number(currentMenuId) === m.id ? "selected" : ""}>${esc(m.name)} (${formatRupiah(m.price_max)})</option>`
      )
      .join("");
    dlg.showModal();
  } catch (err) {
    showToast(err.message, { error: true });
  }
}

export async function savePlanSlot() {
  if (!editingSlot) return;
  const select = document.getElementById("planSlotSelect");
  const menuId = Number(select?.value);
  try {
    const res = await api.setPlanSlot(editingSlot.day, editingSlot.waktu, menuId);
    getState().plan.days = res.data;
    if (res.summary) getState().plan.summary = res.summary;
    notify("plan");
    closeDialog("planSlotDialog");
    showToast("Slot jadwal disimpan");
  } catch (err) {
    showToast(err.message, { error: true });
  }
}

export async function clearPlanSlot() {
  if (!editingSlot) return;
  try {
    const res = await api.deletePlanSlot(editingSlot.day, editingSlot.waktu);
    getState().plan.days = res.data;
    if (res.summary) getState().plan.summary = res.summary;
    notify("plan");
    closeDialog("planSlotDialog");
    showToast("Slot jadwal dikosongkan");
  } catch (err) {
    showToast(err.message, { error: true });
  }
}

export async function openCheckoutLinksDialog() {
  const dlg = document.getElementById("checkoutDialog");
  const body = document.getElementById("checkoutDialogBody");
  if (!dlg || !body) return;

  try {
    const res = await api.getCheckoutLinks();
    const links = res.data || [];
    if (links.length === 0) {
      showToast("Tambahkan minimal satu menu ke keranjang terlebih dahulu");
      return;
    }

    body.innerHTML = `
      <p style="font-size:14px; color:var(--redup);">
        Aplikasi ini tidak melakukan pemesanan langsung. Pilih tautan di bawah untuk membuka pencarian warung di GoFood atau GrabFood.
      </p>
      <div style="display:flex; flex-direction:column; gap:10px;">
        ${links
          .map(
            (l) => `
          <div class="plan-slot-row" style="flex-wrap:wrap;">
            <div class="plan-slot-info">
              <strong>${esc(l.vendor_name)}</strong>
              <span>Area ${esc(l.area_name)}</span>
            </div>
            <div style="display:flex; gap:8px;">
              <a href="${esc(l.gofood_url)}" target="_blank" rel="noopener noreferrer" class="btn btn-secondary btn-compact" data-aksi="log-checkout" data-vendor-id="${l.vendor_id}" data-platform="gofood">
                <span>GoFood</span> ${iconSvg("external")}
              </a>
              <a href="${esc(l.grabfood_url)}" target="_blank" rel="noopener noreferrer" class="btn btn-secondary btn-compact" data-aksi="log-checkout" data-vendor-id="${l.vendor_id}" data-platform="grabfood">
                <span>GrabFood</span> ${iconSvg("external")}
              </a>
            </div>
          </div>
        `
          )
          .join("")}
      </div>
    `;
    dlg.showModal();
  } catch (err) {
    showToast(err.message, { error: true });
  }
}
