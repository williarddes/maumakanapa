/**
 * Pembantu kalkulasi tanggal "minggu depan" & format lokal Indonesia (id-ID).
 * Semua tanggal dihitung dinamis dari waktu lokal saat ini (atau refDate untuk pengujian).
 */

const DAY_FORMATTER = new Intl.DateTimeFormat("id-ID", { weekday: "long" });
const MONTH_LONG_FORMATTER = new Intl.DateTimeFormat("id-ID", { month: "long" });
const MONTH_SHORT_FORMATTER = new Intl.DateTimeFormat("id-ID", { month: "short" });

function capitalize(str) {
  if (!str) return "";
  return str.charAt(0).toUpperCase() + str.slice(1);
}

/** Normalisasi Date ke awal hari kalender lokal (00:00:00). */
export function toLocalDateOnly(date = new Date()) {
  const d = date instanceof Date ? date : new Date(date);
  return new Date(d.getFullYear(), d.getMonth(), d.getDate());
}

/** Tambah N hari secara aman pada tanggal kalender lokal. */
export function addDays(date, days) {
  const d = toLocalDateOnly(date);
  d.setDate(d.getDate() + days);
  return d;
}

/** Format Date menjadi kunci YYYY-MM-DD berbasis waktu lokal. */
export function toIsoDateKey(date) {
  const d = toLocalDateOnly(date);
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

/**
 * Hitung Senin minggu depan berdasarkan `refDate`:
 * - Senin -> +7 hari (Senin berikutnya)
 * - Selasa..Sabtu -> Senin terdekat pekan depan
 * - Minggu -> besok (Senin, +1 hari)
 */
export function getNextWeekMonday(refDate = new Date()) {
  const today = toLocalDateOnly(refDate);
  const dow = today.getDay(); // 0 = Minggu, 1 = Senin, ..., 6 = Sabtu
  const daysUntilNextMonday = dow === 0 ? 1 : 8 - dow;
  return addDays(today, daysUntilNextMonday);
}

/** Dapatkan Senin pada pekan berjalan untuk `refDate`. */
export function getCurrentWeekMonday(refDate = new Date()) {
  const today = toLocalDateOnly(refDate);
  const dow = today.getDay();
  const diffToMonday = dow === 0 ? -6 : 1 - dow;
  return addDays(today, diffToMonday);
}

/** Bentuk label rentang tanggal header, mis. "Jadwal 14-20 Desember 2026". */
export function formatWeekRangeHeader(mondayDate) {
  const start = toLocalDateOnly(mondayDate);
  const end = addDays(start, 6);

  const startDay = start.getDate();
  const endDay = end.getDate();
  const startMonth = MONTH_LONG_FORMATTER.format(start);
  const endMonth = MONTH_LONG_FORMATTER.format(end);
  const startYear = start.getFullYear();
  const endYear = end.getFullYear();

  if (startYear === endYear && startMonth === endMonth) {
    return `Jadwal ${startDay}-${endDay} ${startMonth} ${startYear}`;
  }
  if (startYear === endYear) {
    return `Jadwal ${startDay} ${startMonth}-${endDay} ${endMonth} ${startYear}`;
  }
  return `Jadwal ${startDay} ${startMonth} ${startYear}-${endDay} ${endMonth} ${endYear}`;
}

/** Format label hari singkat-ringkas untuk kartu harian, mis. "Senin, 14 Des". */
export function formatDayLabel(date) {
  const d = toLocalDateOnly(date);
  const dayName = capitalize(DAY_FORMATTER.format(d));
  const monthShort = MONTH_SHORT_FORMATTER.format(d).replace(".", "");
  return `${dayName}, ${d.getDate()} ${capitalize(monthShort)}`;
}

/** Bangun metadata 7 hari (Senin-Minggu) mulai dari `mondayDate`. */
export function buildWeekDays(mondayDate, todayRef = new Date()) {
  const start = toLocalDateOnly(mondayDate);
  const todayKey = toIsoDateKey(todayRef);
  const days = [];

  for (let i = 0; i < 7; i += 1) {
    const d = addDays(start, i);
    const isoDate = toIsoDateKey(d);
    const dayName = capitalize(DAY_FORMATTER.format(d));
    const monthShort = capitalize(MONTH_SHORT_FORMATTER.format(d).replace(".", ""));
    days.push({
      index: i,
      isoDate,
      dayName,
      shortTab: `${dayName.slice(0, 3)} ${d.getDate()}`,
      label: `${dayName}, ${d.getDate()} ${monthShort}`,
      isToday: isoDate === todayKey,
    });
  }
  return days;
}
