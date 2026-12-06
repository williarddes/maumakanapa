import { api } from "../api.js";
import { getState, notify } from "../state.js";
import { esc, formatRupiah } from "../utils.js";
import { showToast } from "./toast.js";

const DAY_SHORTS = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"];
const MEAL_NAMES = {
  sarapan: "Sarapan",
  siang: "Makan siang",
  malam: "Makan malam",
};

export function renderPlanner() {
  const tabsEl = document.getElementById("weekTabs");
  const slotsEl = document.getElementById("planSlots");
  if (!tabsEl || !slotsEl) return;

  const { days, selectedDay } = getState().plan;
  if (!days || days.length === 0) return;

  tabsEl.innerHTML = days
    .map(
      (d, idx) => `
      <button
        type="button"
        class="day-tab ${idx === selectedDay ? "is-active" : ""}"
        data-aksi="select-plan-day"
        data-day="${idx}"
        role="tab"
        aria-selected="${idx === selectedDay ? "true" : "false"}"
      >
        <span>${DAY_SHORTS[idx]}</span>
      </button>
    `
    )
    .join("");

  const activeDay = days[selectedDay] || days[0];
  const slotsHtml = ["sarapan", "siang", "malam"]
    .map((waktu) => {
      const item = activeDay.slots[waktu];
      const metaText = item
        ? `${formatRupiah(item.price_max)} · ${item.kcal ? `Perkiraan ${item.kcal} kkal` : "Kalori belum dicatat"}`
        : "Belum diisi";
      return `
        <div class="plan-slot-row">
          <div class="plan-slot-info">
            <small>${MEAL_NAMES[waktu]}</small>
            <strong>${item ? esc(item.name) : "Slot kosong"}</strong>
            <span class="tabular">${esc(metaText)}</span>
          </div>
          <button
            type="button"
            class="btn btn-secondary btn-compact"
            data-aksi="edit-plan-slot"
            data-day="${activeDay.day_of_week}"
            data-waktu="${waktu}"
            data-menu-id="${item ? item.id : ""}"
          >
            Ubah
          </button>
        </div>
      `;
    })
    .join("");

  const warningHtml = activeDay.budget_kurang
    ? `<div class="budget-status-pill status-over" style="margin-top:4px;">Budget kurang untuk ${esc(activeDay.day_name)}. Termurah ${formatRupiah(activeDay.cheapest_total)}.</div>`
    : "";

  slotsEl.innerHTML = `
    ${slotsHtml}
    ${warningHtml}
    <div class="summary-line tabular" style="margin-top: 4px; color: var(--redup); font-size: 13px;">
      <span>Estimasi ${esc(activeDay.day_name)}</span>
      <strong>${formatRupiah(activeDay.total_price_max)} · ${activeDay.total_kcal} kkal</strong>
    </div>
  `;
}

export async function generateAutoPlan() {
  try {
    const res = await api.generatePlan(false);
    getState().plan.days = res.data;
    notify("plan");
    showToast("Jadwal mingguan berhasil diisi otomatis");
  } catch (err) {
    showToast(err.message, { error: true });
  }
}
