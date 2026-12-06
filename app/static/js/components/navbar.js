import { getState, setFilters } from "../state.js";
import { debounce } from "../utils.js";

export function initNavbar(onFilterChange) {
  const input = document.getElementById("searchInput");
  const clearBtn = document.getElementById("searchClearBtn");
  if (!input) return;

  const { filters } = getState();
  input.value = filters.q;
  if (clearBtn) clearBtn.hidden = filters.q.length === 0;

  const runSearch = debounce((val) => {
    setFilters({ q: val, page: 1 });
    onFilterChange();
  }, 300);

  input.addEventListener("input", () => {
    const val = input.value.trim();
    if (clearBtn) clearBtn.hidden = val.length === 0;
    runSearch(val);
  });
}

export function syncNavbarUI() {
  const { filters, wishlist } = getState();
  const input = document.getElementById("searchInput");
  const clearBtn = document.getElementById("searchClearBtn");
  if (input && input.value.trim() !== filters.q) {
    input.value = filters.q;
  }
  if (clearBtn) {
    clearBtn.hidden = !filters.q;
  }

  const navWishlistCount = document.getElementById("navWishlistCount");
  if (navWishlistCount) {
    navWishlistCount.textContent = String(wishlist.ids.length);
  }
  const navWishlistBtn = document.getElementById("navWishlistBtn");
  if (navWishlistBtn) {
    navWishlistBtn.classList.toggle("is-active", filters.wishlistOnly);
    navWishlistBtn.setAttribute("aria-pressed", String(filters.wishlistOnly));
  }
}
