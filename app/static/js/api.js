export class ApiRequestError extends Error {
  constructor(message, status = 500, code = "INTERNAL_ERROR", details = []) {
    super(message);
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export async function requestJson(url, options = {}) {
  const method = (options.method || "GET").toUpperCase();
  const headers = {
    Accept: "application/json",
    ...(options.headers || {}),
  };

  if (method !== "GET" && method !== "HEAD" && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const response = await fetch(url, {
    ...options,
    method,
    headers,
  });

  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }

  if (!response.ok) {
    const errObj = payload?.error || {};
    throw new ApiRequestError(
      errObj.message || "Permintaan gagal diproses",
      response.status,
      errObj.code || "HTTP_ERROR",
      errObj.details || []
    );
  }

  return payload;
}

export const api = {
  getMenus(params, signal) {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== null && v !== undefined && v !== "" && v !== false) {
        qs.set(k, String(v));
      }
    });
    return requestJson(`/api/menu?${qs.toString()}`, { signal });
  },
  getMenuDetail(id) {
    return requestJson(`/api/menu/${id}`);
  },
  getVendorDetail(id) {
    return requestJson(`/api/vendors/${id}`);
  },
  getBudget() {
    return requestJson("/api/budget");
  },
  updateBudget(body) {
    return requestJson("/api/budget", { method: "PUT", body: JSON.stringify(body) });
  },
  getCart() {
    return requestJson("/api/cart");
  },
  addToCart(menu_item_id, qty = 1) {
    return requestJson("/api/cart", {
      method: "POST",
      body: JSON.stringify({ menu_item_id, qty }),
    });
  },
  updateCartQty(menuId, qty) {
    return requestJson(`/api/cart/${menuId}`, {
      method: "PATCH",
      body: JSON.stringify({ qty }),
    });
  },
  removeCartItem(menuId) {
    return requestJson(`/api/cart/${menuId}`, { method: "DELETE" });
  },
  clearCart() {
    return requestJson("/api/cart", { method: "DELETE" });
  },
  getWishlist() {
    return requestJson("/api/wishlist");
  },
  addWishlist(menuId) {
    return requestJson(`/api/wishlist/${menuId}`, { method: "PUT" });
  },
  removeWishlist(menuId) {
    return requestJson(`/api/wishlist/${menuId}`, { method: "DELETE" });
  },
  randomize(body) {
    return requestJson("/api/randomize", { method: "POST", body: JSON.stringify(body) });
  },
  getPlan() {
    return requestJson("/api/plan");
  },
  setPlanSlot(day, waktu, menu_item_id) {
    return requestJson(`/api/plan/${day}/${waktu}`, {
      method: "PUT",
      body: JSON.stringify({ menu_item_id }),
    });
  },
  deletePlanSlot(day, waktu) {
    return requestJson(`/api/plan/${day}/${waktu}`, { method: "DELETE" });
  },
  generatePlan(overwrite = false) {
    return requestJson("/api/plan/generate", {
      method: "POST",
      body: JSON.stringify({ overwrite }),
    });
  },
  getCheckoutLinks() {
    return requestJson("/api/checkout-links");
  },
  logCheckoutLink(vendor_id, platform) {
    return requestJson("/api/checkout-links", {
      method: "POST",
      body: JSON.stringify({ vendor_id, platform }),
    });
  },
  submitPriceReport(menu_item_id, catatan) {
    return requestJson("/api/price-reports", {
      method: "POST",
      body: JSON.stringify({ menu_item_id, catatan }),
    });
  },
  resetVisitor() {
    return requestJson("/api/visitor/reset", { method: "POST", body: JSON.stringify({}) });
  },
};
