import { api } from "../api.js";
import { getJakartaNowParts, getState, notify } from "../state.js";
import { esc, formatRupiah, iconSvg } from "../utils.js";
import { showToast } from "./toast.js";

const DAY_SHORTS = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"];
const MONTH_NAMES = [
  "Januari",
  "Februari",
  "Maret",
  "April",
  "Mei",
  "Juni",
  "Juli",
  "Agustus",
  "September",
  "Oktober",
  "November",
  "Desember",
];
const MONTH_SHORTS = [
  "Jan",
  "Feb",
  "Mar",
  "Apr",
  "Mei",
  "Jun",
  "Jul",
  "Agu",
  "Sep",
  "Okt",
  "Nov",
  "Des",
];

const MEAL_ORDER = ["sarapan", "siang", "malam"];
const MEAL_NAMES = {
  sarapan: "Sarapan",
  siang: "Makan siang",
  malam: "Makan malam",
};
const MEAL_LOWER = {
  sarapan: "sarapan",
  siang: "makan siang",
  malam: "makan malam",
};
const MEAL_ICONS = {
  sarapan: "sunrise",
  siang: "sun",
  malam: "moon",
};
const DEFAULT_MEAL_WINDOWS = {
  sarapan: ["06:30", "09:00"],
  siang: ["11:30", "14:00"],
  malam: ["17:30", "20:00"],
};
const STATUS_LABELS = {
  aman: "Aman",
  "hati-hati": "Hati-hati",
  over: "Melebihi budget",
};

let tickerId = null;
let visibilityBound = false;

export function applyPlanPayload(res) {
  const plan = getState().plan;
  plan.status = "ok";
  plan.days = res.data || [];
  plan.summary = res.summary || null;
  plan.guidance = Array.isArray(res.guidance) ? res.guidance : [];
  if (res.meal_windows) {
    plan.meal_windows = res.meal_windows;
  }
}

function getMealWindows() {
  return getState().plan.meal_windows || DEFAULT_MEAL_WINDOWS;
}

function formatDotTime(hhmm) {
  return String(hhmm || "").replace(":", ".");
}

function formatWindowRange(waktu) {
  const win = getMealWindows()[waktu] || DEFAULT_MEAL_WINDOWS[waktu];
  return `${formatDotTime(win[0])} - ${formatDotTime(win[1])}`;
}

function getWeekDatesInfo() {
  const now = getJakartaNowParts();
  const todayUtc = Date.UTC(now.year, now.month - 1, now.day);
  const mondayUtc = todayUtc - now.dayIndex * 86_400_000;
  const dates = Array.from({ length: 7 }, (_, idx) => {
    const d = new Date(mondayUtc + idx * 86_400_000);
    return {
      day: d.getUTCDate(),
      month: d.getUTCMonth(),
      year: d.getUTCFullYear(),
    };
  });
  return { now, dates };
}

function formatShortDate(d) {
  return `${d.day} ${MONTH_SHORTS[d.month]}`;
}

function formatFullDate(d) {
  return `${d.day} ${MONTH_NAMES[d.month]}`;
}

function formatWeekChip(dates) {
  const mon = dates[0];
  const sun = dates[6];
  if (mon.month === sun.month && mon.year === sun.year) {
    return `Minggu ini · ${mon.day} sampai ${sun.day} ${MONTH_NAMES[sun.month]} ${sun.year}`;
  }
  if (mon.year === sun.year) {
    return `Minggu ini · ${mon.day} ${MONTH_NAMES[mon.month]} sampai ${sun.day} ${MONTH_NAMES[sun.month]} ${sun.year}`;
  }
  return `Minggu ini · ${mon.day} ${MONTH_NAMES[mon.month]} ${mon.year} sampai ${sun.day} ${MONTH_NAMES[sun.month]} ${sun.year}`;
}

function hasDaySlots(day) {
  return Boolean(day && day.slots && (day.slots.sarapan || day.slots.siang || day.slots.malam));
}

function renderStatusChip(status) {
  if (!status || !STATUS_LABELS[status]) return "";
  return `<span class="plan-status-chip status-${esc(status)}">${esc(STATUS_LABELS[status])}</span>`;
}

