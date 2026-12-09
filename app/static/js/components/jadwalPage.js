import { api } from "../api.js";
import {
  addDays,
  buildWeekDays,
  formatWeekRangeHeader,
  getNextWeekMonday,
  toIsoDateKey,
  toLocalDateOnly,
} from "../nextWeekDates.js";
import {
  formatTimeDot,
  SLOT_ORDER,
  SLOT_RULES,
  validateSlotEntry,
} from "../jadwalValidator.js";
import {
  loadWeekSchedule,
  resetWeekSchedule,
  saveWeekSchedule,
} from "../jadwalStorage.js";
import { esc, formatRupiah } from "../utils.js";
import { openConfirmDialog, closeDialog } from "./dialog.js";
import { showToast } from "./toast.js";

const QUICK_ALL_DAYS = [0, 1, 2, 3, 4, 5, 6];
const QUICK_WEEKDAYS = [0, 1, 2, 3, 4];

let currentMonday = null;
let weekData = null;
let selectedMobileDay = 0;
let editingContext = null; // { dayIdx, slotKey }
let copyContext = null; // { sourceDayIdx, slotKey: string | null }
let catalogMap = new Map();

function getTodayDate() {
  return toLocalDateOnly(new Date());
}

function formatBudgetDisplay(value) {
  if (value === null || value === undefined || value === "") return "";
  return `Rp${Number(value).toLocaleString("id-ID")}`;
}

function parseRupiahInput(raw) {
  const digits = String(raw || "").replace(/[^\d]/g, "");
  if (!digits) return null;
  const num = Number(digits);
  if (!Number.isSafeInteger(num) || num < 0) return NaN;
  return num;
}

function loadCurrentWeekData() {
  const weekKey = toIsoDateKey(currentMonday);
  weekData = loadWeekSchedule(weekKey);
  const daysMeta = buildWeekDays(currentMonday, getTodayDate());
  const todayIdx = daysMeta.findIndex((d) => d.isToday);
  if (todayIdx >= 0) {
    selectedMobileDay = todayIdx;
  } else if (selectedMobileDay < 0 || selectedMobileDay > 6) {
    selectedMobileDay = 0;
  }
}

function computeTotals() {
  let weeklyTotal = 0;
  let filledCount = 0;
  const perDay = [];

  for (let i = 0; i < 7; i += 1) {
    const dayObj = weekData.days[String(i)] || {};
    let dayTotal = 0;
    let dayFilled = 0;
    for (const slotKey of SLOT_ORDER) {
      const entry = dayObj[slotKey];
      if (entry && entry.name) {
        dayFilled += 1;
        filledCount += 1;
        if (typeof entry.cost === "number") {
          dayTotal += entry.cost;
          weeklyTotal += entry.cost;
        }
      }
    }
    perDay.push({ dayTotal, dayFilled });
  }
  return { weeklyTotal, filledCount, perDay };
}

