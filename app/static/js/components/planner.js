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
    ? activeDay.cheapest_total
      ? `<div class="budget-status-pill status-over" style="margin-top:4px;">Budget kurang untuk ${esc(activeDay.day_name)}. Termurah ${formatRupiah(activeDay.cheapest_total)}.</div>`
      : `<div class="budget-status-pill status-over" style="margin-top:4px;">Tidak ada kombinasi menu yang sesuai untuk melengkapi jadwal ${esc(activeDay.day_name)}.</div>`
    : "";

  const summary = getState().plan.summary;
  const weeklyHtml = summary
    ? `<div class="budget-status-pill status-${esc(summary.status)}" style="margin-top:4px; justify-content:space-between;">
         <span>Total 7 hari: <strong class="tabular">${formatRupiah(summary.weekly_total)}</strong></span>
         <span class="tabular">Budget 7x: ${formatRupiah(summary.weekly_budget)}</span>
       </div>`
    : "";

  slotsEl.innerHTML = `
    ${slotsHtml}
    ${warningHtml}
    <div class="summary-line tabular" style="margin-top: 4px; color: var(--redup); font-size: 13px;">
      <span>Estimasi ${esc(activeDay.day_name)}</span>
      <strong>${formatRupiah(activeDay.total_price_max)} · ${activeDay.total_kcal} kkal</strong>
    </div>
    ${weeklyHtml}
  `;
}

export function buildWhatsappScheduleText() {
  const { days, summary } = getState().plan;
  if (!days || days.length === 0) return "";
  const lines = ["*Jadwal Makan Mingguan (Mau Makan Apa?)*", ""];
  days.forEach((d) => {
    const s = d.slots?.sarapan ? `${d.slots.sarapan.name} (${formatRupiah(d.slots.sarapan.price_max)})` : "-";
    const l = d.slots?.siang ? `${d.slots.siang.name} (${formatRupiah(d.slots.siang.price_max)})` : "-";
    const m = d.slots?.malam ? `${d.slots.malam.name} (${formatRupiah(d.slots.malam.price_max)})` : "-";
    lines.push(`*${d.day_name}* (${formatRupiah(d.total_price_max)})`);
    lines.push(`- Sarapan: ${s}`);
    lines.push(`- Siang: ${l}`);
    lines.push(`- Malam: ${m}`);
    lines.push("");
  });
  if (summary) {
    lines.push(`Total 7 hari: ${formatRupiah(summary.weekly_total)} (Budget 7 hari: ${formatRupiah(summary.weekly_budget)})`);
  }
  return lines.join("\n").trim();
}

export async function copyPlanToWhatsapp() {
  const text = buildWhatsappScheduleText();
  if (!text) {
    showToast("Jadwal belum tersedia", { error: true });
    return;
  }
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(text);
    } else {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      ta.remove();
    }
    showToast("Jadwal disalin, siap tempel ke WhatsApp");
  } catch {
    showToast("Gagal menyalin jadwal ke clipboard", { error: true });
  }
}

export function hasAnyPlanSlots() {
  const prevDays = getState().plan.days || [];
  return prevDays.some((d) => d.slots?.sarapan || d.slots?.siang || d.slots?.malam);
}

export async function generateAutoPlan(overwrite = false) {
  try {
    const res = await api.generatePlan(overwrite);
    getState().plan.days = res.data;
    if (res.summary) getState().plan.summary = res.summary;
    notify("plan");
    const hasShortfall = (res.data || []).some((d) => d.budget_kurang);
    if (hasShortfall) {
      showToast("Jadwal diperbarui, tetapi beberapa hari melebihi budget harian", { error: true });
    } else {
      showToast(overwrite ? "Jadwal mingguan berhasil diacak ulang" : "Jadwal mingguan berhasil diisi otomatis");
    }
  } catch (err) {
    showToast(err.message, { error: true });
  }
}