function renderSummaryCard(days, summary, dates) {
  const chipEl = document.getElementById("scheduleDateChip");
  if (chipEl) {
    chipEl.textContent = formatWeekChip(dates);
  }

  const budgetState = getState().budget;
  const dailyBudget = summary
    ? Math.round(summary.weekly_budget / 7)
    : Number(budgetState?.daily_budget ?? 50000);
  const weeklyBudget = summary ? summary.weekly_budget : dailyBudget * 7;
  const weeklyTotal = summary
    ? summary.weekly_total
    : days.reduce((s, d) => s + (d.total_price_max || 0), 0);
  const percent = summary ? summary.percent : 0;
  const status = summary ? summary.status : "aman";
  const remaining = summary ? summary.remaining : weeklyBudget - weeklyTotal;

  const labelEl = document.getElementById("summaryBudgetLabel");
  const totalEl = document.getElementById("summaryWeeklyTotal");
  const capEl = document.getElementById("summaryWeeklyBudget");
  const trackEl = document.getElementById("summaryProgressTrack");
  const barEl = document.getElementById("summaryProgressBar");
  const pillEl = document.getElementById("summaryStatusPill");
  const avgCostEl = document.getElementById("summaryAvgCost");
  const avgKcalEl = document.getElementById("summaryAvgKcal");

  if (labelEl) {
    labelEl.textContent = `Budget 7 hari (${formatRupiah(dailyBudget)} per hari)`;
  }
  if (totalEl) {
    totalEl.textContent = formatRupiah(weeklyTotal);
  }
  if (capEl) {
    capEl.textContent = `dari ${formatRupiah(weeklyBudget)}`;
  }
  if (trackEl) {
    trackEl.setAttribute("aria-label", `Terpakai ${percent}% dari budget 7 hari`);
  }
  if (barEl) {
    const clampedPct = Math.min(100, Math.max(0, percent));
    barEl.style.width = `${clampedPct}%`;
    barEl.className = `progress-bar status-${status}`;
  }
  if (pillEl) {
    pillEl.className = `budget-status-pill status-${status}`;
    if (status === "over") {
      pillEl.innerHTML = `${iconSvg("alert")} <span>Melebihi budget · lebih ${formatRupiah(Math.abs(remaining))}</span>`;
    } else if (status === "hati-hati") {
      pillEl.innerHTML = `${iconSvg("alert")} <span>Hati-hati · sisa ${formatRupiah(remaining)}</span>`;
    } else {
      pillEl.innerHTML = `${iconSvg("check")} <span>Aman · sisa ${formatRupiah(remaining)}</span>`;
    }
  }

  const filledDays = days.filter(hasDaySlots);
  const avgCost = filledDays.length
    ? Math.round(filledDays.reduce((s, d) => s + (d.total_price_max || 0), 0) / filledDays.length)
    : 0;
  const avgKcal = filledDays.length
    ? Math.round(filledDays.reduce((s, d) => s + (d.total_kcal || 0), 0) / filledDays.length)
    : 0;

  if (avgCostEl) {
    avgCostEl.textContent = `${formatRupiah(avgCost)} / hari`;
  }
  if (avgKcalEl) {
    avgKcalEl.textContent = `${avgKcal} kkal / hari`;
  }
  return dailyBudget;
}