function renderJadwalPage() {
  const root = document.getElementById("jadwalApp");
  if (!root || !currentMonday || !weekData) return;

  const todayRef = getTodayDate();
  const nextWeekMonday = getNextWeekMonday(todayRef);
  const weekKey = toIsoDateKey(currentMonday);
  const nextWeekKey = toIsoDateKey(nextWeekMonday);
  const daysMeta = buildWeekDays(currentMonday, todayRef);
  const { weeklyTotal, filledCount, perDay } = computeTotals();

  const headerTitleEl = document.getElementById("jadwalRangeTitle");
  const weekKeyBadgeEl = document.getElementById("jadwalWeekKeyBadge");
  const backNextBtn = document.getElementById("jadwalJumpNextBtn");
  const budgetInputEl = document.getElementById("jadwalWeeklyBudgetInput");
  const summaryEl = document.getElementById("jadwalWeeklySummary");
  const mobileTabsEl = document.getElementById("jadwalMobileTabs");
  const gridEl = document.getElementById("jadwalDaysGrid");

  if (headerTitleEl) {
    headerTitleEl.textContent = formatWeekRangeHeader(currentMonday);
  }
  if (weekKeyBadgeEl) {
    weekKeyBadgeEl.textContent =
      weekKey === nextWeekKey
        ? `Minggu depan · ${weekKey}`
        : `Pekan ${weekKey}`;
  }
  if (backNextBtn) {
    backNextBtn.classList.toggle("is-active", weekKey === nextWeekKey);
    backNextBtn.setAttribute("aria-pressed", weekKey === nextWeekKey ? "true" : "false");
  }
  if (budgetInputEl && document.activeElement !== budgetInputEl) {
    budgetInputEl.value = formatBudgetDisplay(weekData.weeklyBudget);
  }

  if (summaryEl) {
    const budget = weekData.weeklyBudget;
    let budgetBanner = "";
    if (typeof budget === "number") {
      if (weeklyTotal > budget) {
        budgetBanner = `<span class="jadwal-warn-pill status-over">Melebihi anggaran mingguan sebesar ${formatRupiah(weeklyTotal - budget)} (batas ${formatRupiah(budget)})</span>`;
      } else if (budget > 0 && weeklyTotal * 100 >= budget * 80) {
        budgetBanner = `<span class="jadwal-warn-pill status-hati-hati">Hampir mencapai anggaran mingguan (sisa ${formatRupiah(budget - weeklyTotal)})</span>`;
      } else {
        budgetBanner = `<span class="jadwal-warn-pill status-aman">Sesuai anggaran (sisa ${formatRupiah(budget - weeklyTotal)})</span>`;
      }
    }
    summaryEl.innerHTML = `
      <div class="jadwal-summary-stats">
        <span>Slot terisi: <strong class="tabular">${filledCount}/21</strong></span>
        <span>Total perkiraan biaya mingguan: <strong class="tabular">${formatRupiah(weeklyTotal)}</strong></span>
      </div>
      ${budgetBanner}
    `;
  }

  if (mobileTabsEl) {
    mobileTabsEl.innerHTML = daysMeta
      .map(
        (day) => `
        <button
          type="button"
          class="day-tab ${day.index === selectedMobileDay ? "is-active" : ""} ${day.isToday ? "is-today-tab" : ""}"
          data-aksi="jadwal-select-day"
          data-day="${day.index}"
          role="tab"
          aria-selected="${day.index === selectedMobileDay ? "true" : "false"}"
        >
          <span>${esc(day.shortTab)}</span>
        </button>
      `
      )
      .join("");
  }

  if (gridEl) {
    gridEl.innerHTML = daysMeta
      .map((day) => {
        const daySlots = weekData.days[String(day.index)] || {};
        const stats = perDay[day.index];
        const isMobileActive = day.index === selectedMobileDay;

        const slotsHtml = SLOT_ORDER.map((slotKey) => {
          const rule = SLOT_RULES[slotKey];
          const entry = daySlots[slotKey];
          if (!entry || !entry.name) {
            return `
              <div class="jadwal-slot-card is-empty">
                <div class="jadwal-slot-top">
                  <span class="jadwal-slot-name">${esc(rule.label)}</span>
                  <span class="jadwal-slot-time-hint tabular">${esc(rule.rangeText)}</span>
                </div>
                <button
                  type="button"
                  class="btn btn-quiet btn-compact jadwal-add-btn"
                  data-aksi="jadwal-open-slot"
                  data-day="${day.index}"
                  data-slot="${slotKey}"
                >
                  + Tambah ${esc(rule.label)}
                </button>
              </div>
            `;
          }

          return `
            <div class="jadwal-slot-card is-filled">
              <div class="jadwal-slot-top">
                <span class="jadwal-slot-name">${esc(rule.label)}</span>
                <span class="jadwal-slot-badge tabular">${esc(formatTimeDot(entry.time))}</span>
              </div>
              <strong class="jadwal-menu-title">${esc(entry.name)}</strong>
              ${
                typeof entry.cost === "number"
                  ? `<span class="jadwal-slot-cost tabular">${formatRupiah(entry.cost)}</span>`
                  : `<span class="jadwal-slot-cost is-muted">Biaya belum dicatat</span>`
              }
              ${
                entry.notes
                  ? `<p class="jadwal-slot-notes">${esc(entry.notes)}</p>`
                  : ""
              }
              <div class="jadwal-slot-actions">
                <button
                  type="button"
                  class="btn btn-secondary btn-compact"
                  data-aksi="jadwal-open-slot"
                  data-day="${day.index}"
                  data-slot="${slotKey}"
                >
                  Ubah
                </button>
                <button
                  type="button"
                  class="btn btn-quiet btn-compact"
                  data-aksi="jadwal-open-copy"
                  data-day="${day.index}"
                  data-slot="${slotKey}"
                  aria-label="Terapkan ${esc(rule.label)} ${esc(day.label)} ke hari lain"
                  title="Terapkan ke hari lain"
                >
                  Salin
                </button>
                <button
                  type="button"
                  class="icon-btn jadwal-del-btn"
                  data-aksi="jadwal-confirm-delete-slot"
                  data-day="${day.index}"
                  data-slot="${slotKey}"
                  aria-label="Hapus ${esc(rule.label)} ${esc(day.label)}"
                  title="Hapus"
                >
                  <svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <path d="M3 6h18" />
                    <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6" />
                    <path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
                  </svg>
                </button>
              </div>
            </div>
          `;
        }).join("");

        return `
          <article class="jadwal-day-card ${day.isToday ? "is-today" : ""} ${isMobileActive ? "is-mobile-active" : ""}" data-day-index="${day.index}">
            <header class="jadwal-day-head">
              <div>
                <h2 class="jadwal-day-title">${esc(day.label)}</h2>
                ${day.isToday ? `<span class="badge badge-warn">Hari ini</span>` : ""}
              </div>
              <span class="jadwal-day-total tabular">${formatRupiah(stats.dayTotal)}</span>
            </header>

            ${
              stats.dayFilled === 0
                ? `<p class="jadwal-day-empty-msg">Belum ada menu. Yuk, tambahkan!</p>`
                : ""
            }

            <div class="jadwal-slots-list">${slotsHtml}</div>

            ${
              stats.dayFilled > 0
                ? `<div class="jadwal-day-foot">
                     <button type="button" class="btn btn-quiet btn-compact" data-aksi="jadwal-open-copy" data-day="${day.index}">
                       Terapkan hari ini ke hari lain
                     </button>
                   </div>`
                : ""
            }
          </article>
        `;
      })
      .join("");
  }
}

