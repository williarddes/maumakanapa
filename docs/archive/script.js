/* =========================================================
   Mau Makan Apa? - script.js
   ========================================================= */

/* ---------- 1. "Database" sederhana ----------
   Ganti dengan data warung asli di sekitar kampus kamu.
   Nanti bisa diganti fetch("/api/...") ke backend FastAPI. */
const WAKTU = ["Sarapan", "Makan Siang", "Makan Malam"];
const IKON = { "Sarapan": "🌅", "Makan Siang": "☀️", "Makan Malam": "🌙" };
const CHIP_BUDGET = [20000, 30000, 50000, 75000];

// kategori: "Hemat" (murah) atau "Kenyang" (porsi besar)
const MENU = [
  { waktu: "Sarapan", nama: "Nasi Uduk", harga: 8000, warung: "Warung Bu Ani", kategori: "Hemat" },
  { waktu: "Sarapan", nama: "Bubur Ayam", harga: 10000, warung: "Bubur Kang Asep", kategori: "Hemat" },
  { waktu: "Sarapan", nama: "Nasi Kuning Komplit", harga: 15000, warung: "Warung Bu Ani", kategori: "Kenyang" },
  { waktu: "Sarapan", nama: "Lontong Sayur + Telur", harga: 14000, warung: "Bubur Kang Asep", kategori: "Kenyang" },
  { waktu: "Makan Siang", nama: "Nasi Telur Dadar + Sayur", harga: 12000, warung: "Warteg Bahari", kategori: "Hemat" },
  { waktu: "Makan Siang", nama: "Mie Ayam", harga: 13000, warung: "Mie Ayam Pak Jon", kategori: "Hemat" },
  { waktu: "Makan Siang", nama: "Ayam Geprek + Nasi", harga: 18000, warung: "Geprek Jaya", kategori: "Kenyang" },
  { waktu: "Makan Siang", nama: "Nasi Rames Komplit", harga: 20000, warung: "Warteg Bahari", kategori: "Kenyang" },
  { waktu: "Makan Malam", nama: "Nasi Goreng", harga: 12000, warung: "Nasgor Abang", kategori: "Hemat" },
  { waktu: "Makan Malam", nama: "Soto Ayam", harga: 14000, warung: "Soto Lamongan Cak Man", kategori: "Hemat" },
  { waktu: "Makan Malam", nama: "Pecel Lele + Nasi", harga: 18000, warung: "Pecel Lele Mas Eko", kategori: "Kenyang" },
  { waktu: "Makan Malam", nama: "Nasi Ayam Bakar", harga: 22000, warung: "Pecel Lele Mas Eko", kategori: "Kenyang" },
];

// jarak dalam meter dari gerbang kampus
const WARUNG = [
  { nama: "Warung Bu Ani", jarak: 150, harga: 11500, rating: 4.5, andalan: "Nasi uduk & nasi kuning" },
  { nama: "Bubur Kang Asep", jarak: 300, harga: 12000, rating: 4.3, andalan: "Bubur ayam" },
  { nama: "Warteg Bahari", jarak: 250, harga: 16000, rating: 4.2, andalan: "Nasi rames" },
  { nama: "Mie Ayam Pak Jon", jarak: 400, harga: 13000, rating: 4.6, andalan: "Mie ayam" },
  { nama: "Geprek Jaya", jarak: 200, harga: 18000, rating: 4.4, andalan: "Ayam geprek" },
  { nama: "Nasgor Abang", jarak: 500, harga: 12000, rating: 4.1, andalan: "Nasi goreng" },
  { nama: "Soto Lamongan Cak Man", jarak: 600, harga: 14000, rating: 4.7, andalan: "Soto ayam" },
  { nama: "Pecel Lele Mas Eko", jarak: 350, harga: 20000, rating: 4.0, andalan: "Pecel lele & ayam bakar" },
];

/* ---------- 2. Fungsi bantu ---------- */
const $ = (id) => document.getElementById(id);

// 12000 -> "Rp12.000"
function rupiah(n) {
  return (n < 0 ? "-" : "") + "Rp" + Math.abs(Math.round(n)).toLocaleString("id-ID");
}