function renderDesktopBoard(days, dates, todayIdx, dailyBudget) {
  const labelCells = MEAL_ORDER.map(
    (w) => `
      <div class="board-label-cell">
        <span class="board-label-title">${iconSvg(MEAL_ICONS[w])} <span>${esc(MEAL_NAMES[w])}</span></span>
        <span class="board-label-time tabular">${esc(formatWindowRange(w))}</span>
      </div>
    `
  ).join("");

  const dayColumns = days
    .map((d, idx) => {
      const isToday = idx === todayIdx;
      const dateStr = formatShortDate(dates[idx]);
      const slotBtns = MEAL_ORDER.map((waktu) => {
        const item = d.slots?.[waktu];
        const ariaLabel = `Ubah ${MEAL_LOWER[waktu]} ${d.day_name}: ${item ? item.name : "Kosong"}`;
        if (!item) {
          return `
            <button
              type="button"
              class="board-slot-btn is-empty"
              data-aksi="edit-plan-slot"
              data-day="${d.day_of_week}"
              data-waktu="${waktu}"
              data-menu-id=""
              aria-label="${esc(ariaLabel)}"
            >
              <span class="slot-empty-title">Kosong</span>
              <span class="slot-empty-cta">Pilih menu</span>
            </button>
          `;
        }
        const kcalText = item.kcal !== null && item.kcal !== undefined
          ? `${item.kcal} kkal`
          : "Kalori belum dicatat";
        return `
          <button
            type="button"
            class="board-slot-btn is-filled"
            data-aksi="edit-plan-slot"
            data-day="${d.day_of_week}"
            data-waktu="${waktu}"
            data-menu-id="${item.id}"
            aria-label="${esc(ariaLabel)}"
          >
            <strong class="slot-menu-name">${esc(item.name)}</strong>
            <span class="slot-menu-price tabular">${formatRupiah(item.price_max)}</span>
            <span class="slot-menu-kcal tabular">${esc(kcalText)}</span>
          </button>
        `;
      }).join("");

      const statusChip = hasDaySlots(d) ? renderStatusChip(d.status) : "";

      return `
        <div class="board-day-col ${isToday ? "is-today" : ""}">
          <div class="board-day-head ${isToday ? "is-today" : ""}">
            <div class="board-day-head-top">
              <strong>${esc(d.day_name)}</strong>
              ${isToday ? '<span class="today-pill">HARI INI</span>' : ""}
            </div>
            <span class="board-day-date tabular">${esc(dateStr)}</span>
          </div>
          ${slotBtns}
          <div class="board-day-total">
            <strong class="tabular">${formatRupiah(d.total_price_max)}</strong>
            <span class="board-total-kcal tabular">${d.total_kcal} kkal</span>
            ${statusChip}
          </div>
        </div>
      `;
    })
    .join("");

  return `
    <div class="board-desktop-wrap">
      <div class="board-scroll-wrap">
        <div class="board-grid">
          <div class="board-label-col">
            <div class="board-corner-cell">Waktu makan</div>
            ${labelCells}
            <div class="board-label-total">
              <strong>Total harian</strong>
              <span class="tabular">maks. ${formatRupiah(dailyBudget)}</span>
            </div>
          </div>
          ${dayColumns}
        </div>
      </div>
    </div>
  `;
}

function renderMobileBoard(days, dates, todayIdx, selectedDay) {
  const activeIdx = selectedDay >= 0 && selectedDay < 7 ? selectedDay : todayIdx;
  const activeDay = days[activeIdx] || days[0];
  const activeDate = dates[activeIdx];
  const isSelectedToday = activeIdx === todayIdx;

  const tabsHtml = days
    .map((d, idx) => {
      const isActive = idx === activeIdx;
      const isToday = idx === todayIdx;
      return `
        <button
          type="button"
          class="mobile-day-tab ${isActive ? "is-active" : ""} ${isToday ? "is-today" : ""}"
          data-aksi="select-plan-day"
          data-day="${idx}"
          role="tab"
          aria-selected="${isActive ? "true" : "false"}"
        >
          <span class="mobile-tab-day">${esc(DAY_SHORTS[idx])}</span>
          <strong class="mobile-tab-num tabular">${dates[idx].day}</strong>
        </button>
      `;
    })
    .join("");

  const activeSlotsHtml = MEAL_ORDER.map((waktu) => {
    const item = activeDay.slots?.[waktu];
    const ariaLabel = `Ubah ${MEAL_LOWER[waktu]} ${activeDay.day_name}: ${item ? item.name : "Kosong"}`;
    const metaText = item
      ? `${formatRupiah(item.price_max)} · ${item.kcal !== null && item.kcal !== undefined ? `${item.kcal} kkal` : "Kalori belum dicatat"}`
      : "Belum diisi";
    return `
      <div class="mobile-slot-row">
        <div class="mobile-slot-info">
          <small>${iconSvg(MEAL_ICONS[waktu])} ${esc(MEAL_NAMES[waktu])} · ${esc(formatWindowRange(waktu))}</small>
          <strong>${item ? esc(item.name) : "Kosong"}</strong>
          <span class="tabular">${esc(metaText)}</span>
        </div>
        <button
          type="button"
          class="btn btn-secondary btn-compact"
          data-aksi="edit-plan-slot"
          data-day="${activeDay.day_of_week}"
          data-waktu="${waktu}"
          data-menu-id="${item ? item.id : ""}"
          aria-label="${esc(ariaLabel)}"
        >
          ${item ? "Ubah" : "Pilih"}
        </button>
      </div>
    `;
  }).join("");

  const overviewRows = days
    .map((d, idx) => {
      const isToday = idx === todayIdx;
      const isActive = idx === activeIdx;
      const label = isToday ? "Hari ini" : `${d.day_name}, ${formatShortDate(dates[idx])}`;
      const chip = hasDaySlots(d) ? renderStatusChip(d.status) : "";
      return `
        <button
          type="button"
          class="overview-row ${isActive ? "is-active" : ""}"
          data-aksi="select-plan-day"
          data-day="${idx}"
        >
          <span class="overview-day">${esc(label)}</span>
          <span class="overview-meta tabular">${formatRupiah(d.total_price_max)} · ${d.total_kcal} kkal</span>
          <span class="overview-status">${chip}</span>
        </button>
      `;
    })
    .join("");

  return `
    <div class="board-mobile">
      <div class="mobile-day-tabs" role="tablist" aria-label="Pilih hari dalam seminggu">
        ${tabsHtml}
      </div>

      <div class="mobile-selected-day-card">
        <div class="mobile-day-card-head">
          <div>
            <h3>${esc(activeDay.day_name)}, ${esc(formatFullDate(activeDate))}</h3>
          </div>
          ${isSelectedToday ? '<span class="today-pill">HARI INI</span>' : ""}
        </div>

        <div class="mobile-slots-list">
          ${activeSlotsHtml}
        </div>

        <div class="mobile-day-total">
          <div class="tabular">
            <span>Total hari ini</span>
            <strong>${formatRupiah(activeDay.total_price_max)} · ${activeDay.total_kcal} kkal</strong>
          </div>
          ${hasDaySlots(activeDay) ? renderStatusChip(activeDay.status) : ""}
        </div>
      </div>

      <div class="mobile-week-overview">
        <h4>Seminggu sekilas</h4>
        <div class="overview-list">
          ${overviewRows}
        </div>
      </div>
    </div>
  `;
}