function clearFieldErrors() {
  for (const field of ["time", "name", "cost", "notes"]) {
    const input = document.getElementById(`jadwalSlot${field.charAt(0).toUpperCase()}${field.slice(1)}`);
    const errEl = document.getElementById(`jadwalErr${field.charAt(0).toUpperCase()}${field.slice(1)}`);
    if (input) {
      input.classList.remove("is-invalid");
      input.removeAttribute("aria-invalid");
    }
    if (errEl) {
      errEl.textContent = "";
      errEl.hidden = true;
    }
  }
}

function showFieldErrors(errors) {
  for (const [field, msg] of Object.entries(errors)) {
    const cap = field.charAt(0).toUpperCase() + field.slice(1);
    const input = document.getElementById(`jadwalSlot${cap}`);
    const errEl = document.getElementById(`jadwalErr${cap}`);
    if (input) {
      input.classList.add("is-invalid");
      input.setAttribute("aria-invalid", "true");
    }
    if (errEl) {
      errEl.textContent = msg;
      errEl.hidden = false;
    }
  }
}

function openSlotEditor(dayIdx, slotKey) {
  const dlg = document.getElementById("jadwalSlotDialog");
  if (!dlg) return;

  const daysMeta = buildWeekDays(currentMonday, getTodayDate());
  const dayMeta = daysMeta[dayIdx];
  const rule = SLOT_RULES[slotKey];
  if (!dayMeta || !rule) return;

  editingContext = { dayIdx, slotKey };
  const existing = weekData.days[String(dayIdx)]?.[slotKey] || null;

  document.getElementById("jadwalSlotDialogTitle").textContent = `${existing ? "Ubah" : "Tambah"} ${rule.label}`;
  document.getElementById("jadwalSlotDialogSub").textContent = `${dayMeta.label} · Rentang jam ${rule.rangeText}`;

  const timeInput = document.getElementById("jadwalSlotTime");
  const nameInput = document.getElementById("jadwalSlotName");
  const costInput = document.getElementById("jadwalSlotCost");
  const notesInput = document.getElementById("jadwalSlotNotes");
  const quickTimesEl = document.getElementById("jadwalQuickTimes");

  timeInput.min = rule.minTime;
  timeInput.max = rule.maxTime;
  timeInput.value = existing?.time || rule.defaultTime;
  nameInput.value = existing?.name || "";
  costInput.value = existing && typeof existing.cost === "number" ? String(existing.cost) : "";
  notesInput.value = existing?.notes || "";

  if (quickTimesEl) {
    quickTimesEl.innerHTML = rule.quickTimes
      .map(
        (q) =>
          `<button type="button" class="chip chip-preset" data-aksi="jadwal-pick-time" data-time="${esc(q.value)}">${esc(q.label)}</button>`
      )
      .join("");
  }

  clearFieldErrors();
  dlg.showModal();
  nameInput.focus();
}

