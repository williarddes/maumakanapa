import { getState } from "../state.js";

const PANEL_TITLES = {
  rencana: "Jadwal dan budget",
  keranjang: "Keranjang dan wishlist",
  akun: "Navigasi akun",
};

export function openDrawer(panelKey) {
  const drawer = document.getElementById("sidebarDrawer");
  const backdrop = document.getElementById("drawerBackdrop");
  const titleEl = document.getElementById("drawerTitle");
  if (!drawer || !backdrop) return;

  if (titleEl) {
    titleEl.textContent = PANEL_TITLES[panelKey] || "Panel";
  }

  drawer.querySelectorAll("[data-panel]").forEach((card) => {
    card.hidden = card.dataset.panel !== panelKey;
  });

  drawer.scrollTop = 0;
  drawer.classList.add("is-open");
  backdrop.hidden = false;
  getState().ui.panel = panelKey;
  syncBottomNavUI();
}

export function closeDrawer() {
  const drawer = document.getElementById("sidebarDrawer");
  const backdrop = document.getElementById("drawerBackdrop");
  if (!drawer || !backdrop) return;

  drawer.classList.remove("is-open");
  backdrop.hidden = true;

  if (window.innerWidth >= 1100) {
    drawer.querySelectorAll("[data-panel]").forEach((card) => {
      card.hidden = false;
    });
  }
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
    const drawer = document.getElementById("sidebarDrawer");
    const backdrop = document.getElementById("drawerBackdrop");
    const isDesktop = window.innerWidth >= 1100;

    if (nav) {
      nav.hidden = isDesktop;
    }
    if (isDesktop && drawer) {
      drawer.classList.remove("is-open");
      if (backdrop) backdrop.hidden = true;
      drawer.querySelectorAll("[data-panel]").forEach((card) => {
        card.hidden = false;
      });
    }
  };

  syncVisibility();
  window.addEventListener("resize", syncVisibility);
}