function getTodayTimingInfo(hhmm) {
  const windows = getMealWindows();
  for (const w of MEAL_ORDER) {
    const [start, end] = windows[w] || DEFAULT_MEAL_WINDOWS[w];
    if (hhmm >= start && hhmm <= end) {
      return {
        headerChip: `Waktunya ${MEAL_LOWER[w]}`,
        headerTone: "now",
      };
    }
  }
  for (const w of MEAL_ORDER) {
    const [start] = windows[w] || DEFAULT_MEAL_WINDOWS[w];
    if (hhmm < start) {
      return {
        headerChip: `Berikutnya: ${MEAL_NAMES[w]} pukul ${formatDotTime(start)}`,
        headerTone: "next",
      };
    }
  }
  return {
    headerChip: "Jadwal hari ini selesai",
    headerTone: "done",
  };
}

function getSlotTimeStatus(waktu, hhmm) {
  const windows = getMealWindows();
  const [start, end] = windows[waktu] || DEFAULT_MEAL_WINDOWS[waktu];
  if (hhmm > end) return { label: "Sudah lewat", cls: "is-past" };
  if (hhmm >= start && hhmm <= end) return { label: "Sekarang", cls: "is-now" };
  return { label: "Nanti", cls: "is-upcoming" };
}

function renderTodayCard(days, dates, now) {
  const card = document.getElementById("todayCard");
  if (!card) return;

  if (!days || days.length === 0) {
    card.innerHTML = `
      <div class="panel-head"><h2>Hari ini</h2></div>
      <p class="section-sub">Memuat jadwal hari ini...</p>
    `;
    return;
  }

  const todayIdx = now.dayIndex;
  const todayDay = days[todayIdx] || days[0];
  const todayDate = dates[todayIdx];
  const timing = getTodayTimingInfo(now.hhmm);

  const rowsHtml = MEAL_ORDER.map((waktu) => {
    const item = todayDay.slots?.[waktu];
    const slotStatus = getSlotTimeStatus(waktu, now.hhmm);
    const ariaLabel = `Ubah ${MEAL_LOWER[waktu]} ${todayDay.day_name}: ${item ? item.name : "Kosong"}`;
    const kcalText = item
      ? item.kcal !== null && item.kcal !== undefined
        ? `${item.kcal} kkal`
        : "Kalori belum dicatat"
      : "";

    return `
      <div class="today-slot-row ${slotStatus.cls}">
        <div class="today-slot-main">
          <div class="today-slot-top">
            <span class="today-slot-label">${iconSvg(MEAL_ICONS[waktu])} ${esc(MEAL_NAMES[waktu])} · <span class="tabular">${esc(formatWindowRange(waktu))}</span></span>
            <span class="time-status-pill ${slotStatus.cls}">${esc(slotStatus.label)}</span>
          </div>
          ${
            item
              ? `<strong class="today-slot-title">${esc(item.name)}</strong>
                 <span class="today-slot-meta">${esc(item.vendor.name)} · ${esc(item.area.name)}</span>
                 <span class="today-slot-price tabular">${formatRupiah(item.price_max)} · ${esc(kcalText)}</span>`
              : `<strong class="today-slot-title is-empty">Kosong</strong>
                 <span class="today-slot-meta">Belum ada menu dipilih untuk waktu ini</span>`
          }
        </div>
        <button
          type="button"
          class="btn btn-secondary btn-compact"
          data-aksi="edit-plan-slot"
          data-day="${todayDay.day_of_week}"
          data-waktu="${waktu}"
          data-menu-id="${item ? item.id : ""}"
          aria-label="${esc(ariaLabel)}"
        >
          ${item ? "Ubah" : "Pilih"}
        </button>
      </div>
    `;
  }).join("");

  card.innerHTML = `
    <div class="panel-head today-card-head">
      <h2>Hari ini · ${esc(todayDay.day_name)}, ${esc(formatFullDate(todayDate))}</h2>
      <span class="today-phase-chip is-${esc(timing.headerTone)}">${esc(timing.headerChip)}</span>
    </div>
    <div class="today-slots-list">
      ${rowsHtml}
    </div>
  `;
}