function handleSaveSlotForm(event) {
  event.preventDefault();
  if (!editingContext) return;

  const { dayIdx, slotKey } = editingContext;
  const daySlots = weekData.days[String(dayIdx)] || {};
  const rawInput = {
    time: document.getElementById("jadwalSlotTime")?.value,
    name: document.getElementById("jadwalSlotName")?.value,
    cost: document.getElementById("jadwalSlotCost")?.value,
    notes: document.getElementById("jadwalSlotNotes")?.value,
  };

  clearFieldErrors();
  const result = validateSlotEntry(slotKey, rawInput, daySlots);
  if (!result.valid) {
    showFieldErrors(result.errors);
    const firstErrField = Object.keys(result.errors)[0];
    if (firstErrField) {
      const cap = firstErrField.charAt(0).toUpperCase() + firstErrField.slice(1);
      document.getElementById(`jadwalSlot${cap}`)?.focus();
    }
    return;
  }

  weekData.days[String(dayIdx)][slotKey] = result.sanitized;
  saveWeekSchedule(toIsoDateKey(currentMonday), weekData);
  closeDialog("jadwalSlotDialog");
  editingContext = null;
  renderJadwalPage();
  showToast("Jadwal tersimpan");
}

function openCopyDialog(sourceDayIdx, slotKey = null) {
  const dlg = document.getElementById("jadwalCopyDialog");
  if (!dlg) return;

  copyContext = { sourceDayIdx, slotKey };
  const daysMeta = buildWeekDays(currentMonday, getTodayDate());
  const sourceDay = daysMeta[sourceDayIdx];
  const targetListEl = document.getElementById("jadwalCopyTargets");
  const subtitleEl = document.getElementById("jadwalCopySubtitle");

  if (subtitleEl) {
    subtitleEl.textContent = slotKey
      ? `Salin ${SLOT_RULES[slotKey].label} dari ${sourceDay.label} ke hari yang dipilih:`
      : `Salin seluruh slot terisi dari ${sourceDay.label} ke hari yang dipilih:`;
  }

  if (targetListEl) {
    targetListEl.innerHTML = daysMeta
      .map(
        (d) => `
        <label class="jadwal-check-item">
          <input type="checkbox" name="copyTargetDay" value="${d.index}" ${d.index === sourceDayIdx ? "disabled" : ""} />
          <span>${esc(d.label)} ${d.index === sourceDayIdx ? "(sumber)" : ""}</span>
        </label>
      `
      )
      .join("");
  }

  dlg.showModal();
}

