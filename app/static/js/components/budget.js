import { api } from "../api.js";
import { getState, notify } from "../state.js";
import { formatRupiah, iconSvg } from "../utils.js";
import { applyPlanPayload } from "./planner.js";
import { showToast } from "./toast.js";

export function renderBudgetPanel() {
  const budget = getState().budget;
  const input = document.getElementById("budgetInput");
  const pctEl = document.getElementById("budgetPercentText");
  const bar = document.getElementById("budgetProgressBar");
  const pill = document.getElementById("budgetStatusPill");
  if (!input || !pctEl || !bar || !pill) return;

  if (document.activeElement !== input) {
    input.value = formatRupiah(budget.daily_budget);
  }
  pctEl.textContent = `${budget.percent}%`;

  const clampedPct = Math.min(100, Math.max(0, budget.percent));
  bar.style.width = `${clampedPct}%`;
  bar.className = `progress-bar status-${budget.status}`;
  pill.className = `budget-status-pill status-${budget.status}`;

  if (budget.status === "over") {
    const overBy = Math.abs(budget.remaining);
    pill.innerHTML = `${iconSvg("alert")} <span>Over budget ${formatRupiah(overBy)}. Coba ganti satu menu atau naikkan budget.</span>`;
  } else if (budget.status === "hati-hati") {
    pill.innerHTML = `${iconSvg("alert")} <span>Hati-hati, sisa budget ${formatRupiah(budget.remaining)}</span>`;
  } else {
    pill.innerHTML = `${iconSvg("check")} <span>Aman, sisa budget ${formatRupiah(budget.remaining)}</span>`;
  }
}

export function initBudgetForm() {
  const form = document.getElementById("budgetForm");
  const input = document.getElementById("budgetInput");
  if (!form || !input) return;

  input.addEventListener("focus", () => {
    const digits = input.value.replace(/[^\d]/g, "");
    input.value = digits || String(getState().budget.daily_budget);
    input.select();
  });

  input.addEventListener("blur", () => {
    const digits = input.value.replace(/[^\d]/g, "");
    if (digits !== "") {
      input.value = formatRupiah(Number(digits));
    } else {
      input.value = formatRupiah(getState().budget.daily_budget);
    }
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const rawStr = input.value.replace(/[^\d]/g, "");
    if (rawStr === "") {
      showToast("Masukkan nominal budget harian", { error: true });
      return;
    }
    const raw = Number(rawStr);
    if (!Number.isSafeInteger(raw) || raw < 0 || raw > 10_000_000) {
      showToast("Budget harus antara Rp0 sampai Rp10.000.000", { error: true });
      return;
    }
    await saveBudget(raw);
    input.value = formatRupiah(raw);
  });
}

export async function saveBudget(dailyBudget) {
  try {
    const res = await api.updateBudget({ daily_budget: dailyBudget });
    getState().budget = res;
    notify("budget");
    api
      .getPlan()
      .then((planRes) => {
        applyPlanPayload(planRes);
        notify("plan");
      })
      .catch(() => {});
    showToast(`Budget harian disimpan (${formatRupiah(dailyBudget)})`);
  } catch (err) {
    showToast(err.message, { error: true });
  }
}
