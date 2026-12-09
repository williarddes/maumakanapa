import { api } from "../api.js";
import { getState, notify } from "../state.js";
import { esc, formatRupiah, iconSvg } from "../utils.js";
import { showToast } from "./toast.js";

export function syncCartPayload(res) {
  const state = getState();
  state.cart = {
    items: res.data || [],
    total: res.total || 0,
    total_kcal: res.total_kcal || 0,
    total_qty: res.total_qty || 0,
  };
  if (res.budget) {
    state.budget = res.budget;
  }
  notify("cart");
}

export function renderCartPanel() {
  const { cart, wishlist, ui } = getState();

  const cartTabCount = document.getElementById("cartTabCount");
  const favoritTabCount = document.getElementById("favoritTabCount");
  const navCartCount = document.getElementById("navCartCount");
  const bnavCartCount = document.getElementById("bnavCartCount");
  const totalEl = document.getElementById("cartTotalDisplay");
  const kcalEl = document.getElementById("cartKcalDisplay");

  if (cartTabCount) cartTabCount.textContent = String(cart.total_qty);
  if (favoritTabCount) favoritTabCount.textContent = String(wishlist.items.length);
  if (navCartCount) navCartCount.textContent = String(cart.total_qty);
  if (bnavCartCount) bnavCartCount.textContent = String(cart.total_qty);
  if (totalEl) totalEl.textContent = formatRupiah(cart.total);
  if (kcalEl) kcalEl.textContent = `${cart.total_kcal} kkal`;

  document.querySelectorAll('[data-aksi="switch-cart-tab"]').forEach((btn) => {
    btn.classList.toggle("is-active", btn.dataset.tab === ui.cartTab);
  });

  const cartView = document.getElementById("cartView");
  const favoritView = document.getElementById("favoritView");
  if (cartView && favoritView) {
    cartView.hidden = ui.cartTab !== "cart";
    favoritView.hidden = ui.cartTab !== "favorit";
  }

  const cartList = document.getElementById("cartList");
  if (cartList) {
    if (!cart.items.length) {
      cartList.innerHTML = '<p style="color:var(--redup); font-size:13px; text-align:center; padding:12px 0;">Keranjang masih kosong</p>';
    } else {
      cartList.innerHTML = cart.items
        .map(
          (entry) => `
          <div class="cart-row">
            <div class="cart-row-info">
              <strong>${esc(entry.menu.name)}</strong>
              <span class="tabular">${esc(entry.menu.vendor.name)} · ${formatRupiah(entry.menu.price_max)}</span>
            </div>
            <div class="qty-group">
              <button type="button" class="qty-btn" data-aksi="cart-qty" data-menu-id="${entry.menu.id}" data-qty="${entry.qty - 1}" aria-label="Kurangi jumlah">${iconSvg("minus")}</button>
              <span class="qty-val tabular">${entry.qty}</span>
              <button type="button" class="qty-btn" data-aksi="cart-qty" data-menu-id="${entry.menu.id}" data-qty="${entry.qty + 1}" aria-label="Tambah jumlah" ${entry.qty >= 20 ? "disabled" : ""}>${iconSvg("plus")}</button>
              <button type="button" class="qty-btn" data-aksi="cart-remove" data-menu-id="${entry.menu.id}" aria-label="Hapus dari keranjang">${iconSvg("trash")}</button>
            </div>
          </div>
        `
        )
        .join("");
    }
  }

  const favoritListEl = document.getElementById("favoritList");
  if (favoritListEl) {
    if (!wishlist.items.length) {
      favoritListEl.innerHTML = '<p style="color:var(--redup); font-size:13px; text-align:center; padding:12px 0;">Belum ada menu di favorit</p>';
    } else {
      favoritListEl.innerHTML = wishlist.items
        .map(
          (item) => `
          <div class="cart-row">
            <div class="cart-row-info">
              <strong>${esc(item.name)}</strong>
              <span class="tabular">${esc(item.vendor.name)} · ${formatRupiah(item.price_max)}</span>
            </div>
            <div class="qty-group">
              <button type="button" class="btn btn-secondary btn-compact" data-aksi="add-cart" data-menu-id="${item.id}">Tambah</button>
              <button type="button" class="qty-btn" data-aksi="toggle-wishlist" data-menu-id="${item.id}" aria-label="Hapus dari favorit">${iconSvg("trash")}</button>
            </div>
          </div>
        `
        )
        .join("");
    }
  }
}

export async function optimisticAddToCart(menuId, qty = 1) {
  const state = getState();
  const prevCart = structuredClone(state.cart);
  const prevBudget = { ...state.budget };

  // Optimistic update bila item sudah diketahui di menu/wishlist/cart
  const knownItem =
    state.menu.data.find((m) => m.id === menuId) ||
    state.wishlist.items.find((m) => m.id === menuId) ||
    state.cart.items.find((e) => e.menu.id === menuId)?.menu;

  if (knownItem) {
    const existing = state.cart.items.find((e) => e.menu.id === menuId);
    if (existing) {
      existing.qty = Math.min(20, existing.qty + qty);
      existing.line_total = existing.menu.price_max * existing.qty;
      existing.line_kcal = (existing.menu.kcal || 0) * existing.qty;
    } else {
      state.cart.items.unshift({
        menu: knownItem,
        qty,
        line_total: knownItem.price_max * qty,
        line_kcal: (knownItem.kcal || 0) * qty,
      });
    }
    state.cart.total_qty = state.cart.items.reduce((s, e) => s + e.qty, 0);
    state.cart.total = state.cart.items.reduce((s, e) => s + e.menu.price_max * e.qty, 0);
    state.cart.total_kcal = state.cart.items.reduce((s, e) => s + (e.menu.kcal || 0) * e.qty, 0);
    notify("cart");
  }

  try {
    const res = await api.addToCart(menuId, qty);
    syncCartPayload(res);
    showToast("Menu ditambahkan ke keranjang");
  } catch (err) {
    state.cart = prevCart;
    state.budget = prevBudget;
    notify("cart");
    showToast(err.message, { error: true });
  }
}

export async function optimisticSetQty(menuId, nextQty) {
  const state = getState();
  const prevCart = structuredClone(state.cart);
  const prevBudget = { ...state.budget };

  try {
    const res =
      nextQty <= 0
        ? await api.removeCartItem(menuId)
        : await api.updateCartQty(menuId, nextQty);
    syncCartPayload(res);
  } catch (err) {
    state.cart = prevCart;
    state.budget = prevBudget;
    notify("cart");
    showToast(err.message, { error: true });
  }
}

export async function toggleWishlistItem(menuId) {
  const state = getState();
  const inWish = state.wishlist.ids.includes(menuId);
  try {
    const res = inWish ? await api.removeWishlist(menuId) : await api.addWishlist(menuId);
    state.wishlist = { items: res.data || [], ids: res.ids || [] };
    notify("wishlist");
    showToast(inWish ? "Dihapus dari favorit" : "Disimpan ke favorit");
  } catch (err) {
    showToast(err.message, { error: true });
  }
}
