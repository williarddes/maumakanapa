import { getState } from "../state.js";

const PANEL_TITLES = {
  budget: "Atur budget harian",
  keranjang: "Keranjang dan favorit",
  akun: "Akun",
};

export function openDrawer(panelKey) {
  const normalized = panelKey === "rencana" ? "budget" : panelKey;
  const drawer = document.getElementById("sidebarDrawer");
  const backdrop = document.getElementById("drawerBackdrop");
  const titleEl = document.getElementById("drawerTitle");
  if (!drawer || !backdrop) return;

  if (titleEl) {
    titleEl.textContent = PANEL_TITLES[normalized] || "Panel";
  }

  drawer.querySelectorAll("[data-panel]").forEach((card) => {
    card.hidden = card.dataset.panel !== normalized;
  });

  drawer.scrollTop = 0;
  drawer.classList.add("is-open");
  drawer.setAttribute("aria-hidden", "false");
  backdrop.hidden = false;
  getState().ui.panel = normalized;
  syncBottomNavUI();
}

export function closeDrawer() {
  const drawer = document.getElementById("sidebarDrawer");
  const backdrop = document.getElementById("drawerBackdrop");
  if (!drawer || !backdrop) return;

  drawer.classList.remove("is-open");
  drawer.setAttribute("aria-hidden", "true");
  backdrop.hidden = true;
}

export function syncBottomNavUI() {
  const activePanel = getState().ui.panel;
  document.querySelectorAll('[data-aksi="bnav"]').forEach((btn) => {
    const isCurrent = btn.dataset.panel === activePanel;
    btn.classList.toggle("is-active", isCurrent);
    if (isCurrent) {
      btn.setAttribute("aria-current", "page");
    } else {
      btn.removeAttribute("aria-current");
    }
  });
}

export function initResponsiveDrawer() {
  const syncVisibility = () => {
    const nav = document.getElementById("bottomNav");
    const isDesktop = window.innerWidth >= 1100;
    if (nav) {
      nav.hidden = isDesktop;
    }
  };

  syncVisibility();
  window.addEventListener("resize", syncVisibility);
}
