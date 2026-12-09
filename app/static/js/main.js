import { api } from "./api.js";
import { closeDrawer, initResponsiveDrawer, openDrawer, syncBottomNavUI } from "./components/bottomNav.js";
import { initBudgetForm, renderBudgetPanel, saveBudget } from "./components/budget.js";
import {
  optimisticAddToCart,
  optimisticSetQty,
  renderCartPanel,
  syncCartPayload,
  toggleWishlistItem,
} from "./components/cart.js";
import {
  clearPlanSlot,
  closeDialog,
  executeConfirmAction,
  openCheckoutLinksDialog,
  openConfirmDialog,
  openMenuDetail,
  openPlanSlotDialog,
  openVendorDetail,
  savePlanSlot,
} from "./components/dialog.js";
import { initSortControl, syncFiltersUI } from "./components/filters.js";
import { renderRandomizerResult, runRandomizer } from "./components/hero.js";
import { renderMenuGrid } from "./components/menuGrid.js";
import { initNavbar, syncNavbarUI } from "./components/navbar.js";
import {
  applyPlanPayload,
  copyPlanToWhatsapp,
  generateAutoPlan,
  hasAnyPlanSlots,
  renderPlanner,
  startTodayTicker,
} from "./components/planner.js";
import { handleJadwalAction, initJadwalPage } from "./components/jadwalPage.js";
import { showToast } from "./components/toast.js";
import { getState, notify, readFiltersFromUrl, resetFilters, setFilters, subscribe, syncFiltersToUrl } from "./state.js";

let menuAbortController = null;

async function fetchMenus() {
  if (menuAbortController) {
    menuAbortController.abort();
  }
  menuAbortController = new AbortController();

  const state = getState();
  state.menu.status = "loading";
  renderMenuGrid();

  const f = state.filters;
  try {
    const res = await api.getMenus(
      {
        q: f.q,
        area: f.area,
        segment: f.segment,
        jenis: f.jenis,
        vegetarian: f.vegetarian ? "true" : "",
        pedas: f.pedas ? "true" : "",
        buka_sekarang: f.buka_sekarang ? "true" : "",
        favorit: f.wishlistOnly ? "true" : "",
        harga_maks: f.harga_maks,
        kkal_maks: f.kkal_maks,
        waktu: f.waktu,
        urut: f.urut,
        page: f.page,
        limit: 12,
      },
      menuAbortController.signal
    );
    state.menu = { status: "ok", data: res.data || [], meta: res.meta || {} };
    notify("menu");
  } catch (err) {
    if (err.name === "AbortError") return;
    state.menu.status = "error";
    notify("menu");
  }
}

async function fetchPlan() {
  const plan = getState().plan;
  plan.status = "loading";
  renderPlanner();
  try {
    const res = await api.getPlan();
    applyPlanPayload(res);
    notify("plan");
  } catch {
    plan.status = "error";
    notify("plan");
  }
}

async function hydrateBeranda() {
  const initialPanel = new URLSearchParams(window.location.search).get("panel");
  readFiltersFromUrl();
  if (initialPanel) {
    syncFiltersToUrl();
  }
  initNavbar(fetchMenus);
  initSortControl(fetchMenus);
  initBudgetForm();
  initResponsiveDrawer();

  subscribe((_state, slice) => {
    if (slice === "all" || slice === "filters" || slice === "menu" || slice === "wishlist") {
      syncNavbarUI();
      syncFiltersUI();
      renderMenuGrid();
    }
    if (slice === "all" || slice === "cart" || slice === "wishlist" || slice === "ui") {
      renderCartPanel();
    }
    if (slice === "all" || slice === "cart" || slice === "budget") {
      renderBudgetPanel();
    }
    if (slice === "all" || slice === "plan") {
      renderPlanner();
    }
    if (slice === "all" || slice === "randomizer") {
      renderRandomizerResult();
    }
  });

  renderPlanner();
  startTodayTicker();

  await Promise.all([
    fetchMenus(),
    api.getCart().then(syncCartPayload).catch(() => {}),
    api
      .getWishlist()
      .then((res) => {
        getState().wishlist = { items: res.data || [], ids: res.ids || [] };
        notify("wishlist");
      })
      .catch(() => {}),
    fetchPlan(),
  ]);

  if (initialPanel === "keranjang" || initialPanel === "budget") {
    openDrawer(initialPanel);
  } else if (initialPanel === "katalog") {
    document.getElementById("katalog")?.scrollIntoView({ behavior: "smooth" });
  }
}