// Cegah teks berbahaya masuk ke HTML (penting kalau nanti data dari pengguna)
function esc(teks) {
  return String(teks).replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

// Pesan singkat di bawah layar
let timerToast;
function toast(pesan) {
  const el = $("toast");
  el.textContent = pesan;
  el.classList.add("show");
  clearTimeout(timerToast);
  timerToast = setTimeout(() => el.classList.remove("show"), 2200);
}

// Simpan pengaturan di browser (aman jika storage diblokir)
function simpan() {
  try {
    localStorage.setItem("mauMakanApa", JSON.stringify({ budget: $("budget").value, kategori: $("kategori").value }));
  } catch (e) { /* abaikan */ }
}
function muat() {
  try {
    const data = JSON.parse(localStorage.getItem("mauMakanApa"));
    if (data) { $("budget").value = data.budget; $("kategori").value = data.kategori; }
  } catch (e) { /* abaikan */ }
}

/* ---------- 3. Logika jadwal ---------- */
// Pilih menu acak untuk satu waktu makan; `hindari` = menu yang tidak ingin diulang
function pilihMenu(waktu, kategori, hindari) {
  let kandidat = MENU.filter((m) => m.waktu === waktu);
  if (kategori !== "Semua") kandidat = kandidat.filter((m) => m.kategori === kategori);
  if (hindari && kandidat.length > 1) kandidat = kandidat.filter((m) => m !== hindari);
  return kandidat[Math.floor(Math.random() * kandidat.length)];
}

function buatJadwal(kategori) {
  const hasil = {};
  WAKTU.forEach((w) => (hasil[w] = pilihMenu(w, kategori)));
  return hasil;
}

const hitungTotal = (j) => WAKTU.reduce((sum, w) => sum + j[w].harga, 0);
const cariJarak = (nama) => (WARUNG.find((w) => w.nama === nama) || { jarak: 0 }).jarak;

let jadwal = buatJadwal("Semua");

/* ---------- 4. Tampilan ---------- */
function renderChips() {
  const budget = Number($("budget").value);
  $("chips").innerHTML = CHIP_BUDGET.map((n) =>
    `<button class="chip" type="button" data-nilai="${n}" aria-pressed="${n === budget}">${rupiah(n)}</button>`
  ).join("");
}

function renderRingkasan() {
  const budget = Number($("budget").value) || 0;
  const total = hitungTotal(jadwal);
  const sisa = budget - total;
  const aman = sisa >= 0;
  const persenAsli = budget > 0 ? Math.round((total / budget) * 100) : 100;
  const persenBar = Math.min(persenAsli, 100);

  $("mBudget").textContent = rupiah(budget);
  $("mTotal").textContent = rupiah(total);
  $("mSisa").textContent = rupiah(sisa);
  $("mStatus").textContent = aman ? "Aman" : "Over budget";
  document.querySelector(".m-sisa").className = "metrik-kartu m-sisa " + (aman ? "aman" : "over");

  $("bar").style.width = persenBar + "%";
  $("bar").className = "bar" + (aman ? "" : " over-bg");
  $("bar").setAttribute("aria-valuenow", persenBar);
  $("persen").textContent = persenAsli + "% terpakai";

  $("notif").className = "notif " + (aman ? "ok" : "bad");
  $("notif").textContent = aman
    ? "Budget aman! Kamu masih punya sisa " + rupiah(sisa) + " 🎉"
    : "Over budget " + rupiah(-sisa) + ". Coba pilih kategori Hemat atau acak ulang menu.";
}

function renderJadwal() {
  $("jadwal").innerHTML = WAKTU.map((w) => {
    const m = jadwal[w];
    return `<article class="kartu">
      <div class="kartu-waktu">${IKON[w]} ${w}</div>
      <div class="kartu-menu">${esc(m.nama)}</div>
      <div class="kartu-harga">${rupiah(m.harga)}</div>
      <div class="kartu-info">📍 ${esc(m.warung)} • ${cariJarak(m.warung)} m dari kampus</div>
      <button class="btn-ganti" type="button" data-waktu="${w}" aria-label="Ganti menu ${w}">🔄 Ganti menu</button>
    </article>`;
  }).join("");
}

function renderWarung() {
  const urut = $("urutan").value;
  const kata = $("cari").value.trim().toLowerCase();
  const daftar = WARUNG
    .filter((w) => (w.nama + " " + w.andalan).toLowerCase().includes(kata))
    .sort((a, b) => (urut === "rating" ? b.rating - a.rating : a[urut] - b[urut]));

  $("kosong").classList.toggle("hidden", daftar.length > 0);

  $("warungKartu").innerHTML = daftar.map((w) => `<article class="kartu">
      <div class="kartu-menu">${esc(w.nama)}</div>
      <div class="kartu-harga">± ${rupiah(w.harga)}</div>
      <div class="kartu-info">⭐ ${w.rating} • 📍 ${w.jarak} m</div>
      <div class="kartu-info">Andalan: ${esc(w.andalan)}</div>
    </article>`).join("");

  $("warungTabel").innerHTML = daftar.length ? `<table>
    <thead><tr><th>Warung</th><th>Harga rata-rata</th><th>Jarak</th><th>Rating</th><th>Andalan</th></tr></thead>
    <tbody>${daftar.map((w) => `<tr><td>${esc(w.nama)}</td><td>${rupiah(w.harga)}</td>
      <td>${w.jarak} m</td><td>${w.rating}</td><td>${esc(w.andalan)}</td></tr>`).join("")}</tbody></table>` : "";
}

function pilihTab(tabel) {
  $("warungKartu").classList.toggle("hidden", tabel);
  $("warungTabel").classList.toggle("hidden", !tabel);
  $("tabKartu").setAttribute("aria-selected", String(!tabel));
  $("tabTabel").setAttribute("aria-selected", String(tabel));
}

/* ---------- 5. Aksi pengguna ---------- */
function acakUlang() {
  jadwal = buatJadwal($("kategori").value);
  renderJadwal();
  renderRingkasan();
}

async function salinJadwal() {
  const baris = WAKTU.map((w) => `${IKON[w]} ${w}: ${jadwal[w].nama} (${rupiah(jadwal[w].harga)}) - ${jadwal[w].warung}`);
  const teks = `Jadwal makan hari ini\n${baris.join("\n")}\nTotal: ${rupiah(hitungTotal(jadwal))} dari budget ${rupiah(Number($("budget").value) || 0)}`;
  try {
    await navigator.clipboard.writeText(teks);
    toast("Jadwal berhasil disalin ✅");
  } catch (e) {
    toast("Gagal menyalin, coba salin manual");
  }
}

$("form").addEventListener("submit", (e) => { e.preventDefault(); acakUlang(); simpan(); toast("Jadwal baru siap 🍽️"); });
$("btnAcak").addEventListener("click", acakUlang);
$("btnSalin").addEventListener("click", salinJadwal);

// Budget berubah -> status langsung diperbarui, menu tidak diacak ulang
$("budget").addEventListener("input", () => { renderChips(); renderRingkasan(); simpan(); });
$("kategori").addEventListener("change", simpan);

// Klik chip budget (event delegation)
$("chips").addEventListener("click", (e) => {
  const chip = e.target.closest(".chip");
  if (!chip) return;
  $("budget").value = chip.dataset.nilai;
  renderChips(); renderRingkasan(); simpan();
});

// Ganti satu menu saja
$("jadwal").addEventListener("click", (e) => {
  const btn = e.target.closest(".btn-ganti");
  if (!btn) return;
  const w = btn.dataset.waktu;
  jadwal[w] = pilihMenu(w, $("kategori").value, jadwal[w]);
  renderJadwal();
  renderRingkasan();
});

$("cari").addEventListener("input", renderWarung);
$("urutan").addEventListener("change", renderWarung);
$("tabKartu").addEventListener("click", () => pilihTab(false));
$("tabTabel").addEventListener("click", () => pilihTab(true));

/* ---------- 6. Mulai ---------- */
muat();
jadwal = buatJadwal($("kategori").value);
renderChips();
renderRingkasan();
renderJadwal();
renderWarung();
