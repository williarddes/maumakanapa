(() => {
  const state = {
    foods: [],
    allFoods: [],
    appState: null,
    selectedDay: "Senin",
    editingScheduleSlot: null,
    filters: {
      q: "",
      zone: "all",
      area: "all",
      tag: "",
      category: "",
      maxPrice: null,
      maxCal: null,
      wishlistOnly: false,
      quick: "all",
    },
  };

  // --- Helpers ---
  const formatRp = (num) => {
    const n = Number(num) || 0;
    const sign = n < 0 ? "-" : "";
    return `${sign}Rp${Math.abs(n).toLocaleString("id-ID")}`;
  };

  const escapeHtml = (str) =>
    String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");

  const showToast = (msg) => {
    const container = document.getElementById("toastContainer");
    const toast = document.createElement("div");
    toast.className = "toast";
    toast.textContent = msg;
    container.appendChild(toast);
    setTimeout(() => {
      toast.remove();
    }, 3000);
  };

  async function apiFetch(url, options = {}) {
    const res = await fetch(url, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || "Terjadi kesalahan server");
    }
    return data;
  }

  // --- Initial Load ---
  async function init() {
    bindEvents();
    await Promise.all([loadAllFoodsForSelect(), loadAppState(), fetchAndRenderFoods()]);
  }

  async function loadAllFoodsForSelect() {
    const data = await apiFetch("/api/foods");
    state.allFoods = data.foods || [];
  }

  async function loadAppState() {
    const data = await apiFetch("/api/state");
    applyAppState(data);
  }

  function applyAppState(data) {
    state.appState = data;
    renderSchedule();
    renderCartAndWishlist();
    renderBudget();
    renderProfileBindings();
  }

  // --- Catalog Filtering & Rendering ---
  async function fetchAndRenderFoods() {
    const params = new URLSearchParams();
    const f = state.filters;
    if (f.q) params.set("q", f.q);
    if (f.zone && f.zone !== "all") params.set("zone", f.zone);
    if (f.area && f.area !== "all") params.set("area", f.area);
    if (f.tag) params.set("tag", f.tag);
    if (f.category) params.set("category", f.category);
    if (f.maxPrice) params.set("max_price", f.maxPrice);
    if (f.maxCal) params.set("max_cal", f.maxCal);
    if (f.wishlistOnly) params.set("wishlist_only", "1");

    const data = await apiFetch(`/api/foods?${params.toString()}`);
    state.foods = data.foods || [];
    renderFoodCatalogs();
    updateActiveFilterBanner();
    syncFilterButtonsUI();
  }

  function renderFoodCard(food) {
    const wishlistIds = state.appState?.wishlist?.ids || [];
    const isSaved = wishlistIds.includes(food.id);
    const tags = (food.special_tags || "").split(",").filter(Boolean);

    const tagHtml = tags
      .slice(0, 3)
      .map((t) => {
        let cls = "tag-badge";
        if (t === "Vegetarian") cls += " veg";
        if (t === "Pedas") cls += " spicy";
        return `<span class="${cls}">${escapeHtml(t)}</span>`;
      })
      .join("");

    return `
      <article class="food-card" data-food-id="${food.id}">
        <div class="food-card-top">
          <h3 class="food-card-title">${escapeHtml(food.name)}</h3>
          <button type="button" class="btn-heart ${isSaved ? "saved" : ""}" data-wishlist-id="${food.id}" title="${isSaved ? "Hapus dari Favorit" : "Simpan ke Favorit"}">
            ${isSaved ? "❤️" : "🤍"}
          </button>
        </div>

        <div class="food-card-mid">
          <img class="food-thumb" src="${escapeHtml(food.image_url)}" alt="${escapeHtml(food.name)}" loading="lazy" />
          <div class="food-meta">
            <span class="food-location" title="${escapeHtml(food.location_name)}">📍 ${escapeHtml(food.location_name)}</span>
            <span class="food-price-range">${formatRp(food.price_min)} – ${formatRp(food.price_max)}</span>
            <span class="food-cal-row">🔥 ${food.calories} kkal • ⭐ ${food.rating}</span>
          </div>
        </div>

        <div class="food-tags">${tagHtml}</div>

        <div class="food-card-actions">
          <button type="button" class="btn-detail" data-detail-id="${food.id}">Lihat Detail</button>
          <button type="button" class="btn-add-cart-sm" data-addcart-id="${food.id}" title="Tambah ke Keranjang">+ Keranjang</button>
        </div>
      </article>
    `;
  }

  function renderFoodCatalogs() {
    const kampusFoods = state.foods.filter((f) => f.zone_type === "dalam_kampus");
    const luarFoods = state.foods.filter((f) => f.zone_type === "luar_kampus");

    const kampusSection = document.getElementById("catalogKampusSection");
    const luarSection = document.getElementById("catalogLuarSection");
    const kampusGrid = document.getElementById("kampusFoodGrid");
    const luarGrid = document.getElementById("luarFoodGrid");
    const emptyState = document.getElementById("emptyCatalogState");

    document.getElementById("kampusCountBadge").textContent = `${kampusFoods.length} menu`;
    document.getElementById("luarCountBadge").textContent = `${luarFoods.length} menu`;

    if (state.foods.length === 0) {
      kampusSection.classList.add("hidden");
      luarSection.classList.add("hidden");
      emptyState.classList.remove("hidden");
      return;
    }

    emptyState.classList.add("hidden");

    if (kampusFoods.length > 0) {
      kampusSection.classList.remove("hidden");
      kampusGrid.innerHTML = kampusFoods.map(renderFoodCard).join("");
    } else {
      kampusSection.classList.add("hidden");
    }

    if (luarFoods.length > 0) {
      luarSection.classList.remove("hidden");
      luarGrid.innerHTML = luarFoods.map(renderFoodCard).join("");
    } else {
      luarSection.classList.add("hidden");
    }
  }

  function updateActiveFilterBanner() {
    const f = state.filters;
    const parts = [];
    if (f.q) parts.push(`Cari "${f.q}"`);
    if (f.zone === "dalam_kampus") parts.push("Area Kampus UI");
    if (f.tag) parts.push(f.tag);
    if (f.area && f.area !== "all") parts.push(`Lokasi: ${f.area.toUpperCase()}`);
    if (f.category) parts.push(f.category);
    if (f.maxPrice) parts.push(`< ${formatRp(f.maxPrice)}`);
    if (f.maxCal) parts.push(`≤ ${f.maxCal} kkal`);
    if (f.wishlistOnly) parts.push("Favorit Saya");

    const banner = document.getElementById("activeFilterBanner");
    if (parts.length > 0) {
      banner.classList.remove("hidden");
      document.getElementById("activeFilterText").textContent = parts.join(" • ");
      document.getElementById("catalogResultCount").textContent = `(${state.foods.length} menu ditemukan)`;
    } else {
      banner.classList.add("hidden");
    }
  }

  function syncFilterButtonsUI() {
    const f = state.filters;
    document.querySelectorAll(".nav-pill").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.quick === f.quick);
    });
    document.querySelectorAll(".chip-tag").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.tag === f.tag);
    });
    document.querySelectorAll(".chip-area, .area-card").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.area === f.area);
    });
    document.querySelectorAll(".chip-budget").forEach((btn) => {
      btn.classList.toggle("active", Number(btn.dataset.maxprice) === f.maxPrice);
    });
    document.querySelectorAll(".chip-cat, .showcase-card").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.category === f.category);
    });
    document.getElementById("navWishlistFilterBtn").classList.toggle("active", f.wishlistOnly);
  }

  function resetFilters() {
    state.filters = {
      q: "",
      zone: "all",
      area: "all",
      tag: "",
      category: "",
      maxPrice: null,
      maxCal: null,
      wishlistOnly: false,
      quick: "all",
    };
    document.getElementById("realTimeSearch").value = "";
    document.getElementById("clearSearchBtn").classList.add("hidden");
    fetchAndRenderFoods();
  }

  // --- Randomizer ---
  async function runRandomizer() {
    const area = document.getElementById("randomizerAreaSelect").value;
    const foodType = document.getElementById("randomizerTypeSelect").value;
    const params = new URLSearchParams({ area, food_type: foodType });
    const box = document.getElementById("randomizerResult");
    let data;
    try {
      data = await apiFetch(`/api/randomizer?${params.toString()}`);
    } catch (error) {
      box.classList.add("hidden");
      box.innerHTML = "";
      showToast(error.message);
      return;
    }

    const food = data.food;
    const addon = data.combo_addon;
    const comboText = addon
      ? ` + Bonus ${escapeHtml(addon.name)} (${formatRp(addon.default_price)})`
      : "";

    box.classList.remove("hidden");
    box.innerHTML = `
      <div class="rand-left">
        <img src="${escapeHtml(food.image_url)}" alt="${escapeHtml(food.name)}" />
        <div>
          <span class="rand-badge ${data.within_budget ? "" : "warn"}">
            ${data.within_budget ? "✅ Sesuai Sisa Budget" : "💡 Opsi Paling Hemat"} • ${escapeHtml(data.message)}
          </span>
          <div style="font-weight:800;font-size:15px;">${escapeHtml(food.name)}${comboText}</div>
          <div style="font-size:12.5px;color:#6f6257;">
            📍 ${escapeHtml(food.warung_name)} (${escapeHtml(food.location_name)}) •
            <strong>${formatRp(food.default_price)}</strong> • 🔥 ${food.calories} kkal
          </div>
        </div>
      </div>
      <div class="rand-actions">
        <button type="button" class="btn-secondary" id="randReRollBtn">🎲 Acak Lagi</button>
        <button type="button" class="btn-primary" id="randAddCartBtn" data-id="${food.id}" data-addon="${addon ? addon.id : ""}">+ Masuk Keranjang</button>
      </div>
    `;

    document.getElementById("randReRollBtn").addEventListener("click", runRandomizer);
    document.getElementById("randAddCartBtn").addEventListener("click", async (e) => {
      const id = Number(e.currentTarget.dataset.id);
      const addonId = e.currentTarget.dataset.addon ? Number(e.currentTarget.dataset.addon) : null;
      await addToCart(id);
      if (addonId) await addToCart(addonId);
    });
  }

  // --- Cart & Wishlist ---
  async function addToCart(foodId) {
    const data = await apiFetch("/api/cart", {
      method: "POST",
      body: JSON.stringify({ food_id: foodId, quantity: 1 }),
    });
    applyAppState(data);
    showToast("Berhasil ditambahkan ke keranjang! 🛒");
  }

  async function updateCartQty(foodId, delta) {
    const data = await apiFetch(`/api/cart/${foodId}`, {
      method: "PATCH",
      body: JSON.stringify({ delta }),
    });
    applyAppState(data);
  }

  async function toggleWishlist(foodId) {
    const data = await apiFetch("/api/wishlist/toggle", {
      method: "POST",
      body: JSON.stringify({ food_id: foodId }),
    });
    applyAppState(data);
    renderFoodCatalogs();
    if (state.filters.wishlistOnly) {
      fetchAndRenderFoods();
    }
    showToast(data.toggled_added ? "Disimpan ke Favorit Saya ❤️" : "Dihapus dari Favorit Saya");
  }

  function renderCartAndWishlist() {
    if (!state.appState) return;
    const { cart, wishlist } = state.appState;

    document.getElementById("cartTabCount").textContent = cart.count;
    document.getElementById("wishlistTabCount").textContent = wishlist.items.length;
    document.getElementById("navWishlistCount").textContent = wishlist.items.length;

    const mobileBadge = document.getElementById("mobileCartBadge");
    mobileBadge.textContent = cart.count;
    mobileBadge.classList.toggle("hidden", cart.count === 0);

    document.getElementById("cartSubtotalDisplay").textContent = formatRp(cart.subtotal);
    document.getElementById("cartCaloriesDisplay").textContent = `${cart.total_calories} kkal`;

    const cartList = document.getElementById("cartItemsList");
    if (cart.items.length === 0) {
      cartList.innerHTML = `<div style="text-align:center;padding:16px;color:#6f6257;font-size:12.5px;">Keranjang masih kosong. Yuk pilih makanan di katalog!</div>`;
    } else {
      cartList.innerHTML = cart.items
        .map(
          (item) => `
          <div class="cart-item-row">
            <img src="${escapeHtml(item.image_url)}" alt="${escapeHtml(item.name)}" />
            <div class="cart-item-info">
              <strong>${escapeHtml(item.name)}</strong>
              <small>${escapeHtml(item.location_name)} • ${formatRp(item.default_price)}</small>
            </div>
            <div class="cart-qty-ctrl">
              <button type="button" class="qty-btn" data-qty-id="${item.food_id}" data-delta="-1" aria-label="Kurangi">−</button>
              <span class="qty-val">${item.quantity}</span>
              <button type="button" class="qty-btn" data-qty-id="${item.food_id}" data-delta="1" aria-label="Tambah">+</button>
            </div>
          </div>
        `
        )
        .join("");
    }

    const wishList = document.getElementById("wishlistItemsList");
    if (wishlist.items.length === 0) {
      wishList.innerHTML = `<div style="text-align:center;padding:16px;color:#6f6257;font-size:12.5px;">Belum ada menu favorit. Klik ikon ❤️ pada kartu menu!</div>`;
    } else {
      wishList.innerHTML = wishlist.items
        .map(
          (item) => `
          <div class="cart-item-row">
            <img src="${escapeHtml(item.image_url)}" alt="${escapeHtml(item.name)}" />
            <div class="cart-item-info">
              <strong>${escapeHtml(item.name)}</strong>
              <small>${escapeHtml(item.location_name)} • ${formatRp(item.default_price)} • ${item.calories} kkal</small>
            </div>
            <div class="cart-qty-ctrl">
              <button type="button" class="btn-add-cart-sm" style="padding:4px 8px;font-size:11px;" data-addcart-id="${item.food_id}">+Cart</button>
              <button type="button" class="qty-btn" data-wishlist-id="${item.food_id}" title="Hapus">✕</button>
            </div>
          </div>
        `
        )
        .join("");
    }
  }

  // --- Weekly Schedule ---
  function renderSchedule() {
    if (!state.appState) return;
    const schedule = state.appState.schedule || [];
    const weekStrip = document.getElementById("weekStrip");

    weekStrip.innerHTML = schedule
      .map(
        (d, i) => `
        <button type="button" class="day-btn ${d.day === state.selectedDay ? "active" : ""}" data-day="${d.day}">
          <span>${d.short}</span>
          <strong>${i + 1}</strong>
        </button>
      `
      )
      .join("");

    const activeDay = schedule.find((d) => d.day === state.selectedDay) || schedule[0];
    if (!activeDay) return;

    const budgetInput = document.getElementById("scheduleBudgetInput");
    if (budgetInput.value === "") budgetInput.value = state.appState.budget.daily_budget;
    document.getElementById("autoScheduleFeedback").textContent = "";
    document.getElementById("scheduleDaySummary").textContent = activeDay.day;
    const slotsEl = document.getElementById("scheduleSlots");
    slotsEl.innerHTML =
      activeDay.slots
        .map(
          (slot) => `
          <div class="slot-row">
            <div class="slot-info">
              <span class="slot-label">${escapeHtml(slot.meal_slot)}</span>
              <span class="slot-meal-name">${slot.custom_title ? escapeHtml(slot.custom_title) : "Belum dijadwalkan"}</span>
              <span class="slot-meta">${slot.food_id ? `${formatRp(slot.estimated_cost)} • ${slot.calories} kkal` : "Klik Ubah untuk pilih menu"}</span>
            </div>
            <button type="button" class="slot-edit-btn" data-edit-day="${activeDay.day}" data-edit-slot="${slot.meal_slot}" data-current-food="${slot.food_id || ""}">
              Ubah
            </button>
          </div>
        `
        )
        .join("") +
      `
        <div class="schedule-day-totals">
          <span>Estimasi ${activeDay.day}:</span>
          <span>${formatRp(activeDay.total_cost)} • ${activeDay.total_calories} kkal</span>
        </div>
      `;
  }

  async function generateSchedule(event) {
    event.preventDefault();
    const button = document.getElementById("generateScheduleBtn");
    if (button.disabled) return;
    const day = state.selectedDay;
    const budget = Number(document.getElementById("scheduleBudgetInput").value);
    const feedback = document.getElementById("autoScheduleFeedback");
    feedback.textContent = "";
    button.disabled = true;
    button.textContent = "Menyusun jadwal…";
    try {
      const data = await apiFetch("/api/schedule/generate", {
        method: "POST",
        body: JSON.stringify({ day_of_week: day, budget }),
      });
      applyAppState(data);
      const result = data.generated_schedule;
      feedback.textContent = `${day}: ${result.filled_slots} dari 3 waktu makan terisi. Total ${formatRp(result.total_cost)} dari budget ${formatRp(result.budget)} • ${result.total_calories} kkal. Slot di luar budget ditandai "-".`;
      showToast(`Jadwal ${day} berhasil disusun!`);
    } catch (error) {
      feedback.textContent = error.message;
      showToast(error.message);
    } finally {
      button.disabled = false;
      button.textContent = "🎲 Susun Jadwal Otomatis";
    }
  }

  function openScheduleModal(day, slot, currentFoodId) {
    state.editingScheduleSlot = { day, slot };
    document.getElementById("scheduleModalSubtitle").textContent = `Atur menu untuk hari ${day} (${slot})`;
    const sel = document.getElementById("scheduleFoodSelect");
    sel.innerHTML = state.allFoods
      .map(
        (f) =>
          `<option value="${f.id}" ${Number(currentFoodId) === f.id ? "selected" : ""}>${escapeHtml(f.name)} — ${formatRp(f.default_price)} (${f.calories} kkal)</option>`
      )
      .join("");
    openModal("scheduleModal");
  }

  // --- Budget ---
  function renderBudget() {
    if (!state.appState) return;
    const b = state.appState.budget;
    document.getElementById("dailyBudgetInput").value = b.daily_budget;
    document.getElementById("budgetSpentDisplay").textContent = formatRp(b.spent_today);

    const remEl = document.getElementById("budgetRemainingDisplay");
    remEl.textContent = `Sisa: ${formatRp(b.remaining)}`;
    remEl.classList.toggle("danger", b.is_over_budget);

    const bar = document.getElementById("budgetProgressBar");
    bar.style.width = `${b.percent_used}%`;
    bar.classList.toggle("danger", b.is_over_budget || b.percent_used >= 90);

    document.getElementById("randomizeBudgetHint").textContent = `(Sisa ${formatRp(Math.max(b.remaining, 0))})`;
  }

  async function saveDailyBudget(newBudget) {
    const val = Math.max(0, Number(newBudget) || 0);
    const data = await apiFetch("/api/budget", {
      method: "POST",
      body: JSON.stringify({ daily_budget: val }),
    });
    applyAppState(data);
    showToast(`Budget harian diperbarui ke ${formatRp(val)}`);
  }

  // --- Food Detail Modal ---
  function openFoodDetail(foodId) {
    const food = state.allFoods.find((f) => f.id === foodId) || state.foods.find((f) => f.id === foodId);
    if (!food) return;

    const tags = (food.special_tags || "")
      .split(",")
      .filter(Boolean)
      .map((t) => `<span class="tag-badge">${escapeHtml(t)}</span>`)
      .join("");

    document.getElementById("foodDetailBody").innerHTML = `
      <div class="detail-header">
        <img src="${escapeHtml(food.image_url)}" alt="${escapeHtml(food.name)}" />
        <div>
          <span class="mini-tag">${food.zone_type === "dalam_kampus" ? "🎓 Dalam Kampus UI" : "🏘️ Luar Kampus Depok"}</span>
          <h3 id="detailModalTitle" style="margin:6px 0 4px;">${escapeHtml(food.name)}</h3>
          <div style="font-size:13px;color:#6f6257;">🏪 ${escapeHtml(food.warung_name)} • 📍 ${escapeHtml(food.location_name)}</div>
        </div>
      </div>

      <p style="font-size:13.5px;color:#4b4037;margin:0 0 10px;">${escapeHtml(food.description)}</p>
      <div class="food-tags" style="margin-bottom:12px;">${tags}</div>

      <div class="detail-stats">
        <div class="detail-stat-box">
          <small>Range Harga</small>
          <strong>${formatRp(food.price_min)} – ${formatRp(food.price_max)}</strong>
        </div>
        <div class="detail-stat-box">
          <small>Estimasi Kalori</small>
          <strong>🔥 ${food.calories} kkal</strong>
        </div>
        <div class="detail-stat-box">
          <small>Rating &amp; Waktu</small>
          <strong>⭐ ${food.rating} • ${escapeHtml(food.prep_time)}</strong>
        </div>
      </div>

      <div class="form-group" style="background:#fdf7ef;padding:10px 12px;border-radius:12px;">
        <label style="margin-bottom:6px;">📅 Masukkan ke Jadwal Makan (${state.selectedDay})</label>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <button type="button" class="btn-secondary quick-assign-slot" data-slot="Sarapan" data-food="${food.id}">+ Sarapan</button>
          <button type="button" class="btn-secondary quick-assign-slot" data-slot="Makan Siang" data-food="${food.id}">+ Makan Siang</button>
          <button type="button" class="btn-secondary quick-assign-slot" data-slot="Makan Malam" data-food="${food.id}">+ Makan Malam</button>
        </div>
      </div>

      <div class="modal-actions">
        <button type="button" class="btn-secondary" data-close-modal="foodDetailModal">Tutup</button>
        <button type="button" class="btn-primary" id="modalAddCartBtn" data-food="${food.id}">🛒 Tambah ke Keranjang (${formatRp(food.default_price)})</button>
      </div>
    `;

    document.getElementById("modalAddCartBtn").addEventListener("click", async () => {
      await addToCart(food.id);
      closeModal("foodDetailModal");
    });

    document.querySelectorAll(".quick-assign-slot").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const slot = btn.dataset.slot;
        const data = await apiFetch("/api/schedule", {
          method: "POST",
          body: JSON.stringify({
            day_of_week: state.selectedDay,
            meal_slot: slot,
            food_id: food.id,
          }),
        });
        applyAppState(data);
        showToast(`${food.name} dijadwalkan untuk ${state.selectedDay} (${slot})`);
      });
    });

    openModal("foodDetailModal");
  }

  // --- Checkout Modal ---
  function openCheckoutModal() {
    const cart = state.appState?.cart;
    if (!cart || cart.items.length === 0) {
      showToast("Keranjang masih kosong! Pilih makanan dulu ya 🍜");
      return;
    }

    const profile = state.appState.profile;
    document.getElementById("checkoutAreaSelect").value = profile.kos_area || "Kutek";
    document.getElementById("checkoutAddressInput").value = profile.kos_address || "";

    const itemsHtml = cart.items
      .map((i) => `<div style="display:flex;justify-content:space-between;margin-bottom:4px;"><span>${i.quantity}x ${escapeHtml(i.name)}</span><strong>${formatRp(i.default_price * i.quantity)}</strong></div>`)
      .join("");

    document.getElementById("checkoutSummaryBox").innerHTML = `
      ${itemsHtml}
      <hr style="border:none;border-top:1px dashed #dfcdb6;margin:8px 0;" />
      <div style="display:flex;justify-content:space-between;font-weight:800;font-size:14px;">
        <span>Total Pembayaran</span>
        <span>${formatRp(cart.subtotal)}</span>
      </div>
    `;

    openModal("checkoutModal");
  }

  // --- Account Modals ---
  function renderProfileBindings() {
    if (!state.appState) return;
    const p = state.appState.profile;
    document.getElementById("navUserName").textContent = p.name.split(" ")[0];
    document.getElementById("sidebarFacultyTag").textContent = p.faculty;
    document.getElementById("orderHistoryBadge").textContent = (state.appState.orders || []).length;
  }

  function openAccountModal(type) {
    const p = state.appState.profile;
    const orders = state.appState.orders || [];
    const budget = state.appState.budget;
    const titleEl = document.getElementById("accountModalTitle");
    const bodyEl = document.getElementById("accountModalBody");

    if (type === "profile") {
      titleEl.textContent = "🧑‍🎓 Profil Mahasiswa UI";
      bodyEl.innerHTML = `
        <form id="profileForm">
          <div class="form-group">
            <label>Nama Lengkap</label>
            <input type="text" id="profName" value="${escapeHtml(p.name)}" required />
          </div>
          <div class="form-group">
            <label>Fakultas / Program</label>
            <select id="profFaculty">
              ${["Fasilkom UI", "FIB UI", "FT (Teknik) UI", "FEB UI", "FH UI", "Vokasi UI", "FMIPA UI", "FISIP UI"]
                .map((fac) => `<option value="${fac}" ${p.faculty === fac ? "selected" : ""}>${fac}</option>`)
                .join("")}
            </select>
          </div>
          <div class="form-group">
            <label>Angkatan</label>
            <input type="text" id="profYear" value="${escapeHtml(p.npm_year)}" />
          </div>
          <div class="modal-actions">
            <button type="button" class="btn-secondary" data-close-modal="accountModal">Tutup</button>
            <button type="submit" class="btn-primary">Simpan Profil</button>
          </div>
        </form>
      `;
      document.getElementById("profileForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        const data = await apiFetch("/api/profile", {
          method: "POST",
          body: JSON.stringify({
            name: document.getElementById("profName").value,
            faculty: document.getElementById("profFaculty").value,
            npm_year: document.getElementById("profYear").value,
          }),
        });
        applyAppState(data);
        closeModal("accountModal");
        showToast("Profil mahasiswa berhasil disimpan!");
      });
    } else if (type === "orders") {
      titleEl.textContent = "🧾 Riwayat Pesanan GoFood / GrabFood";
      bodyEl.innerHTML =
        orders.length === 0
          ? `<p style="color:#6f6257;">Belum ada pesanan.</p>`
          : orders
              .map(
                (o) => `
              <div class="order-history-card">
                <div style="display:flex;justify-content:space-between;font-weight:800;margin-bottom:4px;">
                  <span>${escapeHtml(o.order_code)} • ${escapeHtml(o.platform)}</span>
                  <span>${formatRp(o.total_amount)}</span>
                </div>
                <div style="color:#6f6257;margin-bottom:4px;">📍 ${escapeHtml(o.delivery_area)} — ${escapeHtml(o.delivery_address)}</div>
                <div>${(o.items || []).map((i) => `${i.qty}x ${escapeHtml(i.name)}`).join(", ")}</div>
                <div style="margin-top:4px;font-weight:700;color:#1f9d55;">Status: ${escapeHtml(o.status)}</div>
              </div>
            `
              )
              .join("");
    } else if (type === "address") {
      titleEl.textContent = "📍 Alamat Pengiriman Kos / Kampus";
      bodyEl.innerHTML = `
        <form id="addressForm">
          <div class="form-group">
            <label>Area Kos / Sekitar UI</label>
            <select id="addrArea">
              ${["Kutek", "Kukusan", "Barel", "Margonda", "Beji", "Kampus UI (Fasilkom / FIB / Teknik)"]
                .map((a) => `<option value="${a}" ${p.kos_area === a ? "selected" : ""}>${a}</option>`)
                .join("")}
            </select>
          </div>
          <div class="form-group">
            <label>Alamat Lengkap Kos / Titik Jemput</label>
            <textarea id="addrDetail" rows="3">${escapeHtml(p.kos_address)}</textarea>
          </div>
          <div class="modal-actions">
            <button type="button" class="btn-secondary" data-close-modal="accountModal">Tutup</button>
            <button type="submit" class="btn-primary">Simpan Alamat</button>
          </div>
        </form>
      `;
      document.getElementById("addressForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        const data = await apiFetch("/api/profile", {
          method: "POST",
          body: JSON.stringify({
            kos_area: document.getElementById("addrArea").value,
            kos_address: document.getElementById("addrDetail").value,
          }),
        });
        applyAppState(data);
        closeModal("accountModal");
        showToast("Alamat kos diperbarui!");
      });
    } else {
      titleEl.textContent = "⚙️ Pengaturan Preferensi & Kalori";
      bodyEl.innerHTML = `
        <form id="settingsForm">
          <div class="form-group">
            <label>Target Kalori Harian (kkal)</label>
            <input type="number" id="setCalGoal" min="1000" max="4000" step="100" value="${budget.calorie_goal}" />
          </div>
          <div class="form-group">
            <label>Preferensi Diet Utama</label>
            <select id="setDiet">
              ${["Semua Menu", "Vegetarian", "Hemat Anak Kos", "Pedas Lovers"]
                .map((d) => `<option value="${d}" ${p.dietary_pref === d ? "selected" : ""}>${d}</option>`)
                .join("")}
            </select>
          </div>
          <div class="modal-actions">
            <button type="button" class="btn-secondary" data-close-modal="accountModal">Tutup</button>
            <button type="submit" class="btn-primary">Simpan Pengaturan</button>
          </div>
        </form>
      `;
      document.getElementById("settingsForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        await apiFetch("/api/budget", {
          method: "POST",
          body: JSON.stringify({ calorie_goal: Number(document.getElementById("setCalGoal").value) }),
        });
        const data = await apiFetch("/api/profile", {
          method: "POST",
          body: JSON.stringify({ dietary_pref: document.getElementById("setDiet").value }),
        });
        applyAppState(data);
        closeModal("accountModal");
        showToast("Pengaturan disimpan!");
      });
    }

    openModal("accountModal");
  }

  // --- Modals & Mobile/Tablet Drawer ---
  function openModal(id) {
    document.getElementById(id).classList.remove("hidden");
  }

  function closeModal(id) {
    document.getElementById(id).classList.add("hidden");
  }

  function openMobileDrawer(sectionId, title) {
    const sidebar = document.getElementById("rightSidebar");
    const backdrop = document.getElementById("drawerBackdrop");
    document.getElementById("sidebarDrawerTitle").textContent = title;

    ["panelSchedule", "panelCart", "panelBudget", "panelAccount"].forEach((pid) => {
      const el = document.getElementById(pid);
      if (sectionId === "all") {
        el.classList.remove("hidden");
      } else if (sectionId === "budget_account") {
        el.classList.toggle("hidden", pid !== "panelBudget" && pid !== "panelAccount");
      } else {
        el.classList.toggle("hidden", pid !== sectionId);
      }
    });

    sidebar.classList.add("drawer-open");
    sidebar.scrollTop = 0;
    backdrop.classList.remove("hidden");
  }

  function closeMobileDrawer() {
    const sidebar = document.getElementById("rightSidebar");
    const backdrop = document.getElementById("drawerBackdrop");
    sidebar.classList.remove("drawer-open");
    backdrop.classList.add("hidden");
    if (window.innerWidth >= 1100) {
      ["panelSchedule", "panelCart", "panelBudget", "panelAccount"].forEach((pid) => {
        document.getElementById(pid).classList.remove("hidden");
      });
    }
  }

  // --- Event Binding ---
  function bindEvents() {
    // Real-time search with debounce
    const searchInput = document.getElementById("realTimeSearch");
    const clearBtn = document.getElementById("clearSearchBtn");
    let searchTimer = null;

    searchInput.addEventListener("input", () => {
      clearTimeout(searchTimer);
      const val = searchInput.value.trim();
      clearBtn.classList.toggle("hidden", val.length === 0);
      searchTimer = setTimeout(() => {
        state.filters.q = val;
        fetchAndRenderFoods();
      }, 180);
    });

    clearBtn.addEventListener("click", () => {
      searchInput.value = "";
      clearBtn.classList.add("hidden");
      state.filters.q = "";
      fetchAndRenderFoods();
    });

    // Navbar quick pills
    document.querySelectorAll(".nav-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        const mode = btn.dataset.quick;
        state.filters.quick = mode;
        state.filters.zone = mode === "kampus" ? "dalam_kampus" : "all";
        state.filters.maxPrice = mode === "hemat" ? 16000 : null;
        state.filters.maxCal = mode === "lowcal" ? 500 : null;
        if (mode === "all") {
          state.filters.tag = "";
          state.filters.area = "all";
          state.filters.category = "";
          state.filters.wishlistOnly = false;
        }
        fetchAndRenderFoods();
      });
    });

    // Navbar profile & wishlist
    document.getElementById("navProfileBtn").addEventListener("click", () => openAccountModal("profile"));
    document.getElementById("navWishlistFilterBtn").addEventListener("click", () => {
      state.filters.wishlistOnly = !state.filters.wishlistOnly;
      fetchAndRenderFoods();
    });

    // Toolbar chips
    document.querySelectorAll(".chip-tag").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.filters.tag = state.filters.tag === btn.dataset.tag ? "" : btn.dataset.tag;
        fetchAndRenderFoods();
      });
    });

    document.querySelectorAll(".chip-area, .area-card").forEach((btn) => {
      btn.addEventListener("click", () => {
        const area = btn.dataset.area;
        state.filters.area = state.filters.area === area ? "all" : area;
        fetchAndRenderFoods();
        if (btn.classList.contains("area-card")) {
          document.getElementById("catalogKampusSection").scrollIntoView({ behavior: "smooth", block: "start" });
        }
      });
    });

    document.querySelectorAll(".chip-budget").forEach((btn) => {
      btn.addEventListener("click", () => {
        const mp = Number(btn.dataset.maxprice);
        state.filters.maxPrice = state.filters.maxPrice === mp ? null : mp;
        fetchAndRenderFoods();
      });
    });

    document.querySelectorAll(".chip-cat, .showcase-card").forEach((btn) => {
      btn.addEventListener("click", () => {
        const cat = btn.dataset.category;
        state.filters.category = state.filters.category === cat ? "" : cat;
        fetchAndRenderFoods();
        if (btn.classList.contains("showcase-card")) {
          const target = document.getElementById("catalogLuarSection").classList.contains("hidden")
            ? document.getElementById("catalogKampusSection")
            : document.getElementById("catalogLuarSection");
          target.scrollIntoView({ behavior: "smooth", block: "start" });
        }
      });
    });

    document.getElementById("resetFiltersBtn").addEventListener("click", resetFilters);
    document.getElementById("emptyResetBtn").addEventListener("click", resetFilters);

    // Randomizer
    document.getElementById("randomizeBtn").addEventListener("click", runRandomizer);

    // Area carousel arrows
    const track = document.getElementById("areaCardsTrack");
    document.getElementById("areaPrevBtn").addEventListener("click", () => track.scrollBy({ left: -260, behavior: "smooth" }));
    document.getElementById("areaNextBtn").addEventListener("click", () => track.scrollBy({ left: 260, behavior: "smooth" }));

    // Delegated clicks inside Food Grids & Cart/Wishlist
    document.body.addEventListener("click", async (e) => {
      const detailBtn = e.target.closest("[data-detail-id]");
      if (detailBtn) {
        openFoodDetail(Number(detailBtn.dataset.detailId));
        return;
      }

      const addCartBtn = e.target.closest("[data-addcart-id]");
      if (addCartBtn) {
        await addToCart(Number(addCartBtn.dataset.addcartId));
        return;
      }

      const wishBtn = e.target.closest("[data-wishlist-id]");
      if (wishBtn) {
        await toggleWishlist(Number(wishBtn.dataset.wishlistId));
        return;
      }

      const qtyBtn = e.target.closest("[data-qty-id]");
      if (qtyBtn) {
        await updateCartQty(Number(qtyBtn.dataset.qtyId), Number(qtyBtn.dataset.delta));
        return;
      }

      const dayBtn = e.target.closest("[data-day]");
      if (dayBtn) {
        state.selectedDay = dayBtn.dataset.day;
        renderSchedule();
        return;
      }

      const editSlotBtn = e.target.closest("[data-edit-slot]");
      if (editSlotBtn) {
        openScheduleModal(
          editSlotBtn.dataset.editDay,
          editSlotBtn.dataset.editSlot,
          editSlotBtn.dataset.currentFood
        );
        return;
      }

      const closeModalBtn = e.target.closest("[data-close-modal]");
      if (closeModalBtn) {
        closeModal(closeModalBtn.dataset.closeModal);
        return;
      }

      if (e.target.classList.contains("modal")) {
        e.target.classList.add("hidden");
      }
    });

    // Cart / Wishlist tabs
    document.querySelectorAll(".cart-tab").forEach((tab) => {
      tab.addEventListener("click", () => {
        document.querySelectorAll(".cart-tab").forEach((t) => t.classList.remove("active"));
        tab.classList.add("active");
        const isCart = tab.dataset.carttab === "cart";
        document.getElementById("cartView").classList.toggle("hidden", !isCart);
        document.getElementById("wishlistView").classList.toggle("hidden", isCart);
      });
    });

    // Schedule modal actions
    document.getElementById("autoScheduleForm").addEventListener("submit", generateSchedule);
    document.getElementById("saveSlotBtn").addEventListener("click", async () => {
      if (!state.editingScheduleSlot) return;
      const foodId = Number(document.getElementById("scheduleFoodSelect").value);
      const data = await apiFetch("/api/schedule", {
        method: "POST",
        body: JSON.stringify({
          day_of_week: state.editingScheduleSlot.day,
          meal_slot: state.editingScheduleSlot.slot,
          food_id: foodId,
        }),
      });
      applyAppState(data);
      closeModal("scheduleModal");
      showToast("Jadwal makan diperbarui!");
    });

    document.getElementById("clearSlotBtn").addEventListener("click", async () => {
      if (!state.editingScheduleSlot) return;
      const data = await apiFetch("/api/schedule", {
        method: "POST",
        body: JSON.stringify({
          day_of_week: state.editingScheduleSlot.day,
          meal_slot: state.editingScheduleSlot.slot,
          food_id: null,
        }),
      });
      applyAppState(data);
      closeModal("scheduleModal");
      showToast("Slot jadwal dikosongkan.");
    });

    // Budget controls
    document.getElementById("saveBudgetBtn").addEventListener("click", () => {
      saveDailyBudget(document.getElementById("dailyBudgetInput").value);
    });

    document.querySelectorAll(".preset-btn").forEach((btn) => {
      btn.addEventListener("click", () => saveDailyBudget(btn.dataset.budget));
    });

    document.getElementById("resetSpentBtn").addEventListener("click", async () => {
      const data = await apiFetch("/api/budget", {
        method: "POST",
        body: JSON.stringify({ reset_spent: true }),
      });
      applyAppState(data);
      showToast("Pengeluaran hari ini di-reset ke Rp0!");
    });

    document.getElementById("toggleTipsBtn").addEventListener("click", () => {
      const box = document.getElementById("tipsHematBox");
      const hidden = box.classList.toggle("hidden");
      document.getElementById("tipsArrow").textContent = hidden ? "▾" : "▴";
    });

    // Checkout modal
    document.getElementById("openCheckoutBtn").addEventListener("click", openCheckoutModal);
    document.querySelectorAll(".platform-option").forEach((opt) => {
      opt.addEventListener("click", () => {
        document.querySelectorAll(".platform-option").forEach((o) => o.classList.remove("active"));
        opt.classList.add("active");
        opt.querySelector("input").checked = true;
      });
    });

    document.getElementById("confirmCheckoutBtn").addEventListener("click", async () => {
      const platform = document.querySelector("input[name='platform']:checked").value;
      const delivery_area = document.getElementById("checkoutAreaSelect").value;
      const delivery_address = document.getElementById("checkoutAddressInput").value;
      const data = await apiFetch("/api/checkout", {
        method: "POST",
        body: JSON.stringify({ platform, delivery_area, delivery_address }),
      });
      applyAppState(data);
      closeModal("checkoutModal");
      showToast(`Pesanan ${data.last_order.order_code} via ${platform} berhasil dibuat! 🛵`);
    });

    // Account navigation
    document.querySelectorAll("[data-account-modal]").forEach((btn) => {
      btn.addEventListener("click", () => openAccountModal(btn.dataset.accountModal));
    });

    // Tablet & Mobile Bottom Nav
    document.querySelectorAll(".bottom-nav-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".bottom-nav-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        const tab = btn.dataset.bnav;
        if (tab === "home") {
          closeMobileDrawer();
          window.scrollTo({ top: 0, behavior: "smooth" });
        } else if (tab === "catalog") {
          closeMobileDrawer();
          document.getElementById("catalogKampusSection").scrollIntoView({ behavior: "smooth" });
        } else if (tab === "schedule") {
          openMobileDrawer("panelSchedule", "📅 Jadwal Makan Mingguan");
        } else if (tab === "cart") {
          openMobileDrawer("panelCart", "🛒 Keranjang & Wishlist");
        } else if (tab === "account") {
          openMobileDrawer("budget_account", "💰 Budget & Akun");
        }
      });
    });

    document.getElementById("closeSidebarDrawerBtn").addEventListener("click", closeMobileDrawer);
    document.getElementById("drawerBackdrop").addEventListener("click", closeMobileDrawer);

    window.addEventListener("resize", () => {
      if (window.innerWidth >= 1100) {
        document.getElementById("rightSidebar").classList.remove("drawer-open");
        document.getElementById("drawerBackdrop").classList.add("hidden");
        ["panelSchedule", "panelCart", "panelBudget", "panelAccount"].forEach((pid) => {
          document.getElementById(pid).classList.remove("hidden");
        });
      }
    });
  }

  document.addEventListener("DOMContentLoaded", init);
})();