function initAkunPage() {
  initResponsiveDrawer();
  const form = document.getElementById("akunPrefsForm");
  if (form) {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const budgetRaw = document.getElementById("akunBudgetInput")?.value.trim() ?? "";
      const kcalRaw = document.getElementById("akunKcalInput")?.value.trim() ?? "";
      if (budgetRaw === "" || kcalRaw === "") {
        showToast("Budget harian dan target kalori wajib diisi", { error: true });
        return;
      }
      const daily_budget = Number(budgetRaw);
      const target_kcal = Number(kcalRaw);
      if (!Number.isSafeInteger(daily_budget) || daily_budget < 0) {
        showToast("Budget harus bilangan bulat 0 atau lebih", { error: true });
        return;
      }
      if (!Number.isSafeInteger(target_kcal) || target_kcal < 500 || target_kcal > 6000) {
        showToast("Target kalori harus antara 500 sampai 6000 kkal", { error: true });
        return;
      }
      try {
        const res = await api.updateBudget({ daily_budget, target_kcal });
        const statusEl = document.getElementById("akunBudgetStatusText");
        if (statusEl && res.status) {
          statusEl.textContent = res.status;
        }
        showToast("Preferensi berhasil disimpan");
      } catch (err) {
        showToast(err.message, { error: true });
      }
    });
  }
}

