export function esc(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function formatRupiah(amount) {
  const n = Number(amount) || 0;
  const prefix = n < 0 ? "-Rp" : "Rp";
  return `${prefix}${Math.abs(Math.round(n)).toLocaleString("id-ID")}`;
}

export function formatRangeHarga(min, max) {
  if (min === max) return formatRupiah(max);
  return `${formatRupiah(min)} - ${formatRupiah(max)}`;
}

export function formatHargaRingkas(min, max) {
  const fmtUnit = (val) => (val >= 1000 && val % 1000 === 0 ? `${val / 1000}` : null);
  const rMin = fmtUnit(min);
  const rMax = fmtUnit(max);
  if (min === max) {
    return rMax ? `Rp${rMax}rb` : formatRupiah(max);
  }
  if (rMin && rMax) {
    return `Rp${rMin}-${rMax}rb`;
  }
  return formatRupiah(max);
}

const JENIS_LABELS = {
  nasi: "Nasi",
  mie: "Mie",
  ayam: "Ayam",
  sup: "Kuah",
  minuman: "Minuman",
  jajanan: "Jajanan",
  cafe: "Cafe",
  lainnya: "Lainnya",
};

export function labelJenis(jenis) {
  return JENIS_LABELS[jenis] || esc(jenis);
}

export function debounce(fn, delay = 300) {
  let timer = null;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), delay);
  };
}

export function iconSvg(name, className = "icon") {
  const icons = {
    heart: '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>',
    plus: '<path d="M5 12h14"/><path d="M12 5v14"/>',
    minus: '<path d="M5 12h14"/>',
    trash: '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>',
    check: '<path d="M20 6 9 17l-5-5"/>',
    alert: '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    external: '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
    sunrise: '<path d="M12 2v8"/><path d="m4.93 10.93 1.41 1.41"/><path d="M2 18h2"/><path d="M20 18h2"/><path d="m19.07 10.93-1.41 1.41"/><path d="M22 22H2"/><path d="m8 6 4-4 4 4"/><path d="M16 18a4 4 0 0 0-8 0"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/>',
    moon: '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
  };
  const body = icons[name] || "";
  return `<svg class="${esc(className)}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg>`;
}
