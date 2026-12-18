const state = {
  category: "All",
  products: [],
  cart: new Map(),
};

const ICONS = {
  shield: `<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 3l7 4v5c0 5-3.5 8.5-7 9-3.5-.5-7-4-7-9V7l7-4z"/><path d="M9 12l2 2 4-4"/></svg>`,
  wifi: `<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2"><path d="M5 12.5a10 10 0 0 1 14 0"/><path d="M8.5 16a5 5 0 0 1 7 0"/><circle cx="12" cy="19.5" r="1" fill="currentColor"/></svg>`,
  sofa: `<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 12V8a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v4"/><path d="M2 12h20v5h-2v2h-2v-2H6v2H4v-2H2v-5z"/></svg>`,
  bowl: `<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 12h16a8 8 0 0 1-16 0z"/><path d="M9 6c0 1.5 1 2 1 3M14 6c0 1.5 1 2 1 3"/></svg>`,
  book: `<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>`,
};

async function fetchJSON(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Request failed");
  }
  return res.json();
}

async function loadMeta() {
  const meta = await fetchJSON("/api/meta");
  document.getElementById("taglineScript").textContent = meta.tagline_script;
  document.getElementById("heroTitle").textContent = meta.hero_title;
  document.getElementById("heroPill").textContent = meta.hero_pill;
  document.getElementById("heroSubtitle").innerHTML = meta.subtitle.replace(/\n/g, "<br />");
  document.getElementById("jumpCatalogBtn").textContent = meta.cta_pill;
  document.getElementById("sealScript").textContent = meta.seal_script;
  document.getElementById("sealSub").textContent = meta.seal_sub;
  document.getElementById("whatsappNumber").textContent = meta.whatsapp_number;
  document.getElementById("addressText").textContent = meta.address;

  document.getElementById("statsMeta").textContent =
    `${meta.total_products} products • ${meta.total_orders} orders • ${meta.low_stock_count} low-stock alerts`;

  const row = document.getElementById("highlightsRow");
  if (row) {
    row.innerHTML = meta.highlights
      .map(
        (h) => `
        <div class="highlight-circle">
          <span class="highlight-icon">${ICONS[h.icon] || ""}</span>
          <span class="highlight-label">${h.label}</span>
        </div>
      `
      )
      .join("");
  }
}

async function loadProducts() {
  const q = state.category === "All" ? "" : `?category=${encodeURIComponent(state.category)}`;
  state.products = await fetchJSON(`/api/products${q}`);
  const grid = document.getElementById("productsGrid");

  if (!state.products.length) {
    grid.innerHTML = `<p class="muted">No products in this category.</p>`;
    return;
  }

  grid.innerHTML = state.products
    .map(
      (p) => `
      <article class="product-card">
        <div>
          <span class="badge">${p.badge}</span>
          <h4>${p.name}</h4>
          <div class="product-meta">${p.category} • Stock: ${p.stock}</div>
        </div>
        <div>
          <div class="product-price">₹${Number(p.price).toFixed(2)}</div>
          <button class="add-btn" style="width:100%" ${p.stock <= 0 ? "disabled" : ""} onclick="addToCart(${p.id})">
            ${p.stock <= 0 ? "Out of Stock" : "Add to Room Cart"}
          </button>
        </div>
      </article>
    `
    )
    .join("");
}

window.addToCart = function (productId) {
  const prod = state.products.find((p) => p.id === productId);
  if (!prod) return;
  const current = state.cart.get(productId) || { product: prod, qty: 0 };
  if (current.qty >= prod.stock) return;
  current.qty += 1;
  state.cart.set(productId, current);
  renderCart();
};

function renderCart() {
  const container = document.getElementById("cartItems");
  const totalEl = document.getElementById("cartTotal");
  const entries = Array.from(state.cart.values());

  if (!entries.length) {
    container.innerHTML = `<p class="muted">No items added yet.</p>`;
    totalEl.textContent = "₹0.00";
    return;
  }

  let total = 0;
  container.innerHTML = entries
    .map(({ product, qty }) => {
      const line = product.price * qty;
      total += line;
      return `
        <div class="cart-item">
          <span>${product.name} × ${qty}</span>
          <strong>₹${line.toFixed(2)}</strong>
        </div>
      `;
    })
    .join("");
  totalEl.textContent = `₹${total.toFixed(2)}`;
}

async function loadOrders() {
  const orders = await fetchJSON("/api/orders");
  const el = document.getElementById("ordersList");
  if (!orders.length) {
    el.innerHTML = `<p class="muted">No room orders yet.</p>`;
    return;
  }
  el.innerHTML = orders
    .map(
      (o) => `
      <div class="order-row">
        <strong>#${o.id} • ${o.student_name}</strong> (Room ${o.room_number})<br />
        <span>₹${Number(o.total_amount).toFixed(2)} • ${o.status} • ${o.items.length} item(s)</span>
      </div>
    `
    )
    .join("");
}

document.getElementById("categoryPills").addEventListener("click", async (e) => {
  const btn = e.target.closest(".cat-btn");
  if (!btn) return;
  document.querySelectorAll(".cat-btn").forEach((b) => b.classList.remove("active"));
  btn.classList.add("active");
  state.category = btn.dataset.category;
  await loadProducts();
});

document.getElementById("resetViewBtn").addEventListener("click", async () => {
  state.category = "All";
  document.querySelectorAll(".cat-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.category === "All");
  });
  await loadProducts();
});

document.getElementById("jumpCatalogBtn").addEventListener("click", () => {
  document.getElementById("catalogSection").scrollIntoView({ behavior: "smooth" });
});

document.getElementById("checkoutForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const feedback = document.getElementById("orderFeedback");
  const items = Array.from(state.cart.values()).map(({ product, qty }) => ({
    product_id: product.id,
    quantity: qty,
  }));

  if (!items.length) {
    feedback.textContent = "Add at least one item to your cart first.";
    return;
  }

  try {
    const order = await fetchJSON("/api/orders", {
      method: "POST",
      body: JSON.stringify({
        student_name: document.getElementById("studentName").value.trim(),
        room_number: document.getElementById("roomNumber").value.trim(),
        phone: document.getElementById("studentPhone").value.trim(),
        items,
      }),
    });
    state.cart.clear();
    renderCart();
    e.target.reset();
    feedback.textContent = `Order #${order.id} confirmed for Room ${order.room_number}!`;
    await Promise.all([loadProducts(), loadOrders(), loadMeta()]);
  } catch (err) {
    feedback.textContent = err.message;
  }
});

document.getElementById("addProductForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    await fetchJSON("/api/products", {
      method: "POST",
      body: JSON.stringify({
        name: document.getElementById("prodName").value.trim(),
        category: document.getElementById("prodCategory").value,
        badge: document.getElementById("prodBadge").value.trim() || "NEW",
        price: parseFloat(document.getElementById("prodPrice").value),
        stock: parseInt(document.getElementById("prodStock").value, 10),
      }),
    });
    e.target.reset();
    await Promise.all([loadProducts(), loadMeta()]);
  } catch (err) {
    alert(err.message);
  }
});

async function init() {
  try {
    await loadMeta();
  } catch (err) {
    console.error("Meta failed:", err);
  }

  try {
    await loadProducts();
  } catch (err) {
    console.error("Products failed:", err);
    document.getElementById("productsGrid").innerHTML = `<p class="muted">Could not load products.</p>`;
  }

  try {
    await loadOrders();
  } catch (err) {
    console.error("Orders failed:", err);
  }
}

init();