function selectCopyTargets(indices) {
  const boxes = document.querySelectorAll('#jadwalCopyTargets input[name="copyTargetDay"]');
  boxes.forEach((box) => {
    if (box.disabled) return;
    box.checked = indices.includes(Number(box.value));
  });
}

function handleApplyCopy() {
  if (!copyContext) return;
  const { sourceDayIdx, slotKey } = copyContext;
  const checked = Array.from(
    document.querySelectorAll('#jadwalCopyTargets input[name="copyTargetDay"]:checked')
  ).map((el) => Number(el.value));

  if (checked.length === 0) {
    showToast("Pilih minimal satu hari tujuan", { error: true });
    return;
  }

  const sourceDay = weekData.days[String(sourceDayIdx)] || {};
  let appliedDays = 0;
  const skippedDays = [];
  const daysMeta = buildWeekDays(currentMonday, getTodayDate());

  for (const targetIdx of checked) {
    if (slotKey) {
      const entry = sourceDay[slotKey];
      if (!entry) continue;
      const targetDaySlots = weekData.days[String(targetIdx)] || {};
      const check = validateSlotEntry(slotKey, entry, targetDaySlots);
      if (!check.valid) {
        skippedDays.push(daysMeta[targetIdx].shortTab);
        continue;
      }
      weekData.days[String(targetIdx)][slotKey] = { ...entry };
      appliedDays += 1;
    } else {
      for (const k of SLOT_ORDER) {
        const entry = sourceDay[k];
        weekData.days[String(targetIdx)][k] = entry ? { ...entry } : null;
      }
      appliedDays += 1;
    }
  }

  saveWeekSchedule(toIsoDateKey(currentMonday), weekData);
  closeDialog("jadwalCopyDialog");
  copyContext = null;
  renderJadwalPage();

  if (skippedDays.length > 0 && appliedDays === 0) {
    showToast(`Bentrok jarak 3 jam pada ${skippedDays.join(", ")}`, { error: true });
  } else if (skippedDays.length > 0) {
    showToast(`Tersalin ke ${appliedDays} hari; dilewati karena bentrok jam: ${skippedDays.join(", ")}`);
  } else {
    showToast(`Jadwal tersimpan ke ${appliedDays} hari`);
  }
}

async function loadCatalogSuggestions() {
  const datalist = document.getElementById("jadwalCatalogList");
  if (!datalist) return;
  try {
    const res = await api.getMenus({ limit: 50, urut: "nama" });
    const items = res.data || [];
    catalogMap = new Map();
    datalist.innerHTML = items
      .map((item) => {
        catalogMap.set(item.name.toLowerCase(), item);
        return `<option value="${esc(item.name)}">${formatRupiah(item.price_max)} · ${esc(item.vendor?.name || "")}</option>`;
      })
      .join("");
  } catch {
    // Tetap berjalan normal meski gagal memuat saran katalog
  }
}

