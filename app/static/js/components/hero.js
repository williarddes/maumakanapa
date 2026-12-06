import { api } from "../api.js";
import { getState, notify } from "../state.js";
import { esc, formatRupiah } from "../utils.js";
import { showToast } from "./toast.js";

const MEAL_LABELS = {
  sarapan: "Sarapan",
  siang: "Makan siang",
  malam: "Makan malam",
};

export function renderRandomizerResult() {
  const box = document.getElementById("randomizerResult");
  if (!box) return;

  const { mode, result } = getState().randomizer;

  document.querySelectorAll('[data-aksi="set-rand-mode"]').forEach((btn) => {
    btn.classList.toggle("is-active", btn.dataset.mode === mode);
  });

  if (!result) {
    box.hidden = true;
    box.innerHTML = "";
    box.classList.remove("is-error");
    return;
  }

  box.hidden = false;
  if (!result.data) {
    box.classList.add("is-error");
    if (result.reason === "BUDGET_TIDAK_CUKUP") {
      box.innerHTML = `
        <p>Budget belum cukup untuk makan sebanyak itu. Kombinasi termurah <strong>${formatRupiah(result.cheapest_total)}</strong>, kurang <strong>${formatRupiah(result.shortfall)}</strong> dari sisa budgetmu.</p>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <button type="button" class="btn btn-secondary btn-compact" data-aksi="randomize-single">Acak 1 kali makan saja</button>
          <button type="button" class="btn btn-quiet btn-compact" data-aksi="close-randomizer">Tutup</button>
        </div>
      `;
    } else if (result.reason === "TARGET_KALORI_TIDAK_SESUAI") {
      box.innerHTML = `
        <p>Belum ada kombinasi menu untuk semua waktu makan yang dipilih dalam batas <strong>${esc(result.target_kcal)} kkal</strong> dan sisa budgetmu. Coba ubah jenis makanan, lokasi, atau target kalori di halaman Akun.</p>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <button type="button" class="btn btn-secondary btn-compact" data-aksi="randomize-single">Acak 1 kali makan saja</button>
          <button type="button" class="btn btn-quiet btn-compact" data-aksi="close-randomizer">Tutup</button>
        </div>
      `;
    } else {
      box.innerHTML = `
        <p>Belum ada kombinasi menu yang cocok dengan filter ini. Coba longgarkan pilihan lokasi atau jenis.</p>
        <div>
          <button type="button" class="btn btn-quiet btn-compact" data-aksi="close-randomizer">Tutup</button>
        </div>
      `;
    }
    return;
  }

  box.classList.remove("is-error");
  const { items, total, total_kcal, remaining_after } = result.data;
  const entries = Object.entries(items);
  const itemIds = entries.map(([, item]) => item.id).join(",");

  box.innerHTML = `
    <div class="rand-items-grid">
      ${entries
        .map(
          ([waktu, item]) => `
        <div class="rand-slot-card">
          <span class="rand-slot-label">${esc(MEAL_LABELS[waktu] || waktu)}</span>
          <strong style="font-size:14px; font-weight:500;">${esc(item.name)}</strong>
          <span style="font-size:12px; color:var(--redup);">${esc(item.vendor.name)} · ${esc(item.area.name)}</span>
          <span class="tabular" style="font-size:13px; color:var(--oranye-tua);">${formatRupiah(item.price_max)} · ${item.kcal ? `Perkiraan ${item.kcal} kkal` : "Kalori belum dicatat"}</span>
        </div>
      `
        )
        .join("")}
    </div>
    <div class="rand-footer">
      <div class="tabular" style="font-size:14px;">
        Total usulan: <strong>${formatRupiah(total)}</strong> (${total_kcal} kkal) · Sisa setelah dipakai: <strong>${formatRupiah(remaining_after)}</strong>
      </div>
      <div style="display:flex; gap:8px; flex-wrap:wrap;">
        <button type="button" class="btn btn-secondary btn-compact" data-aksi="randomize">Acak lagi</button>
        <button type="button" class="btn btn-primary btn-compact" data-aksi="apply-randomizer" data-ids="${esc(itemIds)}">Pakai usulan</button>
      </div>
    </div>
  `;
}

export async function runRandomizer(meals = ["sarapan", "siang", "malam"]) {
  const area = document.getElementById("randAreaSelect")?.value || "";
  const jenis = document.getElementById("randJenisSelect")?.value || "";
  const { randomizer, filters } = getState();

  const body = {
    meals,
    mode: randomizer.mode,
    filters: {
      ...(area ? { area } : {}),
      ...(jenis ? { jenis } : {}),
      ...(filters.vegetarian ? { vegetarian: true } : {}),
      ...(filters.pedas ? { pedas: true } : {}),
    },
  };

  try {
    const res = await api.randomize(body);
    getState().randomizer.result = res;
    notify("randomizer");
  } catch (err) {
    showToast(err.message, { error: true });
  }
}
