/**
 * Definisi slot waktu makan & aturan validasi jadwal harian.
 */

export const SLOT_RULES = {
  sarapan: {
    key: "sarapan",
    label: "Sarapan",
    minTime: "05:00",
    maxTime: "10:00",
    defaultTime: "07:00",
    rangeText: "05.00-10.00",
    quickTimes: [
      { label: "06.00", value: "06:00" },
      { label: "Pagi 07.00", value: "07:00" },
      { label: "09.00", value: "09:00" },
    ],
  },
  siang: {
    key: "siang",
    label: "Makan Siang",
    minTime: "11:00",
    maxTime: "15:00",
    defaultTime: "12:30",
    rangeText: "11.00-15.00",
    quickTimes: [
      { label: "11.30", value: "11:30" },
      { label: "Siang 12.30", value: "12:30" },
      { label: "14.00", value: "14:00" },
    ],
  },
  malam: {
    key: "malam",
    label: "Makan Malam",
    minTime: "17:30",
    maxTime: "21:30",
    defaultTime: "19:00",
    rangeText: "17.30-21.30",
    quickTimes: [
      { label: "18.00", value: "18:00" },
      { label: "Malam 19.00", value: "19:00" },
      { label: "20.30", value: "20:30" },
    ],
  },
};

export const SLOT_ORDER = ["sarapan", "siang", "malam"];
export const MIN_GAP_MINUTES = 180; // Minimal selisih 3 jam antar waktu makan
export const MAX_MENU_NAME_LEN = 60;
export const MAX_NOTES_LEN = 200;

/** Konversi HH:mm menjadi menit sejak 00:00, atau null bila tidak valid. */
export function timeToMinutes(hhmm) {
  if (typeof hhmm !== "string") return null;
  const match = /^([01]\d|2[0-3]):([0-5]\d)$/.exec(hhmm.trim());
  if (!match) return null;
  return Number(match[1]) * 60 + Number(match[2]);
}

/** Format HH:mm menjadi HH.mm untuk tampilan ramah Bahasa Indonesia. */
export function formatTimeDot(hhmm) {
  return typeof hhmm === "string" ? hhmm.replace(":", ".") : "";
}

/**
 * Validasi input slot sebelum disimpan.
 * Mengembalikan `{ valid: boolean, errors: { time?, name?, cost?, notes? }, sanitized }`.
 */
export function validateSlotEntry(slotKey, rawInput, daySlots = {}) {
  const rule = SLOT_RULES[slotKey];
  if (!rule) {
    return { valid: false, errors: { time: "Slot waktu makan tidak dikenali." }, sanitized: null };
  }

  const errors = {};
  const timeStr = typeof rawInput?.time === "string" ? rawInput.time.trim() : "";
  const timeMin = timeToMinutes(timeStr);
  const minAllowed = timeToMinutes(rule.minTime);
  const maxAllowed = timeToMinutes(rule.maxTime);

  if (timeMin === null) {
    errors.time = `Isi jam makan yang valid (format 24 jam, contoh ${formatTimeDot(rule.defaultTime)}).`;
  } else if (timeMin < minAllowed || timeMin > maxAllowed) {
    errors.time = `${rule.label} sebaiknya antara ${rule.rangeText}`;
  } else {
    // Cek urutan & selisih minimal 3 jam terhadap slot lain yang terisi di hari yang sama
    const currentIndex = SLOT_ORDER.indexOf(slotKey);
    for (let i = 0; i < SLOT_ORDER.length; i += 1) {
      if (i === currentIndex) continue;
      const otherKey = SLOT_ORDER[i];
      const otherEntry = daySlots?.[otherKey];
      if (!otherEntry || !otherEntry.name) continue;
      const otherMin = timeToMinutes(otherEntry.time);
      if (otherMin === null) continue;

      const otherLabel = SLOT_RULES[otherKey].label;
      if (i < currentIndex) {
        if (timeMin <= otherMin) {
          errors.time = `${rule.label} harus lebih akhir dari ${otherLabel} (${formatTimeDot(otherEntry.time)}).`;
          break;
        }
        if (timeMin - otherMin < MIN_GAP_MINUTES) {
          errors.time = `Jarak ${rule.label} dengan ${otherLabel} (${formatTimeDot(otherEntry.time)}) minimal 3 jam.`;
          break;
        }
      } else {
        if (timeMin >= otherMin) {
          errors.time = `${rule.label} harus lebih awal dari ${otherLabel} (${formatTimeDot(otherEntry.time)}).`;
          break;
        }
        if (otherMin - timeMin < MIN_GAP_MINUTES) {
          errors.time = `Jarak ${rule.label} dengan ${otherLabel} (${formatTimeDot(otherEntry.time)}) minimal 3 jam.`;
          break;
        }
      }
    }
  }

  const cleanName = typeof rawInput?.name === "string" ? rawInput.name.trim() : "";
  if (!cleanName) {
    errors.name = "Nama menu wajib diisi.";
  } else if (cleanName.length > MAX_MENU_NAME_LEN) {
    errors.name = `Nama menu maksimal ${MAX_MENU_NAME_LEN} karakter.`;
  }

  const rawCost = rawInput?.cost;
  let cleanCost = null;
  if (rawCost !== null && rawCost !== undefined && String(rawCost).trim() !== "") {
    const parsedCost = Number(String(rawCost).replace(/[^\d.-]/g, ""));
    if (!Number.isFinite(parsedCost) || parsedCost < 0 || !Number.isInteger(parsedCost)) {
      errors.cost = "Perkiraan biaya harus berupa angka rupiah 0 atau lebih.";
    } else if (parsedCost > 10_000_000) {
      errors.cost = "Perkiraan biaya terlalu besar (maksimal Rp10.000.000).";
    } else {
      cleanCost = parsedCost;
    }
  }

  const cleanNotes = typeof rawInput?.notes === "string" ? rawInput.notes.trim() : "";
  if (cleanNotes.length > MAX_NOTES_LEN) {
    errors.notes = `Catatan maksimal ${MAX_NOTES_LEN} karakter.`;
  }

  return {
    valid: Object.keys(errors).length === 0,
    errors,
    sanitized: {
      time: timeStr,
      name: cleanName,
      cost: cleanCost,
      notes: cleanNotes,
    },
  };
}