export function initJadwalPage() {
  currentMonday = getNextWeekMonday(getTodayDate());
  loadCurrentWeekData();
  renderJadwalPage();
  loadCatalogSuggestions();

  document.getElementById("jadwalSlotForm")?.addEventListener("submit", handleSaveSlotForm);

  document.getElementById("jadwalSlotName")?.addEventListener("change", (ev) => {
    const costInput = document.getElementById("jadwalSlotCost");
    if (!costInput || costInput.value.trim() !== "") return;
    const match = catalogMap.get(ev.target.value.trim().toLowerCase());
    if (match && typeof match.price_max === "number") {
      costInput.value = String(match.price_max);
    }
  });

  document.getElementById("jadwalBudgetForm")?.addEventListener("submit", (ev) => {
    ev.preventDefault();
    const budgetInput = document.getElementById("jadwalWeeklyBudgetInput");
    const errEl = document.getElementById("jadwalBudgetError");
    const parsed = parseRupiahInput(budgetInput?.value);

    if (Number.isNaN(parsed) || (parsed !== null && parsed > 100_000_000)) {
      budgetInput?.classList.add("is-invalid");
      if (errEl) {
        errEl.textContent = "Masukkan anggaran valid (0 sampai Rp100.000.000).";
        errEl.hidden = false;
      }
      return;
    }

    budgetInput?.classList.remove("is-invalid");
    if (errEl) {
      errEl.textContent = "";
      errEl.hidden = true;
    }

    weekData.weeklyBudget = parsed;
    saveWeekSchedule(toIsoDateKey(currentMonday), weekData);
    renderJadwalPage();
    showToast("Jadwal tersimpan");
  });
}

export function handleJadwalAction(aksi, target) {
  switch (aksi) {
    case "jadwal-prev-week":
      currentMonday = addDays(currentMonday, -7);
      loadCurrentWeekData();
      renderJadwalPage();
      return true;

    case "jadwal-next-week":
      currentMonday = addDays(currentMonday, 7);
      loadCurrentWeekData();
      renderJadwalPage();
      return true;

    case "jadwal-jump-next":
      currentMonday = getNextWeekMonday(getTodayDate());
      loadCurrentWeekData();
      renderJadwalPage();
      return true;

    case "jadwal-select-day":
      selectedMobileDay = Number(target.dataset.day) || 0;
      renderJadwalPage();
      return true;

    case "jadwal-open-slot":
      openSlotEditor(Number(target.dataset.day), target.dataset.slot);
      return true;

    case "jadwal-pick-time": {
      const timeInput = document.getElementById("jadwalSlotTime");
      if (timeInput) {
        timeInput.value = target.dataset.time || "";
        timeInput.focus();
      }
      return true;
    }

    case "jadwal-confirm-delete-slot": {
      const dayIdx = Number(target.dataset.day);
      const slotKey = target.dataset.slot;
      const daysMeta = buildWeekDays(currentMonday, getTodayDate());
      const label = `${SLOT_RULES[slotKey]?.label || slotKey} (${daysMeta[dayIdx]?.label || ""})`;
      openConfirmDialog({
        title: "Hapus menu dari jadwal",
        message: `Yakin ingin menghapus ${label}?`,
        okLabel: "Hapus",
        onConfirm: () => {
          weekData.days[String(dayIdx)][slotKey] = null;
          saveWeekSchedule(toIsoDateKey(currentMonday), weekData);
          renderJadwalPage();
          showToast("Menu dihapus dari jadwal");
        },
      });
      return true;
    }

    case "jadwal-open-copy":
      openCopyDialog(Number(target.dataset.day), target.dataset.slot || null);
      return true;

    case "jadwal-copy-weekdays":
      selectCopyTargets(QUICK_WEEKDAYS);
      return true;

    case "jadwal-copy-all":
      selectCopyTargets(QUICK_ALL_DAYS);
      return true;

    case "jadwal-apply-copy":
      handleApplyCopy();
      return true;

    case "jadwal-confirm-reset-week": {
      const rangeLabel = formatWeekRangeHeader(currentMonday);
      openConfirmDialog({
        title: "Reset jadwal minggu ini",
        message: `Semua menu dan catatan pada ${rangeLabel} akan dihapus. Lanjutkan?`,
        okLabel: "Reset jadwal",
        onConfirm: () => {
          const res = resetWeekSchedule(toIsoDateKey(currentMonday));
          weekData = res.data;
          renderJadwalPage();
          showToast("Jadwal minggu ini berhasil direset");
        },
      });
      return true;
    }

    default:
      return false;
  }
}