function bindDocumentDelegation() {
  document.addEventListener("click", async (e) => {
    const target = e.target.closest("[data-aksi]");
    if (!target) return;

    const aksi = target.dataset.aksi;
    if (handleJadwalAction(aksi, target)) {
      return;
    }
    const state = getState();

    switch (aksi) {
      case "clear-search":
        setFilters({ q: "", page: 1 });
        fetchMenus();
        break;

      case "reset-all":
        if (document.body.dataset.page === "beranda") {
          e.preventDefault();
          resetFilters();
          fetchMenus();
        }
        break;

      case "quick-filter": {
        const mode = target.dataset.quick;
        if (mode === "all") {
          resetFilters();
        } else {
          setFilters({
            segment: mode === "kampus_ui" ? "kampus_ui" : "",
            harga_maks: mode === "hemat" ? 16000 : null,
            kkal_maks: mode === "lowcal" ? 500 : null,
            page: 1,
          });
        }
        fetchMenus();
        break;
      }

      case "toggle-bool": {
        const key = target.dataset.filter;
        setFilters({ [key]: !state.filters[key], page: 1 });
        fetchMenus();
        break;
      }

      case "toggle-waktu": {
        const w = target.dataset.waktu;
        setFilters({ waktu: state.filters.waktu === w ? "" : w, page: 1 });
        fetchMenus();
        break;
      }

      case "toggle-area": {
        const area = target.dataset.area;
        setFilters({ area: state.filters.area === area ? "" : area, page: 1 });
        fetchMenus();
        break;
      }

      case "toggle-price": {
        const price = Number(target.dataset.maxprice);
        setFilters({ harga_maks: state.filters.harga_maks === price ? null : price, page: 1 });
        fetchMenus();
        break;
      }

      case "toggle-jenis": {
        const jenis = target.dataset.jenis;
        setFilters({ jenis: state.filters.jenis === jenis ? "" : jenis, page: 1 });
        fetchMenus();
        break;
      }

      case "toggle-favorit-filter":
      case "toggle-wishlist-filter":
        setFilters({ wishlistOnly: !state.filters.wishlistOnly, page: 1 });
        fetchMenus();
        if (state.filters.wishlistOnly) {
          document.getElementById("katalog")?.scrollIntoView({ behavior: "smooth" });
        }
        break;

      case "retry-plan":
        await fetchPlan();
        break;

      case "open-drawer":
        openDrawer(target.dataset.panel || "keranjang");
        break;

      case "toggle-filter-panel": {
        const panel = document.getElementById("advancedFilterPanel");
        const btn = document.getElementById("toggleFilterDrawerBtn");
        if (panel && btn) {
          const nextOpen = panel.hidden;
          panel.hidden = !nextOpen;
          btn.setAttribute("aria-expanded", String(nextOpen));
          btn.classList.toggle("is-active", nextOpen);
        }
        break;
      }

      case "retry-menu":
        fetchMenus();
        break;

      case "page-prev":
        if (state.filters.page > 1) {
          setFilters({ page: state.filters.page - 1 });
          fetchMenus();
        }
        break;

      case "page-next":
        if (state.filters.page < (state.menu.meta.total_pages || 1)) {
          setFilters({ page: state.filters.page + 1 });
          fetchMenus();
        }
        break;

      case "set-rand-mode":
        state.randomizer.mode = target.dataset.mode;
        notify("randomizer");
        break;

      case "randomize":
        await runRandomizer(["sarapan", "siang", "malam"]);
        break;

      case "randomize-single":
        await runRandomizer(["siang"]);
        break;

      case "close-randomizer":
        state.randomizer.result = null;
        notify("randomizer");
        break;

      case "apply-randomizer": {
        const ids = (target.dataset.ids || "")
          .split(",")
          .map((s) => Number(s))
          .filter((n) => n > 0);
        for (const id of ids) {
          await optimisticAddToCart(id, 1);
        }
        break;
      }

      case "open-detail":
        await openMenuDetail(Number(target.dataset.menuId));
        break;

      case "open-vendor":
        await openVendorDetail(Number(target.dataset.vendorId));
        break;

      case "add-cart":
        await optimisticAddToCart(Number(target.dataset.menuId), 1);
        break;

      case "add-cart-close":
        await optimisticAddToCart(Number(target.dataset.menuId), 1);
        closeDialog("detailDialog");
        break;

      case "cart-qty":
        await optimisticSetQty(Number(target.dataset.menuId), Number(target.dataset.qty));
        break;

      case "cart-remove":
        await optimisticSetQty(Number(target.dataset.menuId), 0);
        break;

      case "clear-cart":
        try {
          const res = await api.clearCart();
          syncCartPayload(res);
          showToast("Keranjang dikosongkan");
        } catch (err) {
          showToast(err.message, { error: true });
        }
        break;

      case "toggle-wishlist":
        await toggleWishlistItem(Number(target.dataset.menuId));
        if (state.filters.wishlistOnly) {
          setFilters({ page: 1 });
          fetchMenus();
        }
        break;

      case "switch-cart-tab":
        state.ui.cartTab = target.dataset.tab;
        notify("ui");
        break;

      case "preset-budget":
        await saveBudget(Number(target.dataset.budget));
        break;

      case "select-plan-day":
        state.plan.selectedDay = Number(target.dataset.day);
        notify("plan");
        break;

      case "edit-plan-slot":
        await openPlanSlotDialog(target.dataset.day, target.dataset.waktu, target.dataset.menuId);
        break;

      case "save-plan-slot":
        await savePlanSlot();
        break;

      case "clear-plan-slot":
        await clearPlanSlot();
        break;

      case "copy-plan-whatsapp":
        await copyPlanToWhatsapp();
        break;

      case "toggle-price-report": {
        const box = document.getElementById("priceReportFormBox");
        if (box) box.hidden = !box.hidden;
        break;
      }

      case "submit-price-report": {
        const menuId = Number(target.dataset.menuId);
        const input = document.getElementById("priceReportNoteInput");
        const catatan = input?.value.trim() || "";
        if (!catatan) {
          showToast("Tulis catatan perubahan harga terlebih dahulu", { error: true });
          break;
        }
        try {
          await api.submitPriceReport(menuId, catatan);
          if (input) input.value = "";
          const box = document.getElementById("priceReportFormBox");
          if (box) box.hidden = true;
          showToast("Terima kasih, laporan harga sudah dicatat");
        } catch (err) {
          showToast(err.message, { error: true });
        }
        break;
      }

      case "smart-generate-plan":
        if (hasAnyPlanSlots()) {
          openConfirmDialog({
            title: "Isi ulang jadwal mingguan",
            message: "Jadwal mingguan sudah berisi beberapa menu. Ganti seluruh jadwal mingguan dengan rekomendasi baru?",
            okLabel: "Acak ulang jadwal",
            onConfirm: () => generateAutoPlan(true),
          });
        } else {
          await generateAutoPlan(false);
        }
        break;

      case "confirm-action":
        await executeConfirmAction();
        break;

      case "generate-plan":
        await generateAutoPlan(false);
        break;

      case "regenerate-plan":
        await generateAutoPlan(true);
        break;

      case "open-checkout-links":
        await openCheckoutLinksDialog();
        break;

      case "log-checkout":
        api
          .logCheckoutLink(Number(target.dataset.vendorId), target.dataset.platform)
          .catch(() => {});
        break;

      case "close-dialog":
        closeDialog(target.dataset.dialog);
        break;

      case "bnav": {
        const panel = target.dataset.panel;
        if (panel === "jadwal") {
          if (document.body.dataset.page === "beranda") {
            e.preventDefault();
            closeDrawer();
            state.ui.panel = "jadwal";
            syncBottomNavUI();
            document.getElementById("jadwal")?.scrollIntoView({ behavior: "smooth" });
          }
        } else if (panel === "menu") {
          if (document.body.dataset.page === "beranda") {
            e.preventDefault();
            closeDrawer();
            state.ui.panel = "menu";
            syncBottomNavUI();
            document.getElementById("katalog")?.scrollIntoView({ behavior: "smooth" });
          }
        } else if (panel === "keranjang") {
          if (document.body.dataset.page !== "beranda") {
            window.location.href = "/?panel=keranjang";
            return;
          }
          openDrawer("keranjang");
        }
        break;
      }

      case "close-drawer":
        closeDrawer();
        state.ui.panel = "jadwal";
        syncBottomNavUI();
        break;

      case "confirm-reset-visitor":
        openConfirmDialog({
          title: "Reset sesi pengunjung",
          message: "Semua isi keranjang, favorit, jadwal mingguan, dan pengaturan budget akan dikembalikan ke awal.",
          okLabel: "Reset sekarang",
          onConfirm: async () => {
            try {
              await api.resetVisitor();
              window.location.reload();
            } catch (err) {
              showToast(err.message, { error: true });
            }
          },
        });
        break;

      case "reset-visitor":
        try {
          await api.resetVisitor();
          window.location.reload();
        } catch (err) {
          showToast(err.message, { error: true });
        }
        break;
    }
  });

  document.getElementById("drawerBackdrop")?.addEventListener("click", () => {
    closeDrawer();
    getState().ui.panel = "jadwal";
    syncBottomNavUI();
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      const drawer = document.getElementById("sidebarDrawer");
      if (drawer?.classList.contains("is-open")) {
        closeDrawer();
        getState().ui.panel = "jadwal";
        syncBottomNavUI();
      }
    }
  });
}

document.addEventListener("DOMContentLoaded", () => {
  bindDocumentDelegation();
  const page = document.body.dataset.page;
  if (page === "akun") {
    initAkunPage();
  } else if (page === "jadwal") {
    initJadwalPage();
  } else {
    hydrateBeranda();
  }
});