function renderGuidanceCard(guidance) {
  const card = document.getElementById("guidanceCard");
  const listEl = document.getElementById("guidanceList");
  if (!card || !listEl) return;

  if (!guidance || guidance.length === 0) {
    card.hidden = true;
    listEl.innerHTML = "";
    return;
  }

  card.hidden = false;
  listEl.innerHTML = guidance
    .map((g) => {
      const iconName = MEAL_ICONS[g.kunci] || "sun";
      return `
        <div class="guidance-item">
          <div class="guidance-icon" aria-hidden="true">${iconSvg(iconName)}</div>
          <div class="guidance-copy">
            <strong>${esc(g.judul)}</strong>
            <p>${esc(g.isi)}</p>
          </div>
        </div>
      `;
    })
    .join("");
}

export function renderPlanner() {
  const boardEl = document.getElementById("scheduleBoard");
  if (!boardEl) return;

  const { status, days, summary, guidance, selectedDay } = getState().plan;
  const { now, dates } = getWeekDatesInfo();
  const dailyBudget = renderSummaryCard(days || [], summary, dates);

  if (status === "loading") {
    boardEl.innerHTML = '<div class="board-loading">Memuat jadwal...</div>';
    renderTodayCard([], dates, now);
    renderGuidanceCard([]);
    return;
  }

  if (status === "error") {
    boardEl.innerHTML = `
      <div class="state-box">
        <p>Gagal memuat jadwal mingguan.</p>
        <button type="button" class="btn btn-primary" data-aksi="retry-plan">Coba lagi</button>
      </div>
    `;
    renderTodayCard(days || [], dates, now);
    renderGuidanceCard(guidance || []);
    return;
  }

  if (!hasAnyPlanSlots()) {
    boardEl.innerHTML = `
      <div class="schedule-empty-card">
        <img
          src="/static/img/owl-mascot.webp"
          srcset="/static/img/owl-mascot.webp 1x, /static/img/owl-mascot@2x.webp 2x"
          alt="Maskot burung hantu Mau Makan Apa?"
          class="empty-mascot-img"
          width="96"
          height="96"
        />
        <h3>Jadwal minggu ini masih kosong</h3>
        <p>Isi otomatis sesuai budget ${formatRupiah(dailyBudget)} per hari, lalu ubah menu yang tidak cocok.</p>
        <button type="button" class="btn btn-primary" data-aksi="smart-generate-plan">Isi otomatis</button>
      </div>
    `;
  } else {
    boardEl.innerHTML =
      renderDesktopBoard(days, dates, now.dayIndex, dailyBudget) +
      renderMobileBoard(days, dates, now.dayIndex, selectedDay);
  }

  renderTodayCard(days, dates, now);
  renderGuidanceCard(guidance);
}

export function startTodayTicker() {
  const scheduleTick = () => {
    if (tickerId) {
      clearInterval(tickerId);
      tickerId = null;
    }
    if (!document.hidden) {
      tickerId = setInterval(() => {
        if (!document.hidden) {
          renderPlanner();
        }
      }, 60_000);
    }
  };

  scheduleTick();
  if (!visibilityBound) {
    visibilityBound = true;
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) {
        if (tickerId) {
          clearInterval(tickerId);
          tickerId = null;
        }
      } else {
        renderPlanner();
        scheduleTick();
      }
    });
  }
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
    if (!res.data) {
      showToast("Belum ada kombinasi menu yang cocok untuk mengisi jadwal", { error: true });
      return;
    }
    applyPlanPayload(res);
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
