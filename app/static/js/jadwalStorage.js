/**
 * Adapter penyimpanan jadwal mingguan ke localStorage dengan key per minggu (YYYY-MM-DD).
 * Dibungkus dalam satu modul agar mudah dipindahkan ke REST API/SQLite di masa depan.
 */

import { MAX_MENU_NAME_LEN, MAX_NOTES_LEN, SLOT_ORDER, timeToMinutes } from "./jadwalValidator.js";

const KEY_PREFIX = "mmq:jadwal:";

export function makeWeekStorageKey(weekMondayKey) {
  return `${KEY_PREFIX}${weekMondayKey}`;
}

export function createEmptyWeekData(weekMondayKey) {
  const days = {};
  for (let i = 0; i < 7; i += 1) {
    days[String(i)] = { sarapan: null, siang: null, malam: null };
  }
  return {
    weekKey: weekMondayKey,
    weeklyBudget: null,
    days,
  };
}

function sanitizeSlot(raw) {
  if (!raw || typeof raw !== "object") return null;
  const name = typeof raw.name === "string" ? raw.name.trim().slice(0, MAX_MENU_NAME_LEN) : "";
  const time = typeof raw.time === "string" ? raw.time.trim() : "";
  if (!name || timeToMinutes(time) === null) return null;

  let cost = null;
  if (raw.cost !== null && raw.cost !== undefined && raw.cost !== "") {
    const n = Number(raw.cost);
    if (Number.isInteger(n) && n >= 0 && n <= 10_000_000) {
      cost = n;
    }
  }
  const notes = typeof raw.notes === "string" ? raw.notes.trim().slice(0, MAX_NOTES_LEN) : "";
  return { time, name, cost, notes };
}

function sanitizeWeekData(parsed, weekMondayKey) {
  const base = createEmptyWeekData(weekMondayKey);
  if (!parsed || typeof parsed !== "object") return base;

  if (parsed.weeklyBudget !== null && parsed.weeklyBudget !== undefined && parsed.weeklyBudget !== "") {
    const budget = Number(parsed.weeklyBudget);
    if (Number.isInteger(budget) && budget >= 0 && budget <= 100_000_000) {
      base.weeklyBudget = budget;
    }
  }

  if (parsed.days && typeof parsed.days === "object") {
    for (let i = 0; i < 7; i += 1) {
      const dayRaw = parsed.days[String(i)];
      if (!dayRaw || typeof dayRaw !== "object") continue;
      for (const slotKey of SLOT_ORDER) {
        base.days[String(i)][slotKey] = sanitizeSlot(dayRaw[slotKey]);
      }
    }
  }

  return base;
}

export function loadWeekSchedule(weekMondayKey, storage = window.localStorage) {
  try {
    const raw = storage.getItem(makeWeekStorageKey(weekMondayKey));
    if (!raw) return createEmptyWeekData(weekMondayKey);
    const parsed = JSON.parse(raw);
    return sanitizeWeekData(parsed, weekMondayKey);
  } catch {
    return createEmptyWeekData(weekMondayKey);
  }
}

export function saveWeekSchedule(weekMondayKey, data, storage = window.localStorage) {
  const clean = sanitizeWeekData(data, weekMondayKey);
  try {
    storage.setItem(makeWeekStorageKey(weekMondayKey), JSON.stringify(clean));
    return { ok: true, data: clean };
  } catch {
    return { ok: false, data: clean };
  }
}

export function resetWeekSchedule(weekMondayKey, storage = window.localStorage) {
  const fresh = createEmptyWeekData(weekMondayKey);
  try {
    storage.removeItem(makeWeekStorageKey(weekMondayKey));
    return { ok: true, data: fresh };
  } catch {
    return { ok: false, data: fresh };
  }
}
